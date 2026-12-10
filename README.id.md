[English](README.md) · [简体中文](README.zh-CN.md) · [Bahasa Melayu](README.ms.md) · **Bahasa Indonesia** · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md)

# Direktori Saluran Publik Doubo

Indeks M3U saluran TV yang disiarkan **secara gratis dan terbuka** oleh penyiar di seluruh dunia, diperbarui setiap hari. Jelajahi direktori dalam bahasa Anda di <https://doubo.tv/id/playlists/>

> Repositori ini **tidak menyimpan atau meneruskan video apa pun**. Isinya hanya tautan yang lolos [kebijakan pencantuman](POLICY.md).

## Cara pakai

Tempel salah satu tautan ini ke [Doubo](https://doubo.tv) atau pemutar apa pun yang mendukung playlist M3U:

| Playlist | Tautan |
| --- | --- |
| Semua saluran | `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/index.m3u` |
| Berdasarkan negara | `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/countries/<code>.m3u` (mis. `my`, `id`, `vn`, `th`) |
| Berdasarkan kategori | `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/categories/<id>.m3u` (mis. `news`, `kids`, `sports`) |
| Berdasarkan bahasa | `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/languages/<code>.m3u` (kode ISO 639-3, mis. `msa`, `ind`, `vie`) |
| Indeks mesin | `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/index.json` |

### Negara populer

- Malaysia: `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/countries/my.m3u`
- Indonesia: `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/countries/id.m3u`
- Vietnam: `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/countries/vn.m3u`
- Thailand: `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/countries/th.m3u`
- Filipina: `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/countries/ph.m3u`
- Singapura: `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/countries/sg.m3u`

Tautan cadangan: jika jsDelivr lambat atau diblokir di jaringan Anda, ganti `https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist` dengan `https://raw.githubusercontent.com/streamline-iptv/iptv-playlists/dist`. jsDelivr bisa tertinggal beberapa jam dari build harian; tautan GitHub paling lama tertinggal beberapa menit.

### Playlist per topik

Playlist siap pakai per minat, diperbarui setiap hari. Setiap halaman topik menampilkan acara yang sedang dan akan tayang, cara menambahkan daftar, dan pemutar web gratis.

| Topik | Halaman | Playlist |
| --- | --- | --- |
| Olahraga live | [doubo.tv/id/sports/](https://doubo.tv/id/sports/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=sports) | `https://doubo.tv/m3u/topics/sports.m3u` |
| Sepak bola live (Piala Dunia, Liga Inggris) | [doubo.tv/id/football/](https://doubo.tv/id/football/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=football) | `https://doubo.tv/m3u/topics/football.m3u` |
| Kartun & anime live | [doubo.tv/id/cartoons/](https://doubo.tv/id/cartoons/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=cartoons) | `https://doubo.tv/m3u/topics/cartoons.m3u` |
| Saluran film gratis | [doubo.tv/id/movies/](https://doubo.tv/id/movies/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=movies) | `https://doubo.tv/m3u/topics/movies.m3u` |
| TV belanja live (Korea) | [doubo.tv/id/shopping/](https://doubo.tv/id/shopping/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=shopping) | `https://doubo.tv/m3u/topics/shopping.m3u` |
| Outdoor, memancing & golf | [doubo.tv/id/outdoor/](https://doubo.tv/id/outdoor/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=outdoor) | `https://doubo.tv/m3u/topics/outdoor.m3u` |
| TV Jepang & Korea live | [doubo.tv/id/japan-korea/](https://doubo.tv/id/japan-korea/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=japan-korea) | `https://doubo.tv/m3u/topics/japan-korea.m3u` |
| Saluran dokumenter | [doubo.tv/id/documentaries/](https://doubo.tv/id/documentaries/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=documentaries) | `https://doubo.tv/m3u/topics/documentaries.m3u` |
| K-pop: acara musik & grup idola | [doubo.tv/id/kpop/](https://doubo.tv/id/kpop/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=kpop) | `https://doubo.tv/m3u/topics/kpop.m3u` |
| J-pop: acara musik & grup idola | [doubo.tv/id/jpop/](https://doubo.tv/id/jpop/?utm_source=github&utm_medium=readme&utm_campaign=topics&utm_content=jpop) | `https://doubo.tv/m3u/topics/jpop.m3u` |

## Apa yang dicantumkan

1. Hanya stream dari domain situs resmi saluran, atau dari CDN penyiaran / platform streaming gratis resmi dalam [daftar izin](policy/allowed-hosts.txt).
2. Tidak ada saluran berbayar, konten dewasa, atau saluran yang sudah tutup.
3. Saluran dalam daftar blokir iptv-org atau [daftar penghapusan](policy/takedown.csv) kami tidak dicantumkan.
4. Setiap build harian memeriksa setiap stream hingga segmen video pertama dan hanya menyimpan yang bisa diputar; stream bertanda pembatasan wilayah tetap dicantumkan karena hanya bisa diperiksa dari negara asalnya.

Detail lengkap: [POLICY.md](POLICY.md).

## Sumber

Data dan tautan saluran berasal dari proyek komunitas [iptv-org/database](https://github.com/iptv-org/database) dan [iptv-org/iptv](https://github.com/iptv-org/iptv), disaring dengan kebijakan yang lebih ketat di atas. Daftar publik lain yang dikelola juga digabungkan (lihat [sources.yml](sources.yml)), dan tugas mingguan mencari playlist publik di GitHub: stream dari domain situs resmi saluran ditambahkan otomatis, sedangkan stream di CDN bersama hanya dicatat di [discovered/REPORT.md](discovered/REPORT.md) untuk ditinjau.

## Permintaan penghapusan

Pemegang hak dapat meminta saluran atau tautan dihapus melalui [permintaan penghapusan](https://github.com/streamline-iptv/iptv-playlists/issues/new?template=takedown.yml). Permintaan diproses dalam 72 jam dan berlaku pada build harian berikutnya.

## Struktur repositori

- `main`: skrip pembuat (`scripts/build.py`), kebijakan (`policy/`), dan workflow.
- `dist`: playlist yang dibuat setiap hari oleh GitHub Actions. Jangan diedit manual.

## Kontribusi

Usulan untuk daftar izin host diterima melalui pull request; jelaskan mengapa host tersebut sumber resmi. Koreksi data saluran diajukan ke [iptv-org/database](https://github.com/iptv-org/database).

## Lisensi

Kode: [MIT](LICENSE). Playlist dan data indeks: [CC BY 4.0](LICENSE-DATA.md); cantumkan “Doubo Public Channel Directory” saat menerbitkan ulang atau mengembangkan daftar ini. Lisensi ini hanya mencakup pilihan tautan kami; setiap stream milik penyiarnya.
