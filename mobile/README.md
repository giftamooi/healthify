# Healthify Mobile (React Native + Expo)

Aplikasi mobile Healthify: skor risiko musiman, lemari obat, apotek terdekat, dan kondisi (Teduh + TidurKu), ditemani maskot **Kapsi**. Bukan alat diagnosis.

- API: https://healthify.stei.site/api (dokumentasi: /api/docs)
- Desain: canvas "Healthify App Redesign"

## Akun demo

- Email: `demo@healthify.id`
- Password: `demo12345`

## Menjalankan

```bash
cd mobile
npm install
npx expo start            # scan QR dengan Expo Go
```

## Testing

```bash
npm test
```

Unit test (Jest) di `__tests__/`: validasi form, hitung sisa stok, format tanggal/jarak/jam buka apotek, progres level, index mood, dan penanganan galat API (offline, profil belum lengkap).

## Struktur

```
App.js                          navigasi: stack (masuk, profil kesehatan, tambah obat, hubungkan Teduh) + 5 tab
src/theme.js                    warna, font Nunito, warna level risiko
src/api/http.js                 fetch + timeout + jenis galat
src/api/ApiService.js           semua endpoint Healthify
src/context/AuthContext.js      token JWT + status profil
src/components/Kapsi.js         maskot Kapsi (8 pose) + latar bukit
src/components/ui.js            tombol, kartu, chip, toast, state card, dll.
src/screens/                    layar aplikasi
src/utils/                      validasi, format, lokasi, pesan antar layar
```

## Integrasi kelompok lain

Aplikasi **tidak** memanggil API kelompok lain secara langsung. Server Healthify yang memanggil, jadi API key mereka hanya ada di `.env` server.

| Kelompok | Data | Endpoint Healthify | Layar |
|---|---|---|---|
| Teduh | Rata-rata mood 7 hari, skor WHO-5 terakhir (dengan Kode Teduh dan izin pengguna) | `GET /api/wellbeing`, `PUT /api/integrations/teduh` | Tab Kondisi, Hubungkan Teduh |
| TidurKu | Skor tidur rata-rata per kota (anonim) | `GET /api/wellbeing` | Tab Kondisi |

Kalau API kelompok lain mati, bagian itu menampilkan pesan "tidak merespons" dan bagian lain tetap jalan.

Data apotek berasal dari OpenStreetMap (© kontributor OpenStreetMap) lewat `GET /api/pharmacies/nearby`.

## Build APK

```bash
npm install -g eas-cli
eas login
eas build -p android --profile preview
```
