"""Koreksi harga HSPK hasil tinjauan kewajaran (+10% / +15%, upah tanpa eskalasi) dan harga baja per diameter."""

import sqlite3
from statistics import median

import pytest

from database.harga_besi import PER_KG, harga_kelas, harga_pasar, jenis_diameter, kode_diameter
from database.hspk_bandung_2027 import AHSP, HSD
from database.koreksi_hspk import (
    BESI_DIAMETER,
    DIKOREKSI,
    SUMBER_BESI,
    SUMBER_KOREKSI,
    faktor_eskalasi,
)


def _hsd(nama: str, satuan: str) -> float:
    return next(h for _t, n, s, h in HSD if n == nama and s == satuan)


def test_aturan_eskalasi():
    # contoh pengguna: Pipa Baja dia. 400 mm, HSPK Rp7.833.317 = 3,40x rekomendasi Rp2.302.933 -> +15%
    assert faktor_eskalasi("bahan", 7_833_317, 2_302_933) == pytest.approx(1.15)
    assert _hsd("Pipa Baja dia. 400 mm", "m'") == 2_648_373
    assert faktor_eskalasi("bahan", 2.19, 1.0) == pytest.approx(1.10)  # di bawah ambang 2,2x
    assert faktor_eskalasi("bahan", 2.2, 1.0) == pytest.approx(1.15)
    assert faktor_eskalasi("bahan", 0, 100.0) == pytest.approx(1.10)  # harga nol di HSPK
    assert faktor_eskalasi("upah", 10.0, 1.0) == pytest.approx(1.0)  # upah: dasar UMK 2027 sudah dipakai


def test_harga_tidak_wajar_dikoreksi_di_hsd_dan_analisa():
    assert _hsd("Air", "liter") == 103  # Rp1.854/liter = salah satuan; rekomendasi Rp90 x 1,15
    assert _hsd("Kenek", "OH") == pytest.approx(206_513.24)  # upah di bawah UMK dinaikkan, tanpa eskalasi
    assert _hsd("Mortar siap pakai", "kg") == round(4_116 * 1.15)  # Rp42.800/kg (harga per zak) -> per kg
    # komponen analisa ikut terkoreksi, sehingga harga satuan pekerjaan sama dengan daftar harga dasar
    air = {h for kode in AHSP for t, n, s, k, h in AHSP[kode][3] if n == "Air" and s == "liter"}
    assert air == {103}
    assert (("bahan", "air", "liter")) in DIKOREKSI


def test_harga_besi_per_diameter():
    d13 = PER_KG[("U", 13)]
    assert harga_pasar("U", 13)[0] == pytest.approx(median(d13))
    # D12 tidak tercantum: interpolasi linear D10-D13
    d10, d13m = median(PER_KG[("U", 10)]), median(d13)
    assert harga_pasar("U", 12)[0] == pytest.approx(d10 + (d13m - d10) * 2 / 3)
    # BjTS D >= 12 menggantikan BjTS > 12 mm HSPK Rp36.725/kg (>= 2,2x harga pasar) -> +15%; BjTP Ø < 12 -> +10%
    assert BESI_DIAMETER[("U", 13)]["harga"] == round(median(d13) * 1.15)
    assert BESI_DIAMETER[("P", 8)]["harga"] == round(median(PER_KG[("P", 8)]) * 1.10)
    assert BESI_DIAMETER[("U", 13)]["nama"] == "Baja Tulangan Sirip (BjTS) D13"
    assert BESI_DIAMETER[("P", 8)]["nama"] == "Baja Tulangan Polos (BjTP) Ø8"
    assert set(BESI_DIAMETER) >= {("P", 6), ("P", 8), ("P", 10), ("U", 12), ("U", 13), ("U", 16), ("U", 19),
                                  ("U", 22), ("U", 25)}
    # harga kelas HSPK mengikuti daftar yang sama
    assert _hsd("Baja Tulangan Sirip (BjTS) diameter >12 mm", "kg") == round(harga_kelas("U", False) * 1.15)
    assert _hsd("Baja Tulangan Polos (BjTP) diameter < 12 mm", "kg") == round(harga_kelas("P", True) * 1.10)


@pytest.mark.parametrize("kode, d, hasil", [
    ("BSI.KOLOM.U", 13, "BSI.KOLOM.U13"),
    ("BSI.KOLOM.U", 13.0, "BSI.KOLOM.U13"),
    ("BSI.PELAT.P", 8, "BSI.PELAT.P8"),
    ("BSI.KOLOM.U", 14, None),     # tidak ada harga D14 ulir: pekerjaan kelas
    ("BSI.KOLOM.U", 12.7, None),   # diameter tidak bulat (model IFC)
    ("BSI.KOLOM.P", 13, None),     # jenis tidak cocok
    ("BSI.KOLOM", 13, None),       # pembesian asumsi rasio
    ("BTN.KOLOM", 13, None),
    ("BSI.KOLOM.U", None, None),
])
def test_kode_diameter(kode, d, hasil):
    assert kode_diameter(kode, d) == hasil


def test_jenis_diameter():
    assert jenis_diameter(10) == ("P", 10) and jenis_diameter(12) == ("U", 12) and jenis_diameter(32) == ("U", 32)
    assert jenis_diameter(0) is None and jenis_diameter(14) is None


def test_seed_sumber_daya_koreksi_dan_besi(db_sementara):
    from database.seed_data import PEMETAAN, SUMBER_HSPK, seed_pekerjaan

    seed_pekerjaan()
    conn = sqlite3.connect(db_sementara)
    conn.row_factory = sqlite3.Row
    sd = {(r["nama"], r["satuan"]): r for r in conn.execute("SELECT * FROM sumber_daya")}
    assert sd[("Air", "liter")]["sumber"] == SUMBER_KOREKSI and sd[("Air", "liter")]["harga_bawaan"] == 103
    assert sd[("Baja Tulangan Sirip (BjTS) D13", "kg")]["sumber"] == SUMBER_BESI
    assert sd[("Pekerja", "OH")]["sumber"] == SUMBER_HSPK  # harga wajar: tetap harga HSPK
    pid = conn.execute("SELECT id, nama_pekerjaan FROM pekerjaan WHERE kode_ahsp = 'BSI.KOLOM.U13'").fetchone()
    assert pid["nama_pekerjaan"] == "Pembesian Kolom Besi Ulir (BjTS) D13"
    baja = conn.execute("SELECT nama_komponen, koefisien, harga_satuan FROM komponen_harga WHERE pekerjaan_id = ? "
                        "AND nama_komponen LIKE 'Baja%'", (pid["id"],)).fetchall()
    assert [(b[0], b[1], b[2]) for b in baja] == [("Baja Tulangan Sirip (BjTS) D13", 1.05,
                                                   BESI_DIAMETER[("U", 13)]["harga"])]
    # setiap grup pembesian rinci punya pekerjaan per diameter untuk semua diameter berharga
    for grup in ("KOLOM", "BALOK", "SLOOF", "PELAT", "DAK", "FONDASI", "CAKAR"):
        for jenis, d in BESI_DIAMETER:
            assert f"BSI.{grup}.{jenis}{d}" in PEMETAAN
    conn.close()
