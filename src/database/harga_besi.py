"""
Harga pasar baja tulangan per diameter (besi beton panjang 12 m), dasar harga pembesian rinci per diameter.

SUMBER DATA
- "Daftar Harga Besi Beton Polos & Ulir Indonesia", disusun 4 Desember 2026 dari harga katalog publik:
  Jayasteel (daftar harga Desember 2026), Materialku, Indotrading, Baja Sukses. Bukan quotation resmi; harga perlu
  dikonfirmasi ke penjual (mutu, toleransi berat, SNI, ongkir, lokasi) sebelum dipakai untuk HPS / penawaran.
- Harga per kg = harga per batang / berat nominal (d² x 0,006165 x 12 m). Harga satu diameter = median semua merek
  yang tercantum. Diameter yang dipakai aplikasi tetapi tidak tercantum dihitung dengan interpolasi linear harga per
  kg diameter terdekat di bawah dan di atasnya (BjTS D12 dari D10 dan D13).

Harga di modul ini harga pasar (belum dieskalasi). Eskalasi (+10% / +15%) diterapkan di koreksi_hspk.py, sama
dengan harga koreksi HSPK lainnya, lalu menjadi sumber daya "Baja Tulangan ... D13" yang dipakai pekerjaan
pembesian per diameter (seed_data.py) dan harga kelas BjTP / BjTS di daftar harga dasar HSPK.
"""

import re
from statistics import median

# Sama dengan rules/penulangan.py: Ø < 12 mm baja polos (BjTP), D >= 12 mm baja ulir/sirip (BjTS)
BATAS_ULIR = 12
# Diameter yang diberi harga sendiri: diameter standar aplikasi (rules/penulangan.DIAMETER_STANDAR) dan diameter
# lain di daftar harga yang jenisnya sesuai penggolongan aplikasi (mis. D32 untuk besi dari model IFC)
DIAMETER = {"P": (6, 8, 10), "U": (12, 13, 16, 19, 22, 25, 32)}
PANJANG_BATANG = 12

# (jenis P/U, diameter mm, merek, harga per batang 12 m (Rp), berat nominal kg/batang, sumber)
DAFTAR_HARGA = (
    ("P", 6, "Jayasteel (acuan umum)", 27_400, 2.663, "Jayasteel, daftar harga Desember 2026"),
    ("P", 8, "Jayasteel (acuan umum)", 47_350, 4.735, "Jayasteel, daftar harga Desember 2026"),
    ("P", 8, "Lautan Steel", 56_200, 4.735, "Materialku, katalog per batang"),
    ("P", 8, "Master Steel", 59_000, 4.735, "Materialku, katalog per batang"),
    ("P", 10, "Jayasteel (acuan umum)", 74_000, 7.398, "Jayasteel, daftar harga Desember 2026"),
    ("P", 10, "Master Steel", 92_000, 7.398, "Materialku, katalog per batang"),
    ("P", 12, "Jayasteel (acuan umum)", 106_500, 10.653, "Jayasteel, daftar harga Desember 2026"),
    ("P", 12, "Master Steel", 132_500, 10.653, "Materialku, katalog per batang"),
    ("P", 14, "Jayasteel (acuan umum)", 145_000, 14.5, "Jayasteel, daftar harga Desember 2026"),
    ("P", 16, "Jayasteel (acuan umum)", 189_400, 18.939, "Jayasteel, daftar harga Desember 2026"),
    ("P", 19, "Jayasteel (acuan umum)", 268_450, 26.707, "Jayasteel, daftar harga Desember 2026"),
    ("P", 22, "Jayasteel (acuan umum)", 361_700, 35.806, "Jayasteel, daftar harga Desember 2026"),
    ("U", 8, "Inter World Steel (IS)", 57_600, 4.735, "Materialku, katalog per batang"),
    ("U", 10, "Jayasteel (acuan umum)", 74_400, 7.398, "Jayasteel, daftar harga Desember 2026"),
    ("U", 10, "Master Steel", 76_400, 7.398, "Materialku, katalog per batang"),
    ("U", 13, "Inter World Steel (IS)", 144_500, 12.503, "Materialku, katalog per batang"),
    ("U", 13, "Jayasteel (acuan umum)", 125_650, 12.503, "Jayasteel, daftar harga Desember 2026"),
    ("U", 13, "Krakatau Steel (KS)", 162_000, 12.503, "Materialku, katalog per batang"),
    ("U", 13, "Lautan Steel", 154_000, 12.503, "Materialku, katalog per batang"),
    ("U", 16, "Jayasteel (acuan umum)", 190_350, 18.939, "Jayasteel, daftar harga Desember 2026"),
    ("U", 16, "Krakatau Steel (KS)", 245_000, 18.939, "Materialku, katalog per batang"),
    ("U", 16, "Lautan Steel", 227_000, 18.939, "Materialku, katalog per batang"),
    ("U", 19, "Jayasteel (acuan umum)", 269_800, 26.707, "Jayasteel, daftar harga Desember 2026"),
    ("U", 19, "Master Steel", 276_000, 26.707, "Materialku, katalog per batang"),
    ("U", 22, "Jayasteel (acuan umum)", 361_700, 35.806, "Jayasteel, daftar harga Desember 2026"),
    ("U", 25, "Jayasteel (acuan umum)", 469_350, 46.238, "Jayasteel, daftar harga Desember 2026"),
    ("U", 32, "Jayasteel (acuan umum)", 772_800, 75.756, "Jayasteel, daftar harga Desember 2026"),
)
SUMBER_DAFTAR = "Daftar harga besi beton 4 Desember 2026 (Jayasteel, Materialku, Indotrading, Baja Sukses)"


def _per_kg() -> dict:
    """{(jenis, d): [harga per kg tiap merek]} dari DAFTAR_HARGA."""
    out = {}
    for jenis, d, _merek, per_batang, berat, _sumber in DAFTAR_HARGA:
        out.setdefault((jenis, d), []).append(per_batang / berat)
    return out


PER_KG = _per_kg()


def harga_pasar(jenis: str, d: int) -> tuple:
    """(harga pasar per kg, keterangan cara hitung) diameter d jenis P/U, atau (None, '') bila tak dapat dihitung."""
    data = PER_KG.get((jenis, d))
    if data:
        return median(data), f"median {len(data)} merek" if len(data) > 1 else "1 merek"
    ada = sorted(x for j, x in PER_KG if j == jenis)
    bawah, atas = [x for x in ada if x < d], [x for x in ada if x > d]
    if not bawah or not atas:
        return None, ""
    d1, d2 = bawah[-1], atas[0]
    h1, h2 = median(PER_KG[(jenis, d1)]), median(PER_KG[(jenis, d2)])
    return h1 + (h2 - h1) * (d - d1) / (d2 - d1), f"interpolasi {label(jenis, d1)}–{label(jenis, d2)}"


def harga_kelas(jenis: str, kecil: bool) -> float:
    """Harga pasar per kg kelas HSPK 'BjTP/BjTS diameter < 12 mm' (kecil) atau '> 12 mm': median harga per diameter
    yang tercantum di daftar untuk kelas itu (tanpa interpolasi)."""
    nilai = [median(v) for (j, d), v in PER_KG.items()
             if j == jenis and ((d < BATAS_ULIR) if kecil else (d > BATAS_ULIR))]
    return median(nilai)


def label(jenis: str, d: float) -> str:
    return f"{'D' if jenis == 'U' else 'Ø'}{d:g}"


def nama_bahan(jenis: str, d: int) -> str:
    """Nama sumber daya per diameter, mis. 'Baja Tulangan Sirip (BjTS) D13'."""
    kelas = "Sirip (BjTS)" if jenis == "U" else "Polos (BjTP)"
    return f"Baja Tulangan {kelas} {label(jenis, d)}"


def jenis_diameter(d: float | None) -> tuple | None:
    """(jenis, diameter bulat) bila diameter d punya harga sendiri, selain itu None."""
    if not d:
        return None
    bulat = round(d)
    if abs(d - bulat) > 0.05:
        return None
    jenis = "U" if bulat >= BATAS_ULIR else "P"
    return (jenis, bulat) if bulat in DIAMETER[jenis] else None


_KODE_RINCI = re.compile(r"^BSI\.[A-Z_]+\.([PU])$")


def kode_diameter(kode: str, d: float | None) -> str | None:
    """Kode pekerjaan pembesian per diameter: 'BSI.KOLOM.U' + 13 -> 'BSI.KOLOM.U13'. None bila kode bukan pembesian
    rinci (P/U) atau diameternya tidak punya harga sendiri (pekerjaan kelas BjTP / BjTS dipakai)."""
    m = _KODE_RINCI.match(kode or "")
    jd = jenis_diameter(d)
    if not m or not jd or jd[0] != m.group(1):
        return None
    return f"{kode}{jd[1]}"
