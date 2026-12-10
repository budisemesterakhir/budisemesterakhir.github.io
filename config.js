// ============================================================
//  EDIT FILE INI untuk mengganti teks, link, dan episode.
//  Angka views / likes / followers TIDAK diisi di sini:
//  angka itu diambil otomatis oleh update_stats.py -> stats.json
// ============================================================

const CONFIG = {
  judul: "Skripsi Sebelum Kiamat",
  tagline: "Serial animasi interaktif. Budi cuma mau lulus, tapi dunia keburu kiamat zombie. Kamu yang pilih: A atau B?",

  // Episode yang sudah punya halaman cerita (ep-01.html dst.): EP.01 sampai angka ini.
  halamanEpisode: 5,

  saweriaUrl: "https://saweria.co/budisemesterakhir",

  // Leaderboard donasi diambil otomatis oleh update_stats.py.
  // Link widget (berisi stream key) disimpan di saweria-leaderboard-url.txt,
  // bukan di sini, supaya tidak ikut terbuka di web.
  // Leaderboard baru muncul setelah ada donatur pertama; hanya 10 teratas yang ditampilkan.
  tampilkanLeaderboard: true,
  leaderboardMaks: 10,

  // MILESTONE (Adegan 2): angka terkumpul & target diambil otomatis dari widget milestone Saweria.
  // Link widget (berisi stream key) disimpan di saweria-milestone-url.txt, bukan di sini.
  // Target diubah di pengaturan milestone Saweria; judul di web memakai teks di bawah ini.
  milestone: { tampilkan: true, judul: "Bantuan untuk Budi!" },

  // SAWER TERBARU (Adegan 2): 3 donasi terbaru dari alert Saweria, otomatis & live.
  // Link widget alert (berisi stream key) disimpan di saweria-alert-url.txt, bukan di sini.
  // Nama/pesan yang disensor Saweria tetap disembunyikan di web.
  donasiTerbaru: { tampilkan: true, maks: 3 },

  // LIVE ONLINE: URL Firebase Realtime Database kamu (lihat SETUP-ONLINE.md), contoh:
  // firebaseUrl: "https://skripsi-sebelum-kiamat-default-rtdb.asia-southeast1.firebasedatabase.app",
  // URL ini aman ditaruh di web (hanya bisa dibaca). Kosongkan "" untuk pakai stats.json saja.
  firebaseUrl: "https://skripsi-sebelum-kiamat-default-rtdb.asia-southeast1.firebasedatabase.app",

  // Seberapa sering halaman web membaca ulang stats.json (detik), dipakai kalau firebaseUrl kosong
  refreshDetik: 1,

  platform: [
    {
      id: "youtube",
      nama: "YouTube Shorts",
      akun: "@budisemesterakhir",
      url: "https://www.youtube.com/@budisemesterakhir/shorts",
      labelFollower: "Subscriber",
    },
    {
      id: "tiktok",
      nama: "TikTok",
      akun: "@budisemesterakhir",
      url: "https://www.tiktok.com/@budisemesterakhir",
      labelFollower: "Follower",
    },
    {
      id: "instagram",
      nama: "Instagram Reels",
      akun: "@budisemesterakhir",
      url: "https://www.instagram.com/budisemesterakhir/reels/",
      labelFollower: "Follower",
    },
  ],

  // EPISODE GRATIS diambil OTOMATIS dari YouTube Shorts kamu.
  // Syarat: judul video berisi "EP.<nomor>", contoh "... | EP.03".
  // Upload episode baru -> otomatis muncul di web, tidak perlu edit apa-apa.

  // ADEGAN 4: KOMIK
  // status: "segera" (coming soon) | "preorder" | "tersedia" | "habis"
  // harga: angka rupiah, atau null kalau belum ditentukan (tampil "Coming Soon")
  // cover: link/nama file gambar sampul (misal "komik-vol1.jpg"); kosongkan "" untuk sampul kartun otomatis
  // linkBeli: link toko (Saweria, Lynk.id, Karyakarsa, Shopee, Tokopedia, dll.)
  komik: {
    deskripsi: "Cerita Budi versi komik: adegan tambahan yang tidak ada di video.",
    catatan: "Komik Vol. 1 segera hadir. Nanti pembeliannya lewat Saweria.",
    produk: [
      {
        judul: "Skripsi Sebelum Kiamat Vol. 1",
        label: "VOL.1",
        seru: "KIAMAT!",
        detail: "Komik digital · berisi EP.01–EP.05 + bonus cerita",
        harga: null,
        status: "segera",
        cover: "",
        linkBeli: "https://saweria.co/budisemesterakhir",
      },
    ],
  },
};
