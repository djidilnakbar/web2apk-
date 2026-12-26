<div align="center">

<img src="web2apk/assets/banner.jpg" alt="Web ke APK" width="100%">

# Web ke APK

**Ubah tautan atau HTML menjadi aplikasi Android, langsung dari HP lewat Termux, di browser maupun Telegram.**

![Platform](https://img.shields.io/badge/platform-Termux-black)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Android](https://img.shields.io/badge/Android-7.0%2B-green)
![License](https://img.shields.io/badge/license-MIT-yellow)

</div>

## Fitur

- Sumber konten: URL https, kode HTML, file proyek, atau satu ZIP (maks. 35 MB)
- Nama, ID paket, versi, ikon, dan izin aplikasi dapat diatur
- Build dan tanda tangan APK dilakukan di HP
- Mini App Telegram dengan akses terbatas untuk pengguna terdaftar
- Panel admin lokal untuk mengelola akses

## Instalasi

Pasang [Termux dari F-Droid](https://f-droid.org/packages/com.termux/), lalu:

```bash
pkg install -y git make
git clone https://github.com/USERNAME/web2apk-termux.git
cd web2apk-termux
make
```

`make` hanya menampilkan pilihan, belum menjalankan apa pun.

Alat build dan Android platform diunduh otomatis saat pertama dijalankan.

## Perintah

| Perintah | Fungsi |
| --- | --- |
| `make web` | Versi web lokal di Chrome |
| `make tele` | Bot Telegram dan panel admin |
| `make update` | Perbarui aplikasi dan lengkapi alat build |
| `make password` | Ubah password admin, token, atau ID |
| `make test` | Jalankan tes otomatis |

Hentikan dengan `CTRL + C`.

## Menjalankan di Telegram

1. Buat bot melalui [@BotFather](https://t.me/BotFather) dan salin tokennya.
2. Siapkan ID Telegram Anda (angka).
3. Jalankan `make tele`, lalu isi token dan ID saat diminta.
4. Kirim `/start` ke bot Anda.

Alamat publik dibuat otomatis melalui Cloudflare Tunnel dan berganti setiap bot dijalankan.

## Konfigurasi

Semua pengaturan ada di `telegram.env` (contoh: `telegram.env.example`):

```
BOT_TOKEN=token_dari_botfather
OWNER_ID=id_telegram_anda
ADMIN_PASSWORD=password_panel_admin
```

Jika `ADMIN_PASSWORD` kosong, `make tele` membuatkan password acak.

## Panel admin

Buka `http://localhost:8090` di HP yang menjalankan bot.

![Panel admin](docs/panel-admin.png)

## Pembaruan

`make update` mengambil pembaruan dari GitHub (folder hasil `git clone`). Berkas `web2apk-lengkap.zip` di folder Download juga dipasang otomatis, dengan cadangan.

## Struktur

```
web2apk/
  server.py       Server lokal dan proses build
  telegram.py     Bot dan Mini App Telegram
  admin.py        Panel admin
  generator.py    Pembuat project Android
  archive.py      Pemeriksa dan pengekstrak ZIP
  templates/      Kode Java aplikasi
  ui/             Antarmuka web
  assets/         Gambar bot
tests/            Tes otomatis
```

## Keamanan

- Token bot dan password admin disimpan di `telegram.env` dan tidak ikut ke Git.
- Daftar pengguna dan kunci tanda tangan disimpan di `~/web2apk/`, di luar repositori.
- Cadangkan `~/web2apk/key.jks`. Tanpa kunci ini, aplikasi lama tidak dapat diperbarui.
- Kunci tanda tangan memakai kata sandi bawaan. Jangan dipakai untuk rilis di Play Store.

## Lisensi

[MIT](LICENSE)
