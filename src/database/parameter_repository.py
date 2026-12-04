"""
KF-7: parameter aturan (asumsi teknis rule engine) disimpan per proyek.

Setiap proyek memakai PARAMETER_DEFAULT (rules/parameter.py) kecuali nilai yang diubah pengguna,
yang disimpan sebagai JSON di kolom proyek.parameter. Dengan begitu file proyek dan estimasi ulang
selalu memakai asumsi yang sama (KNF-3 konsistensi hasil).
"""

import json
from dataclasses import fields, replace

from aktivitas import catat
from database.estimasi_repository import _connect
from rules.parameter import (
    JENIS_FONDASI_KOLOM,
    JENIS_MENERUS,
    LANTAI_DASAR_OTOMATIS,
    PARAMETER_DEFAULT,
    ParameterEstimasi,
)

# (kunci, label, satuan, minimum, maksimum, desimal) per kelompok, untuk dialog Parameter Aturan
PARAMETER_EDIT = {
    "Jenis fondasi kolom (pilihan, tanpa mengubah model)": [
        ("fondasi_kolom_jenis", "Fondasi kolom dihitung sebagai", "", 0, 2, 0),
        ("footplate_lebar", "Footplate: lebar (0 = otomatis)", "m", 0.0, 3.0, 2),
        ("footplate_tebal", "Footplate: tebal (0 = otomatis)", "m", 0.0, 0.6, 2),
        ("cakar_tebal_pelat", "Cakar ayam: tebal pelat", "m", 0.10, 0.30, 2),
        ("cakar_diameter_pipa", "Cakar ayam: diameter luar pipa", "m", 0.40, 1.50, 2),
        ("cakar_tebal_pipa", "Cakar ayam: tebal dinding pipa", "m", 0.06, 0.15, 2),
        ("cakar_panjang_pipa", "Cakar ayam: panjang pipa", "m", 1.0, 3.5, 2),
        ("cakar_jarak_pipa", "Cakar ayam: jarak antarpipa maksimum", "m", 1.5, 4.0, 2),
        ("cakar_pakai_sloof", "Cakar ayam: sloof tetap dihitung", "", 0, 2, 0),
    ],
    "Fondasi batu kali (turunan dinding lantai dasar)": [
        ("batu_kali_lebar_atas", "Lebar atas", "m", 0.15, 1.5, 2),
        ("batu_kali_lebar_bawah", "Lebar bawah", "m", 0.2, 2.0, 2),
        ("batu_kali_tinggi", "Tinggi", "m", 0.3, 2.0, 2),
    ],
    "Sloof turunan (bila sloof tidak dimodelkan)": [
        ("sloof_lebar", "Lebar sloof (0 = otomatis)", "m", 0.0, 0.6, 2),
        ("sloof_tinggi", "Tinggi sloof (0 = otomatis)", "m", 0.0, 0.8, 2),
    ],
    "Fondasi menerus dari model (STRIP_FOOTING)": [
        ("fondasi_menerus_jenis", "Dihitung sebagai", "", 0, 2, 0),
    ],
    "Fondasi sumuran (turunan kolom struktur lantai dasar)": [
        ("sumuran_diameter", "Diameter sumuran", "m", 0.4, 2.0, 2),
        ("sumuran_kedalaman", "Kedalaman sumuran", "m", 0.5, 6.0, 2),
        ("sumuran_jumlah_tiang", "Jumlah sumuran per kolom", "buah", 1, 4, 0),
        ("poer_panjang", "Panjang poer", "m", 0.4, 3.0, 2),
        ("poer_lebar", "Lebar poer", "m", 0.4, 3.0, 2),
        ("poer_tebal", "Tebal poer", "m", 0.15, 1.0, 2),
    ],
    "Pekerjaan tanah": [
        ("ruang_kerja_galian", "Ruang kerja galian footplate / poer tiap sisi", "m", 0.0, 1.0, 2),
        ("ruang_kerja_galian_menerus", "Ruang kerja galian fondasi batu kali tiap sisi", "m", 0.0, 0.5, 2),
        ("kemiringan_galian", "Kemiringan talud galian (horizontal per 1 m dalam)", "m/m", 0.0, 1.5, 2),
        ("tebal_pasir_fondasi", "Pasir bawah fondasi", "m", 0.0, 0.3, 2),
        ("tebal_pasir_sloof", "Pasir bawah sloof", "m", 0.0, 0.3, 2),
        ("tebal_pasir_lantai", "Pasir bawah lantai", "m", 0.0, 0.3, 2),
        ("tebal_lantai_kerja", "Lantai kerja / rabat", "m", 0.0, 0.2, 2),
        ("kedalaman_fondasi_telapak", "Kedalaman dasar footplate / fondasi beton", "m", 0.5, 4.0, 2),
    ],
    "Lantai dasar (dasar fondasi turunan, sloof, persiapan, urugan lantai)": [
        ("elevasi_lantai_dasar", "Lantai dasar", "m", LANTAI_DASAR_OTOMATIS, 999.0, 3),
    ],
    "Pekerjaan persiapan": [
        ("jarak_bowplank", "Jarak bowplank dari as dinding luar", "m", 0.5, 3.0, 2),
    ],
    "Pembesian bila penampang tidak diketahui": [
        ("rasio_besi_kolom", "Rasio besi kolom", "kg/m³", 50, 400, 0),
        ("rasio_besi_balok", "Rasio besi balok", "kg/m³", 50, 400, 0),
        ("rasio_besi_sloof", "Rasio besi sloof", "kg/m³", 50, 400, 0),
        ("rasio_besi_pelat", "Rasio besi pelat", "kg/m³", 30, 300, 0),
        ("rasio_besi_fondasi", "Rasio besi fondasi", "kg/m³", 30, 300, 0),
        ("rasio_besi_tangga", "Rasio besi tangga beton", "kg/m³", 30, 300, 0),
    ],
    "Dinding, atap, dan pintu": [
        ("jumlah_sisi_plester", "Sisi plester & acian", "sisi", 1, 2, 0),
        ("jumlah_sisi_cat", "Sisi cat", "sisi", 1, 2, 0),
        ("cat_plafon", "Plafon dicat", "", 0, 1, 0),
        ("material_dari_model", "Bahan dinding & lantai dari nama model", "", 0, 1, 0),
        ("batas_kemiringan_dak", "Batas kemiringan dak datar", "°", 0, 15, 1),
        ("jumlah_engsel_pintu", "Engsel per daun pintu", "buah", 2, 4, 0),
        ("bekisting_balok_monolit", "Bekisting balok dikurangi tebal pelat", "", 0, 1, 0),
    ],
}
# Parameter berupa pilihan: nilai -> label (ditampilkan sebagai daftar pilihan di dialog)
PILIHAN = {
    "fondasi_menerus_jenis": JENIS_MENERUS,
    "fondasi_kolom_jenis": JENIS_FONDASI_KOLOM,
    "cakar_pakai_sloof": {2: "Otomatis (ya bila bangunan ≥ 2 lantai)", 1: "Ya",
                          0: "Tidak (pelat cakar ayam menggantikan sloof)"},
    "bekisting_balok_monolit": {1: "Ya (b + 2(h − t))", 0: "Tidak (b + 2h)"},
    "cat_plafon": {1: "Ya (gypsum, GRC, kayu lapis)", 0: "Tidak (spandrel, akustik, lambrisering)"},
    "material_dari_model": {1: "Ya (mis. \"Bata ½ Batu\" → bata merah, \"Carport\" → keramik unpolished)",
                            0: "Tidak (semua elemen memakai Pilihan Material proyek)"},
}
_SPEK = {k: (label, sat, lo, hi, d) for grup in PARAMETER_EDIT.values() for k, label, sat, lo, hi, d in grup}
_TIPE = {f.name: f.type for f in fields(ParameterEstimasi)}


class ParameterTidakValid(ValueError):
    """Nilai parameter ditolak. Pesannya siap ditampilkan ke pengguna."""


def _ke_param(perubahan: dict) -> ParameterEstimasi:
    bersih = {k: v for k, v in perubahan.items() if k in _SPEK}
    return replace(PARAMETER_DEFAULT, **bersih)


def parameter_dari_json(teks: str | None) -> ParameterEstimasi:
    try:
        return _ke_param(json.loads(teks or "{}"))
    except (ValueError, TypeError):
        return PARAMETER_DEFAULT


def muat_parameter(proyek_id: int) -> ParameterEstimasi:
    conn = _connect()
    try:
        row = conn.execute("SELECT parameter FROM proyek WHERE id = ?", (proyek_id,)).fetchone()
    finally:
        conn.close()
    return parameter_dari_json(row["parameter"] if row else None)


def perubahan_parameter(proyek_id: int) -> dict:
    """Parameter proyek yang berbeda dari bawaan."""
    p = muat_parameter(proyek_id)
    return {k: getattr(p, k) for k in _SPEK if getattr(p, k) != getattr(PARAMETER_DEFAULT, k)}


def validasi_parameter(nilai: dict) -> dict:
    hasil = {}
    for k, v in nilai.items():
        if k not in _SPEK:
            raise ParameterTidakValid(f"Parameter '{k}' tidak dikenal.")
        label, sat, lo, hi, d = _SPEK[k]
        try:
            v = float(v)
        except (TypeError, ValueError):
            raise ParameterTidakValid(f"{label} harus berupa angka.") from None
        if k in PILIHAN:
            if int(round(v)) not in PILIHAN[k]:
                raise ParameterTidakValid(f"Pilihan '{label}' tidak dikenal.")
        elif k == "elevasi_lantai_dasar":
            if v != LANTAI_DASAR_OTOMATIS and not -50.0 <= v <= 300.0:
                raise ParameterTidakValid("Elevasi lantai dasar harus −50 sampai 300 m, atau otomatis.")
        elif not lo <= v <= hi:
            raise ParameterTidakValid(f"{label} harus {lo:g} sampai {hi:g} {sat}.")
        hasil[k] = int(round(v)) if _TIPE[k] in (int, "int") else v
    p = _ke_param(hasil)
    if p.batu_kali_lebar_atas > p.batu_kali_lebar_bawah:
        raise ParameterTidakValid("Lebar atas batu kali tidak boleh lebih besar dari lebar bawah.")
    for k, nama in (("sloof_lebar", "Lebar sloof"), ("sloof_tinggi", "Tinggi sloof")):
        if 0 < getattr(p, k) < 0.10:
            raise ParameterTidakValid(f"{nama} harus 0 (otomatis) atau minimal 0,10 m.")
    if 0 < p.footplate_lebar < 0.50:
        raise ParameterTidakValid("Lebar footplate harus 0 (otomatis) atau minimal 0,50 m.")
    if 0 < p.footplate_tebal < 0.20:
        raise ParameterTidakValid("Tebal footplate harus 0 (otomatis) atau minimal 0,20 m.")
    if p.cakar_diameter_pipa - 2 * p.cakar_tebal_pipa < 0.20 - 1e-9:
        raise ParameterTidakValid("Diameter dalam pipa cakar ayam (D − 2 × tebal) minimal 0,20 m.")
    return hasil


def teks_nilai(k: str, v) -> str:
    """Nilai parameter untuk ditampilkan/dicatat: label pilihan, 'otomatis', atau angka + satuan."""
    if k in PILIHAN:
        return PILIHAN[k].get(int(round(v)), str(v))
    if k == "elevasi_lantai_dasar":
        return "otomatis" if v == LANTAI_DASAR_OTOMATIS else f"level elevasi {v:+.3f} m"
    label, sat, lo, hi, d = _SPEK[k]
    if v == 0 and "otomatis" in label:
        return "otomatis"
    return f"{v:g} {sat}".strip()


def daftar_level(proyek_id: int) -> list:
    """[(elevasi, nama level)] dari elemen tersimpan, urut naik, untuk pilihan lantai dasar."""
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT lantai, elevasi_lantai FROM elemen_proyek WHERE proyek_id = ? AND elevasi_lantai IS NOT NULL "
            "GROUP BY ROUND(elevasi_lantai, 3) ORDER BY elevasi_lantai", (proyek_id,)).fetchall()
    finally:
        conn.close()
    return [(round(r["elevasi_lantai"], 3), r["lantai"] or "(tanpa nama)") for r in rows]


def simpan_parameter(proyek_id: int, nilai: dict) -> None:
    """Simpan parameter proyek; hanya nilai yang berbeda dari bawaan yang disimpan."""
    bersih = validasi_parameter(nilai)
    beda = {k: v for k, v in bersih.items() if v != getattr(PARAMETER_DEFAULT, k)}
    conn = _connect()
    try:
        conn.execute(
            "UPDATE proyek SET parameter = ?, tanggal_diubah = CURRENT_TIMESTAMP WHERE id = ?",
            (json.dumps(beda) if beda else None, proyek_id),
        )
        conn.commit()
        teks = ", ".join(f"{_SPEK[k][0].lower()} {teks_nilai(k, v)}" for k, v in beda.items()) or "semua nilai bawaan"
        catat("parameter", f"Parameter aturan disimpan: {teks}", proyek_id)
    finally:
        conn.close()
