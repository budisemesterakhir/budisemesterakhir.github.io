# Skripsi Sebelum Kiamat — Web

Web statis: statistik live (views, likes, follower/subscriber) dari YouTube Shorts,
TikTok, dan Instagram Reels, leaderboard Saweria, episode otomatis dari YouTube Shorts,
dan toko komik.

## File

| File | Isi |
|---|---|
| `config.js` | Teks, link akun, Saweria, daftar komik |
| `update_stats.py` | Updater: mengambil angka & episode terbaru → `stats.json` |
| `stats.json` | Data terbaru (dibuat otomatis, jangan diedit) |
| `saweria-leaderboard-url.txt` | Link widget leaderboard (berisi stream key, **rahasia**) |
| `pasang-jadwal.ps1` | Memasang updater agar jalan terus sejak login Windows |
| `update_stats.log` | Catatan perubahan angka & error |

## Seberapa "live"?
- Halaman web membaca `stats.json` **tiap 1 detik**, jadi angka baru langsung muncul tanpa refresh.
- Updater mengecek: TikTok tiap 15 detik, YouTube & Saweria tiap 30 detik, Instagram tiap 5 menit
  (atur di `INTERVAL` dalam `update_stats.py`). Jangan dibuat lebih cepat: platform akan
  memblokir kalau diakses terlalu sering, dan Instagram yang paling ketat.
- Kalau updater berhenti lebih dari 3 menit, titik "Otomatis" di web berubah abu-abu.

## Episode otomatis
Setiap Shorts di YouTube yang judulnya berisi `EP.<nomor>` (misal `... | EP.03`) otomatis
muncul di daftar episode, lengkap dengan thumbnail, views, dan likes.

## Komik (Adegan 4)
Edit `komik.produk` di `config.js`: judul, harga, status (`tersedia` / `preorder` / `habis`),
`linkBeli`, dan `cover` (nama file gambar sampul di folder ini, misal `komik-vol1.jpg`).
Tanpa `cover`, web membuat sampul kartun otomatis.

## Perintah
- Update sekali: `python update_stats.py`
- Hentikan updater: `Stop-ScheduledTask -TaskName "Update Statistik Zombie"`
- Hapus updater: `Unregister-ScheduledTask -TaskName "Update Statistik Zombie" -Confirm:$false`
- Lihat web di laptop: `python -m http.server 5173` lalu buka http://localhost:5173

## Online
Web live di **https://budisemesterakhir.github.io/**
(repo GitHub: budisemesterakhir/budisemesterakhir.github.io, cabang `main`).
Angka statistik live datang dari Firebase, jadi tidak perlu push untuk update angka.

Catatan lama: hosting gratis yang cocok: GitHub Pages. Setelah folder ini jadi repo GitHub, tambahkan
`--push` di `pasang-jadwal.ps1` lalu jalankan ulang (push dibatasi tiap 10 menit, dan
GitHub Pages sendiri butuh ±1 menit untuk memperbarui). `.gitignore` sudah mencegah stream key ikut ter-upload.
