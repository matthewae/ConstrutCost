"""Garis ukur Model 3D (dimensi3d.py): rantai as kolom, tinggi per lantai, kedalaman fondasi, dan P × L × T elemen."""

import math

import numpy as np
import pytest

from dimensi3d import (GARIS_BANTU, GARIS_UKUR, LABEL_ELEVASI, LABEL_RINGKAS, LABEL_UKUR, SISI, dimensi_bangunan,
                       dimensi_elemen, elevasi, kotak_denah, kunci_sisi, meter)
from model3d import Elemen3D, Model3D


def _kotak(x0, x1, y0, y1, z0, z1, putar=0.0):
    """Titik sudut kotak (koordinat tampilan, Y ke atas), opsional diputar di denah terhadap titik tengahnya."""
    p = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)] + [[x0, y0, z0]], dtype=float)
    if putar:
        c = np.array([(x0 + x1) / 2, (z0 + z1) / 2])
        a = math.radians(putar)
        rot = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        p[:, [0, 2]] = (p[:, [0, 2]] - c) @ rot.T + c
    return p.astype(np.float32)


def _el(nama, ifc, posisi, termasuk=None):
    return Elemen3D(nama, ifc, nama, None, None, posisi, np.zeros_like(posisi), (), termasuk)


def _kolom(nama, x, z, y0=0.0, y1=7.0, b=0.3):
    return _el(nama, "IfcColumn", _kotak(x - b / 2, x + b / 2, y0, y1, z - b / 2, z + b / 2))


def _gedung(fondasi=False):
    """Kolom 30/30 di as X 0, 3, 7 dan as Z 0, 4 (dua lantai, puncak +7,00); kolom praktis 12/12 dan kolom
    kanopi (termasuk) tidak menjadi as."""
    el = [_kolom(f"K{i}{j}", x, z) for i, x in enumerate((0.0, 3.0, 7.0)) for j, z in enumerate((0.0, 4.0))]
    el.append(_kolom("Praktis", 5.0, 0.0, b=0.12))
    k = _kolom("Kanopi", 9.0, 2.0)
    k.termasuk = "kanopi"
    el.append(k)
    if fondasi:
        el.append(_el("Footplate", "IfcFooting", _kotak(-0.5, 0.5, -1.5, -1.2, -0.5, 0.5)))
    lantai = [("00 Fondasi", -1.2), ("01 Lantai 1", 0.0), ("02 Lantai 2", 3.5)]
    return Model3D(elemen=el, lantai=lantai)


def _teks(daftar, jenis=None):
    return [x[3] for x in daftar if jenis is None or x[4] == jenis]


def test_format_meter_dan_elevasi():
    assert meter(4) == "4,00 m" and meter(0.12) == "0,12 m" and meter(12.034) == "12,03 m"
    assert elevasi(0.001) == "±0,00" and elevasi(3.5) == "+3,50" and elevasi(-1.85) == "-1,85"
    assert kunci_sisi(-1, 1) == "-1,1"


def test_rantai_as_kolom_dan_total_per_sisi():
    d = dimensi_bangunan(_gedung())
    r = d["ringkasan"]
    assert r["dasar"] == "as kolom"
    assert r["panjang"] == pytest.approx(7.0) and r["lebar"] == pytest.approx(4.0)
    assert r["tinggi"] == pytest.approx(7.0)
    assert set(d["sisi"]) == {kunci_sisi(sx, sz) for sx, sz in SISI}
    s = d["sisi"]["1,1"]
    # total 7,00 didahulukan (prioritas label), lalu segmen 3,00 + 4,00 di sisi X dan 4,00 di sisi Z (dua as, tanpa
    # total)
    assert _teks(s["label"]) == ["7,00 m", "3,00 m", "4,00 m", "4,00 m"]
    ukur = [g for g in s["garis"] if g[6] == GARIS_UKUR]
    assert len(ukur) == 4 and all(len(g) == 7 for g in ukur)
    # rantai X berada 1,0 m di luar sisi Z+ (tepi kolom 4,15), total 1,8 m
    z_rantai = sorted({round(g[2], 3) for g in ukur if g[2] == g[5] and g[0] != g[3]})
    assert z_rantai == [pytest.approx(5.15), pytest.approx(5.95)]
    # sisi kamera X-/Z-: rantai di luar tepi bawah
    s2 = d["sisi"]["-1,-1"]
    assert min(g[2] for g in s2["garis"]) < -0.15 - 1.0


def test_garis_bantu_membawa_arah_garis_ukurnya():
    for g in dimensi_bangunan(_gedung())["sisi"]["1,-1"]["garis"]:
        if g[6] != GARIS_BANTU:
            continue
        arah = np.array(g[7:10])
        garis = np.array(g[3:6]) - np.array(g[0:3])
        assert np.linalg.norm(arah) == pytest.approx(1.0)
        assert abs(arah @ garis) < 1e-9  # garis bantu tegak lurus garis ukur yang ditunjuknya


def test_rantai_tinggi_per_lantai_dan_kedalaman_fondasi():
    d = dimensi_bangunan(_gedung(fondasi=True))
    assert set(d["tinggi"]) == set(d["sisi"])
    t = d["tinggi"]["-1,1"]
    assert _teks(t["label"], LABEL_UKUR) == ["7,00 m", "1,50 m", "3,50 m", "3,50 m"]
    assert _teks(t["label"], LABEL_ELEVASI) == ["-1,50", "±0,00", "+3,50", "+7,00"]
    x, y, z = t["dasar"]
    assert y == pytest.approx(0.0)
    assert x < -0.5 and z > 4.15  # sudut X-/Z+, digeser keluar menyerong
    vertikal = [g for g in t["garis"] if g[0] == g[3] and g[2] == g[5]]
    assert len(vertikal) == len(t["garis"]) == 4  # 3 segmen + total


def test_tanpa_kolom_memakai_batas_luar_model():
    pelat = _el("Pelat", "IfcSlab", _kotak(0, 5, 0, 0.12, 0, 8))
    d = dimensi_bangunan(Model3D(elemen=[pelat], lantai=[("Lantai 1", 0.0)]))
    r = d["ringkasan"]
    assert r["dasar"] == "batas luar model"
    assert (r["panjang"], r["lebar"]) == (pytest.approx(5.0), pytest.approx(8.0))
    assert _teks(d["sisi"]["1,1"]["label"]) == ["5,00 m", "8,00 m"]
    assert dimensi_bangunan(Model3D()) == {"sisi": {}, "tinggi": {}, "ringkasan": None}


def test_kotak_denah_dan_ukuran_dinding_miring():
    p = _kotak(0, 4, 0, 3, 0, 0.15, putar=30)
    _c, u, _v, lu, lv = kotak_denah(p[:, [0, 2]])
    assert (lu, lv) == (pytest.approx(4.0, abs=1e-3), pytest.approx(0.15, abs=1e-3))
    assert abs(u @ np.array([math.cos(math.radians(30)), math.sin(math.radians(30))])) == pytest.approx(1.0, abs=1e-3)
    d = dimensi_elemen(p)
    assert d["teks"] == "P × L × T = 4,00 × 0,15 × 3,00 m"
    for s in d["sisi"].values():
        assert s["label"][0][4] == LABEL_RINGKAS  # ringkasan elemen terpilih: prioritas tertinggi
        assert _teks(s["label"], LABEL_UKUR) == ["4,00 m", "0,15 m", "3,00 m"]
        for g in s["garis"]:
            if g[6] == GARIS_BANTU:
                assert abs(np.array(g[7:10]) @ (np.array(g[3:6]) - np.array(g[0:3]))) < 1e-6
    assert dimensi_elemen(np.zeros((0, 3))) == {"sisi": {}, "ukuran": None, "teks": ""}


def test_ukuran_pelat_sejajar_sumbu():
    d = dimensi_elemen(_kotak(0, 2.75, 3.5, 3.62, 0, 2.75))
    assert d["teks"] == "P × L × T = 2,75 × 2,75 × 0,12 m"
