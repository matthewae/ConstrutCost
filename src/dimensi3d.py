"""
Garis ukur (dimensi) untuk penampil 3D (gui/penampil3d.py): ukuran bangunan dan ukuran elemen yang dipilih, dalam
meter.

Semua koordinat memakai koordinat tampilan model3d (Y ke atas, sudah digeser). Garis ukur dibuat untuk keempat arah
pandang (kamera di sisi -X/+X dan -Z/+Z bangunan); penampil memilih yang menghadap kamera saat menggambar, sehingga
garis ukur selalu berada di sisi bangunan yang terlihat.

Ukuran bangunan:
- rantai ukuran as kolom ke as kolom di sepanjang sisi X dan sisi Z, ditambah ukuran total as ke as (kolom struktur
  saja; kolom praktis yang lebih kecil dari KOLOM_MIN tidak dipakai). Model tanpa kolom memakai batas luar model;
- tinggi per lantai dari muka tanah (±0,00) sampai puncak bangunan, tinggi total, dan kedalaman elemen terbawah
  (fondasi) di bawah muka tanah, dengan tanda elevasi tiap lantai.

Ukuran elemen: panjang × lebar × tinggi kotak terkecil yang membungkus elemen (dihitung di denah, sehingga dinding
atau balok miring tetap terukur sepanjang sumbunya).

Penampil menyembunyikan garis yang hampir searah pandangan (mis. rantai sisi samping pada pandangan Depan, garis
tinggi pada pandangan Atas) dan label yang bertabrakan; urutan label = prioritas.

Format data (dikirim ke QML apa adanya):
    {"garis": [[x1, y1, z1, x2, y2, z2, jenis], ...], "label": [[x, y, z, teks, jenis], ...]}
jenis garis: GARIS_UKUR (bertanda di kedua ujung), GARIS_BANTU (garis bantu tipis, ditambah arah garis ukurnya
[dx, dy, dz] agar ikut tersembunyi bersamanya); jenis label: LABEL_UKUR, LABEL_ELEVASI, LABEL_RINGKAS.
"""

import math

import numpy as np

GARIS_UKUR, GARIS_BANTU = 0, 1
LABEL_UKUR, LABEL_ELEVASI, LABEL_RINGKAS = 0, 1, 2
SISI = ((-1, -1), (-1, 1), (1, -1), (1, 1))  # (arah X, arah Z) kamera dari pusat bangunan
KOLOM_MIN = 0.18  # m: penampang kolom struktur terkecil yang dipakai sebagai as (kolom praktis 11-15 cm tidak)
TOLERANSI_AS = 0.15  # m: as kolom yang berselisih kurang dari ini dianggap satu as
JARAK_RANTAI, JARAK_TOTAL, LEBIH_BANTU = 1.0, 1.8, 0.25  # m dari tepi bangunan


def meter(x: float) -> str:
    """4.0 -> '4,00 m' (koma desimal)."""
    return f"{x:.2f}".replace(".", ",") + " m"


def elevasi(x: float) -> str:
    """Tanda elevasi terhadap muka tanah: '±0,00', '+3,50', '-1,85'."""
    if abs(x) < 0.005:
        return "±0,00"
    return ("+" if x > 0 else "-") + f"{abs(x):.2f}".replace(".", ",")


def kunci_sisi(sx: int, sz: int) -> str:
    return f"{sx},{sz}"


def _kelompok(nilai, toleransi: float = TOLERANSI_AS) -> list:
    """Nilai yang berdekatan (< toleransi) digabung menjadi rata-ratanya, urut naik."""
    hasil, grup = [], []
    for v in sorted(nilai):
        if grup and v - grup[-1] >= toleransi:
            hasil.append(sum(grup) / len(grup))
            grup = []
        grup.append(v)
    if grup:
        hasil.append(sum(grup) / len(grup))
    return hasil


def as_kolom(model) -> tuple:
    """(as X, as Z) kolom struktur: titik tengah denah IfcColumn yang penampangnya >= KOLOM_MIN di kedua arah."""
    xs, zs = [], []
    for e in model.elemen:
        if e.ifc != "IfcColumn" or e.termasuk:
            continue
        mn, mx = e.batas()
        if min(mx[0] - mn[0], mx[2] - mn[2]) < KOLOM_MIN:
            continue
        xs.append(float(mn[0] + mx[0]) / 2)
        zs.append(float(mn[2] + mx[2]) / 2)
    return _kelompok(xs), _kelompok(zs)


def _titik(sumbu: int, s: float, lain: int, t: float, y: float) -> list:
    """Titik [x, y, z] dengan koordinat `sumbu` = s dan koordinat `lain` = t (sumbu 0 = X, 2 = Z)."""
    p = [0.0, y, 0.0]
    p[sumbu], p[lain] = s, t
    return p


def _rantai(simpul: list, sumbu: int, tepi: float, arah: int, y: float, total: bool) -> tuple:
    """Rantai ukuran di sepanjang `sumbu` (0 = X, 2 = Z) pada jarak dari `tepi` ke arah `arah` (-1/+1).
    Return (garis, label segmen, label total)."""
    lain = 2 - sumbu
    garis, label, label_total = [], [], []
    t_rantai, t_total = tepi + arah * JARAK_RANTAI, tepi + arah * JARAK_TOTAL
    ujung = t_total if total else t_rantai
    arah_ukur = _titik(sumbu, 1.0, lain, 0.0, 0.0)
    for s in simpul:  # garis bantu dari tepi bangunan sampai sedikit melewati garis ukur terluar
        garis.append(_titik(sumbu, s, lain, tepi + arah * LEBIH_BANTU, y)
                     + _titik(sumbu, s, lain, ujung + arah * LEBIH_BANTU, y) + [GARIS_BANTU] + arah_ukur)
    for a, b in zip(simpul, simpul[1:]):
        garis.append(_titik(sumbu, a, lain, t_rantai, y) + _titik(sumbu, b, lain, t_rantai, y) + [GARIS_UKUR])
        label.append(_titik(sumbu, (a + b) / 2, lain, t_rantai, y) + [meter(b - a), LABEL_UKUR])
    if total:
        a, b = simpul[0], simpul[-1]
        garis.append(_titik(sumbu, a, lain, t_total, y) + _titik(sumbu, b, lain, t_total, y) + [GARIS_UKUR])
        label_total.append(_titik(sumbu, (a + b) / 2, lain, t_total, y) + [meter(b - a), LABEL_UKUR])
    return garis, label, label_total


def dimensi_bangunan(model) -> dict:
    """{"sisi": {"sx,sz": {"garis", "label"}} rantai as kolom di sisi X dan Z yang menghadap kamera di (sx, sz),
    "tinggi": {"sx,sz": {"garis", "label", "dasar"}} rantai tinggi di sudut denah (sx, sz),
    "ringkasan": {"panjang", "lebar", "tinggi", "dasar"}}; kosong bila model tanpa elemen."""
    if not model.elemen:
        return {"sisi": {}, "tinggi": {}, "ringkasan": None}
    mn, mx = (np.asarray(v, dtype=float) for v in model.batas())
    y0 = float(model.tinggi_tanah())
    y_tanah = y0 + 0.02  # sedikit di atas grid lantai
    ax, az = as_kolom(model)
    dasar = "as kolom"
    if len(ax) < 2 or len(az) < 2:
        ax, az, dasar = [float(mn[0]), float(mx[0])], [float(mn[2]), float(mx[2])], "batas luar model"
    puncak = float(mx[1])
    tinggi = [y0] + [float(e - model.geser[2]) for _n, e in model.lantai
                     if y0 + 0.05 < e - model.geser[2] < puncak - 0.05] + [puncak]
    bawah = float(mn[1])
    sisi = {}
    for sx, sz in SISI:
        tepi_z = float(mx[2] if sz > 0 else mn[2])
        tepi_x = float(mx[0] if sx > 0 else mn[0])
        garis, label, total = _rantai(ax, 0, tepi_z, sz, y_tanah, len(ax) > 2)
        g, lb, tt = _rantai(az, 2, tepi_x, sx, y_tanah, len(az) > 2)
        # urutan = prioritas di penampil: label yang bertabrakan dengan label sebelumnya tidak digambar
        sisi[kunci_sisi(sx, sz)] = {"garis": garis + g, "label": total + tt + label + lb}
    # tinggi: satu rantai per sudut denah, digeser keluar menyerong; penampil memakai sudut yang paling kiri di layar
    # agar tidak menutupi bangunan. Rantai per lantai, tinggi total di luarnya, kedalaman elemen terbawah di bawah tanah
    simpul = ([bawah] if bawah < y0 - 0.1 else []) + tinggi
    pojok = {}
    for sx, sz in SISI:
        cx, cz = float(mx[0] if sx > 0 else mn[0]), float(mx[2] if sz > 0 else mn[2])
        x1, z1 = cx + sx * JARAK_RANTAI * 0.7071, cz + sz * JARAK_RANTAI * 0.7071
        x2, z2 = cx + sx * JARAK_TOTAL * 0.7071, cz + sz * JARAK_TOTAL * 0.7071
        garis, label, elev, total = [], [], [], []
        for a_, b_ in zip(simpul, simpul[1:]):
            garis.append([x1, a_, z1, x1, b_, z1, GARIS_UKUR])
            label.append([x1, (a_ + b_) / 2, z1, meter(b_ - a_), LABEL_UKUR])
        for y in simpul:
            elev.append([x1, y, z1, elevasi(y - y0), LABEL_ELEVASI])  # tanda elevasi di simpul rantai tinggi
        if len(tinggi) > 2:
            garis.append([x2, y0, z2, x2, puncak, z2, GARIS_UKUR])
            total.append([x2, (y0 + puncak) / 2, z2, meter(puncak - y0), LABEL_UKUR])
        pojok[kunci_sisi(sx, sz)] = {"garis": garis, "label": total + label + elev, "dasar": [x1, y0, z1]}
    ringkasan = {"panjang": ax[-1] - ax[0], "lebar": az[-1] - az[0], "tinggi": puncak - y0, "dasar": dasar}
    return {"sisi": sisi, "tinggi": pojok, "ringkasan": ringkasan}


def _hull(p: np.ndarray) -> np.ndarray:
    """Convex hull 2D (monotone chain), titik berlawanan arah jarum jam."""
    p = np.unique(np.round(p, 4), axis=0)
    if len(p) < 3:
        return p
    p = p[np.lexsort((p[:, 1], p[:, 0]))]

    def silang(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    bawah, atas = [], []
    for q in p:
        while len(bawah) >= 2 and silang(bawah[-2], bawah[-1], q) <= 0:
            bawah.pop()
        bawah.append(q)
    for q in p[::-1]:
        while len(atas) >= 2 and silang(atas[-2], atas[-1], q) <= 0:
            atas.pop()
        atas.append(q)
    return np.asarray(bawah[:-1] + atas[:-1])


def kotak_denah(xz: np.ndarray) -> tuple:
    """Persegi panjang terkecil yang membungkus titik denah (n, 2): (pusat, u, v, panjang_u, panjang_v) dengan u sumbu
    terpanjang dan v tegak lurus u (vektor satuan). Sisi sejajar sumbu X/Z didahulukan bila luasnya sama."""
    h = _hull(np.asarray(xz, dtype=float))
    if len(h) < 3:
        mn, mx = xz.min(axis=0), xz.max(axis=0)
        u, v, lu, lv = np.array([1.0, 0.0]), np.array([0.0, 1.0]), float(mx[0] - mn[0]), float(mx[1] - mn[1])
        pusat = (mn + mx) / 2
    else:
        sudut = {0.0}
        for a, b in zip(h, np.roll(h, -1, axis=0)):
            d = b - a
            if np.hypot(*d) > 1e-6:
                sudut.add(round(math.atan2(d[1], d[0]) % (math.pi / 2), 6))
        terbaik = None
        for t in sorted(sudut):
            u0, v0 = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
            pu, pv = h @ u0, h @ v0
            luas = (pu.max() - pu.min()) * (pv.max() - pv.min())
            if terbaik is None or luas < terbaik[0] - 1e-9:
                terbaik = (luas, u0, v0, pu.min(), pu.max(), pv.min(), pv.max())
        _l, u, v, a0, a1, b0, b1 = terbaik
        lu, lv = float(a1 - a0), float(b1 - b0)
        pusat = u * (a0 + a1) / 2 + v * (b0 + b1) / 2
    if lv > lu:
        u, v, lu, lv = v, -u, lv, lu
    return np.asarray(pusat, dtype=float), u, v, lu, lv


def dimensi_elemen(posisi: np.ndarray) -> dict:
    """{"sisi": {"sx,sz": {"garis", "label"}}, "ukuran": (panjang, lebar, tinggi), "teks": 'P × L × T = ...'} kotak
    pembungkus elemen (posisi segitiga koordinat tampilan)."""
    p = np.asarray(posisi, dtype=float)
    if not len(p):
        return {"sisi": {}, "ukuran": None, "teks": ""}
    c, u, v, lu, lv = kotak_denah(p[:, [0, 2]])
    y0, y1 = float(p[:, 1].min()), float(p[:, 1].max())
    h = y1 - y0
    off = min(max(0.1 * max(lu, lv, h), 0.12), 0.6)
    teks = "P × L × T = " + " × ".join(f"{x:.2f}".replace(".", ",") for x in (lu, lv, h)) + " m"

    def titik(q, y):
        return [float(q[0]), float(y), float(q[1])]

    sisi = {}
    for sx, sz in SISI:
        d = np.array([sx, sz], dtype=float)
        su = 1.0 if u @ d >= 0 else -1.0
        sv = 1.0 if v @ d >= 0 else -1.0
        garis, label = [], []
        if lu > 0.005:  # panjang: di tepi atas, sisi lebar yang menghadap kamera
            a, b = c - u * lu / 2 + v * sv * lv / 2, c + u * lu / 2 + v * sv * lv / 2
            geser = v * sv * off
            for q in (a, b):
                garis.append(titik(q + v * sv * 0.03, y1) + titik(q + geser * 1.35, y1) + [GARIS_BANTU] + titik(u, 0))
            garis.append(titik(a + geser, y1) + titik(b + geser, y1) + [GARIS_UKUR])
            label.append(titik((a + b) / 2 + geser, y1) + [meter(lu), LABEL_UKUR])
        if lv > 0.005:  # lebar: di tepi atas, sisi pendek yang menghadap kamera
            a, b = c + u * su * lu / 2 - v * lv / 2, c + u * su * lu / 2 + v * lv / 2
            geser = u * su * off
            for q in (a, b):
                garis.append(titik(q + u * su * 0.03, y1) + titik(q + geser * 1.35, y1) + [GARIS_BANTU] + titik(v, 0))
            garis.append(titik(a + geser, y1) + titik(b + geser, y1) + [GARIS_UKUR])
            label.append(titik((a + b) / 2 + geser, y1) + [meter(lv), LABEL_UKUR])
        if h > 0.005:  # tinggi: di sudut yang menghadap kamera, sedikit keluar
            q = c + u * su * lu / 2 + v * sv * lv / 2 + (u * su + v * sv) * off * 0.7
            garis.append(titik(q, y0) + titik(q, y1) + [GARIS_UKUR])
            label.append(titik(q, (y0 + y1) / 2) + [meter(h), LABEL_UKUR])
        label.insert(0, titik(c, y1 + max(off * 1.6, 0.25)) + [teks, LABEL_RINGKAS])  # prioritas tertinggi
        sisi[kunci_sisi(sx, sz)] = {"garis": garis, "label": label}
    return {"sisi": sisi, "ukuran": (lu, lv, h), "teks": teks}
