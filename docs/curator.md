# Weekly curator agent

The daily build (`build.yml`) and the weekly discovery job (`discover.yml`) are mechanical: they
list streams that pass [POLICY.md](../POLICY.md) and drop streams that stop playing. What they
cannot do is judge a stream on a shared CDN: is this host one broadcaster serving its own free
channels, or a relay of somebody else's? Discovery only counts those streams. The curator agent
is a scheduled Claude session that does that review every week, keeps the hand-picked lists
healthy, and reports what changed. This file is its runbook.

It runs on Tuesdays, after Monday's discovery run. Everything it changes goes through a pull
request in this repository (and, for the website's hand-picked list, in the site repository),
which it merges itself; the next daily build then judges and probes the result like any other
source.

## Rules that never bend

- **Free and lawful only.** List a stream only when it is the broadcaster's own free stream, or
  the channel's own account on an official free ad-supported (FAST) platform (Pluto TV, Samsung
  TV Plus, Roku, Tubi, Plex, Rakuten TV, Xumo, LG Channels, Amagi/Wurl/Frequency playouts of
  those), or public, educational or government access TV.
- **Never** list: relays from paid operators or OTT services (any title tagged with a paid
  service, such as "(Vision+)"), aggregator accounts that carry many unrelated broadcasters,
  premium sports-rights channels (beIN, Sky Sports, ESPN, DAZN, TNT Sports, SuperSport, S Sport,
  Eurosport and the like) or premium movie channels unless the rights holder itself streams
  them free, adult channels, bare IP addresses, unknown relay hosts.
- **When in doubt, leave it out.** Rejecting a good stream costs little; listing a pirated one
  can cost the app its store listings.
- Do not loosen `policy/allowed-hosts.txt` to let a single list in. Add a whole host only when it
  is an official FAST platform or a broadcast CDN used only by broadcasters' own accounts, with
  the justification in the pull request.
- At most 40 new streams and at most 5 policy-file changes per run.

## Steps

### 1. Check the pipeline

```bash
gh api "repos/streamline-iptv/iptv-playlists/actions/workflows/discover.yml/runs?per_page=1" --jq '.workflow_runs[0]|[.created_at,.conclusion]'
gh api "repos/streamline-iptv/iptv-playlists/actions/workflows/build.yml/runs?per_page=3"   --jq '.workflow_runs[]|[.created_at,.conclusion]'
```

If this week's discovery run failed or was cancelled, start it once
(`gh api -X POST repos/streamline-iptv/iptv-playlists/actions/workflows/discover.yml/dispatches -f ref=main`)
and continue with last week's `discovered/candidates.json`. If the build failed on its last two
runs, read the log, fix it in this run's pull request if the fix is small, otherwise report it.

### 2. Review discovery candidates

```bash
pip install -r scripts/requirements.txt
git clone -q --depth 1 https://github.com/iptv-org/database ../database   # only if you need channel data
python scripts/curate.py hosts --top 40
```

`discovered/candidates.json` lists this week's streams that sit on an allowlisted CDN but not on
the channel's own domain, grouped by the stream's hostname. For each host, top down:

1. Who runs it? Look at the hostname, the channel names it carries, the countries and the
   categories. A host that carries one broadcaster's channels (all "Multimedios …", all RTM, all
   of one public broadcaster) is a candidate; a host mixing unrelated broadcasters from several
   countries, or titles tagged with a paid service, is a relay: reject it.
2. Find evidence: the broadcaster's own website or player loading the same host (fetch the
   channel's `website` and look for the hostname), or the host's name matching the broadcaster.
   No evidence, no listing.
3. Probe the streams you would accept: write them to a scratch M3U and run
   `python scripts/curate.py probe scratch.m3u`. Keep only `ok` streams.
4. Append the accepted streams to `sources/reviewed.m3u` as one group per host:

   ```
   # <hostname>: <owner> (<country>): <evidence>. Reviewed <YYYY-MM-DD>.
   #EXTINF:-1 tvg-id="<channel id>",<title>
   <url>
   ```

   Keep `#EXTVLCOPT` lines from the candidate when it has them.
5. A relay host that keeps coming back and is clearly a paid operator or aggregator goes into
   `policy/blocked-hosts.txt` with a comment saying whose it is, so it is never listed even if
   it is on an allowed CDN.
6. A broadcaster whose streams sit on a second domain it owns (not its website's) goes into
   `policy/official-domains.csv` with the evidence column filled; discovery will then add its
   streams by itself.

### 3. Keep the hand-picked lists healthy

```bash
python scripts/curate.py probe sources/sea-curated.m3u
python scripts/curate.py probe sources/reviewed.m3u
curl -fsSL -o /tmp/index.m3u https://raw.githubusercontent.com/streamline-iptv/iptv-playlists/dist/index.m3u
```

Remove a stream from these files only when it is `dead` now **and** the latest directory build
(`/tmp/index.m3u`) no longer lists its URL: two independent failures, so a single bad minute
does not remove a channel. Note removals in the pull request.

The website's own hand-checked list, `assets/m3u/official-tv.m3u` in `maweis1981/streamline-site`,
is the first playlist many app users get (it is the Android starter list and the App Review
list). Probe it with `python scripts/curate.py probe <path>`, then probe any `dead` entry again
ten minutes later. For an entry dead both times: if the directory (`/tmp/index.m3u`) lists a
playing stream for the same `tvg-id`, replace the URL; otherwise leave it and report it (a
geo-locked stream looks dead from the cloud). Never add channels to that list in this job.

### 4. Ship

- One branch per repository, `curator/<YYYY-MM-DD>`, one Conventional Commit
  (`chore: weekly curation <date>`), a pull request whose body lists every host accepted (with
  the evidence) or rejected, every policy change and every removal.
- Merge it yourself with a squash merge once it is open (`gh api -X PUT repos/<owner>/<repo>/pulls/<n>/merge -f merge_method=squash`).
  If the merge is refused (a permission prompt or rule), leave the pull request open, ready for
  review, and put its link at the top of the report as the one thing a person needs to do.
- After a merge, start the build so the directory updates today:
  `gh api -X POST repos/streamline-iptv/iptv-playlists/actions/workflows/build.yml/dispatches -f ref=main`.
- If nothing changed, open no pull request.

### 5. Report

Reply with a short summary in Simplified Chinese: pipeline status, streams added (by
broadcaster), hosts rejected and why, removals, the official-tv list status, links to the merged
pull requests, and anything that needs a person.
