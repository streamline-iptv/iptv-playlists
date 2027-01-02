# 收录规则 · Inclusion policy

本目录只是一个索引：不存储、不转码、不转发任何视频，也不提供任何付费频道的访问方式。每条链接在每日构建时都要通过以下全部规则：

This directory is an index only: it stores, transcodes and relays no video and offers no access to paid channels. Every link must pass all of the rules below at each daily build:

1. **频道可识别** · The channel exists in [iptv-org/database](https://github.com/iptv-org/database) with a country and categories. An official FAST channel that iptv-org does not list yet can be added to [`policy/extra-channels.csv`](policy/extra-channels.csv) with its country, categories and the evidence that it is the rights holder's own channel; ids iptv-org already has (even closed ones) are never taken from that file, and every other rule below still applies.
2. **非成人、未停播** · The channel is not marked NSFW, is not in the `xxx` category and has not closed.
3. **未被投诉** · The channel is not on the iptv-org blocklist (DMCA / NSFW) and is not on our own [takedown list](policy/takedown.csv).
4. **来源可信** · The stream is served either from one of the channel's own domains (its website's domain, plus other domains its broadcaster runs, listed with evidence in [`policy/official-domains.csv`](policy/official-domains.csv)), or from a host in [`policy/allowed-hosts.txt`](policy/allowed-hosts.txt) (broadcast-grade CDNs, official free ad-supported platforms, public access TV). Links on a redirect service in [`policy/redirectors.txt`](policy/redirectors.txt) are followed at build time; the address they land on is judged by this rule and is what gets listed. If the service refuses a link with 403 because the feed is locked to another region, and the file records which platform that kind of link lands on (for example Pluto TV), the link is kept as it is, labelled geo-blocked, and judged by that platform. Bare IP addresses, unknown relay hosts and the paid-operator and aggregator accounts in [`policy/blocked-hosts.txt`](policy/blocked-hosts.txt) are always left out, even on an allowed CDN.
5. **可以播放** · Each daily build follows the stream to its first media segment (master playlist → variant → segment) and checks that the segment is real audio/video. Streams labelled geo-blocked are kept, because they can only be checked from their own country.

**来源** · Sources: every stream above can come from iptv-org, another curated list in [`sources.yml`](sources.yml), or the weekly discovery job ([`scripts/discover.py`](scripts/discover.py)). Discovery adds a stream automatically only when it is served from one of the channel's own domains; streams found on shared CDNs are listed in [`discovered/REPORT.md`](discovered/REPORT.md) and only listed after a review (by a person, or by the weekly curator agent following [`docs/curator.md`](docs/curator.md)) that finds the host serves one broadcaster's own free channels. All sources go through the same rules.

修改白名单、官方域名表、补充频道表、屏蔽列表或跳转服务列表需提交 Pull Request 并说明理由。Changes to the allowlist, the official-domains list, the extra-channels list, the blocked-hosts list or the redirector list go through a pull request with a short justification.

## YouTube 官方频道 · Official YouTube channels

[`youtube/channels.yml`](youtube/channels.yml) 列出电视台和版权方自己的 YouTube 频道（24 小时直播和官方上传的完整节目），每日构建写入 `youtube.json` 和 `youtube.m3u`（M3U 里是 youtube.com 链接，播放器须用官方嵌入播放器打开）：

1. 只收电视台或版权方自己运营的频道（官网链接到它，或 YouTube 标示为官方频道），不收搬运、剪辑或粉丝频道。主题播放列表（财经、加密货币与大宗商品、AI 科技、电商直播、太空与天气、K-pop、J-pop）也可收录公司、交易所、航天机构、气象机构、唱片公司和艺人团体自己的官方频道，规则相同，只出现在对应主题里（`topics`）。
2. 只记录频道和视频 ID，不下载、不缓存、不转发任何视频；构建时用 oEmbed 去掉关闭嵌入的视频。
3. 播放器必须使用 YouTube 官方嵌入播放器，不得去除或遮挡广告、不得在播放器上方叠加内容、不得分离音轨或后台播放，观看数、广告、字幕和地区限制都留给频道方（[YouTube API Services 开发者政策](https://developers.google.com/youtube/terms/developer-policies)）。

[`youtube/channels.yml`](youtube/channels.yml) lists broadcasters' and rights holders' own YouTube channels (24/7 live streams and full programmes they upload); the daily build writes them to `youtube.json` and `youtube.m3u` (youtube.com links that players must open in YouTube's embedded player):

1. Only a channel the broadcaster or rights holder runs itself (its website links to it, or YouTube marks it official). No re-uploads, clip or fan channels. The themed playlists (markets, crypto and commodities, AI and technology, e-commerce and live shopping, space and weather, K-pop, J-pop) may also list a company's, exchange's, space agency's, weather service's, music label's or artist group's own channel under the same rule; those appear only in their topic (`topics`).
2. Only channel and video IDs are recorded. No video is downloaded, cached or relayed; videos with embedding turned off are dropped using oEmbed.
3. Players must use YouTube's own embedded player: no removing or covering ads, no overlays on the player, no separating audio, no background playback. Views, ads, captions and regional rules stay with the channel ([YouTube API Services Developer Policies](https://developers.google.com/youtube/terms/developer-policies)).

## 下架 · Takedown

提交[下架申请](https://github.com/streamline-iptv/iptv-playlists/issues/new?template=takedown.yml)，或在申请中注明频道 ID / 链接。处理后条目会写入 `policy/takedown.csv`，下一次构建即移除。

File a [takedown request](https://github.com/streamline-iptv/iptv-playlists/issues/new?template=takedown.yml) naming the channel ID or link. Once handled, the entry is added to `policy/takedown.csv` and disappears from the next build.
