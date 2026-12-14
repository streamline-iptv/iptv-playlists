"""Build dist/youtube.json from youtube/channels.yml.

Each listed channel is an official channel of a broadcaster or rights holder (POLICY.md).
For every channel the build records:

- whether the handle still points at the listed channel id (a handle can be given away),
- the live stream it is running now, if any, and whether that stream may be embedded,
- its latest uploads that may be embedded (Shorts left out).

Only public pages are read: the channel page, its /live page, the uploads RSS feed and each
video's embed page (the player's own verdict on whether it plays on another site; oEmbed when that
page does not answer). A video the owner keeps to YouTube itself is left out, and a channel left
with nothing playable is left out of youtube.m3u. No API key, no video data is
downloaded, and players must play everything in YouTube's own embedded player.

If YouTube does not answer for a channel, its entry from the previous build is kept so one
failed request does not empty it.

Usage: python scripts/youtube.py --channels youtube/channels.yml --out dist/youtube.json [--m3u dist/youtube.m3u]
       [--previous URL] [--uploads N]
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "en",
    # Skip the EU consent interstitial, which has no channel data in it.
    "Cookie": "SOCS=CAI; CONSENT=YES+1",
}
PREVIOUS = "https://raw.githubusercontent.com/streamline-iptv/iptv-playlists/dist/youtube.json"
# The broadcaster categories make up youtube.m3u and the site's /youtube/ page. The topic categories
# are channels listed only for a themed playlist (`topics`), such as a company's own channel.
BROADCAST = {"news", "drama", "documentary", "general"}
CATEGORIES = BROADCAST | {"business", "technology", "science", "weather", "shopping", "music"}
# Themed playlists on doubo.tv (streamline-site _config.yml topic_pages with `youtube_topic`).
TOPICS = {"finance", "crypto-commodities", "ai-tech", "ecommerce", "space-weather", "el-nino", "kpop", "jpop"}
REQUIRED = ("handle", "channel_id", "name", "broadcaster", "country", "languages", "category", "website")
OPTIONAL = ("topics",)
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "media": "http://search.yahoo.com/mrss/"}


class Unavailable(Exception):
    """YouTube did not answer usefully for this channel."""


def get(url: str, tries: int = 2, timeout: int = 20, referer: str | None = None) -> bytes:
    last: Exception | None = None
    headers = {**HEADERS, "Referer": referer} if referer else HEADERS
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                raise
            last = e
        except Exception as e:  # network errors
            last = e
        time.sleep(1 + attempt * 2)
    raise last or Unavailable(url)


# ---- channel list ---------------------------------------------------------------------------

def load_channels(path: Path) -> list[dict]:
    channels = yaml.safe_load(path.read_text(encoding="utf-8"))["channels"]
    errors, seen = [], set()
    for i, ch in enumerate(channels):
        where = f"entry {i + 1} (@{ch.get('handle', '?')})"
        for key in REQUIRED:
            if not ch.get(key):
                errors.append(f"{where}: missing {key}")
        if not re.fullmatch(r"UC[\w-]{22}", str(ch.get("channel_id", ""))):
            errors.append(f"{where}: channel_id must look like UC + 22 characters")
        if ch.get("category") not in CATEGORIES:
            errors.append(f"{where}: category must be one of {sorted(CATEGORIES)}")
        if not re.fullmatch(r"[A-Z]{2}", str(ch.get("country", ""))):
            errors.append(f"{where}: country must be an ISO 3166-1 alpha-2 code")
        if not all(re.fullmatch(r"[a-z]{3}", str(lang)) for lang in ch.get("languages") or []):
            errors.append(f"{where}: languages must be ISO 639-3 codes")
        if not str(ch.get("website", "")).startswith("https://"):
            errors.append(f"{where}: website must be an https URL")
        topics = ch.get("topics") or []
        if not isinstance(topics, list) or not set(topics) <= TOPICS:
            errors.append(f"{where}: topics must be a list from {sorted(TOPICS)}")
        if ch.get("category") not in BROADCAST and not topics:
            errors.append(f"{where}: a {ch.get('category')} channel is only listed for a topic; add topics")
        if ch.get("channel_id") in seen:
            errors.append(f"{where}: channel_id listed twice")
        seen.add(ch.get("channel_id"))
    if errors:
        raise SystemExit("youtube/channels.yml is invalid:\n  " + "\n  ".join(errors))
    return channels


# ---- YouTube pages --------------------------------------------------------------------------

def channel_page(handle: str) -> tuple[str | None, str | None]:
    """The channel id the handle points at, and the channel's avatar (for playlist logos)."""
    page = get(f"https://www.youtube.com/@{handle}").decode("utf-8", "replace")
    m = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', page)
    logo = re.search(r'<meta property="og:image" content="(https://yt3\.(?:googleusercontent|ggpht)\.com/[^"]+)"', page)
    avatar = re.sub(r"=s\d+-", "=s176-", html.unescape(logo.group(1))) if logo else None
    return (m.group(1) if m else None), avatar


# What a site sees when it embeds a video. oEmbed alone is not enough: it answers 200 for videos whose
# content owner blocks display "on this website or application" (seen live on TTV NEWS, 2026-12-09), and
# YouTube's embedded player then shows only "Watch on YouTube". The embed page, loaded with a third-party
# Referer, carries the player's own verdict in previewPlayabilityStatus.
EMBED_REFERER = "https://doubo.tv/"
REGION = ("not made this video available in your country", "not available in your country")


def playability(video: str) -> str:
    """ok, region (blocked only where the build runs: viewers elsewhere can play it), offline (a live stream or
    premiere that is not on now), blocked (never plays in an embed: owner or content claim blocks other sites,
    private, removed, age-restricted), or unknown (the embed page did not answer)."""
    try:
        page = get(f"https://www.youtube.com/embed/{video}?hl=en", timeout=20, referer=EMBED_REFERER).decode("utf-8", "replace")
    except Exception:
        return "unknown"
    i = page.find("previewPlayabilityStatus")
    if i < 0:
        return "unknown"
    part = page[i:i + 3000].replace('\\"', '"')
    m = re.search(r'"status":"([A-Z_]+)"', part)
    if not m:
        return "unknown"
    status = m.group(1)
    if status == "OK":
        return "ok"
    if status == "LIVE_STREAM_OFFLINE":
        return "offline"
    if status == "UNPLAYABLE" and any(r in part for r in REGION):
        return "region"
    if status in ("UNPLAYABLE", "LOGIN_REQUIRED", "ERROR", "AGE_CHECK_REQUIRED", "CONTENT_CHECK_REQUIRED"):
        return "blocked"
    return "unknown"


def oembed_ok(video: str) -> bool:
    """oEmbed answers 401 when the owner turned embedding off (and 404 when the video is gone)."""
    try:
        get(f"https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v={video}", timeout=15)
        return True
    except urllib.error.HTTPError:
        return False


def embeddable(video: str) -> bool:
    """Whether YouTube's embedded player will play the video on a third-party site or app."""
    state = playability(video)
    if state == "unknown":
        return oembed_ok(video)
    if state == "offline":
        return False
    return state in ("ok", "region")


def live_now(handle: str) -> dict | None:
    """The live stream the channel is running now, from its /live page (the /channel/UC…/live
    form no longer resolves to the stream)."""
    page = get(f"https://www.youtube.com/@{handle}/live").decode("utf-8", "replace")
    # YouTube serves two shapes of this page: one with the player response (canonical link,
    # isLiveNow) and a lighter one with only the watch-next data (current video endpoint, isLive on the
    # view count). Its first "videoId" is often a recommended video, so only these markers are trusted.
    live = '"isLiveNow":true' in page or '"isLive":true,"extraShortViewCount"' in page
    m = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/watch\?v=([\w-]{11})"', page) \
        or re.search(r'"currentVideoEndpoint":\{.{0,400}?"videoId":"([\w-]{11})"', page) \
        or re.search(r'"updatedMetadataEndpoint":\{"videoId":"([\w-]{11})"', page)
    if not m or not live:
        return None
    runs = re.search(r'"videoPrimaryInfoRenderer":\{"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', page)
    meta = re.search(r'<meta name="title" content="([^"]+)"', page)
    title = json.loads(f'"{runs.group(1)}"') if runs else html.unescape(meta.group(1)) if meta else ""
    video = m.group(1)
    return {"video": video, "title": title.strip(), "embeddable": embeddable(video)}


def uploads(channel_id: str, limit: int) -> list[dict]:
    feed = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?playlist_id=UU{channel_id[2:]}", tries=3))
    items = []
    for entry in feed.findall("a:entry", NS):
        video = entry.findtext("yt:videoId", namespaces=NS)
        title = entry.findtext("a:title", namespaces=NS) or ""
        link = entry.find("a:link", NS)
        if not video or "/shorts/" in (link.get("href", "") if link is not None else "") or re.search(r"#shorts\b", title, re.I):
            continue
        items.append({"video": video, "title": title.strip()[:200], "published": (entry.findtext("a:published", namespaces=NS) or "")[:10]})
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        allowed = list(pool.map(lambda i: embeddable(i["video"]), items))
    return [i for i, ok in zip(items, allowed) if ok][:limit]


# ---- build ----------------------------------------------------------------------------------

def listed(ch: dict) -> dict:
    """The fields copied from channels.yml into youtube.json."""
    return {key: ch[key] for key in REQUIRED + OPTIONAL if key in ch}


def entry(ch: dict, limit: int) -> dict:
    found, logo = channel_page(ch["handle"])
    if found and found != ch["channel_id"]:
        # The handle now belongs to another channel: never point people at it.
        raise SystemExit(f"@{ch['handle']} now resolves to {found}, not the listed {ch['channel_id']}; review youtube/channels.yml")
    cid = ch["channel_id"]
    out = listed(ch)
    out["url"] = f"https://www.youtube.com/@{ch['handle']}"
    if logo:
        out["logo"] = logo
    out["uploads_playlist"] = f"UU{cid[2:]}"
    out["live"] = live_now(ch["handle"])
    out["videos"] = uploads(cid, limit)
    return out


GROUPS = {"news": "News", "drama": "Drama", "documentary": "Documentary", "general": "General"}


def m3u(channels: list[dict]) -> str:
    """The channels as an IPTV playlist, so players list them like any other channel.

    A channel running an embeddable live stream points at that stream; any other channel points at
    its uploads playlist. Players must recognise these youtube.com addresses and play them in
    YouTube's embedded player (embed/<video> or embed/videoseries?list=<playlist>), never extract
    the media."""
    def attr(value: str) -> str:
        return value.replace('"', "'").replace("\n", " ").strip()

    lines = ["#EXTM3U", "# Official broadcaster YouTube channels. Play only in YouTube's embedded player (POLICY.md)."]
    for c in channels:
        if c.get("category") not in BROADCAST:
            continue  # listed for a themed playlist only (doubo.tv topic pages)
        live = c.get("live")
        if live and live.get("embeddable"):
            url = f"https://www.youtube.com/watch?v={live['video']}"
        elif c.get("videos"):
            url = f"https://www.youtube.com/playlist?list={c.get('uploads_playlist') or 'UU' + c['channel_id'][2:]}"
        else:
            continue
        logo = f' tvg-logo="{attr(c["logo"])}"' if c.get("logo") else ""
        group = GROUPS.get(c.get("category", ""), "General")
        lines.append(f'#EXTINF:-1 tvg-country="{attr(c.get("country", ""))}"{logo} group-title="{group}",{attr(c["name"])}')
        lines.append(url)
    return "\n".join(lines) + "\n"


def recheck(entry: dict) -> dict:
    """A previous build's entry, with what no longer plays in an embed taken out (older builds only asked
    oEmbed, which passes videos the owner keeps to YouTube itself)."""
    live = entry.get("live")
    if live and live.get("embeddable"):
        entry["live"] = {**live, "embeddable": embeddable(live["video"])}
    videos = entry.get("videos") or []
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        allowed = list(pool.map(lambda i: embeddable(i["video"]), videos))
    entry["videos"] = [v for v, ok in zip(videos, allowed) if ok]
    return entry


def previous_entries(url: str) -> dict[str, dict]:
    try:
        data = json.loads(get(url, tries=2))
        return {c["channel_id"]: c for c in data.get("channels", [])}
    except Exception:
        return {}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--channels", default="youtube/channels.yml", type=Path)
    parser.add_argument("--out", default="dist/youtube.json", type=Path)
    parser.add_argument("--m3u", default="dist/youtube.m3u", type=Path, help="the same channels as an M3U playlist")
    parser.add_argument("--previous", default=PREVIOUS, help="last published youtube.json, used when a channel fails")
    parser.add_argument("--uploads", type=int, default=12, help="latest embeddable uploads to keep per channel")
    parser.add_argument("--check", action="store_true", help="only validate the channel list")
    args = parser.parse_args()

    channels = load_channels(args.channels)
    if args.check:
        print(f"{len(channels)} channels OK")
        return

    previous = previous_entries(args.previous)
    built, kept = [], 0
    for ch in channels:
        try:
            item = entry(ch, args.uploads)
        except (Unavailable, urllib.error.URLError, ET.ParseError, TimeoutError) as e:
            old = previous.get(ch["channel_id"])
            print(f"  @{ch['handle']}: {type(e).__name__} {e}; {'kept previous entry' if old else 'left out'}", file=sys.stderr)
            if old:
                built.append(recheck({**{k: v for k, v in old.items() if k not in OPTIONAL}, **listed(ch)}))
                kept += 1
            continue
        live = item["live"]
        state = "yes" if live and live["embeddable"] else "not embeddable" if live else "no"
        print(f"  @{ch['handle']}: live={state}, {len(item['videos'])} videos")
        if not (live and live["embeddable"]) and not item["videos"]:
            # Nothing plays outside YouTube (TTV NEWS, 2026-12): players hide it; review channels.yml.
            print(f"::warning::@{ch['handle']} has nothing that plays in an embed; left out of youtube.m3u")
        built.append(item)

    out = {
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": "Official broadcaster channels. Play only in YouTube's embedded player (POLICY.md).",
        "channels": built,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.m3u.write_text(m3u(built), encoding="utf-8")
    live = sum(1 for c in built if c.get("live") and c["live"].get("embeddable"))
    print(f"{len(built)} of {len(channels)} channels written ({live} live now, {kept} from the previous build) to {args.out}")


if __name__ == "__main__":
    main()
