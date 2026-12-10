# Healthify

Tugas Besar II3160 Teknologi Sistem Terintegrasi x II3140 Pengembangan Aplikasi Web dan Mobile
Kelompok Healthify (K02)

| Nama                      | NIM      | Peran              |
| ------------------------- | -------- | ------------------ |
| Endda Tsa Azzahra Syaifur | 18224094 | Mobile Developer   |
| Gifta Mooira Prasharnissa | 18224106 | Backend dan Bisnis |

Healthify adalah layanan untuk mencatat obat rutin dan memperkirakan risiko kesehatan musiman dari data cuaca. Layanan ini mengambil prakiraan kelembaban dan curah hujan dari Open-Meteo, lalu menghitung skor risiko untuk 7 hari ke depan. Skor itu dibandingkan dengan sisa stok obat pengguna, supaya pengguna tahu apakah stoknya cukup untuk melewati periode yang rawan.

Catatan: di laporan Tugas 1 nama layanannya masih Healther, lalu kami ganti jadi Healthify. Healthify bukan alat diagnosis, dan semua data yang dipakai adalah data uji.

- Base URL: `https://healthify.stei.site/api`
- Dokumentasi (Swagger): `https://healthify.stei.site/api/docs`
- OpenAPI: `https://healthify.stei.site/api/openapi.json`

## Arsitektur

Semua service jalan di STB pakai Docker Compose. Akses dari luar lewat Cloudflare Tunnel, jadi tidak ada port yang dibuka ke internet.

```
Aplikasi mobile / kelompok lain
            |
   https://healthify.stei.site
            |
   [tunnel]  cloudflared
            |
   [gateway] nginx  -> rate limit 10 req/detik per IP
            |
   [core-service] FastAPI (Python)  -> SQLite (volume docker)
            |
   Open-Meteo (prakiraan cuaca)
```

| Kontainer    | Isi                                           | Batas resource   |
| ------------ | --------------------------------------------- | ---------------- |
| core-service | FastAPI, logika domain, auth, database SQLite | 256 MB, 0.5 CPU  |
| gateway      | nginx 1.28, pintu masuk `/api` dan rate limit | 64 MB, 0.25 CPU  |
| tunnel       | cloudflared, untuk akses publik               | 128 MB, 0.25 CPU |

Ketiganya pakai `restart: unless-stopped`, jadi kalau STB mati lalu nyala lagi, service ikut jalan lagi.

Pembagian kode di `core-service/app` mengikuti bounded context dari Tugas 1:

- `domain.py`: logika inti (skor risiko dan kesiapan stok). Isinya fungsi biasa tanpa database, jadi gampang dites.
- `weather.py`: penerjemah data Open-Meteo ke istilah domain kami ("hari lembab", "hari hujan"). Kalau format Open-Meteo berubah, cukup file ini yang diubah. Hasilnya di-cache 1 jam.
- `security.py`: hash password, JWT, dan pengecekan API key.
- `db.py`: tabel `users` dan `medicines`.
- `main.py`: daftar endpoint.

## Autentikasi

Ada dua cara, tergantung siapa yang memanggil.

| Pemanggil         | Cara                                         | Header                          |
| ----------------- | -------------------------------------------- | ------------------------------- |
| Pengguna aplikasi | login dulu, dapat token JWT (berlaku 24 jam) | `Authorization: Bearer <token>` |
| Kelompok lain     | API key dari kami                            | `X-API-Key: <key>`              |

### Cara dapat API key

Hubungi kami (kontak di bawah) dan sebutkan nama kelompok kalian. Satu kelompok dapat satu key. Key dipakai untuk endpoint `/api/public/risk` dan `/api/public/pharmacies`.

Kalau mau coba endpoint yang butuh login, pakai akun uji ini:

- email: `demo@healthify.id`
- password: `demo12345`

## Daftar Endpoint

| Method | Path                         | Auth    | Fungsi                                      |
| ------ | ---------------------------- | ------- | ------------------------------------------- |
| GET    | `/api/health`                | -       | cek service hidup                           |
| POST   | `/api/auth/register`         | -       | daftar akun                                 |
| POST   | `/api/auth/login`            | -       | login, dapat token                          |
| POST   | `/api/auth/password/forgot`  | -       | lupa password: kirim kode 6 angka ke email  |
| POST   | `/api/auth/password/reset`   | -       | atur password baru dengan kode dari email   |
| POST   | `/api/auth/password/change`  | JWT     | ganti password (wajib password lama)        |
| GET    | `/api/profile`               | JWT     | lihat profil                                |
| PUT    | `/api/profile`               | JWT     | isi lokasi dan kerentanan                   |
| GET    | `/api/medicines`             | JWT     | daftar obat                                 |
| POST   | `/api/medicines`             | JWT     | tambah obat                                 |
| PATCH  | `/api/medicines/{id}`        | JWT     | ubah stok, dosis, jadwal, atau kategori     |
| DELETE | `/api/medicines/{id}`        | JWT     | hapus obat                                  |
| POST   | `/api/medicines/{id}/intakes` | JWT    | catat minum obat (ada batas harian)         |
| DELETE | `/api/medicines/{id}/intakes/last` | JWT | batalkan catatan terakhir (maks 10 menit) |
| GET    | `/api/medicine-catalog?q=`   | JWT     | cari nama obat + kategori + efek samping    |
| GET    | `/api/wellbeing`             | JWT     | mood (Teduh), tidur (TidurKu), efek obat    |
| POST   | `/api/integrations/tidurku/login` | JWT | sambungkan akun TidurKu (email + password) |
| POST   | `/api/integrations/tidurku/akun-bersama` | JWT | sambungkan akun TidurKu lewat Akun bersama |
| DELETE | `/api/integrations/tidurku`  | JWT     | putuskan akun TidurKu                       |
| GET    | `/api/readiness`             | JWT     | skor risiko + saran stok (fitur utama)      |
| GET    | `/api/public/risk?lat=&lon=` | API key | skor risiko per lokasi, untuk kelompok lain |
| GET    | `/api/.well-known/jwks.json` | -       | kunci publik Healthify untuk akun bersama   |
| POST   | `/api/auth/federation-token` | JWT     | terbitkan token jaminan untuk Teduh/TidurKu |
| POST   | `/api/auth/federated`        | token jaminan | tukar token jaminan dengan token Healthify |
| DELETE | `/api/auth/federation/link`  | JWT     | putuskan tautan akun Teduh/TidurKu          |
| GET    | `/api/auth/federation`       | JWT     | status verifikasi email, izin, dan tautan   |
| PUT/DELETE | `/api/auth/federation/consents/{app}` | JWT | izinkan atau cabut "Tautkan ke Teduh/TidurKu" |
| POST   | `/api/auth/email/verify/request` | JWT | kirim kode verifikasi email (maks 3 per jam) |
| POST   | `/api/auth/email/verify`     | - / JWT | verifikasi email dengan token tautan atau kode 6 angka |
| POST   | `/api/auth/password`         | JWT     | atur kata sandi pertama (akun dari Teduh/TidurKu) |

Kode status yang mungkin keluar:

| Kode      | Artinya                                 |
| --------- | --------------------------------------- |
| 200 / 201 | berhasil                                |
| 400       | profil belum diisi (lokasi kosong)      |
| 401       | token atau API key salah / tidak ada    |
| 404       | data tidak ditemukan                    |
| 409       | email sudah terdaftar, atau jatah minum obat hari ini sudah habis |
| 428       | jarak minum obat terlalu dekat, kirim ulang dengan `?confirm=true` |
| 422       | format input salah                      |
| 429       | terlalu banyak request, tunggu sebentar |
| 503       | Open-Meteo sedang tidak bisa dihubungi  |

## Contoh Request

Login:

```bash
curl -X POST https://healthify.stei.site/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "demo@healthify.id", "password": "demo12345"}'
```

```json
{ "access_token": "eyJhbGciOi...", "token_type": "bearer" }
```

Isi profil dan tambah obat (token dari login di atas):

```bash
curl -X PUT https://healthify.stei.site/api/profile \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"latitude": -6.89, "longitude": 107.61, "vulnerabilities": ["asma"]}'

curl -X POST https://healthify.stei.site/api/medicines \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name": "Salbutamol", "dose_per_intake": 1, "intakes_per_day": 3, "stock_units": 8}'
```

Cek kesiapan:

```bash
curl https://healthify.stei.site/api/readiness \
  -H "Authorization: Bearer <token>"
```

```json
{
  "risk_score": 89,
  "risk_level": "tinggi",
  "humid_days": 6,
  "rainy_days": 4,
  "stock_days_left": 2.7,
  "advice": "Risiko tinggi diperkirakan dalam 7 hari ke depan, sedangkan stok obat hanya cukup sekitar 3 hari. Pertimbangkan menambah stok sebelum periode rawan.",
  "disclaimer": "Bukan diagnosis; bukan pengganti saran tenaga medis."
}
```

Endpoint untuk kelompok lain:

```bash
curl "https://healthify.stei.site/api/public/risk?lat=-6.89&lon=107.61" \
  -H "X-API-Key: <key-kelompok-kalian>"
```

```json
{
  "lat": -6.89,
  "lon": 107.61,
  "risk_score": 74,
  "risk_level": "tinggi",
  "humid_days": 6,
  "rainy_days": 4,
  "horizon_days": 7
}
```

Contoh angka di atas diambil dari hasil tes kami untuk Bandung tanggal 22 November 2026, jadi hasilnya akan beda tergantung cuaca saat dipanggil.

## Cara Skor Dihitung

1. Ambil prakiraan 7 hari dari Open-Meteo.
2. Satu hari dihitung "lembab" kalau kelembaban rata-ratanya 80% ke atas, dan "hujan" kalau curah hujannya 10 mm ke atas.
3. Skor = 100 x (0,6 x proporsi hari lembab + 0,4 x proporsi hari hujan).
4. Kalau pengguna punya kerentanan (misalnya asma), skor dikali 1,2. Skor maksimal 100.
5. Level: 0-33 rendah, 34-66 sedang, 67-100 tinggi.
6. Sisa stok = stok / (dosis x frekuensi per hari), diambil dari obat yang paling cepat habis. Kalau risikonya sedang atau tinggi dan stok kurang dari 7 hari, pengguna dapat saran untuk menambah stok.

Endpoint `/api/public/risk` memakai rumus yang sama tanpa pengali kerentanan, karena tidak ada data pengguna di sana.

## Kategori Obat dan Pengaman Minum Obat

**Kategori dan efek samping.** Katalog obat (`core-service/app/catalog.py`) memberi tiap obat kategori `fisik` atau `mental` dan efek umum dari label obat: `kantuk`, `susah_tidur`, `pola_tidur`, atau `mood`. Kategori obat yang tidak ada di katalog dipilih sendiri oleh pengguna. Di `/api/wellbeing`, efek ini dicocokkan dengan data partner:

- skor tidur TidurKu di bawah 60 dan obat bisa mengganggu tidur → catatan ditautkan ke TidurKu
- rata-rata mood Teduh di bawah 3 dan obat bisa memengaruhi mood → catatan ditautkan ke Teduh

Pesannya hanya mengajak bertanya ke dokter atau apoteker, tidak pernah menyuruh mengubah dosis atau berhenti minum obat.

**Pengaman catat minum obat.**

1. Aplikasi meminta konfirmasi sebelum mencatat.
2. Server menolak (409) bila catatan hari ini sudah sama dengan jadwal `intakes_per_day`.
3. Server meminta konfirmasi (428) bila jarak dari catatan terakhir kurang dari setengah jarak ideal (misalnya 4 jam untuk 3x sehari).
4. Catatan bisa dibatalkan maksimal 10 menit, dan stok dikembalikan.
5. Bila jadwal dari dokter berubah, pengguna mengubahnya lewat `PATCH /api/medicines/{id}` (tombol Edit). Riwayat minum tetap tersimpan, jadi batas harian tidak bisa dilewati dengan menghapus lalu menambah obat lagi.

Batasnya memakai jadwal yang diisi pengguna dari resep atau label, bukan dosis maksimal medis. Healthify bukan alat diagnosis atau resep.

## Kesepakatan Integrasi dengan Kelompok Lain

Healthify bekerja sama dengan dua kelompok dari Set L. Ketiga kelompok saling memakai API. Kesepakatan yang sama juga dicatat di README Teduh dan TidurKu.

| Kelompok | Aplikasi | Alamat API |
| -------- | -------- | ---------- |
| Teduh (K02) | kesehatan mental: mood dan WHO-5 | `https://teduh.stei.site/api` |
| nomtan (K01) | TidurKu: pelacak tidur | `https://nomtan.stei.fun/api` |

### Healthify memakai API Teduh

- Endpoint: `GET /partner/users/{kodeTeduh}/wellbeing-summary`, header `X-API-Key` dari Teduh.
- Di Healthify (Profil, Hubungkan Teduh) ada tiga cara menghubungkan Teduh. Ketiganya berujung pada Kode Teduh yang sama.
  - Akun Teduh: pengguna mengisi email dan password Teduh. Healthify memanggil `POST /auth/login` Teduh sekali untuk mencari Kode Teduh. Password dan token Teduh tidak disimpan dan tidak masuk log.
  - Akun bersama: kalau akun Teduh sudah tersambung lewat Akun bersama, Healthify memakai id akun Teduh dari sambungan itu. Tidak perlu kode atau password.
  - Kode Teduh: pengguna menempel kodenya sendiri.
- Pengguna tetap harus memberi izin untuk Healthify di aplikasi Teduh. Kalau izinnya dicabut, Teduh membalas 403 dan Healthify memutus hubungannya.
- Data yang dipakai: `averageMood7Days`, `latestWho5Score`, `updatedAt`. Ditampilkan di tab Kondisi dan dicocokkan dengan efek obat (`mood`).
- Mood per kota: `GET /partner/wellbeing-index?city={idKota}&days=7`, header `X-API-Key` yang sama. Tidak perlu akun Teduh. Kota diambil dari profil pengguna lalu diubah ke id kota Teduh (contoh "Bandung" jadi `bandung`). Data yang dipakai: `averageMood`, `averageWho5`, `users`. Teduh menyembunyikan angkanya kalau penggunanya kurang dari 5 (`available: false`), dan Healthify menampilkan bahwa datanya belum cukup. Kota yang tidak ada di daftar Teduh tidak dipanggil.
- Batas dari Teduh: 60 permintaan per menit.

### Healthify memakai API TidurKu

- Endpoint: `GET /public/aggregate/score?city={kota}&date={tanggal}`, header `X-API-Key` dari TidurKu. Kota diambil dari profil pengguna, tanggal memakai hari ini (WIB).
- Contoh balasan: `{"city":"Bandung","date":"2026-12-09","averageScore":78.2,"sampleSize":12}`. Data ini anonim, tanpa akun pengguna.
- Kalau sampel kota itu belum cukup, TidurKu membalas `404 NOT_ENOUGH_DATA` dan Healthify menampilkan bahwa data tidur belum tersedia.
- Data yang dipakai: `averageScore` dan `sampleSize`. Ditampilkan di tab Kondisi dan dicocokkan dengan efek obat (`kantuk`, `susah_tidur`, `pola_tidur`).

Selain data kota, pengguna bisa menyambungkan akun TidurKu miliknya sendiri untuk melihat lama tidurnya. Polanya sama dengan yang dipakai aplikasi Teduh ke TidurKu.

- Sambungkan dengan email dan password TidurKu (`POST /auth/login` TidurKu), atau lewat Akun bersama (`POST /auth/federated` TidurKu dengan token jaminan Healthify).
- Password hanya diteruskan ke TidurKu dan tidak disimpan. Yang disimpan hanya token login TidurKu yang berumur pendek. Token dan password tidak masuk log.
- Data diambil dari `GET /sleep-sessions?from={tanggal}&limit=100` dengan token itu. Yang dipakai hanya `endAt` dan `durationMinutes` 14 hari terakhir, dijumlah per hari bangun (WIB).
- Tab Kondisi menampilkan rata-rata lama tidur 7 hari, jumlah hari dengan tidur 7 jam atau lebih, dan tidur terakhir. Data disimpan 5 menit supaya TidurKu tidak dipanggil terus.
- Kalau token habis, kartu meminta pengguna menyambungkan lagi. Kalau disambungkan lewat Akun bersama, Healthify masuk ulang sendiri. Kalau TidurKu mati, data terakhir tetap tampil.
- Sambungan bisa diputus di Profil (`DELETE /api/integrations/tidurku`). Token dan data tidur yang tersimpan ikut dihapus.

### Kelompok lain memakai API Healthify

| Endpoint | Auth | Dipakai oleh |
| -------- | ---- | ------------ |
| `GET /api/public/risk?lat=&lon=` | `X-API-Key`, satu key per kelompok | Teduh, TidurKu |
| `GET /api/public/pharmacies?lat=&lon=&radius_m=` | `X-API-Key` | Teduh, TidurKu |
| `GET /api/medicines`, `GET /api/readiness` | JWT dari akun uji | TidurKu (layar insight), Teduh |

Data di `/api/public/*` tidak berisi data pengguna. Akun uji untuk endpoint JWT dibagikan lewat pesan pribadi. Batas dari Healthify: 10 permintaan per detik per IP, lebih dari itu dibalas 429.

### Kalau API kelompok lain mati

- Setiap panggilan diberi batas waktu 10 detik.
- Hasil yang berhasil disimpan 5 menit, jadi Healthify tidak memanggil terus-menerus.
- Kalau partner mati atau membalas error, `/api/wellbeing` tetap 200 dan bagian partner itu ditandai tidak tersedia. Aplikasi menampilkan pesan "sedang tidak merespons", dan fitur lain tetap jalan.
- API key kelompok lain disimpan di `.env` server, tidak pernah ada di aplikasi mobile.

### Bukti pemanggilan

Setiap panggilan ke Teduh dan TidurKu dicatat di log server:

```bash
docker compose logs core-service | grep partner=
```

Bentuknya seperti ini:

```
2026-12-09 21:05:12 INFO partner=tidurku status=200 ms=341 path=/api/public/aggregate/score?city=Bandung&date=2026-12-09
2026-12-09 21:05:12 INFO partner=teduh status=200 ms=255 path=/api/partner/users/***/wellbeing-summary
2026-12-09 21:06:40 INFO partner=tidurku cache=hit path=/api/public/aggregate/score?city=Bandung&date=2026-12-09
```

Kode Teduh milik pengguna disamarkan dan API key tidak ikut dicatat.

### Kontak

- Healthify: Gifta (18224106) dan Azza (18224094)
- Teduh: Melvin dan Amerta
- TidurKu: Naomi dan Antan

Perubahan endpoint atau format data dikabarkan ke kelompok lain lewat grup sebelum dipasang.

## Akun Bersama (Teduh, Healthify, TidurKu)

Bagian ini mengikuti dokumen "Kesepakatan Akun Bersama" dari tiga kelompok. Pengguna cukup login di satu aplikasi, lalu bisa masuk ke dua aplikasi lain tanpa mengetik email dan kata sandi lagi. Kata sandi tidak pernah dikirim ke aplikasi lain.

Alurnya, contoh dari Healthify ke Teduh:

1. Pengguna menyalakan "Tautkan ke Teduh" di Healthify (Profil, Akun bersama).
2. Aplikasi meminta token jaminan ke `POST /api/auth/federation-token` dengan `{"audience": "teduh"}`.
3. Server Healthify membuat token itu dan menandatanganinya dengan kunci rahasia (JWT EdDSA, Ed25519). Token berlaku 120 detik dan hanya bisa dipakai sekali.
4. Token dikirim ke `POST /auth/federated` milik Teduh. Teduh mengecek tanda tangannya dengan kunci publik kami di `/api/.well-known/jwks.json`.

Untuk arah sebaliknya, token dari Teduh atau TidurKu diterima di `POST /api/auth/federated`. Token hanya diterima kalau:

- algoritmanya EdDSA dan tanda tangannya cocok dengan kunci publik pengirim
- pengirimnya (`iss`) Teduh atau TidurKu, dan tujuannya (`aud`) Healthify
- umurnya paling lama 120 detik (selisih jam sampai 60 detik masih diterima)
- id tokennya (`jti`) belum pernah dipakai. Id ini disimpan 5 menit
- `email` dan `sub` terisi dengan benar

Endpoint ini dibatasi 10 permintaan per menit per IP dan per `sub`.

Aturan menyambungkan akun:

| Keadaan | Hasil |
| ------- | ----- |
| `iss` + `sub` sudah tertaut | langsung dapat token Healthify |
| belum ada akun dengan email itu | akun baru dibuat tanpa kata sandi (`created: true`) |
| ada akun, email terverifikasi di kedua sisi | tersambung otomatis |
| ada akun, email belum terverifikasi | `409 LINK_REQUIRES_PASSWORD`, kirim ulang token yang sama bersama `password` Healthify |
| akun sudah tertaut ke `sub` lain dari penerbit yang sama | `409 LINK_CONFLICT` |

Pesan error di endpoint akun bersama berbentuk `{"error": {"code", "message", "details"}}`, misalnya `TOKEN_INVALID`, `TOKEN_REPLAYED`, `NOT_LINKED`, `RATE_LIMITED`, dan `ISSUER_UNAVAILABLE`.

Verifikasi email memakai kode 6 angka yang diketik di aplikasi, atau tautan di email. Server hanya menyimpan hash kodenya. Kode berlaku 24 jam, hanya bisa dipakai sekali, dan hangus setelah 5 kali salah. Kalau `SMTP_USER` dan `SMTP_PASSWORD` belum diisi, kode muncul di log server (`docker compose logs core-service`) supaya tetap bisa diuji.

Di aplikasi mobile, bagian ini ada di menu Profil, Akun bersama. Isinya verifikasi email, atur kata sandi untuk akun yang dibuat lewat Teduh atau TidurKu, izin "Tautkan ke Teduh/TidurKu", dan daftar akun yang tersambung. Layar Masuk juga punya pilihan "Masuk lewat Teduh / TidurKu". Aplikasi juga bisa dibuka lewat tautan `healthify://federated?token=...`.

Yang belum dibuat: pemberitahuan ke Teduh dan TidurKu saat akun dihapus. Healthify memang belum punya fitur hapus akun.

## Menjalankan Sendiri

Butuh Docker dan Docker Compose.

```bash
git clone https://github.com/giftamooi/healthify.git
cd healthify
cp .env.example .env
```

Isi `.env`:

- `JWT_SECRET`: string acak panjang, misalnya dari `openssl rand -hex 32`
- `API_KEYS`: API key untuk kelompok lain, dipisah koma kalau lebih dari satu
- `DB_PATH`: biarkan `/data/healthify.db`
- `TUNNEL_TOKEN` dan `COMPOSE_PROFILES=tunnel`: hanya diisi di STB
- `FEDERATION_KID` dan `FEDERATION_PRIVATE_KEY`: kunci akun bersama, dibuat dengan `docker compose exec core-service python -m app.federation genkey`
- `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`: untuk mengirim email verifikasi (misalnya Gmail dengan App Password). Boleh dikosongkan, kode akan muncul di log

Lalu jalankan:

```bash
docker compose up -d --build
docker compose ps
```

Buka `http://localhost:8080/api/docs` untuk mencoba. Unit test bisa dijalankan dari folder `core-service` dengan `pip install -r requirements.txt` lalu `python -m pytest`.

Kalau `.env` diubah, kontainer perlu dibuat ulang supaya perubahannya terbaca:

```bash
docker compose up -d --force-recreate
```
