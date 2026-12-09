<p align="center"><img src="docs/img/logo.svg" width="112" height="112" alt="Exit Radar"></p>

<h1 align="center">Exit Radar</h1>

<p align="center"><b>Rank CoinMarketCap hari ini, di sebelah kadar asasnya.</b><br>
<a href="README.md">English</a> · Dibina di Malaysia oleh <a href="https://aimanmalib.com">Aiman Malib</a> · <a href="https://sasateguh.com">Sasa Teguh</a></p>

Exit Radar membuat satu panggilan hidup CoinMarketCap untuk 1,000 syiling teratas. Setiap syiling mendapat kadar asasnya:
bahagian syiling pada jalur rank dan umur yang sama yang keluar dari ranking dalam 12 bulan.

![Laporan Exit Radar: kad senarai pantau dengan kadar keluar 12 bulan setiap syiling, rank ke jalur seterusnya, dan satu amaran](docs/img/report-iphone.png)

Ia juga menunjukkan berapa rank lagi setiap syiling dari jalur yang kadarnya berbeza. Kadar asas, bukan ramalan atau nasihat.

**Trek:** Markets and Trading Tools · Python 3.10+, pustaka piawai sahaja, tiada kebergantungan · MIT

**Video demo (87 saat):** [youtu.be/S6-Ka4ekGi8](https://youtu.be/S6-Ka4ekGi8)

## Kenapa

Pedagang melihat syiling turun dari rank 98 ke 104 dan menganggapnya bunyi. Sejarah berkata lain. Daripada syiling #1 hingga
#100 yang sudah 12 hingga 23 bulan dalam ranking, 1.3% keluar dari ranking dalam 12 bulan berikutnya. Pada umur yang sama di
#101 hingga #500, 9.6%, kira-kira tujuh kali ganda. Official Trump berada di #99 dalam larian di bawah, 22 bulan dalam
ranking: dua rank dari garis itu.

Exit Radar mengambil rank hari ini dari CoinMarketCap, menunjukkan syiling yang hampir dengan garis seperti itu, dan memberi
amaran bila syiling dalam senarai pantau anda masuk ke sel berkadar lebih tinggi.

## Cuba dalam 60 saat

Tanpa kunci. Ini memainkan semula larian hidup yang dirakam dalam `examples/offline/` (tiada panggilan rangkaian ke CoinMarketCap):

```bash
git clone https://github.com/aimanmalib/exit-radar && cd exit-radar
python3 -m exit_radar --offline examples/offline --out out/demo --lang ms
# buka out/demo/report.html
```

Dengan kunci CoinMarketCap anda sendiri (pelan Basic percuma memadai untuk titik akhir ini):

```bash
export CMC_API_KEY=...            # dihantar hanya sebagai kepala X-CMC_PRO_API_KEY, tidak pernah ditulis ke cakera
python3 -m exit_radar --watch BTC,ETH,TRUMP --out out/live
python3 -m exit_radar --watchlist examples/watchlist.txt --fail-on-alert   # kod keluar 3 bila ada amaran
```

Setiap larian menulis `report.html` (satu fail, boleh susun dan tapis, butang EN/BM, susun atur kad di telefon), `report.csv`
(satu baris setiap syiling; nama lajur dalam [README Inggeris](README.md#try-it-in-60-seconds)), `watchlist.json` (≤ 20
simbol; simbol yang dikongsi dua syiling = yang rank terbaik, ditanda `ambiguous`), `alerts.json` (`[]` bila tiada amaran) dan
`receipt.json` (URL tanpa kunci, baris `curl` yang menamakan `$CMC_API_KEY`, status HTTP, `credit_count`, masa, SHA-256 bait
respons). Larian lalu disimpan dalam `state/last-run.json`. Tetapan dalam `exit_radar/config.json`; teks dalam
`exit_radar/locales/`.

## Titik akhir CoinMarketCap yang dipakai

Satu panggilan setiap larian hidup:

```
GET https://pro-api.coinmarketcap.com/v1/cryptocurrency/listings/latest?start=1&limit=1000&convert=USD&sort=market_cap
Header: X-CMC_PRO_API_KEY: $CMC_API_KEY
```

Medan dibaca: `id`, `name`, `symbol`, `cmc_rank`, dan dari `quote.USD`: `price`, `volume_24h`, `percent_change_24h`,
`percent_change_7d`, `market_cap`; dari `status`: `timestamp` dan `credit_count`. Dokumen menyebut 1 kredit setiap 200
syiling (5 untuk 1,000); kedua-dua larian hidup di sini dicaj 4 (`credit_count` 4).

## Bukti panggilan sebenar

Kod panggilan: `exit_radar/cmc.py` fungsi `fetch` (petikan dalam [README Inggeris](README.md#evidence-of-a-real-call)).
Resit larian hidup kedua, 2026-12-09 12:41 UTC ([`examples/receipt.json`](examples/receipt.json)):

| | |
|---|---|
| Status HTTP | 200 |
| `credit_count` | 4 |
| Baris | 1,000 |
| Saiz respons | 1,339,052 bait, 737 ms |
| SHA-256 bait respons | `801974eb2533a073e7833551249fb836e1f0fdcfcba8abae590dfb5c927fe0a0` |

Bait respons yang tepat ada dalam `examples/offline/listings.json.gz`:

```bash
gunzip -c examples/offline/listings.json.gz | sha256sum     # 801974eb...e0a0
```

## Amaran sebenar dari dua larian hidup

Senarai pantau contoh ([`examples/watchlist.txt`](examples/watchlist.txt)) memuat BTC, ETH dan setiap syiling yang berada
dalam 5 rank dari garis #100, #500 atau #1,000 pada larian pertama (11:32 UTC). Pada larian kedua (12:41 UTC), Elastos (ELA)
yang tadinya #998 sudah keluar dari 1,000 teratas: sel `501-1000 x 48+` (6.1%) → `1001-2500 x 48+` (sekurang-kurangnya 16%;
rank tepatnya tidak diketahui kerana panggilan meliputi 1,000 teratas). Itu `examples/alerts.json` seperti yang ditulis larian.

## Jadual kadar

Kadar keluar 12 bulan ikut jalur rank dan umur ranking, terbitan 2026-12-08:

| Jalur rank | 0–11 bulan | 12–23 bulan | 24–47 bulan | 48+ bulan |
|---|---|---|---|---|
| #1–#100 | 4.8% | 1.3% | 1.0% | 0.7% |
| #101–#500 | 14% | 9.6% | 4.9% | 1.2% |
| #501–#1,000 | 12% | 8.8% | 8.5% | 6.1% |
| #1,001–#2,500 | 16% | 21% | 19% | 16% |

«Umur ranking» = bilangan bulan sejak syiling pertama kali muncul dalam ranking bulanan CoinMarketCap. «Keluar» = tiada dalam
ranking 12 bulan kemudian. Sel yang terlalu sedikit syiling ditulis `too few`, tidak diteka.

## Apa yang API CMC mungkinkan, dan di mana ia menyukarkan

**Dimungkinkan.** Satu panggilan `listings/latest` memulangkan 1,000 syiling dengan rank, harga, perubahan 24 jam dan 7 hari,
volum dan permodalan pasaran, dalam 737 ms, untuk 4 kredit. Setiap respons membawa `status.credit_count` dan
`status.timestamp`, jadi setiap laporan ada resit yang boleh disemak sesiapa.

**Menyukarkan.** `listings/latest` tiada umur ranking (`date_added` Bitcoin = 2010-07-13, sedangkan ranking bulanan bermula
Mei 2013), jadi bulan ranked pertama datang dari indeks terbitan. Simbol tidak unik (dua syiling dalam 1,000 teratas memakai
`MASK`). Syiling yang jatuh di bawah had hilang begitu sahaja dari respons, tanpa rank.

## Sumber kadar

Kadar dan indeks umur ranking diterbitkan oleh Aktuari, projek saya yang lain, di
[aktuari.sasateguh.com](https://aktuari.sasateguh.com/jadual-hayat/#rank-bands). Exit Radar tidak mengira semula jadual itu:
ia membaca blok `client-data` halaman `/aset/` dan fail indeks yang ditunjuknya, menyimpannya dalam cache, dan
menggabungkannya dengan rank hidup hari ini. Kadar asas menerangkan syiling seperti ini pada masa lalu; ia bukan ramalan untuk
syiling ini dan bukan nasihat dagangan.

## Keselamatan kunci

Kunci dibaca dari `$CMC_API_KEY` dan dihantar hanya sebagai kepala `X-CMC_PRO_API_KEY`. Ia tidak pernah dicetak atau ditulis:
resit, CSV, HTML dan log menamakan pembolehubah, bukan nilainya. Tanpa kunci dan tanpa `--offline`, Exit Radar keluar dengan
kod 2 tanpa panggilan rangkaian. Lihat [SECURITY.md](SECURITY.md).

## Ujian

```bash
python3 -m unittest discover -s tests -t .
```

Ujian berjalan luar talian atas pelayan `http.server` tempatan. Keputusan reka bentuk: [`docs/decisions/`](docs/decisions/).

## Data dan lesen

Kod: MIT ([LICENSE](LICENSE)). Data: API CoinMarketCap (rank hidup) dan jadual jalur rank serta indeks umur ranking
terbitan Aktuari (diterbitkan dari API CoinMarketCap). Bukan nasihat pelaburan.
