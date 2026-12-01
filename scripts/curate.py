"""Helpers for the weekly curator agent (docs/curator.md).

  python scripts/curate.py hosts [--top N]
      Summarise discovered/candidates.json: per stream host, how many channels, which
      countries and categories, and a few channel names, so a reviewer can tell whether the
      host serves one broadcaster's own channels or relays many.

  python scripts/curate.py probe FILE_OR_URL [--json]
      Probe every entry of an M3U the way the daily build does (master playlist, variant,
      first media segment) and print one line per entry: ok / dead / geo (labelled
      [Geo-blocked], not checked). Exit code 0 always; read the output.

Probes run from wherever this script runs: a stream that is geo-locked to another country
looks dead from here, so treat "dead" as a hint, not proof, for regional broadcasters.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from build import ROOT, USER_AGENT, parse_playlist, probe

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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    hosts = sub.add_parser("hosts")
    hosts.add_argument("--top", type=int, default=30)
    p = sub.add_parser("probe")
    p.add_argument("target")
    p.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.command == "hosts":
        cmd_hosts(args.top)
    else:
        cmd_probe(args.target, args.json)


if __name__ == "__main__":
    main()
