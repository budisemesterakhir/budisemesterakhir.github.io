"""
Ambil statistik terbaru dari YouTube, TikTok, dan Instagram lalu simpan ke stats.json.

Pakai:   python update_stats.py          (sekali jalan)
         python update_stats.py --loop   (jalan terus, lihat INTERVAL)
Jadwal:  jalankan pasang-jadwal.ps1 sekali (updater otomatis jalan tiap login).

Tidak butuh paket tambahan. Instagram dibaca dengan Microsoft Edge (mode headless),
yang sudah terpasang di Windows.
Kalau satu platform gagal, angka lamanya dipakai (tidak jadi 0).
"""

import html
import json
import os
import re
import socket
import subprocess
import sys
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
            videos[m.group(1)] = {
                "id": m.group(1),
                "url": f"https://www.tiktok.com/@{HANDLE_TT}/video/{m.group(1)}",
                "views": int(play.group(1)),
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
    if followers is None and not out:
        raise RuntimeError("halaman Instagram tidak berisi data (mungkin diminta login)")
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


def episodes_from_youtube(yt: dict) -> list:
    """Episode = Shorts yang judulnya berisi 'EP.<angka>'."""
    eps = {}
    for v in yt.get("videos", []):
        m = re.search(r"\bEP\.?\s*(\d+)", v.get("judul", ""), re.I)
        if not m:
            continue
        nomor = int(m.group(1))
        judul = v["judul"].split("|")[0].strip() or v["judul"]
        eps.setdefault(nomor, {
            "nomor": nomor,
            "judul": judul,
            "url": v["url"],
            "thumbnail": f"https://i.ytimg.com/vi/{v['id']}/oardefault.jpg",
            "views": v.get("views", 0),
            "likes": v.get("likes", 0),
        })
    return [eps[k] for k in sorted(eps)]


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
        if key not in SAWERIA_KEYS and data.get("followers") is None:
            data["followers"] = prev.get("followers")  # kadang tidak terbaca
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
        if key == "youtube" and "error" not in new:
            state["episode"] = episodes_from_youtube(new)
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
    next_run = {k: 0.0 for k in SOURCES}
    last_push = 0.0
    while True:
        due = [k for k in SOURCES if time.monotonic() >= next_run[k]]
        for key in due:
            run_source(state, key)
            next_run[key] = time.monotonic() + INTERVAL[key]
            save_state(state)  # simpan per sumber, supaya web langsung dapat angka baru
            fb.publish(state)  # kirim ke Firebase kalau berubah (atau tiap 60 detik)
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
