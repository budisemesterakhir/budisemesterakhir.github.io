"""
Ambil statistik terbaru dari YouTube, TikTok, dan Instagram lalu simpan ke stats.json.

Pakai:   python update_stats.py          (sekali jalan)
         python update_stats.py --loop   (jalan terus, lihat INTERVAL)
Jadwal:  jalankan pasang-jadwal.ps1 sekali (updater otomatis jalan tiap login).

Tidak butuh paket tambahan. Instagram dibaca dengan Microsoft Edge (mode headless),
yang sudah terpasang di Windows.
Kalau satu platform gagal, angka lamanya dipakai (tidak jadi 0).
"""

import base64
import html
import json
import os
import queue
import re
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

HANDLE_YT = "budisemesterakhir"
HANDLE_TT = "budisemesterakhir"
HANDLE_IG = "budisemesterakhir"

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "stats.json"
LOG = ROOT / "update_stats.log"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
# Profil Edge terpisah untuk mode loop dan sekali-jalan, supaya keduanya tidak bentrok
EDGE_PROFILE = Path(os.environ.get("LOCALAPPDATA", ROOT)) / (
    "zombie-stats-edge" if "--loop" in sys.argv else "zombie-stats-edge-manual")


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "ignore")


def parse_num(text: str) -> int:
    """'1.2K' -> 1200, '3,218' -> 3218, '2M' -> 2000000"""
    t = text.strip().replace(",", "").upper()
    mult = 1
    if t.endswith("K"):
        mult, t = 1_000, t[:-1]
    elif t.endswith("M"):
        mult, t = 1_000_000, t[:-1]
    elif t.endswith("B"):
        mult, t = 1_000_000_000, t[:-1]
    return int(round(float(t) * mult))


# ---------------------------------------------------------------- YouTube
_THUMB_TETAP = {}


def yt_thumbnail(vid: str) -> str:
    """Gambar Shorts yang benar-benar ada. Video baru sering belum punya semua ukuran."""
    if vid in _THUMB_TETAP:
        return _THUMB_TETAP[vid]
    for nama in ("oardefault", "oar2", "maxresdefault", "hqdefault"):
        url = f"https://i.ytimg.com/vi/{vid}/{nama}.jpg"
        try:
            get(url)  # 404 akan gagal
        except Exception:
            continue
        if nama in ("oardefault", "oar2"):
            _THUMB_TETAP[vid] = url  # sudah versi tegak, tidak perlu dicek lagi
        return url
    return ""


def youtube() -> dict:
    page = get(f"https://www.youtube.com/@{HANDLE_YT}/shorts")
    subs = re.search(r'"accessibilityLabel":"([\d.,]+[KMB]?) subscribers', page)
    ids = list(dict.fromkeys(re.findall(r'"videoId":"([\w-]{11})"', page)))
    videos = []
    for vid in ids:
        p = get(f"https://www.youtube.com/shorts/{vid}")
        views = re.search(r'"viewCount":"(\d+)"', p)
        # Halaman juga memuat video rekomendasi; "likeCount" hanya milik video ini.
        likes = (re.search(r'"likeCount":"(\d+)"', p)
                 or re.search(r'"accessibilityText":"like this video along with ([\d,]+) other', p))
        title = re.search(r'<meta name="title" content="([^"]*)"', p)
        videos.append({
            "id": vid,
            "judul": html.unescape(title.group(1)) if title else "",
            "url": f"https://www.youtube.com/shorts/{vid}",
            "thumbnail": yt_thumbnail(vid),
            "views": int(views.group(1)) if views else 0,
            "likes": parse_num(likes.group(1)) if likes else 0,
        })
    return {
        "followers": parse_num(subs.group(1)) if subs else None,
        "views": sum(v["views"] for v in videos),
        "likes": sum(v["likes"] for v in videos),
        "videos": videos,
    }


# ---------------------------------------------------------------- TikTok
def tiktok() -> dict:
    page = get(f"https://www.tiktok.com/embed/@{HANDLE_TT}")
    followers = re.search(r'"followerCount":(\d+)', page)
    hearts = re.search(r'"heartCount":(\d+)', page)
    videos = {}
    for m in re.finditer(r'"id":"(\d{17,20})"', page):
        chunk = page[m.end(): m.end() + 3000]
        nxt = re.search(r'"id":"\d{17,20}"', chunk)
        if nxt:
            chunk = chunk[: nxt.start()]
        play = re.search(r'"playCount":(\d+)', chunk)
        if play:
            digg = re.search(r'"diggCount":(\d+)', chunk)
            cover = re.search(r'"(?:originCoverUrl|coverUrl)":("(?:[^"\\]|\\.)*")', chunk)
            videos[m.group(1)] = {
                "id": m.group(1),
                "url": f"https://www.tiktok.com/@{HANDLE_TT}/video/{m.group(1)}",
                "views": int(play.group(1)),
                "likes": int(digg.group(1)) if digg else 0,
                "thumbnail": json.loads(cover.group(1)) if cover else "",
            }
    if followers is None or not videos:
        raise RuntimeError("halaman embed TikTok tidak berisi data")
    vids = list(videos.values())
    return {
        "followers": int(followers.group(1)),
        "views": sum(v["views"] for v in vids),
        "likes": int(hearts.group(1)) if hearts else 0,
        "videos": vids,
    }


# ---------------------------------------------------------------- Instagram
def edge_dump(url: str) -> str:
    edge = next((p for p in EDGE_PATHS if Path(p).exists()), None)
    if not edge:
        raise RuntimeError("Microsoft Edge tidak ditemukan")
    res = subprocess.run(
        [edge, "--headless=new", "--disable-gpu", "--no-first-run",
         f"--user-data-dir={EDGE_PROFILE}", "--virtual-time-budget=15000",
         "--dump-dom", url],
        capture_output=True, timeout=60,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return res.stdout.decode("utf-8", "ignore")


def instagram() -> dict:
    page = edge_dump(f"https://www.instagram.com/{HANDLE_IG}/reels/")
    followers = re.search(r'title="([\d.,]+[KMB]?)"><span[^>]*>[^<]*</span></span> followers', page) \
        or re.search(r'>([\d.,]+[KMB]?)</span></span> followers', page)
    codes = set(re.findall(rf'href="/{HANDLE_IG}/reel/([\w-]+)/"', page))
    # Di data JSON halaman, tiap reel ditulis: ..."like_count":N,"play_count":N,..."code":"XXXX"
    out, seen, prev_end = [], set(), 0
    for m in re.finditer(r'"code":"([\w-]+)"', page):
        code = m.group(1)
        seg = page[max(prev_end, m.start() - 1500): m.start()]
        prev_end = m.end()
        if code not in codes or code in seen:
            continue
        play = re.findall(r'"play_count":(\d+)', seg)
        like = re.findall(r'"like_count":(\d+)', seg)
        seen.add(code)
        out.append({
            "id": code,
            "url": f"https://www.instagram.com/reel/{code}/",
            "views": int(play[-1]) if play else 0,
            "likes": int(like[-1]) if like else 0,
        })
    if not out:
        # Kadang Instagram mengirim halaman tidak lengkap (followers ada, daftar reels kosong).
        # Anggap gagal supaya angka lama tetap dipakai, bukan jadi 0.
        raise RuntimeError("daftar reels Instagram tidak terbaca (mungkin diminta login)")
    return {
        "followers": parse_num(followers.group(1)) if followers else None,
        "views": sum(r["views"] for r in out),
        "likes": sum(r["likes"] for r in out),
        "videos": out,
    }


# ---------------------------------------------------------------- Saweria
class _TextLines(HTMLParser):
    """Kumpulkan potongan teks yang terlihat di dalam <div id="__next">."""

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.inside = False
        self.skip = 0
        self.lines = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        if self.inside:
            self.depth += 1
        elif dict(attrs).get("id") == "__next":
            self.inside, self.depth = True, 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if self.inside:
            self.depth -= 1
            if self.depth <= 0:
                self.inside = False

    def handle_data(self, data):
        t = " ".join(data.split())
        if self.inside and not self.skip and t:
            self.lines.append(t)


AMOUNT = re.compile(r"(?:Rp\.?\s*)?([\d][\d.,]*)\s*$", re.I)


def saweria() -> dict:
    url_file = ROOT / "saweria-leaderboard-url.txt"
    if not url_file.exists():
        raise RuntimeError("saweria-leaderboard-url.txt tidak ada")
    url = url_file.read_text(encoding="utf-8").strip()
    p = _TextLines()
    p.feed(edge_dump(url))
    lines = [l for l in p.lines if l not in ("...", "…")]
    # Widget menampilkan judul lalu pasangan "nama" + "jumlah".
    entries, title, pending = [], None, None
    for line in lines:
        if re.fullmatch(r"#?\d{1,2}\.?", line):
            continue  # nomor urut (1, 2, #3, ...)
        m = AMOUNT.search(line)
        is_amount = bool(m) and ("rp" in line.lower() or re.fullmatch(r"\d{1,3}([.,]\d{3})+|\d{4,}", line))
        if is_amount:
            inline = line[: m.start()].strip(" -:|").removesuffix("Rp").strip(" -:|")
            if inline and pending and title is None and not entries:
                title = pending  # baris sebelumnya adalah judul widget
            nama = (inline or pending or "").strip()
            if nama:
                jumlah = int(re.sub(r"[.,]", "", m.group(1)))
                entries.append({"nama": nama, "jumlah": jumlah})
            pending = None
        else:
            if pending and title is None and not entries:
                title = pending
            pending = line
    if title is None and pending and not entries:
        title = pending
    return {"judul": title or "", "donatur": entries[:20]}


def milestone() -> dict:
    """Widget milestone Saweria: judul + "RpX / RpY"."""
    url_file = ROOT / "saweria-milestone-url.txt"
    if not url_file.exists():
        raise RuntimeError("saweria-milestone-url.txt tidak ada")
    url = url_file.read_text(encoding="utf-8").strip()
    p = _TextLines()
    p.feed(edge_dump(url))
    teks = " ".join(p.lines)
    m = re.search(r"Rp\.?\s*([\d.,]+)\s*/\s*Rp\.?\s*([\d.,]+)", teks, re.I)
    if not m:
        raise RuntimeError("angka milestone tidak terbaca")
    angka = lambda s: int(re.sub(r"[.,]", "", s))
    judul = next((l for l in p.lines if not re.search(r"Rp\.?\s*[\d]", l, re.I)), "")
    return {"judul": judul, "terkumpul": angka(m.group(1)), "target": angka(m.group(2))}


# ---------------------------------------------------------------- Saweria: donasi terbaru (alert)
# Widget alert Saweria tidak punya riwayat: donasi dikirim langsung lewat WebSocket
# wss://events.saweria.co/stream?streamKey=... saat terjadi. Updater ikut tersambung
# (sama seperti widget di OBS) dan menyimpan beberapa donasi terbaru.
ALERT_URL_FILE = ROOT / "saweria-alert-url.txt"
ALERT_SAMPLE = ROOT / "saweria-alert-contoh.log"   # contoh pesan mentah (lokal, tidak di-upload)
DONASI_MAKS = 3
# Riwayat donasi disimpan permanen di file ini (tidak ikut di-upload ke GitHub) supaya tidak hilang
# walaupun stats.json terhapus atau dibuat ulang.
DONASI_FILE = ROOT / "donasi-riwayat.json"
DONASI_SIMPAN = 100


def muat_riwayat() -> list:
    try:
        d = json.loads(DONASI_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, list) else []
    except Exception:
        return []


def simpan_riwayat(daftar: list) -> None:
    try:
        tmp = DONASI_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(daftar[:DONASI_SIMPAN], ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, DONASI_FILE)
    except Exception as e:  # noqa: BLE001
        log(f"donasi    GAGAL simpan riwayat {e!r}")


def pulihkan_donasi(state: dict) -> bool:
    """Kalau daftar donasi di state kosong tapi riwayat ada, isi lagi. True kalau ada yang dipulihkan."""
    if state.get("donasiTerbaru"):
        return False
    riwayat = muat_riwayat()
    if not riwayat:
        return False
    state["donasiTerbaru"] = riwayat[:DONASI_MAKS]
    log(f"donasi    DIPULIHKAN {len(state['donasiTerbaru'])} donasi dari riwayat")
    return True


LEADERBOARD_MAKS = 10


def gabung_leaderboard(lb) -> dict:
    """Gabungkan leaderboard widget Saweria dengan riwayat sawer di laptop, maksimal 10 teratas.
    Widget Saweria kadang tidak menampilkan semua donatur (misalnya yang kecil), jadi donatur dari
    riwayat ikut dimasukkan. Kalau satu nama ada di dua sumber, dipakai angka yang lebih besar
    (bukan dijumlah), supaya tidak terhitung dua kali."""
    lb = dict(lb or {})
    gabung = {}
    for d in lb.get("donatur") or []:
        nama = str(d.get("nama") or "").strip()
        if nama:
            gabung[nama.lower()] = {"nama": nama, "jumlah": int(d.get("jumlah") or 0)}
    total = {}
    for r in muat_riwayat():
        nama = str(r.get("nama") or "").strip() or "Seseorang"
        kunci = str(r.get("id")) if nama == "Seseorang" else nama.lower()  # anonim jangan digabung
        t = total.setdefault(kunci, {"nama": nama, "jumlah": 0})
        t["jumlah"] += int(r.get("jumlah") or 0)
    for kunci, t in total.items():
        if kunci in gabung:
            gabung[kunci]["jumlah"] = max(gabung[kunci]["jumlah"], t["jumlah"])
        else:
            gabung[kunci] = t
    urut = sorted(gabung.values(), key=lambda x: (-x["jumlah"], x["nama"].lower()))
    lb["donatur"] = urut[:LEADERBOARD_MAKS]
    lb.setdefault("judul", "")
    return lb
alert_queue: "queue.Queue[dict]" = queue.Queue()


class MiniWebSocket:
    """Klien WebSocket kecil (tanpa paket tambahan), cukup untuk menerima pesan teks."""

    def __init__(self, url: str, timeout: float = 30):
        u = urllib.parse.urlsplit(url)
        host, port = u.hostname, u.port or 443
        path = u.path + ("?" + u.query if u.query else "")
        raw = socket.create_connection((host, port), timeout=timeout)
        self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\n"
               f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
               f"Origin: https://saweria.co\r\nUser-Agent: {UA}\r\n\r\n")
        self.sock.sendall(req.encode())
        self.buf = b""
        while b"\r\n\r\n" not in self.buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("koneksi ditutup saat handshake")
            self.buf += chunk
        head, self.buf = self.buf.split(b"\r\n\r\n", 1)
        status = head.split(b"\r\n", 1)[0]
        if b" 101" not in status:
            raise ConnectionError(f"handshake ditolak: {status.decode(errors='ignore')}")

    def _read(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("koneksi ditutup")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, opcode: int, payload: bytes = b"") -> None:
        mask = os.urandom(4)
        n = len(payload)
        head = bytes([0x80 | opcode])
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack(">Q", n)
        body = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(head + mask + body)

    def recv_text(self):
        """Kembalikan satu pesan teks. Ping dibalas otomatis. None kalau timeout."""
        parts, first_op = [], None
        while True:
            try:
                b1, b2 = self._read(2)
            except socket.timeout:
                if parts:
                    raise
                return None
            fin, op = b1 & 0x80, b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            data = self._read(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if op == 0x9:          # ping
                self.send(0xA, data)
                continue
            if op == 0xA:          # pong
                continue
            if op == 0x8:          # close
                raise ConnectionError("server menutup koneksi")
            if op in (0x1, 0x2):
                first_op = op
            parts.append(data)
            if fin:
                return b"".join(parts).decode("utf-8", "ignore") if first_op == 0x1 else None

    def close(self):
        try:
            self.send(0x8)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


def _simpan_contoh(text: str) -> None:
    try:
        lama = ALERT_SAMPLE.read_text(encoding="utf-8").splitlines() if ALERT_SAMPLE.exists() else []
        lama.append(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {text[:4000]}")
        ALERT_SAMPLE.write_text("\n".join(lama[-10:]) + "\n", encoding="utf-8")
    except Exception:
        pass


def donasi_dari_pesan(text: str) -> list:
    """Ambil daftar donasi dari satu pesan WebSocket Saweria."""
    try:
        msg = json.loads(text)
    except ValueError:
        return []
    if not isinstance(msg, dict) or msg.get("type") in ("action", "queue"):
        return []
    out = []
    for d in msg.get("data") or []:
        if not isinstance(d, dict) or "amount" not in d:
            continue
        try:
            jumlah = int(float(str(d.get("amount")).replace(",", "")))
        except ValueError:
            continue
        nama = "Seseorang" if d.get("is_name_flagged") else (str(d.get("donator") or "").strip() or "Seseorang")
        pesan = "" if d.get("is_message_flagged") else str(d.get("message") or "").strip()
        out.append({
            "id": str(d.get("id") or f"{nama}-{jumlah}-{pesan}")[:80],
            "nama": nama[:60],
            "jumlah": jumlah,
            "mataUang": str(d.get("currency") or "IDR"),
            "pesan": pesan[:280],
            "waktu": now_iso(),
        })
    return out


def alert_listener() -> None:
    """Thread: tetap tersambung ke Saweria dan masukkan donasi baru ke antrean."""
    tunggu = 5
    pernah_gagal = None
    while True:
        try:
            if not ALERT_URL_FILE.exists():
                raise RuntimeError("saweria-alert-url.txt tidak ada")
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(ALERT_URL_FILE.read_text(encoding="utf-8").strip()).query)
            key = (q.get("streamKey") or [""])[0]
            if not key:
                raise RuntimeError("streamKey tidak ada di saweria-alert-url.txt")
            ws = MiniWebSocket("wss://events.saweria.co/stream?streamKey=" + urllib.parse.quote(key))
            log("alert     OK   tersambung ke Saweria (menunggu donasi)")
            pernah_gagal, tunggu = None, 5
            terakhir = time.monotonic()
            try:
                while True:
                    text = ws.recv_text()
                    if text is None:
                        # tidak ada pesan: kirim ping supaya koneksi tetap hidup
                        if time.monotonic() - terakhir > 25:
                            ws.send(0x9, b"hi")
                            terakhir = time.monotonic()
                        continue
                    terakhir = time.monotonic()
                    donasi = donasi_dari_pesan(text)
                    if donasi:
                        _simpan_contoh(text)
                    for d in donasi:
                        alert_queue.put(d)
            finally:
                ws.close()
        except Exception as e:  # noqa: BLE001
            if str(e) != pernah_gagal:
                log(f"alert     GAGAL {e!r} (sambung ulang dalam {tunggu} detik)")
                pernah_gagal = str(e)
            time.sleep(tunggu)
            tunggu = min(tunggu * 2, 120)


def ambil_donasi_baru(state: dict) -> bool:
    """Pindahkan donasi dari antrean ke state. True kalau ada yang baru."""
    baru = False
    daftar = state.get("donasiTerbaru") or []
    while True:
        try:
            d = alert_queue.get_nowait()
        except queue.Empty:
            break
        if any(x.get("id") == d["id"] for x in daftar):
            continue
        daftar.insert(0, d)
        baru = True
        log(f"alert     BARU {d['nama']} Rp{d['jumlah']:,}")
    if baru:
        state["donasiTerbaru"] = daftar[:DONASI_MAKS]
        semua = muat_riwayat()
        ada = {x.get("id") for x in semua}
        simpan_riwayat([x for x in daftar if x.get("id") not in ada] + semua)
    return baru


# ---------------------------------------------------------------- main
def log(msg: str) -> None:
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    # simpan log maksimal 500 baris
    lines = LOG.read_text(encoding="utf-8").splitlines()[-500:]
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")


# Seberapa sering tiap sumber dicek (detik) dalam mode --loop.
# Jangan terlalu kecil: platform akan memblokir kalau diakses terlalu sering.
INTERVAL = {
    "tiktok": 15,      # 1 permintaan ringan
    "youtube": 30,     # 1 + jumlah Shorts permintaan
    "saweria": 30,     # buka Edge headless
    "milestone": 30,   # buka Edge headless
    "instagram": 300,  # paling ketat memblokir; jangan dipercepat
}
PUSH_INTERVAL = 600   # --push ke GitHub paling sering tiap 10 menit

SOURCES = {"youtube": youtube, "tiktok": tiktok, "instagram": instagram, "saweria": saweria, "milestone": milestone}
# Sumber Saweria disimpan di kunci sendiri, bukan di "platform"
SAWERIA_KEYS = {"saweria": "leaderboard", "milestone": "milestone"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_state() -> dict:
    if OUT.exists():
        try:
            return json.loads(OUT.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_state(state: dict) -> None:
    """Tulis atomik supaya web tidak pernah membaca file setengah jadi."""
    state["diperbarui"] = now_iso()
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    for _ in range(20):
        try:
            os.replace(tmp, OUT)
            return
        except PermissionError:  # file sedang dibaca server web
            time.sleep(0.1)
    log("simpan    GAGAL stats.json sedang dipakai")


def build_episodes(state: dict) -> list:
    """Episode digabung dari YouTube, TikTok, dan Instagram berdasarkan urutan tayang:
    video pertama di tiap sosmed = EP.01, video kedua = EP.02, dan seterusnya.
    Begitu ada video baru di sosmed mana pun, episode baru langsung muncul."""
    plat = state.get("platform", {})
    eps = []
    for key in ("youtube", "tiktok", "instagram"):
        vids = list(reversed((plat.get(key) or {}).get("videos") or []))  # terlama dulu
        for i, v in enumerate(vids):
            while len(eps) <= i:
                n = len(eps) + 1
                eps.append({"nomor": n, "judul": "", "thumbnail": "", "url": "",
                            "views": 0, "likes": 0, "link": {}, "per": {}})
            e = eps[i]
            e["link"][key] = v["url"]
            e["per"][key] = {"views": v.get("views", 0), "likes": v.get("likes", 0)}
            if key == "youtube":
                judul = v.get("judul", "")
                e["judul"] = judul.split("|")[0].strip() or judul
                e["thumbnail"] = v.get("thumbnail", "")
            elif key == "tiktok" and not e["thumbnail"]:
                e["thumbnail"] = v.get("thumbnail", "")  # dipakai selama belum ada di YouTube
    for e in eps:
        e["judul"] = e["judul"] or f"Episode {e['nomor']}"
        e["views"] = sum(x["views"] for x in e["per"].values())
        e["likes"] = sum(x["likes"] for x in e["per"].values())
        e["url"] = e["link"].get("youtube") or e["link"].get("tiktok") or e["link"].get("instagram") or ""
    return eps


def run_source(state: dict, key: str) -> bool:
    """Jalankan satu sumber, gabungkan hasilnya ke state. True kalau ada perubahan."""
    fn = SOURCES[key]
    if key in SAWERIA_KEYS:
        prev = state.get(SAWERIA_KEYS[key], {})
    else:
        prev = state.setdefault("platform", {}).get(key, {})
    try:
        data = fn()
    except Exception as e:  # noqa: BLE001
        if prev.get("error") != str(e)[:200]:
            log(f"{key:9s} GAGAL {e!r} (pakai data lama)")
        new = dict(prev, error=str(e)[:200])
        changed = new != prev
    else:
        if key == "saweria":
            data = gabung_leaderboard(data)
        if key not in SAWERIA_KEYS and data.get("followers") is None:
            data["followers"] = prev.get("followers")  # kadang tidak terbaca
        if key not in SAWERIA_KEYS and (prev.get("views") or 0) > 0 and not data.get("views"):
            # angka tidak mungkin tiba-tiba jadi 0: halaman yang terbaca pasti tidak lengkap
            e = RuntimeError("views tiba-tiba 0, halaman tidak lengkap")
            if prev.get("error") != str(e):
                log(f"{key:9s} GAGAL {e!r} (pakai data lama)")
            state.setdefault("platform", {})[key] = dict(prev, error=str(e))
            return prev.get("error") != str(e)
        compare = {k: v for k, v in prev.items() if k not in ("dicek", "error", "diperbarui")}
        changed = compare != data
        if changed:
            if key == "saweria":
                log(f"{key:9s} OK   {len(data['donatur'])} donatur")
            elif key == "milestone":
                log(f"{key:9s} OK   Rp{data['terkumpul']:,} / Rp{data['target']:,}")
            else:
                log(f"{key:9s} OK   followers={data['followers']} views={data['views']} likes={data['likes']}")
        new = dict(data, dicek=now_iso())
    if key in SAWERIA_KEYS:
        state[SAWERIA_KEYS[key]] = new
    else:
        state["platform"][key] = new
        if "error" not in new:
            state["episode"] = build_episodes(state)
    return changed


# ---------------------------------------------------------------- Firebase (live online)
FIREBASE_FILE = Path(os.environ.get("ZOMBIE_FIREBASE_FILE", ROOT / "firebase-rahasia.json"))
FIREBASE_HEARTBEAT = 60  # kirim ulang minimal tiap 60 detik supaya "diperbarui" tetap segar


class Firebase:
    """Kirim state ke Firebase Realtime Database: /stats.json.
    Pengaturan dibaca dari firebase-rahasia.json: {"url": "...", "secret": "..."}.
    File itu dibaca ulang setiap kirim, jadi tidak perlu restart setelah mengisinya."""

    def __init__(self):
        self.last_body = None
        self.last_time = 0.0
        self.last_error = None

    def _conf(self):
        try:
            c = json.loads(FIREBASE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return None
        url, secret = c.get("url", "").rstrip("/"), c.get("secret", "")
        if not url.startswith("http") or not secret or "ISI_" in url + secret or "TEMPEL_" in secret:
            return None
        return url, secret

    def publish(self, state: dict, force: bool = False) -> None:
        conf = self._conf()
        if not conf:
            return
        # bandingkan tanpa cap waktu, supaya hanya kirim kalau angka berubah
        def strip(o):
            if isinstance(o, dict):
                return {k: strip(v) for k, v in o.items() if k not in ("diperbarui", "dicek")}
            if isinstance(o, list):
                return [strip(v) for v in o]
            return o
        body = json.dumps(strip(state), sort_keys=True, ensure_ascii=False)
        due = time.monotonic() - self.last_time >= FIREBASE_HEARTBEAT
        if not force and body == self.last_body and not due:
            return
        url, secret = conf
        data = json.dumps(state, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"{url}/stats.json?auth={urllib.parse.quote(secret)}",
            data=data, method="PUT",
            headers={"Content-Type": "application/json", "User-Agent": "zombie-stats-updater"},
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                r.read()
        except Exception as e:  # noqa: BLE001
            msg = getattr(e, "code", None) and f"HTTP {e.code}" or repr(e)
            if msg != self.last_error:
                log(f"firebase  GAGAL {msg}" + (" (secret salah / rules?)" if "401" in msg else ""))
                self.last_error = msg
            return
        if self.last_error or self.last_body is None:
            log("firebase  OK   data live terkirim")
        self.last_error = None
        self.last_body = body
        self.last_time = time.monotonic()


def single_instance():
    """Cegah dua updater jalan bersamaan."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 47811))
    except OSError:
        print("Updater sudah berjalan.")
        sys.exit(0)
    return s


def main() -> int:
    loop = "--loop" in sys.argv
    do_push = "--push" in sys.argv and (ROOT / ".git").exists()
    state = load_state()
    pulihkan_donasi(state)
    state["leaderboard"] = gabung_leaderboard(state.get("leaderboard"))
    fb = Firebase()

    if not loop:
        for key in SOURCES:
            run_source(state, key)
        save_state(state)
        fb.publish(state, force=True)
        if do_push:
            push()
        return 0

    _lock = single_instance()  # noqa: F841  (dipegang selama proses hidup)
    log("loop      mulai (" + ", ".join(f"{k} {v}s" for k, v in INTERVAL.items()) + ")")
    threading.Thread(target=alert_listener, name="saweria-alert", daemon=True).start()
    next_run = {k: 0.0 for k in SOURCES}
    last_push = 0.0
    while True:
        due = [k for k in SOURCES if time.monotonic() >= next_run[k]]
        for key in due:
            run_source(state, key)
            next_run[key] = time.monotonic() + INTERVAL[key]
            save_state(state)  # simpan per sumber, supaya web langsung dapat angka baru
            fb.publish(state)  # kirim ke Firebase kalau berubah (atau tiap 60 detik)
        if ambil_donasi_baru(state) or pulihkan_donasi(state):
            state["leaderboard"] = gabung_leaderboard(state.get("leaderboard"))
            save_state(state)
            fb.publish(state, force=True)  # donasi baru: langsung kirim ke web
        fb.publish(state)
        if do_push and time.monotonic() - last_push >= PUSH_INTERVAL:
            push()
            last_push = time.monotonic()
        time.sleep(1)


def push() -> None:
    """Kirim stats.json ke GitHub supaya web online ikut berubah."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    git("add", "stats.json")
    if git("diff", "--cached", "--quiet").returncode == 0:
        log("push     tidak ada perubahan")
        return
    git("commit", "-m", "Update statistik otomatis")
    r = git("push")
    log("push     OK" if r.returncode == 0 else f"push     GAGAL {r.stderr.strip()[:200]}")


if __name__ == "__main__":
    sys.exit(main())
