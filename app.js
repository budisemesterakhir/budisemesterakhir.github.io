(function () {
  const C = CONFIG;
  const ada = (id) => document.getElementById(id);
  const $ = (id) => ada(id) || document.createElement("div");

  // ---------- Menu garis tiga (semua halaman)
  const menuBtn = document.querySelector(".menu-btn");
  const siteMenu = document.getElementById("site-menu");
  if (menuBtn && siteMenu) {
    const setMenu = (buka) => {
      siteMenu.hidden = !buka;
      menuBtn.setAttribute("aria-expanded", String(buka));
      menuBtn.setAttribute("aria-label", buka ? "Tutup menu" : "Buka menu");
    };
    menuBtn.addEventListener("click", (e) => { e.stopPropagation(); setMenu(siteMenu.hidden); });
    document.addEventListener("click", (e) => { if (!siteMenu.hidden && !siteMenu.contains(e.target)) setMenu(false); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") setMenu(false); });
    siteMenu.addEventListener("click", (e) => { if (e.target.closest("a")) setMenu(false); });
  }

  // ---------- Menu atas PC: dropdown besar
  const navItems = [...document.querySelectorAll(".nav-pc .nav-item")];
  const tutupSemua = (kecuali) => navItems.forEach((it) => {
    if (it === kecuali) return;
    it.querySelector(".mega").hidden = true;
    it.querySelector(".nav-top").setAttribute("aria-expanded", "false");
  });
  navItems.forEach((it) => {
    const top = it.querySelector(".nav-top");
    const mega = it.querySelector(".mega");
    let timer;
    const buka = () => { clearTimeout(timer); tutupSemua(it); mega.hidden = false; top.setAttribute("aria-expanded", "true"); };
    const tutup = () => { timer = setTimeout(() => { mega.hidden = true; top.setAttribute("aria-expanded", "false"); }, 160); };
    const bisaHover = window.matchMedia("(hover: hover)").matches;
    if (bisaHover) { it.addEventListener("mouseenter", buka); it.addEventListener("mouseleave", tutup); }
    it.addEventListener("focusin", buka);
    it.addEventListener("focusout", (e) => { if (!it.contains(e.relatedTarget)) tutup(); });
    // layar sentuh: ketukan pertama membuka, ketukan kedua membuka halaman
    top.addEventListener("click", (e) => { if (mega.hidden) { e.preventDefault(); buka(); } });
    it.querySelectorAll(".mega-cat").forEach((cat) => {
      const pilih = () => {
        it.querySelectorAll(".mega-cat").forEach((c) => c.classList.toggle("aktif", c === cat));
        it.querySelectorAll(".mega-panel").forEach((p) => { p.hidden = p.id !== cat.dataset.panel; });
      };
      cat.addEventListener("mouseenter", pilih);
      cat.addEventListener("click", pilih);
      cat.addEventListener("focus", pilih);
    });
  });
  if (navItems.length) {
    document.addEventListener("click", (e) => { if (!e.target.closest(".nav-pc")) tutupSemua(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") tutupSemua(); });
  }

  const fmtCompact = new Intl.NumberFormat("id-ID", { notation: "compact", maximumFractionDigits: 1 });
  const fmtFull = new Intl.NumberFormat("id-ID");
  const fmtRp = (n) => "Rp" + fmtFull.format(n);
  const compact = (n) => fmtCompact.format(n);

  const WARNA = { youtube: "var(--yt)", tiktok: "var(--tt)", instagram: "var(--ig)" };
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // Animasi angka dari nilai sebelumnya ke nilai baru
  function animateTo(el, target) {
    const from = Number(el.dataset.v || 0);
    el.dataset.v = target;
    if (reduceMotion || from === target || document.hidden) { el.textContent = compact(target); return; }
    const dur = 1400, start = performance.now();
    function tick(now) {
      const t = Math.min((now - start) / dur, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      el.textContent = compact(Math.round(from + (target - from) * eased));
      if (t < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
    // cadangan: kalau browser menahan animasi (tab di latar, hemat baterai), tetap tampilkan angka akhirnya
    setTimeout(() => { if (Number(el.dataset.v) === target) el.textContent = compact(target); }, dur + 400);
    if (from > 0 && target > from) {
      el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump");
    }
  }

  function waktuLalu(iso) {
    const d = (Date.now() - new Date(iso).getTime()) / 1000;
    if (!isFinite(d)) return "";
    if (d < 3) return "baru saja";
    if (d < 60) return Math.floor(d) + " detik lalu";
    if (d < 3600) return Math.floor(d / 60) + " menit lalu";
    if (d < 86400) return Math.floor(d / 3600) + " jam lalu";
    return new Date(iso).toLocaleString("id-ID", { dateStyle: "medium", timeStyle: "short" });
  }

  // ---------- Teks umum
  if (ada("judul")) document.title = C.judul;
  $("judul").textContent = C.judul;
  $("judul-footer").textContent = C.judul;
  $("tagline").textContent = C.tagline;
  $("tahun").textContent = new Date().getFullYear();
  $("btn-saweria").href = C.saweriaUrl;

  // ---------- Logo sosmed (putih), digambar sendiri sebagai SVG
  const LOGO = {
    youtube: `<svg viewBox="0 0 24 24" class="logo"><rect x="1.5" y="4.5" width="21" height="15" rx="4.5" fill="#fff"/><path class="logo-cut" d="M10 8.6v6.8l5.8-3.4z"/></svg>`,
    tiktok: `<svg viewBox="0 0 24 24" class="logo" fill="none" stroke="#fff" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="15.6" r="3.6"/><path d="M12.6 15.6V3.4"/><path d="M12.6 3.4c.3 2.9 2.4 4.9 5.4 5"/></svg>`,
    instagram: `<svg viewBox="0 0 24 24" class="logo" fill="none" stroke="#fff" stroke-width="2.3"><rect x="3" y="3" width="18" height="18" rx="5.5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.4" cy="6.6" r="1.1" fill="#fff" stroke="none"/></svg>`,
  };

  // ---------- Kartu platform (angka diisi oleh apply())
  $("platforms").innerHTML = C.platform
    .map((p) => `
      <a class="platform" href="${esc(p.url)}" target="_blank" rel="noopener" style="--c:${WARNA[p.id] || "var(--toxic)"}">
        <div class="platform-head">
          <span class="platform-icon" aria-hidden="true">${LOGO[p.id] || ""}</span>
          <span class="platform-id">
            <span class="platform-name">${esc(p.nama)}</span>
            <span class="platform-akun">${esc(p.akun)}</span>
          </span>
          <span class="platform-go" aria-hidden="true">↗</span>
        </div>
        <div class="platform-stats">
          <div><div class="stat-label">Views</div><div class="stat-num" id="${p.id}-views">–</div></div>
          <div><div class="stat-label">Likes</div><div class="stat-num" id="${p.id}-likes">–</div></div>
          <div><div class="stat-label">${esc(p.labelFollower)}</div><div class="stat-num" id="${p.id}-followers">–</div></div>
        </div>
        <div class="share">
          <div class="bar"><div class="bar-fill" id="${p.id}-bar"></div></div>
          <div class="share-text" id="${p.id}-share"></div>
        </div>
      </a>`)
    .join("");

  // ---------- Terapkan data statistik
  let lastUpdate = null;
  function apply(stats) {
    const P = stats.platform || {};
    let views = 0, likes = 0, followers = 0;
    for (const p of C.platform) {
      const s = P[p.id] || {};
      views += s.views || 0;
      likes += s.likes || 0;
      followers += s.followers || 0;
    }
    for (const p of C.platform) {
      const s = P[p.id] || {};
      animateTo($(`${p.id}-views`), s.views || 0);
      animateTo($(`${p.id}-likes`), s.likes || 0);
      animateTo($(`${p.id}-followers`), s.followers || 0);
      const share = views ? ((s.views || 0) / views) * 100 : 0;
      $(`${p.id}-bar`).style.width = share.toFixed(1) + "%";
      $(`${p.id}-share`).textContent = `${share.toFixed(0)}% dari total views · ${(s.videos || []).length} video`;
    }
    animateTo($("total-views"), views);
    animateTo($("total-likes"), likes);
    animateTo($("total-followers"), followers);
    $("total-views-exact").textContent = fmtFull.format(views) + " views";
    $("total-likes-exact").textContent = fmtFull.format(likes) + " likes";
    $("total-followers-exact").textContent = fmtFull.format(followers) + " orang mengikuti";
    renderLeaderboard(stats.leaderboard);
    renderMilestone(stats.milestone);
    renderDonasi(stats.donasiTerbaru);
    renderEpisodes(stats.episode || []);
    lastUpdate = stats.diperbarui;
    showUpdated();
  }

  // Teks "diperbarui X detik lalu" + tanda kalau updater berhenti
  function showUpdated() {
    if (!lastUpdate) return;
    $("update").textContent = "diperbarui " + waktuLalu(lastUpdate);
    const lama = (Date.now() - new Date(lastUpdate).getTime()) / 1000 > 180;
    const live = document.querySelector(".live");
    if (live) live.classList.toggle("stale", lama);
  }

  // Leaderboard baru muncul di web setelah ada donatur pertama
  // ---------- Milestone Saweria (Adegan 2)
  const MS = C.milestone || {};
  if (MS.judul) $("milestone-judul").textContent = MS.judul;
  function renderMilestone(ms) {
    const ada = MS.tampilkan !== false && ms && ms.target > 0;
    $("milestone").hidden = !ada;
    if (!ada) return;
    const pct = Math.min((ms.terkumpul / ms.target) * 100, 100);
    $("milestone-persen").textContent = (pct > 0 && pct < 1 ? pct.toFixed(1) : Math.floor(pct)) + "%";
    $("milestone-terkumpul").textContent = fmtRp(ms.terkumpul);
    $("milestone-target").textContent = fmtRp(ms.target);
    $("milestone-progress").setAttribute("aria-valuenow", pct.toFixed(0));
    $("milestone").classList.toggle("ms-done", pct >= 100);
    requestAnimationFrame(() => ($("milestone-bar").style.width = pct.toFixed(2) + "%"));
  }

  // ---------- Sawer terbaru (Adegan 2)
  const DT = C.donasiTerbaru || {};
  let donasiKey = null, donasiPertama = true;
  function waktuDonasi(iso) {
    const d = (Date.now() - new Date(iso).getTime()) / 1000;
    if (!isFinite(d)) return "";
    if (d < 60) return "baru saja";
    if (d < 3600) return Math.floor(d / 60) + " menit lalu";
    if (d < 86400) return Math.floor(d / 3600) + " jam lalu";
    return Math.floor(d / 86400) + " hari lalu";
  }
  function renderDonasi(list) {
    const tampil = DT.tampilkan !== false;
    $("donasi").hidden = !tampil;
    if (!tampil) return;
    const items = (Array.isArray(list) ? list : Object.values(list || {})).slice(0, DT.maks || 3);
    const key = JSON.stringify(items.map((d) => d.id));
    const lamaIds = donasiKey ? JSON.parse(donasiKey) : [];
    if (key !== donasiKey) {
      $("donasi-list").innerHTML = items.length
        ? items.map((d) => `
          <li class="donasi-item${!donasiPertama && !lamaIds.includes(d.id) ? " donasi-baru" : ""}">
            <div class="donasi-top">
              <span class="donasi-nama">${esc(d.nama || "Seseorang")}</span>
              <span class="donasi-jumlah">${d.mataUang && d.mataUang !== "IDR" ? esc(d.mataUang) + " " + fmtFull.format(d.jumlah || 0) : fmtRp(d.jumlah || 0)}</span>
            </div>
            ${d.pesan ? `<p class="donasi-pesan">"${esc(d.pesan)}"</p>` : ""}
            <span class="donasi-waktu" data-waktu="${esc(d.waktu || "")}">${waktuDonasi(d.waktu)}</span>
          </li>`).join("")
        : `<li class="donasi-kosong">Belum ada sawer. Jadilah yang pertama bantu Budi!</li>`;
      donasiKey = key;
      donasiPertama = false;
    }
  }
  // perbarui tulisan "x menit lalu" tiap 30 detik
  setInterval(() => document.querySelectorAll(".donasi-waktu").forEach((el) => (el.textContent = waktuDonasi(el.dataset.waktu))), 30000);

  function renderLeaderboard(lb) {
    const list = ((lb && lb.donatur) || [])
      .slice()
      .sort((a, b) => (b.jumlah || 0) - (a.jumlah || 0))
      .slice(0, C.leaderboardMaks || 10); // hanya 10 teratas
    $("leaderboard").hidden = !C.tampilkanLeaderboard || !list.length;
    if (!list.length) return;
    $("leaderboard-judul").textContent = "🏆 " + (lb.judul || "Leaderboard Pendukung");
    $("leaderboard-list").innerHTML = list
      .map((d, i) => `<li><span class="lb-rank">${i + 1}</span><span class="lb-name">${esc(d.nama)}</span><span class="lb-amount">${fmtRp(d.jumlah)}</span></li>`)
      .join("");
  }

  // Baca stats.json; hanya render ulang kalau isinya berubah
  let lastText = "", busy = false;
  async function load() {
    if (busy || document.hidden) return;
    busy = true;
    try {
      const r = await fetch("/stats.json?t=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      const text = await r.text();
      if (fbData) return; // data live dari Firebase sudah ada; jangan ditimpa data lama
      if (text !== lastText) {
        apply(JSON.parse(text));
        lastText = text;
      }
    } catch (e) {
      if (!lastUpdate) $("update").textContent = "data belum tersedia";
    } finally {
      busy = false;
    }
  }

  // ---------- Sumber data
  // 1) Firebase stream (live online): data didorong ke browser begitu updater mengirim.
  // 2) Kalau stream gagal: baca Firebase lewat REST tiap 5 detik.
  // 3) Tanpa Firebase: baca stats.json (lokal / ikut di-upload) tiap refreshDetik.
  const FB = (C.firebaseUrl || "").replace(/\/+$/, "");
  let fbData = null;

  function setAtPath(obj, path, value) {
    const keys = path.split("/").filter(Boolean);
    if (!keys.length) return value;
    obj = obj && typeof obj === "object" ? obj : {};
    let cur = obj;
    keys.slice(0, -1).forEach((k) => { cur[k] = cur[k] && typeof cur[k] === "object" ? cur[k] : {}; cur = cur[k]; });
    if (value === null) delete cur[keys[keys.length - 1]];
    else cur[keys[keys.length - 1]] = value;
    return obj;
  }

  function applyFb() {
    if (fbData && typeof fbData === "object") apply(fbData);
  }

  function startFirebase() {
    let pollTimer = null, failures = 0;
    const poll = async () => {
      if (document.hidden) return;
      try {
        const r = await fetch(`${FB}/stats.json`, { cache: "no-store" });
        const text = await r.text();
        if (r.ok && text !== lastText) { lastText = text; fbData = JSON.parse(text); applyFb(); }
      } catch (e) { /* coba lagi nanti */ }
    };
    const startPolling = () => {
      if (pollTimer) return;
      poll();
      pollTimer = setInterval(poll, 5000);
    };

    if (!("EventSource" in window)) return startPolling();
    const es = new EventSource(`${FB}/stats.json`);
    const onMsg = (patch) => (ev) => {
      failures = 0;
      const msg = JSON.parse(ev.data);
      if (patch) Object.entries(msg.data || {}).forEach(([k, v]) => { fbData = setAtPath(fbData, msg.path.replace(/\/$/, "") + "/" + k, v); });
      else fbData = setAtPath(fbData, msg.path, msg.data);
      applyFb();
    };
    es.addEventListener("put", onMsg(false));
    es.addEventListener("patch", onMsg(true));
    es.addEventListener("cancel", () => { es.close(); startPolling(); });
    es.onerror = () => {
      // EventSource menyambung ulang sendiri; kalau terus gagal, pindah ke polling
      if (++failures >= 3 || es.readyState === EventSource.CLOSED) { es.close(); startPolling(); }
    };
  }

  const perluData = ["statistik", "episodes", "ep-nav-picker"].some(ada);
  if (!perluData) {
    // halaman tulisan biasa: tidak perlu data live
  } else if (FB) {
    startFirebase();
    if (/^(localhost|127\.0\.0\.1)$/.test(location.hostname)) load(); // di laptop: tampilkan stats.json dulu
  } else {
    load();
    setInterval(load, (C.refreshDetik || 1) * 1000);
    document.addEventListener("visibilitychange", load);
  }
  setInterval(showUpdated, 1000);

  // ---------- Target Saweria (opsional)

  // ---------- Tombol "Pilih": buka tab pilihan episode / volume, klik -> kartunya digeser ke depan
  const backdrop = document.querySelector(".pick-backdrop");
  const hp = window.matchMedia("(max-width: 560px)");
  let menuTerbuka = null;
  function tutupMenu() {
    if (!menuTerbuka) return;
    menuTerbuka.menu.hidden = true;
    menuTerbuka.btn.setAttribute("aria-expanded", "false");
    // kembalikan tab pilihan ke tempat asalnya
    if (menuTerbuka.menu.parentElement !== menuTerbuka.picker) menuTerbuka.picker.appendChild(menuTerbuka.menu);
    if (backdrop) backdrop.hidden = true;
    document.body.style.overflow = "";
    menuTerbuka = null;
  }
  if (backdrop) backdrop.addEventListener("click", tutupMenu);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") tutupMenu(); });
  document.addEventListener("click", (e) => {
    if (menuTerbuka && !menuTerbuka.picker.contains(e.target) && !menuTerbuka.menu.contains(e.target)) tutupMenu();
  });

  const pickerSiap = new Map();
  // items: [{ tag, judul, sub, gambar }]
  function buildPicker(pickerId, railId, items) {
    const picker = ada(pickerId), rail = railId ? ada(railId) : null;
    if (!picker) return;
    const btn = picker.querySelector(".pick-btn");
    const menu = picker.querySelector(".pick-menu");
    const list = picker.querySelector(".pick-list");
    const current = picker.querySelector(".pick-current");
    picker.hidden = !items.length;
    list.innerHTML = items
      .map((it, i) => `
        <${it.href ? `a href="${esc(it.href)}"` : `button type="button"`} class="pick-item" data-i="${i}" role="listitem">
          ${it.gambar ? `<span class="pick-thumb" style="background-image:url('${esc(it.gambar)}')"></span>` : ""}
          <span class="pick-tag">${esc(it.tag)}</span>
          <span class="pick-text">
            ${it.judul ? `<span class="pick-title">${esc(it.judul)}</span>` : ""}
            ${it.sub ? `<span class="pick-sub">${esc(it.sub)}</span>` : ""}
          </span>
        </${it.href ? "a" : "button"}>`)
      .join("");

    let st = pickerSiap.get(pickerId);
    if (!st) {
      st = { aktif: 0 };
      pickerSiap.set(pickerId, st);

      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        if (menuTerbuka && menuTerbuka.picker === picker) return tutupMenu();
        tutupMenu();
        menu.hidden = false;
        btn.setAttribute("aria-expanded", "true");
        if (hp.matches) {
          // di HP tab pilihan muncul dari bawah layar, di atas semua isi halaman
          document.body.appendChild(menu);
          if (backdrop) backdrop.hidden = false;
          document.body.style.overflow = "hidden";
        }
        menuTerbuka = { picker, menu, btn };
        const aktif = list.children[st.aktif];
        if (aktif) { aktif.scrollIntoView({ block: "nearest" }); aktif.focus({ preventScroll: true }); }
      });
      picker.querySelector(".pick-close").addEventListener("click", tutupMenu);

      list.addEventListener("click", (e) => {
        const item = e.target.closest(".pick-item");
        if (!item || !rail) return; // tanpa rail: link biasa ke halaman episode
        const i = Number(item.dataset.i);
        const card = rail.children[i];
        tutupMenu();
        if (!card) return;
        st.set(i);
        // pastikan kartunya kelihatan di layar, lalu geser ke depan
        const head = picker.getBoundingClientRect();
        if (head.top < 0 || card.getBoundingClientRect().bottom > innerHeight)
          picker.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
        rail.scrollBy({ left: card.getBoundingClientRect().left - rail.getBoundingClientRect().left - 4, behavior: reduceMotion ? "auto" : "smooth" });
        card.classList.remove("picked"); void card.offsetWidth; card.classList.add("picked");
      });

      // saat kartu digeser manual, pilihan yang aktif ikut menyesuaikan
      let t;
      if (rail) rail.addEventListener("scroll", () => {
        clearTimeout(t);
        t = setTimeout(() => {
          const kiri = rail.getBoundingClientRect().left;
          let best = 0, jarak = Infinity;
          [...rail.children].forEach((c, n) => {
            const d = Math.abs(c.getBoundingClientRect().left - kiri);
            if (d < jarak) { jarak = d; best = n; }
          });
          if (rail.scrollLeft >= rail.scrollWidth - rail.clientWidth - 8) best = rail.children.length - 1;
          st.set(best);
        }, 120);
      }, { passive: true });
    }
    st.items = items;
    st.set = (i) => {
      st.aktif = i;
      [...list.children].forEach((el, n) => el.classList.toggle("active", n === i));
      current.textContent = st.items[i] ? st.items[i].tag : "";
    };
    const dipilih = items.findIndex((it) => it.aktif);
    st.set(dipilih >= 0 ? dipilih : Math.min(st.aktif, items.length - 1));
  }

  // ---------- Episode (gratis = otomatis dari YouTube Shorts)
  const pad = (n) => String(n).padStart(2, "0");
  let lastEpKey = null;
  // Halaman cerita episode (/episode/01/ dst.); episode yang belum punya halaman -> video YouTube
  const punyaHalaman = (e) => e.nomor <= (C.halamanEpisode || 0);
  const epHref = (e) => (punyaHalaman(e) ? `/episode/${pad(e.nomor)}/` : e.url);
  const epTarget = (e) => (punyaHalaman(e) ? "" : ` target="_blank" rel="noopener"`);

  function renderEpisodes(list) {
    const key = JSON.stringify(list.map((e) => [e.nomor, e.judul, e.url, e.views, e.likes, e.link]));
    if (key === lastEpKey) return;
    lastEpKey = key;

    const NAMA = { youtube: "YouTube", tiktok: "TikTok", instagram: "Instagram" };
    const cards = list.map((e) => {
      const link = e.link || (e.url ? { youtube: e.url } : {});
      const tombol = ["youtube", "tiktok", "instagram"]
        .filter((k) => link[k])
        .map((k) => `<a class="ep-go" href="${esc(link[k])}" target="_blank" rel="noopener" style="--c:${WARNA[k]}"
             aria-label="Tonton EP.${pad(e.nomor)} di ${NAMA[k]}" title="Tonton di ${NAMA[k]}">${LOGO[k]}<span>${NAMA[k]}</span></a>`)
        .join("");
      return `
      <div class="ep">
        <span class="badge badge-gratis">Gratis</span>
        <span class="ep-num">EP.${pad(e.nomor)}</span>
        <a class="ep-thumb${e.thumbnail ? "" : " no-thumb"}" href="${esc(epHref(e))}"${epTarget(e)} aria-label="Buka episode ${e.nomor}"
           ${e.thumbnail ? `style="background-image:url('${esc(e.thumbnail)}')"` : ""}>${e.thumbnail ? "" : `<span class="ep-big">EP.${pad(e.nomor)}</span>`}<span class="play"></span></a>
        <div class="ep-body">
          <a class="ep-title ep-title-link" href="${esc(epHref(e))}"${epTarget(e)}>${esc(e.judul)}</a>
          <div class="ep-stats"><span>👁 ${compact(e.views || 0)}</span><span>♥ ${compact(e.likes || 0)}</span></div>
          <div class="ep-watch">
            <span class="ep-watch-label">Tonton di:</span>
            <div class="ep-gos">${tombol}</div>
          </div>
        </div>
      </div>`;
    });

    // halaman EP.xx: tombol "Pilih episode" langsung membuka halaman episode lain
    const sekarang = Number(document.body.dataset.ep || 0);
    buildPicker("ep-nav-picker", null, list.map((e) => ({
      tag: `EP.${pad(e.nomor)}`,
      judul: e.judul,
      sub: `👁 ${compact(e.views || 0)} · ♥ ${compact(e.likes || 0)}`,
      gambar: e.thumbnail,
      href: epHref(e),
      aktif: e.nomor === sekarang,
    })));
    // tombol video yang baru menyusul (mis. Instagram diunggah belakangan) ditambahkan otomatis
    const ini = list.find((e) => e.nomor === sekarang);
    const kotak = document.querySelector(".tonton");
    if (ini && ini.link && kotak) ["youtube", "tiktok", "instagram"].forEach((k) => {
      if (!ini.link[k] || kotak.querySelector(`a[href*="${k}.com"]`)) return;
      kotak.insertAdjacentHTML("beforeend", `<a class="btn btn-ghost" href="${esc(ini.link[k])}" target="_blank" rel="noopener">${NAMA[k]}</a>`);
    });
    if (!ada("episodes")) return;

    $("episodes").innerHTML = cards.length
      ? cards.join("")
      : `<p class="muted">Belum ada video. Episode muncul di sini setelah tayang di YouTube Shorts, TikTok, atau Instagram Reels.</p>`;
    buildPicker("ep-picker", "episodes", list.map((e) => ({
      tag: `EP.${pad(e.nomor)}`,
      judul: e.judul,
      sub: `👁 ${compact(e.views || 0)} · ♥ ${compact(e.likes || 0)}`,
      gambar: e.thumbnail,
    })));
  }

  // ---------- Komik (Adegan 5)
  const K = C.komik;
  // Tombol "Adegan 5" di atas disembunyikan kalau komik belum diisi
  $("pilih-komik").hidden = !(K && K.produk && K.produk.length);
  if (ada("komik") && K && K.produk && K.produk.length) {
    $("komik").hidden = false;
    if (K.deskripsi) $("komik-desc").textContent = K.deskripsi;
    $("komik-list").innerHTML = K.produk
      .map((p, i) => `
      <div class="comic">
        <div class="comic-cover ${p.cover ? "has-img" : ""}" ${p.cover ? `style="background-image:url('${esc(p.cover)}')"` : ""}>
          ${p.cover ? "" : `
            <span class="cc-series">${esc(C.judul)}</span>
            <span class="cc-vol">${esc(p.label || "VOL." + (i + 1))}</span>
            <span class="cc-boom">${esc(p.seru || "KIAMAT!")}</span>`}
          ${p.status === "preorder" ? `<span class="comic-flag">PRE-ORDER</span>` : ""}
          ${p.status === "habis" ? `<span class="comic-flag flag-out">HABIS</span>` : ""}
          ${p.status === "segera" ? `<span class="comic-flag flag-soon">COMING SOON</span>` : ""}
        </div>
        <div class="comic-body">
          <div class="ep-title">${esc(p.judul)}</div>
          ${p.detail ? `<p class="ep-meta">${esc(p.detail)}</p>` : ""}
        </div>
      </div>`)
      .join("");
    if (K.catatan) $("komik-note").textContent = K.catatan;
    const STATUS = { segera: "Coming soon", preorder: "Pre-order", tersedia: "Tersedia", habis: "Stok habis" };
    buildPicker("komik-picker", "komik-list", K.produk.map((p, i) => ({
      tag: p.label || "VOL." + (i + 1),
      judul: p.judul,
      sub: [STATUS[p.status], p.detail].filter(Boolean).join(" · "),
      gambar: p.cover || "",
    })));
  }


  // ---------- Karakter: arahkan kursor ke gambar -> potongan karakter besar di tengah, latar bokeh
  const gambarTokoh = document.querySelectorAll("img[data-potong]");
  if (gambarTokoh.length) {
    const layer = document.createElement("div");
    layer.className = "zoom-layer";
    layer.setAttribute("aria-hidden", "true");
    layer.innerHTML = `<div class="bokeh"></div><figure class="zoom-fig"><img alt="" /><figcaption></figcaption></figure>`;
    document.body.appendChild(layer);
    const zImg = layer.querySelector("img"), zCap = layer.querySelector("figcaption");
    const siap = new Set();
    gambarTokoh.forEach((img) => {
      const pre = new Image();
      pre.onload = () => { siap.add(img.dataset.potong); img.closest("figure").classList.add("bisa-zoom"); };
      pre.src = img.dataset.potong;
    });
    const tampil = (img) => {
      if (!siap.has(img.dataset.potong)) return false;
      zImg.src = img.dataset.potong;
      zCap.textContent = img.dataset.nama || "";
      layer.classList.add("on");
      return true;
    };
    const sembunyi = () => layer.classList.remove("on");
    const pakaiHover = window.matchMedia("(hover: hover) and (pointer: fine)");
    gambarTokoh.forEach((img) => {
      img.addEventListener("mouseenter", () => { if (pakaiHover.matches) tampil(img); });
      img.addEventListener("mouseleave", () => { if (pakaiHover.matches) sembunyi(); });
      // HP: ketuk gambar untuk menampilkan, ketuk lagi di mana saja untuk menutup
      img.closest("a")?.addEventListener("click", (e) => {
        if (pakaiHover.matches) return;
        if (tampil(img)) { e.preventDefault(); layer.classList.add("tap"); }
      });
    });
    layer.addEventListener("click", () => { sembunyi(); layer.classList.remove("tap"); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") sembunyi(); });
  }

  // ---------- Adegan 3 & 5: geser ke kanan kalau kartunya tidak muat
  document.querySelectorAll(".rail-wrap").forEach((wrap) => {
    const rail = wrap.querySelector(".rail");
    const prev = wrap.querySelector(".rail-prev");
    const next = wrap.querySelector(".rail-next");
    const hint = wrap.querySelector(".rail-hint");
    const update = () => {
      const max = rail.scrollWidth - rail.clientWidth;
      const bisa = max > 8;
      prev.hidden = !bisa || rail.scrollLeft <= 8;
      next.hidden = !bisa || rail.scrollLeft >= max - 8;
      hint.hidden = !bisa || rail.scrollLeft > 8;
    };
    const step = (arah) => {
      // geser sebanyak kartu yang kelihatan penuh (minimal 1 kartu)
      const card = rail.firstElementChild;
      const gap = parseFloat(getComputedStyle(rail).columnGap) || 0;
      const lebar = card ? card.getBoundingClientRect().width + gap : rail.clientWidth;
      const jumlah = Math.max(1, Math.floor(rail.clientWidth / lebar));
      rail.scrollBy({ left: arah * jumlah * lebar, behavior: reduceMotion ? "auto" : "smooth" });
    };
    prev.addEventListener("click", () => step(-1));
    next.addEventListener("click", () => step(1));
    rail.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    new MutationObserver(update).observe(rail, { childList: true });
    if ("ResizeObserver" in window) new ResizeObserver(update).observe(rail);
    update();
  });
})();
