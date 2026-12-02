# Setup angka live online (Firebase), ±10 menit, sekali saja

Cara kerja:

```
laptop (update_stats.py)  --kirim-->  Firebase Realtime Database  --stream live-->  web online (pengunjung)
```

Angka baru langsung muncul di layar pengunjung tanpa refresh dan tanpa menunggu hosting.

## 1. Buat database
1. Buka https://console.firebase.google.com dan login dengan akun Google kamu.
2. **Create a project** → nama bebas, misal `skripsi-sebelum-kiamat`. Google Analytics boleh dimatikan.
3. Di menu kiri: **Build → Realtime Database → Create Database**.
   - Lokasi: **Singapore (asia-southeast1)**, yang paling dekat dengan Indonesia.
   - Mode: **Start in locked mode**.
4. Salin URL database di bagian atas tab **Data**, contoh:
   `https://skripsi-sebelum-kiamat-default-rtdb.asia-southeast1.firebasedatabase.app`

## 2. Atur izin (Rules)
Tab **Rules** → ganti seluruh isinya dengan di bawah ini → **Publish**:

```json
{
  "rules": {
    ".read": false,
    ".write": false,
    "stats": { ".read": true }
  }
}
```

Artinya: siapa pun boleh **membaca** statistik (untuk web), tapi tidak ada yang bisa
**mengubahnya** kecuali updater kamu yang memegang secret.

## 3. Ambil kunci tulis (Database secret)
⚙️ **Project settings → Service accounts → Database secrets → Show** → salin.

> Jangan bagikan secret ini ke siapa pun, dan jangan taruh di `config.js`.

## 4. Isi file di folder ini
- `firebase-rahasia.json` (RAHASIA, tidak ikut ter-upload):
  ```json
  { "url": "https://....firebasedatabase.app", "secret": "SECRET_DARI_LANGKAH_3" }
  ```
- `config.js` → isi `firebaseUrl` dengan URL yang sama (URL saja, **tanpa** secret).

Updater membaca `firebase-rahasia.json` setiap kali mengirim, jadi tidak perlu di-restart.
Cek `update_stats.log` dan pastikan muncul `firebase  OK   data live terkirim`.

## Batas paket gratis (Spark)
- **100 pengunjung bersamaan** yang tersambung live. Pengunjung ke-101 dan seterusnya
  otomatis dialihkan ke pembacaan tiap 5 detik.
- 10 GB unduhan per bulan. Data statistik ini kecil (±4 KB per kiriman), cukup untuk
  puluhan ribu kunjungan per bulan.
- Kalau nanti ramai sekali, upgrade ke paket Blaze (bayar sesuai pemakaian).

## Penting
- Angka hanya bertambah saat laptop menyala dan updater berjalan. Saat laptop mati,
  web tetap menampilkan angka terakhir.
- Kalau secret bocor: buka Database secrets, hapus secret lama, buat yang baru, lalu
  isi ulang `firebase-rahasia.json`.
