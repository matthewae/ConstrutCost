"""
K4: pemeriksaan kewajaran harga. Hanya memberi peringatan; data harga tidak pernah diubah.

Data HSPK bawaan berasal dari kertas kerja pemutakhiran, sehingga dapat memuat salah satuan, salah ketik harga,
atau salah ketik koefisien yang ikut menaikkan (atau menurunkan) RAB. Modul ini menandai harga yang perlu
diperiksa ulang oleh estimator:

1. Rentang acuan per satuan (RENTANG_BAHAN): harga dasar di luar rentang pasar yang sengaja dibuat lebar,
   mis. air > Rp200/liter atau mortar siap pakai > Rp10.000/kg. Rentang selebar ini hanya menangkap salah satuan
   atau salah ketik, bukan selisih harga pasar yang wajar.
2. Konsistensi antarharga: BjTS jauh lebih mahal daripada BjTP sekelas, diameter > 12 mm jauh lebih mahal per kg,
   beton ready mix mutu rendah lebih mahal daripada mutu di atasnya, atau cat dasar lebih mahal daripada cat
   penutupnya.
3. Analisa pekerjaan (AHSP): beton mutu rendah (lantai kerja K-100/K-125, K-175) hampir semahal beton K-250,
   koefisien bahan beton campuran manual di luar rentang SNI 7394:2008, dan analisa di luar rentang acuan
   (RENTANG_ANALISA, mis. railing besi).

Setiap temuan membawa `harga_acuan`, yaitu harga pembanding untuk uji sensitivitas ("berapa selisih RAB bila
harga ini disamakan dengan acuan"). Harga acuan bukan harga pengganti: estimator memutuskan apakah harga itu benar
(mis. bahan khusus) dan mengubahnya sendiri di halaman Harga Satuan.
"""

import re

from database.estimasi_repository import BUK_RATE, _connect

# Ambang konsistensi antarharga
RASIO_BJTS_BJTP = 1.30     # BjTS boleh lebih mahal daripada BjTP sekelas, tetapi umumnya < 15%
RASIO_DIAMETER = 1.25      # harga per kg diameter > 12 mm umumnya setara dengan diameter < 12 mm
RASIO_CAT_DASAR = 1.20     # cat dasar (primer) umumnya lebih murah daripada cat penutup permukaan yang sama
RASIO_MUTU_RENDAH = 0.90   # beton K-100 s.d. K-175 umumnya ± 70-80% harga K-250 campuran yang sama
ACUAN_MUTU_RENDAH = 0.80

# (pola nama, {satuan: (min, maks)}, keterangan acuan pasar). Pola dicocokkan dengan nama huruf kecil.
RENTANG_BAHAN = (
    (r"^air( bersih)?( \(m3\))?$", {"liter": (0, 200), "m3": (5_000, 300_000)},
     "air PDAM/tangki ± Rp10–150/liter (Rp10.000–150.000/m³)"),
    (r"^semen (portland|pc)|^semen \(pc\)", {"kg": (1_000, 4_000), "zak": (50_000, 160_000), "sak": (50_000, 160_000)},
     "semen PC ± Rp1.300–2.600/kg (zak 50 kg ± Rp65.000–130.000)"),
    (r"^pasir", {"m3": (100_000, 700_000), "kg": (50, 600)},
     "pasir ± Rp150.000–550.000/m³ (± Rp100–400/kg)"),
    (r"^(batu split|split|kerikil|koral)", {"m3": (150_000, 800_000), "kg": (50, 600)},
     "batu split ± Rp250.000–600.000/m³ (± Rp180–420/kg)"),
    (r"^(mortar|semen instan|perekat bata)(?!.*fire)", {"kg": (1_000, 10_000)},
     "mortar instan zak 40 kg ± Rp80.000–200.000 (± Rp2.000–5.000/kg)"),
    (r"^cat\b(?!.*(besi|kayu|minyak|zinc|zync|meni|epoxy|epoksi|marka|karat)).*(tembok|plafon|plafond|berbasis air|emulsi)",
     {"kg": (10_000, 150_000), "liter": (10_000, 200_000)},
     "cat tembok/plafon ± Rp20.000–120.000/kg"),
    (r"^cat\b.*(besi|kayu|minyak|zinc|zync|meni)", {"kg": (20_000, 250_000), "liter": (20_000, 300_000)},
     "cat besi/kayu ± Rp50.000–150.000/kg"),
    (r"^(baja tulangan|besi beton)", {"kg": (9_000, 30_000)},
     "besi beton ± Rp11.000–20.000/kg"),
    (r"^kawat (beton|bendrat|ikat)", {"kg": (12_000, 50_000)},
     "kawat beton ± Rp20.000–35.000/kg"),
    (r"^paku(?!.*(sekrup|rivet|keling|tembak))", {"kg": (12_000, 120_000)},
     "paku ± Rp18.000–60.000/kg"),
    (r"^(bata merah|batu bata)", {"buah": (300, 3_000)},
     "bata merah ± Rp700–1.500/buah"),
    (r"ready ?mix", {"m3": (600_000, 3_500_000)},
     "beton ready mix ± Rp850.000–2.000.000/m³"),
    (r"^(kayu|kaso|papan kayu|balok kayu)", {"m3": (1_000_000, 20_000_000)},
     "kayu ± Rp2.000.000–10.000.000/m³"),
)
RENTANG_UPAH = ({"oh": (60_000, 600_000), "hari": (60_000, 600_000)}, "upah harian ± Rp120.000–350.000/OH")

# (pola nama pekerjaan, {satuan: (min, maks)}, keterangan acuan)
RENTANG_ANALISA = (
    (r"railing|hand ?rail", {"m'": (250_000, 2_500_000)},
     "railing besi/stainless rumah tinggal ± Rp750.000–2.500.000/m'"),
)

# Koefisien bahan per m³ beton campuran manual (SNI 7394:2008, mutu K-100 s.d. K-300), dengan kelonggaran
KOEFISIEN_BETON = (
    (r"^semen (portland|pc)|^semen \(pc\)", "kg", (200, 500), "semen ± 250–420 kg/m³"),
    (r"^pasir", "kg", (500, 1_000), "pasir beton ± 650–900 kg/m³"),
    (r"^(batu split|split|kerikil|koral)", "kg", (700, 1_200), "kerikil/split ± 1.000–1.050 kg/m³"),
    (r"^air\b", "liter", (150, 250), "air ± 205–215 liter/m³"),
)

_SATUAN = {"ltr": "liter", "lt": "liter", "l": "liter", "bh": "buah", "btg": "batang", "m³": "m3", "m²": "m2"}


def _satuan(s: str | None) -> str:
    s = (s or "").strip().lower().replace("³", "3").replace("²", "2")
    return _SATUAN.get(s, s)


def _rp(x: float) -> str:
    desimal = 2 if 0 < abs(x) < 100 else 0
    teks = f"{x:,.{desimal}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"Rp{teks}"


def _kali(r: float) -> str:
    return f"{r:.2f}".replace(".", ",") + "×"


def _mutu_k(nama: str) -> int | None:
    m = re.search(r"\bk\s*-?\s*(\d{3})\b", nama.lower())
    return int(m.group(1)) if m else None


def _kelas_diameter(nama: str) -> str | None:
    n = nama.lower()
    if re.search(r"<\s*12|≤\s*12", n):
        return "kecil"
    if re.search(r">\s*12|≥\s*12", n):
        return "besar"
    return None


class _Kumpul:
    """Menggabungkan beberapa catatan untuk butir yang sama; harga acuan yang paling dekat dengan harga sekarang
    dipakai (uji sensitivitas yang paling hati-hati)."""

    def __init__(self):
        self.isi = {}

    def tambah(self, jenis: str, butir: dict, pesan: str, acuan: float | None, keterangan: str = ""):
        """`acuan` None: catatan tanpa harga pembanding (mis. koefisien janggal)."""
        nama = butir.get("nama") or butir.get("nama_pekerjaan") or ""
        harga = butir.get("harga") if jenis == "sumber_daya" else butir.get("harga_satuan")
        t = self.isi.setdefault((jenis, butir["id"]), {
            "jenis": jenis, "id": butir["id"], "nama": nama, "satuan": butir.get("satuan") or "",
            "tipe": butir.get("tipe") if jenis == "sumber_daya" else butir.get("kategori"),
            "kode": butir.get("kode_ahsp"), "harga": float(harga or 0), "harga_acuan": None,
            "pesan": [], "acuan": [],
        })
        t["pesan"].append(pesan)
        if keterangan and keterangan not in t["acuan"]:
            t["acuan"].append(keterangan)
        if acuan is not None and (t["harga_acuan"] is None or abs(t["harga"] - acuan) < abs(t["harga"] - t["harga_acuan"])):
            t["harga_acuan"] = float(acuan)

    def hasil(self) -> list:
        out = []
        for t in self.isi.values():
            acuan = t["harga"] if t["harga_acuan"] is None else t["harga_acuan"]
            out.append({**t, "harga_acuan": acuan, "catatan": "; ".join(t["pesan"]), "acuan": "; ".join(t["acuan"])})
        return sorted(out, key=lambda t: (t["jenis"] != "sumber_daya", t["nama"].lower()))


def _cek_rentang(k: _Kumpul, sd: dict) -> None:
    sat, h, nama = _satuan(sd["satuan"]), sd["harga"] or 0, sd["nama"].lower().strip()
    if sd["tipe"] == "upah":
        aturan = [(RENTANG_UPAH[0], RENTANG_UPAH[1])]
    else:
        aturan = [(r, ket) for pola, r, ket in RENTANG_BAHAN if re.search(pola, nama)][:1]
    for rentang, ket in aturan:
        if sat not in rentang or h <= 0:
            continue
        lo, hi = rentang[sat]
        if h > hi:
            k.tambah("sumber_daya", sd, f"{_rp(h)}/{sd['satuan']} di atas batas pemeriksaan {_rp(hi)}/{sd['satuan']}"
                     " (kemungkinan salah satuan atau salah ketik)", hi, ket)
        elif h < lo:
            k.tambah("sumber_daya", sd, f"{_rp(h)}/{sd['satuan']} di bawah batas pemeriksaan {_rp(lo)}/{sd['satuan']}"
                     " (kemungkinan harga untuk satuan lain)", lo, ket)


def _cek_baja(k: _Kumpul, semua: list) -> None:
    baja = {}
    for sd in semua:
        n = sd["nama"].lower()
        if _satuan(sd["satuan"]) != "kg" or not n.startswith(("baja tulangan", "besi beton")) or not sd["harga"]:
            continue
        jenis = "S" if re.search(r"bjts|sirip|ulir", n) else "P" if re.search(r"bjtp|polos", n) else None
        kelas = _kelas_diameter(n)
        if jenis and kelas:
            baja.setdefault((jenis, kelas), sd)
    label = {"kecil": "diameter < 12 mm", "besar": "diameter > 12 mm"}
    for kelas in ("kecil", "besar"):
        s, p = baja.get(("S", kelas)), baja.get(("P", kelas))
        if s and p and s["harga"] > p["harga"] * RASIO_BJTS_BJTP:
            k.tambah("sumber_daya", s, f"BjTS {label[kelas]} {_kali(s['harga'] / p['harga'])} BjTP sekelas "
                     f"({_rp(p['harga'])}/kg); selisih pasar umumnya < 15%", p["harga"] * 1.15,
                     "harga BjTS umumnya setara BjTP sekelas + 0–15%")
    for jenis, nama in (("S", "BjTS"), ("P", "BjTP")):
        kecil, besar = baja.get((jenis, "kecil")), baja.get((jenis, "besar"))
        if kecil and besar and besar["harga"] > kecil["harga"] * RASIO_DIAMETER:
            k.tambah("sumber_daya", besar, f"{nama} diameter > 12 mm {_kali(besar['harga'] / kecil['harga'])} "
                     f"diameter < 12 mm ({_rp(kecil['harga'])}/kg); harga per kg umumnya setara",
                     kecil["harga"] * 1.10, "harga per kg diameter besar umumnya setara diameter kecil (± 10%)")


def _cek_ready_mix(k: _Kumpul, semua: list) -> None:
    rm = {}
    for sd in semua:
        mutu = _mutu_k(sd["nama"])
        if mutu and _satuan(sd["satuan"]) == "m3" and re.search(r"ready ?mix", sd["nama"].lower()) and sd["harga"]:
            rm.setdefault(mutu, sd)
    urut = sorted(rm.items())
    for i, (mutu, sd) in enumerate(urut):
        lebih_murah = [(m, s) for m, s in urut[i + 1:] if s["harga"] < sd["harga"] * 0.98]
        if lebih_murah:
            m, s = lebih_murah[0]
            k.tambah("sumber_daya", sd, f"beton ready mix K-{mutu} lebih mahal daripada K-{m} ({_rp(s['harga'])}/m³);"
                     " harga beton naik seiring mutu", s["harga"], "harga beton ready mix naik seiring mutu")


def _cek_cat(k: _Kumpul, semua: list) -> None:
    cat = {}
    for sd in semua:
        m = re.match(r"cat (dasar|penutup)\s*\((.+)\)", sd["nama"].lower().strip())
        if m and sd["harga"]:
            cat.setdefault((m.group(2).strip(), _satuan(sd["satuan"])), {})[m.group(1)] = sd
    for (permukaan, _), d in cat.items():
        dasar, penutup = d.get("dasar"), d.get("penutup")
        if dasar and penutup and dasar["harga"] > penutup["harga"] * RASIO_CAT_DASAR:
            k.tambah("sumber_daya", dasar, f"cat dasar {_kali(dasar['harga'] / penutup['harga'])} cat penutup sejenis "
                     f"({permukaan}, {_rp(penutup['harga'])}/{penutup['satuan']}); cat dasar umumnya lebih murah",
                     penutup["harga"], "cat dasar umumnya lebih murah daripada cat penutup")


def _cek_analisa(k: _Kumpul, pekerjaan: list, komponen: dict) -> None:
    acuan_k250 = [p["harga_satuan"] for p in pekerjaan
                  if _mutu_k(p["nama_pekerjaan"]) == 250 and _satuan(p["satuan"]) == "m3"
                  and not re.search(r"ready ?mix", p["nama_pekerjaan"].lower()) and p["harga_satuan"] > 0]
    ref = min(acuan_k250) if acuan_k250 else 0
    for p in pekerjaan:
        nama, sat, h = p["nama_pekerjaan"], _satuan(p["satuan"]), p["harga_satuan"] or 0
        mutu = _mutu_k(nama)
        manual = mutu and sat == "m3" and not re.search(r"ready ?mix", nama.lower())
        if manual and mutu <= 175 and ref and h >= ref * RASIO_MUTU_RENDAH:
            k.tambah("pekerjaan", p, f"beton K-{mutu} {_rp(h)}/m³ = {h / ref:.0%} beton K-250 ({_rp(ref)}/m³); "
                     "beton mutu rendah umumnya ± 70–80% harga K-250 karena semennya jauh lebih sedikit",
                     ref * ACUAN_MUTU_RENDAH, "beton K-100 s.d. K-175 ± 70–80% harga K-250")
        if manual:
            for kom in komponen.get(p["id"], []):
                for pola, satuan, (lo, hi), ket in KOEFISIEN_BETON:
                    if re.search(pola, kom["nama"].lower()) and _satuan(kom["satuan"]) == satuan:
                        if not lo <= kom["koefisien"] <= hi:
                            k.tambah("pekerjaan", p, f"koefisien {kom['nama']} {kom['koefisien']:g} {kom['satuan']}/m³ "
                                     f"di luar rentang SNI 7394:2008 ({lo:g}–{hi:g} {satuan}; kemungkinan salah ketik)",
                                     None, ket)
                        break
        for pola, rentang, ket in RENTANG_ANALISA:
            if re.search(pola, nama.lower()) and sat in rentang and h > 0:
                lo, hi = rentang[sat]
                if h > hi:
                    k.tambah("pekerjaan", p, f"{_rp(h)}/{p['satuan']} di atas batas pemeriksaan {_rp(hi)}/{p['satuan']}",
                             hi, ket)
                elif h < lo:
                    k.tambah("pekerjaan", p, f"{_rp(h)}/{p['satuan']} di bawah batas pemeriksaan {_rp(lo)}/{p['satuan']}",
                             lo, ket)


def _komponen_semua() -> dict:
    conn = _connect()
    try:
        rows = conn.execute("SELECT pekerjaan_id, nama_komponen AS nama, satuan, koefisien FROM komponen_harga "
                            "WHERE tipe = 'bahan'").fetchall()
    finally:
        conn.close()
    out = {}
    for r in rows:
        out.setdefault(r["pekerjaan_id"], []).append(dict(r))
    return out


def periksa_harga(sumber_daya: list | None = None, pekerjaan: list | None = None,
                  komponen: dict | None = None) -> list:
    """Daftar temuan harga yang perlu diperiksa. Harga dasar hanya dilaporkan bila dipakai analisa pekerjaan atau
    ditambahkan pengguna (ribuan harga HSPK lain tidak berpengaruh pada RAB). Temuan:
    {'jenis': 'sumber_daya' | 'pekerjaan', 'id', 'nama', 'satuan', 'tipe', 'kode', 'harga', 'harga_acuan',
     'catatan', 'acuan'}."""
    from database.harga_repository import daftar_pekerjaan, daftar_sumber_daya

    sumber_daya = daftar_sumber_daya() if sumber_daya is None else sumber_daya
    pekerjaan = daftar_pekerjaan() if pekerjaan is None else pekerjaan
    komponen = _komponen_semua() if komponen is None else komponen
    k = _Kumpul()
    for sd in sumber_daya:
        _cek_rentang(k, sd)
    for cek in (_cek_baja, _cek_ready_mix, _cek_cat):
        cek(k, sumber_daya)
    _cek_analisa(k, pekerjaan, komponen)
    dipakai = {sd["id"] for sd in sumber_daya if sd.get("jumlah_pekerjaan") or sd.get("harga_bawaan") is None}
    return [t for t in k.hasil() if t["jenis"] == "pekerjaan" or t["id"] in dipakai]


def peta_temuan(temuan: list | None = None) -> dict:
    """{(jenis, id): temuan}, untuk menandai baris di halaman Harga Satuan."""
    return {(t["jenis"], t["id"]): t for t in (periksa_harga() if temuan is None else temuan)}


def temuan_proyek(proyek_id: int, temuan: list | None = None) -> list:
    """Temuan yang dipakai di estimasi proyek, dengan dampaknya (termasuk biaya umum & keuntungan):
    'jumlah' (kuantitas di proyek), 'biaya' (Rp), dan 'selisih' = perubahan biaya langsung bila harga itu disamakan
    dengan harga acuan (uji sensitivitas; positif = RAB turun). Baris dengan harga manual tidak dihitung.
    Selisih harga dasar dan selisih analisa yang memakainya dapat tumpang tindih, jadi tidak dijumlahkan."""
    temuan = periksa_harga() if temuan is None else temuan
    if not temuan:
        return []
    conn = _connect()
    try:
        pakai_sd = {r[0]: (r[1] or 0.0, r[2] or 0.0) for r in conn.execute(
            """
            SELECT kh.sumber_daya_id, SUM(he.volume_pekerjaan * kh.koefisien),
                   SUM(he.volume_pekerjaan * kh.koefisien * kh.harga_satuan)
            FROM hasil_estimasi he JOIN komponen_harga kh ON kh.pekerjaan_id = he.pekerjaan_id
            WHERE he.proyek_id = ? AND he.harga_manual IS NULL AND kh.sumber_daya_id IS NOT NULL
            GROUP BY kh.sumber_daya_id
            """, (proyek_id,))}
        pakai_pk = {r[0]: (r[1] or 0.0, r[2] or 0.0) for r in conn.execute(
            "SELECT pekerjaan_id, SUM(volume_pekerjaan), SUM(subtotal_biaya) FROM hasil_estimasi "
            "WHERE proyek_id = ? AND harga_manual IS NULL GROUP BY pekerjaan_id", (proyek_id,))}
    finally:
        conn.close()
    hasil = []
    for t in temuan:
        if t["jenis"] == "sumber_daya":
            jumlah, biaya = pakai_sd.get(t["id"], (0.0, 0.0))
            biaya *= 1 + BUK_RATE
            selisih = (t["harga"] - t["harga_acuan"]) * jumlah * (1 + BUK_RATE)
        else:
            jumlah, biaya = pakai_pk.get(t["id"], (0.0, 0.0))
            selisih = biaya * (1 - t["harga_acuan"] / t["harga"]) if t["harga"] else 0.0
        if jumlah > 1e-9:
            hasil.append({**t, "jumlah": jumlah, "biaya": biaya, "selisih": selisih})
    return sorted(hasil, key=lambda t: -abs(t["selisih"]))
