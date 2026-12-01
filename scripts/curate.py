"""Helpers for the weekly curator agent (docs/curator.md).

  python scripts/curate.py hosts [--top N]
      Summarise discovered/candidates.json: per stream host, how many channels, which
      countries and categories, and a few channel names, so a reviewer can tell whether the
      host serves one broadcaster's own channels or relays many.

  python scripts/curate.py probe FILE_OR_URL [--json]
      Probe every entry of an M3U the way the daily build does (master playlist, variant,
      first media segment) and print one line per entry: ok / dead / geo (labelled
      [Geo-blocked], not checked). Exit code 0 always; read the output.

  python scripts/curate.py fast-sports --data DATABASE_DATA_DIR [--listed INDEX_M3U]
      Read the sports groups of the FAST platforms' own channel lists (Pluto TV, Samsung TV
      Plus, Plex, Roku, as published by app-m3u-generator), match each channel by name to
      iptv-org/database, and for channels the directory does not list yet, follow the redirect,
      apply the policy and probe. Prints one line per candidate. Name matching is fuzzy: check
      that the matched channel id really is the same channel before listing it.

Probes run from wherever this script runs: a stream that is geo-locked to another country
looks dead from here, so treat "dead" as a hint, not proof, for regional broadcasters.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import sys
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path

from build import (ROOT, USER_AGENT, Policy, Redirectors, Stream, load_channels, parse_playlist, probe,
                   read_csv, resolve_redirects)

CANDIDATES = ROOT / "discovered" / "candidates.json"


def cmd_hosts(top: int) -> None:
    data = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    print(f"candidates from discovery run {data['generated']}: {len(data['hosts'])} hosts")
    for g in data["hosts"][:top]:
        streams = g["streams"]
        countries = Counter(s["country"] for s in streams)
        categories = Counter(c for s in streams for c in s["categories"])
        names = sorted({s["title"] for s in streams})
        print(f"\n{g['host']}  channels={g['channels']} streams={len(streams)}")
        print(f"  countries: {dict(countries.most_common(6))}")
        print(f"  categories: {dict(categories.most_common(6))}")
        print(f"  e.g.: {'; '.join(names[:8])}")


def read_text(target: str) -> str:
    if target.startswith(("http://", "https://")):
        request = urllib.request.Request(target, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read().decode("utf-8", errors="replace")
    return Path(target).read_text(encoding="utf-8", errors="replace")


def cmd_probe(target: str, as_json: bool) -> None:
    streams = parse_playlist(read_text(target), "probe")
    to_check = [s for s in streams if not s.geo_blocked]
    with concurrent.futures.ThreadPoolExecutor(32) as pool:
        ok = dict(zip(map(id, to_check), pool.map(probe, to_check)))
    counts: Counter[str] = Counter()
    for s in streams:
        status = "geo" if s.geo_blocked else ("ok" if ok[id(s)] else "dead")
        counts[status] += 1
        if as_json:
            print(json.dumps({"status": status, "channel": s.channel_id, "title": s.title, "url": s.url},
                             ensure_ascii=False))
        else:
            print(f"{status:4}  {s.channel_id or '-':28}  {s.title}  {s.url}")
    print(f"# {dict(counts)}", file=sys.stderr)


FAST_LISTS = "https://raw.githubusercontent.com/BuddyChewChew/app-m3u-generator/main/playlists/{}.m3u"
FAST_REGIONS = {
    "plutotv": ["us", "ca", "mx", "br", "gb", "de", "fr", "es", "it"],
    "samsungtvplus": ["us", "ca", "gb", "de", "fr", "es", "it", "in", "kr"],
    "plex": ["us", "gb", "au"],
    "roku": ["all"],
}
SPORT_GROUP = re.compile(r"sport|deport|calcio|esporte|motor", re.I)


def norm(name: str) -> str:
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"\(.*?\)|\[.*?\]", "", name)
    name = re.sub(r"\b(tv|channel|hd|network|24/7|x pluto tv|by pluto tv)\b", "", name)
    return re.sub(r"[^a-z0-9]", "", name)


def cmd_fast_sports(data: Path, listed_path: str) -> None:
    channels = load_channels(data)
    by_name: dict[str, str] = {}
    for row in read_csv(data / "channels.csv"):
        if row["id"] not in channels:
            continue
        for name in [row["name"], *(row.get("alt_names") or "").split(";")]:
            if name.strip():
                by_name.setdefault(norm(name), row["id"])
    listed = {s.channel_id for s in parse_playlist(read_text(listed_path), "listed")}
    found, unmatched, seen = [], set(), set()
    for service, regions in FAST_REGIONS.items():
        for region in regions:
            try:
                text = read_text(FAST_LISTS.format(f"{service}_{region}"))
            except OSError:
                continue
            for group, title, url in re.findall(r'#EXTINF[^\n]*group-title="([^"]*)"[^\n]*,(.*)\n(\S+)', text):
                if not SPORT_GROUP.search(group):
                    continue
                channel_id = by_name.get(norm(title))
                if channel_id is None:
                    unmatched.add(title.strip())
                elif channel_id not in listed and (channel_id, service) not in seen:
                    seen.add((channel_id, service))
                    found.append(Stream(channel_id, "", title.strip(), url, source=f"{service}_{region}"))
    policy = Policy.load(data)
    resolved = resolve_redirects(found, Redirectors.load(ROOT / "policy" / "redirectors.txt"))
    for s in resolved:
        c = channels[s.channel_id]
        admitted = policy.admits(s, c)
        status = ("ok" if probe(s) else "dead") if admitted else "policy"
        original = next(f.url for f in found if f.channel_id == s.channel_id and f.source == s.source)
        print(f"{status:6} {s.source:18} {s.title[:28]:28} -> {s.channel_id} ({c.name}, {c.country}, "
              f"{','.join(c.categories)}) via {s.host_domain}  {original}")
    print(f"\nnot in iptv-org/database ({len(unmatched)}): {'; '.join(sorted(unmatched))}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    hosts = sub.add_parser("hosts")
    hosts.add_argument("--top", type=int, default=30)
    p = sub.add_parser("probe")
    p.add_argument("target")
    p.add_argument("--json", action="store_true")
    fs = sub.add_parser("fast-sports")
    fs.add_argument("--data", type=Path, required=True)
    fs.add_argument("--listed", default="https://raw.githubusercontent.com/streamline-iptv/iptv-playlists/dist/index.m3u")
    args = parser.parse_args()
    if args.command == "hosts":
        cmd_hosts(args.top)
    elif args.command == "fast-sports":
        cmd_fast_sports(args.data, args.listed)
    else:
        cmd_probe(args.target, args.json)


if __name__ == "__main__":
    main()
