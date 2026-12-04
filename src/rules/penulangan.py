"""
Penulangan rinci per tipe elemen (KF-4, Rumus 2.30 - 2.33).

Elemen struktur dikelompokkan menjadi TIPE berdasarkan penampangnya, seperti daftar tipe pada
gambar kerja dan sheet "Perhitungan Besi" RAB konsultan: Kolom K1 20/25, Balok B1 15/20,
Sloof S1 20/30, Pelat P1 t = 12 cm, dan seterusnya. Setiap tipe punya konfigurasi tulangan
(mis. 6 D13 + sengkang Ø10-150) yang dapat diubah pengguna. Kebutuhan besi dihitung per
diameter:

    W_m     = π d² / 4 × 7850 × 10⁻⁶                       (Rumus 2.30 - 2.31, kg/m')
    L_eff   = L_batang + ΔL_kait (+ lewatan bila > 12 m)    (Rumus 2.32)
    W_total = Σ (W_m × L_eff × n)                           (Rumus 2.33, berat bersih terpasang)

Sisa potongan TIDAK dikalikan di sini: analisa HSPK "1 kg penulangan" sudah memuat baja 1,02 kg (pelat,
fondasi telapak) atau 1,05 kg (kolom, balok, sloof) per kg terpasang, sehingga sisa terhitung tepat sekali
di harga satuan dan di Kebutuhan Bahan (temuan Q1: dulu 1,05 di QTO ikut dikalikan koefisien HSPK).

Konvensi: diameter < 12 mm dianggap baja polos BjTP (simbol Ø), ≥ 12 mm baja ulir/sirip BjTS
(simbol D). Harga satuan mengikuti item HSPK yang sesuai (lihat database/seed_data.py).
Model IFC arsitektur umumnya tidak memuat IfcReinforcingBar, sehingga konfigurasi tulangan
diambil dari tipe (bawaan di bawah, bisa diubah per proyek).
"""

import math
from dataclasses import dataclass

KOLOM, BALOK, SLOOF, PELAT, DAK, FONDASI = "KOLOM", "BALOK", "SLOOF", "PELAT", "DAK", "FONDASI"
PELAT_DASAR = "PELAT_DASAR"  # pelat lantai di atas tanah (slab on grade), lantai dasar
# Kolom yang tidak memikul struktur utama dipisah dari kolom portal (kolom.py): kolom sekunder (kanopi/carport/
# teras/taman) dan kolom arsitektur (non-struktural, hanya memperindah desain).
KOLOM_KANOPI, KOLOM_ARSITEKTUR = "KOLOM_KANOPI", "KOLOM_ARSITEKTUR"
KELOMPOK_KOLOM = (KOLOM, KOLOM_KANOPI, KOLOM_ARSITEKTUR)
LINIER = (*KELOMPOK_KOLOM, BALOK, SLOOF)  # tulangan memanjang + sengkang
BIDANG = (PELAT_DASAR, PELAT, DAK, FONDASI)  # tulangan anyaman dua arah
URUTAN = (FONDASI, SLOOF, KOLOM, KOLOM_KANOPI, KOLOM_ARSITEKTUR, BALOK, PELAT_DASAR, PELAT, DAK)

NAMA_KELOMPOK = {
    KOLOM: "Kolom", KOLOM_KANOPI: "Kolom Sekunder", KOLOM_ARSITEKTUR: "Kolom Arsitektur",
    BALOK: "Balok", SLOOF: "Sloof", PELAT_DASAR: "Pelat Lantai Dasar", PELAT: "Pelat Lantai",
    DAK: "Pelat Atap (Dak)", FONDASI: "Fondasi Beton",  # footplate / fondasi menerus beton
}
# satu huruf: kode tipe diurutkan dengan int(kode[1:])
AWALAN_KODE = {KOLOM: "K", KOLOM_KANOPI: "C", KOLOM_ARSITEKTUR: "A", BALOK: "B", SLOOF: "S", PELAT_DASAR: "L",
               PELAT: "P", DAK: "D", FONDASI: "F"}
KODE_PEKERJAAN = {
    KOLOM: "BSI.KOLOM", KOLOM_KANOPI: "BSI.KOLOM", KOLOM_ARSITEKTUR: "BSI.KOLOM", BALOK: "BSI.BALOK",
    SLOOF: "BSI.SLOOF", PELAT_DASAR: "BSI.PELAT", PELAT: "BSI.PELAT", DAK: "BSI.DAK", FONDASI: "BSI.FONDASI",
}
KELOMPOK_FUNGSI_KOLOM = {"kanopi": KOLOM_KANOPI, "arsitektur": KOLOM_ARSITEKTUR}
CAKAR = "CAKAR"  # fondasi cakar ayam (rules/fondasi_kolom.py): bukan tipe penulangan, hanya kode pekerjaan
KODE_PEKERJAAN[CAKAR] = "BSI.CAKAR"

# Susunan tulangan bidang (kolom tipe_penulangan.lapis):
#   1 = satu lapis (bawah),
#   2 = dua lapis penuh (atas & bawah),
#   3 = bawah penuh + atas di daerah tumpuan saja. Tulangan tumpuan atas dipasang 1/4 bentang dari
#       tiap tepi (praktik pelat dua arah rumah tinggal), jadi panjangnya setengah lapis penuh.
LAPIS_BAWAH, LAPIS_PENUH, LAPIS_TUMPUAN = 1, 2, 3
FAKTOR_LAPIS = {LAPIS_BAWAH: 1.0, LAPIS_PENUH: 2.0, LAPIS_TUMPUAN: 1.5}
NAMA_LAPIS = {
    LAPIS_BAWAH: "1 lapis (bawah)",
    LAPIS_PENUH: "2 lapis penuh (atas & bawah)",
    LAPIS_TUMPUAN: "bawah penuh + atas tumpuan",
}

DIAMETER_STANDAR = (6, 8, 10, 12, 13, 16, 19, 22, 25)  # mm
DENSITAS_BAJA = 7850  # kg/m³, SNI 07-2052-2002
FAKTOR_SISA = 1.0  # Rumus 2.33: berat bersih; sisa potong ada di koefisien baja HSPK (1,02 / 1,05)
SISA_POTONG_BELI = 1.05  # hanya untuk jumlah batang 12 m yang dibeli (tidak memengaruhi biaya)
BATAS_ULIR = 12  # mm
PANJANG_BATANG = 12.0  # m, panjang batang di pasaran
KAIT_UTAMA = 12  # × d, kait standar 90° (SNI 2847:2019 ps. 25.3.1)
LEWATAN = 40  # × d, sambungan lewatan per 12 m (disederhanakan)
KAIT_SENGKANG_MIN = 0.075  # m, kait 135° = 6d ≥ 75 mm (SNI 2847:2019 ps. 25.3.2)

# Batas wajar elemen beton bertulang. Di bawah batas ini elemen dianggap bukan beton bertulang
# (mis. lapisan finishing yang dimodelkan sebagai IfcSlab, gording kayu/baja sebagai IfcBeam):
# tulangan rinci tidak dihitung dan rule engine memakai asumsi rasio kg/m³.
TEBAL_MIN_BIDANG = 0.07  # m
PENAMPANG_MIN_LINIER = 0.10  # m, sisi terkecil kolom/balok/sloof (2 x selimut + tulangan)

# Selimut beton (SNI 2847:2019 Tabel 20.6.1.3.1): balok/kolom 40 mm, pelat 20 mm,
# sloof bersentuhan tanah ≤ D16 40 mm, fondasi dicor langsung di atas tanah 75 mm.
# Pelat lantai dasar dicor di atas pasir urug + plastik: 40 mm.
SELIMUT = {KOLOM: 0.040, KOLOM_KANOPI: 0.040, KOLOM_ARSITEKTUR: 0.040, BALOK: 0.040, SLOOF: 0.040,
           PELAT_DASAR: 0.040, PELAT: 0.020, DAK: 0.020, FONDASI: 0.075}


def berat_per_m(d_mm: float) -> float:
    """Rumus 2.30 - 2.31: berat tulangan per meter (kg/m')."""
    return math.pi * d_mm**2 / 4 * DENSITAS_BAJA * 1e-6


def ulir(d_mm: float) -> bool:
    return d_mm >= BATAS_ULIR


def label_d(d_mm: float) -> str:
    return f"{'D' if ulir(d_mm) else 'Ø'}{d_mm:g}"


def jenis_baja(d_mm: float) -> str:
    return "Ulir (BjTS)" if ulir(d_mm) else "Polos (BjTP)"


def kode_pekerjaan(kelompok: str, d_mm: float) -> str:
    return f"{KODE_PEKERJAAN[kelompok]}.{'U' if ulir(d_mm) else 'P'}"


def _n(x: float, d: int = 3) -> str:
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _cm(x: float) -> str:
    return f"{x * 100:.0f}"


@dataclass
class Penulangan:
    kelompok: str
    n_utama: int = 0  # linier: jumlah tulangan memanjang
    d_utama: float = 0.0  # mm
    jarak_utama: float = 0.0  # m, bidang: jarak antar tulangan
    lapis: int = 1  # bidang: susunan tulangan, lihat LAPIS_BAWAH / LAPIS_PENUH / LAPIS_TUMPUAN
    d_sengkang: float = 0.0  # mm, linier
    jarak_sengkang: float = 0.0  # m, linier
    selimut: float = 0.04  # m

    def ringkas(self) -> str:
        if self.kelompok in LINIER:
            return (
                f"{self.n_utama} {label_d(self.d_utama)}, sengkang "
                f"{label_d(self.d_sengkang)}-{self.jarak_sengkang * 1000:.0f}"
            )
        return f"{label_d(self.d_utama)}-{self.jarak_utama * 1000:.0f} dua arah, {NAMA_LAPIS.get(self.lapis, '?')}"


def label_tipe(kelompok: str, kode: str, b: float | None, h: float | None) -> str:
    """mis. 'Kolom K1 (20/25)', 'Pelat Lantai P1 (t = 12 cm)'."""
    nama = NAMA_KELOMPOK.get(kelompok, kelompok)
    if kelompok in LINIER and b and h:
        return f"{nama} {kode} ({_cm(b)}/{_cm(h)})"
    if h:
        return f"{nama} {kode} (t = {_cm(h)} cm)"
    return f"{nama} {kode}"


# ---------------------------------------------------------------- elemen -> kelompok


def ukuran_elemen(e: dict, batas_kemiringan_dak: float = 5.0):
    """(kelompok, b, h, L) elemen struktur bertulang, atau None.
    Linier: b x h = penampang, L = panjang/tinggi batang. Bidang: h = tebal, b & L = None."""
    kelas, pre = e.get("kelas"), e.get("predefined_type") or ""
    if kelas == "COLUMN":
        fungsi = (e.get("info_kolom") or {}).get("fungsi")
        return KELOMPOK_FUNGSI_KOLOM.get(fungsi, KOLOM), e.get("lebar"), e.get("tebal"), e.get("tinggi")
    if kelas == "BEAM":
        # balok bernama sloof (ditandai preprocessor konteks) dihitung sebagai sloof
        return SLOOF if e.get("balok_sloof") else BALOK, e.get("lebar"), e.get("tinggi"), e.get("panjang")
    if kelas == "WALL" and e.get("sloof_turunan"):
        # sloof turunan di bawah dinding lantai dasar: penampang dari parameter, panjang = panjang dinding
        b, h = e["sloof_turunan"][:2]
        return SLOOF, b, h, e.get("panjang")
    if kelas == "FOOTING" and pre == "FOOTING_BEAM":
        return SLOOF, e.get("lebar"), e.get("tebal"), e.get("panjang")
    if kelas == "FOOTING" and (pre != "STRIP_FOOTING" or e.get("menerus_beton")):
        from .sifat import sumuran_model  # impor lambat: sifat memakai konstanta modul ini

        if sumuran_model(e):
            return None  # sumuran masif: tanpa tipe penulangan (hanya stek yang dimodelkan)
        return FONDASI, None, e.get("tebal"), None
    if kelas == "SLAB" and e.get("rabat"):
        return None  # rabat beton / lantai kerja tidak bertulang
    if kelas == "SLAB":
        # pelat di atas tanah: BASESLAB atau pelat pada lantai dasar (ditandai preprocessor konteks)
        dasar = pre == "BASESLAB" or e.get("di_lantai_dasar", False)
        return PELAT_DASAR if dasar else PELAT, None, e.get("tebal"), None
    if kelas == "ROOF":
        teta = e.get("kemiringan")
        if teta is not None and teta < batas_kemiringan_dak:
            return DAK, None, e.get("tebal"), None
    return None


def kunci_tipe(e: dict, batas_kemiringan_dak: float = 5.0):
    """Kunci pengelompokan tipe: (kelompok, b cm, h cm). None bila penampang tidak diketahui."""
    u = ukuran_elemen(e, batas_kemiringan_dak)
    if u is None:
        return None
    kelompok, b, h, _ = u
    if not bertulang(kelompok, b, h):
        return None
    if kelompok in LINIER:
        return kelompok, round(b * 100), round(h * 100)
    return kelompok, 0, round(h * 100)


def bertulang(kelompok: str, b, h) -> bool:
    """Penampang cukup besar untuk beton bertulang (lihat TEBAL_MIN_BIDANG, PENAMPANG_MIN_LINIER)."""
    if not h or h <= 0:
        return False
    if kelompok in LINIER:
        return bool(b) and min(b, h) >= PENAMPANG_MIN_LINIER - 1e-9
    return h >= TEBAL_MIN_BIDANG - 1e-9


def bawaan(kelompok: str, b: float | None, h: float | None) -> Penulangan:
    """Konfigurasi awal tipikal rumah tinggal <= 2 lantai (asumsi, dapat diubah pengguna).
    Mengacu praktik RAB konsultan (mis. RAP SMK N 6 Bandung: kolom 20/25 = 6 D13 + Ø10-150,
    ring balok 15/20 = 4 Ø10 + Ø8-150) dan batas minimum SNI 2847:2019."""
    c = SELIMUT[kelompok]
    b = b or 0.0
    h = h or 0.0
    if kelompok == KOLOM_ARSITEKTUR or (kelompok in KELOMPOK_KOLOM and min(b, h) <= 0.15):
        # kolom praktis / kolom arsitektur (non-struktural): tulangan minimum 4 Ø10 + Ø6-150
        return Penulangan(kelompok, 4, 10, d_sengkang=6, jarak_sengkang=0.15, selimut=c)
    if kelompok in KELOMPOK_KOLOM:
        if b * h <= 0.04 + 1e-9:
            return Penulangan(kelompok, 4, 13, d_sengkang=8, jarak_sengkang=0.15, selimut=c)
        if b * h <= 0.0625 + 1e-9:
            return Penulangan(kelompok, 6, 13, d_sengkang=10, jarak_sengkang=0.15, selimut=c)
        return Penulangan(kelompok, 8, 16, d_sengkang=10, jarak_sengkang=0.15, selimut=c)
    if kelompok == BALOK:
        if b <= 0.15 and h <= 0.20 + 1e-9:  # ring balok / balok latei
            return Penulangan(BALOK, 4, 10, d_sengkang=8, jarak_sengkang=0.15, selimut=c)
        if h <= 0.30 + 1e-9:
            return Penulangan(BALOK, 4, 13, d_sengkang=8, jarak_sengkang=0.15, selimut=c)
        if h <= 0.40 + 1e-9:
            return Penulangan(BALOK, 6, 13, d_sengkang=10, jarak_sengkang=0.15, selimut=c)
        return Penulangan(BALOK, 6, 16, d_sengkang=10, jarak_sengkang=0.15, selimut=c)
    if kelompok == SLOOF:
        if b * h <= 0.03 + 1e-9:
            return Penulangan(SLOOF, 4, 13, d_sengkang=8, jarak_sengkang=0.15, selimut=c)
        if b * h <= 0.05 + 1e-9:
            return Penulangan(SLOOF, 6, 13, d_sengkang=10, jarak_sengkang=0.15, selimut=c)
        return Penulangan(SLOOF, 6, 16, d_sengkang=10, jarak_sengkang=0.15, selimut=c)
    if kelompok == PELAT_DASAR:
        # pelat di atas tanah rumah tinggal: satu lapis Ø8-150 dua arah (setara wiremesh M8-150, 5,3 kg/m²)
        return Penulangan(PELAT_DASAR, d_utama=8, jarak_utama=0.15, lapis=LAPIS_BAWAH, selimut=c)
    if kelompok in (PELAT, DAK):
        # pelat dua arah: tulangan bawah penuh, tulangan atas hanya di daerah tumpuan
        if h <= 0.15 + 1e-9:
            return Penulangan(kelompok, d_utama=10, jarak_utama=0.15, lapis=LAPIS_TUMPUAN, selimut=c)
        return Penulangan(kelompok, d_utama=13, jarak_utama=0.15, lapis=LAPIS_TUMPUAN, selimut=c)
    if kelompok == FONDASI:
        if h <= 0.30 + 1e-9:
            return Penulangan(FONDASI, d_utama=13, jarak_utama=0.15, lapis=1, selimut=c)
        return Penulangan(FONDASI, d_utama=16, jarak_utama=0.15, lapis=2, selimut=c)
    raise ValueError(f"Kelompok penulangan tidak dikenal: {kelompok}")


# ---------------------------------------------------------------- validasi


class PenulanganTidakValid(ValueError):
    """Konfigurasi tulangan ditolak. Pesannya siap ditampilkan ke pengguna."""


def validasi(p: Penulangan) -> None:
    def cek_d(d, nama):
        if not 6 <= d <= 32:
            raise PenulanganTidakValid(f"Diameter {nama} harus 6 - 32 mm.")

    if not 0.015 <= p.selimut <= 0.10:
        raise PenulanganTidakValid("Selimut beton harus 15 - 100 mm.")
    cek_d(p.d_utama, "tulangan utama")
    if p.kelompok in LINIER:
        if not 2 <= p.n_utama <= 40:
            raise PenulanganTidakValid("Jumlah tulangan utama harus 2 - 40 batang.")
        cek_d(p.d_sengkang, "sengkang")
        if not 0.05 <= p.jarak_sengkang <= 0.30:
            raise PenulanganTidakValid("Jarak sengkang harus 50 - 300 mm.")
    else:
        if not 0.05 <= p.jarak_utama <= 0.40:
            raise PenulanganTidakValid("Jarak tulangan harus 50 - 400 mm.")
        if p.lapis not in FAKTOR_LAPIS:
            raise PenulanganTidakValid("Susunan tulangan tidak dikenal (1 lapis, 2 lapis penuh, atau bawah + atas tumpuan).")


# ---------------------------------------------------------------- hitung


@dataclass
class ItemBesi:
    kode: str  # kode pekerjaan, mis. BSI.KOLOM.U
    berat: float  # kg, berat bersih terpasang (sisa potong di koefisien HSPK)
    rumus: str
    uraian: str  # mis. "Tulangan utama 6 D13"
    diameter: float  # mm


def _rumus_wm(d: float) -> str:
    return f"W_m {label_d(d)} = π × {d:g}² / 4 × 7850 × 10⁻⁶ = {_n(berat_per_m(d))} kg/m'"


def _linier(kelompok, b, h, L, p: Penulangan, sambung_bawah: bool = False, sambung_atas: bool = False) -> list:
    out = []
    # tulangan utama (Rumus 2.32 - 2.33). Kait standar hanya di ujung bebas; di sambungan dengan segmen
    # bawah (pedestal / kolom lantai di bawahnya) tulangan menerus dengan satu lewatan 40d.
    d = p.d_utama
    n_kait = 2 - int(sambung_bawah) - int(sambung_atas)
    kait = n_kait * KAIT_UTAMA * d / 1000
    leff = L + kait
    sambungan = max(0, math.ceil(leff / PANJANG_BATANG) - 1) + int(sambung_bawah)
    lewatan = sambungan * LEWATAN * d / 1000
    leff += lewatan
    wm = berat_per_m(d)
    berat = p.n_utama * leff * wm * FAKTOR_SISA
    teks_kait = f"{n_kait} × {KAIT_UTAMA}d" if n_kait else "0 (menerus ke segmen bawah & atas)"
    tambah = f" + {sambungan} × {LEWATAN}d" if sambungan else ""
    if sambung_bawah or sambung_atas:
        tambah += " (sambungan dengan segmen kolom " + ("bawah" if sambung_bawah else "atas") + \
                  (" & atas" if sambung_bawah and sambung_atas else "") + ")"
    out.append(ItemBesi(
        kode_pekerjaan(kelompok, d), berat,
        f"{_rumus_wm(d)}; L_eff = L + {teks_kait}{tambah} = {_n(L)} + {_n(kait + lewatan)} = {_n(leff)} m; "
        f"W = n × L_eff × W_m = {p.n_utama} × {_n(leff)} × {_n(wm)} = {_n(berat, 2)} kg",
        f"Tulangan utama {p.n_utama} {label_d(d)}", d,
    ))
    # sengkang: sengkang di sambungan dipasang sekali (dihitung pada segmen bawah)
    ds, s, c = p.d_sengkang, p.jarak_sengkang, p.selimut
    bi, hi = max(b - 2 * c, b / 2), max(h - 2 * c, h / 2)
    kait_s = 2 * max(6 * ds / 1000, KAIT_SENGKANG_MIN)
    panjang = 2 * bi + 2 * hi + kait_s
    jumlah = math.floor(L / s + 1e-9) + (0 if sambung_bawah else 1)
    wm = berat_per_m(ds)
    berat = jumlah * panjang * wm * FAKTOR_SISA
    rumus_n = f"L / s{' (tanpa +1: sengkang sambungan dihitung di segmen bawah)' if sambung_bawah else ' + 1'}"
    out.append(ItemBesi(
        kode_pekerjaan(kelompok, ds), berat,
        f"{_rumus_wm(ds)}; n = {rumus_n} = {_n(L)} / {_n(s, 2)}{'' if sambung_bawah else ' + 1'} = {jumlah} buah; "
        f"panjang 1 sengkang = 2(b - 2c) + 2(h - 2c) + kait = 2 × {_n(bi)} + 2 × {_n(hi)} + {_n(kait_s)} "
        f"= {_n(panjang)} m; W = {jumlah} × {_n(panjang)} × {_n(wm)} = {_n(berat, 2)} kg",
        f"Sengkang {label_d(ds)}-{s * 1000:.0f}", ds,
    ))
    return out


def _bidang(kelompok, e, h, p: Penulangan) -> list:
    d, s, c = p.d_utama, p.jarak_utama, p.selimut
    faktor = FAKTOR_LAPIS[p.lapis]
    teks_lapis = {LAPIS_BAWAH: "1 lapis", LAPIS_PENUH: "atas + bawah",
                  LAPIS_TUMPUAN: "bawah + ½ atas di tumpuan"}[p.lapis]
    wm = berat_per_m(d)
    kait = 2 * KAIT_UTAMA * d / 1000
    P, B = e.get("panjang"), e.get("lebar")
    if P and B and P > 0 and B > 0:
        # persegi: hitung batang tiap arah
        nx = math.floor(max(B - 2 * c, 0) / s + 1e-9) + 1
        ny = math.floor(max(P - 2 * c, 0) / s + 1e-9) + 1
        lx, ly = max(P - 2 * c, 0) + kait, max(B - 2 * c, 0) + kait
        panjang = (nx * lx + ny * ly) * faktor
        uraian_l = (
            f"arah L: {nx} × {_n(lx)} m, arah B: {ny} × {_n(ly)} m, × {_n(faktor, 1)} ({teks_lapis}) "
            f"= {_n(panjang)} m"
        )
    else:
        # bentuk tidak reguler: panjang tulangan per m² = 1/s tiap arah
        A = e.get("luas") or 0.0
        if not A and e.get("volume") and h:
            A = e["volume"] / h
        if A <= 0:
            return []
        panjang = 2 * A / s * faktor
        uraian_l = (
            f"2 arah × A / s × {_n(faktor, 1)} ({teks_lapis}) = 2 × {_n(A)} / {_n(s, 2)} × {_n(faktor, 1)} "
            f"= {_n(panjang)} m"
        )
    berat = panjang * wm * FAKTOR_SISA
    return [ItemBesi(
        kode_pekerjaan(kelompok, d), berat,
        f"{_rumus_wm(d)}; panjang total {uraian_l}; W = {_n(panjang)} × {_n(wm)} = {_n(berat, 2)} kg",
        f"Tulangan {label_d(d)}-{s * 1000:.0f} dua arah, {NAMA_LAPIS[p.lapis]}", d,
    )]


def dari_model(e: dict, kode_tetap: str | None = None, batas_kemiringan_dak: float = 5.0,
               kelompok: str | None = None) -> list:
    """Tulangan yang dimodelkan (IfcReinforcingBar, e["besi_model"]): satu ItemBesi per diameter.
    Berat bersih model, sama dengan Rumus 2.33 (sisa potong di koefisien HSPK). Kode pekerjaan mengikuti kelompok elemen
    (polos/ulir), `kelompok` untuk elemen tanpa tipe penulangan yang tetap punya pekerjaan pembesian (mis. stek
    sumuran masif: FONDASI), atau `kode_tetap` untuk elemen tanpa kelompok penulangan (mis. tangga)."""
    data = e.get("besi_model") or {}
    u = ukuran_elemen(e, batas_kemiringan_dak)
    kelompok = u[0] if u else kelompok
    out = []
    for kunci, v in sorted(data.items(), key=lambda x: float(x[0])):
        d = float(kunci)
        berat = v["berat"] * FAKTOR_SISA
        kode = kode_tetap or (kode_pekerjaan(kelompok, d) if kelompok else None)
        if kode is None:
            continue
        out.append(ItemBesi(
            kode, berat,
            f"Tulangan dari model IFC: {v['n']} batang {label_d(d)}, panjang total {_n(v['panjang'], 2)} m; "
            f"W = {_n(v['panjang'], 2)} × {_n(berat_per_m(d))} = {_n(berat, 2)} kg",
            f"Tulangan model {v['n']} btg {label_d(d)}", d,
        ))
    return out


def hitung(e: dict, penulangan: Penulangan | None = None, batas_kemiringan_dak: float = 5.0) -> list:
    """Daftar ItemBesi untuk satu elemen; [] bila dimensinya tidak cukup (pakai rasio)."""
    u = ukuran_elemen(e, batas_kemiringan_dak)
    if u is None:
        return []
    kelompok, b, h, L = u
    if not bertulang(kelompok, b, h):
        return []
    p = penulangan or bawaan(kelompok, b, h)
    if kelompok in LINIER:
        if not (L and L > 0):
            return []
        return _linier(kelompok, b, h, L, p, *_sambungan(e))
    return _bidang(kelompok, e, h, p)


def _sambungan(e: dict) -> tuple:
    """(menyambung ke segmen bawah, menyambung ke segmen atas) untuk kolom yang dimodelkan per segmen
    (pedestal + kolom tiap lantai di satu titik): di sambungan tulangan menerus dengan lewatan, tanpa kait."""
    info = e.get("info_kolom") or {}
    if e.get("kelas") != "COLUMN" or info.get("duplikat") or (info.get("n") or 1) < 2:
        return False, False
    return info.get("urut", 1) > 1, info.get("urut", 1) < info.get("n", 1)
