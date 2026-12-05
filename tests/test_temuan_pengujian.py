"""Perbaikan temuan pengujian black box BAB IV: tulangan sumuran model (KF-3), total dibulatkan di Daftar Proyek
(KF-11), berkas IFC rusak di tengah (KF-14), dimensi dikembalikan ke nilai model (KF-19), perabot ber-mesh padat
(KNF-1), urugan kembali dengan lantai kerja model, urutan katalog "keran", kolom Bobot PDF, status harga khusus, dan
satuan semen pada analisa aspal."""

import os

import pytest
from conftest import AC20, DUPLEX, STRUKTURAL

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


# ---------------------------------------------------------------- KF-3: stek / tulangan sumuran yang dimodelkan
def test_tulangan_sumuran_model_masuk_pembesian_fondasi():
    from rules.definitions import _besi_model_saja
    from rules.parameter import PARAMETER_DEFAULT

    e = {"kelas": "FOOTING", "predefined_type": "CAISSON_FOUNDATION", "volume": 1.26, "tebal": 2.5,
         "nama": "Sumuran SM-1 D0.80 H2.50", "besi_model": {"16": {"n": 6, "panjang": 15.0, "berat": 23.67},
                                                              "8": {"n": 10, "panjang": 25.0, "berat": 9.87}}}
    items = _besi_model_saja(e, PARAMETER_DEFAULT)
    kode = {round(i.diameter): i.kode for i in items}
    assert kode == {8: "BSI.FONDASI.P", 16: "BSI.FONDASI.U"}
    assert sum(i.berat for i in items) == pytest.approx(23.67 + 9.87)  # Q1: berat bersih


# ---------------------------------------------------------------- KF-14: berkas rusak di tengah
def _salin_rusak(tmp_path, cara):
    teks = DUPLEX.read_bytes()
    if cara == "tengah":
        baris = teks.split(b"\n")
        i = next(n for n, x in enumerate(baris) if x.startswith(b"DATA;"))
        t = (i + len(baris)) // 2
        baris[t] = baris[t][:20] + b" ((( RUSAK"
        isi = b"\n".join(baris)
    else:  # dipotong 60% lalu diberi penutup END-ISO-10303-21;
        isi = teks[: int(len(teks) * 0.6)]
        isi = isi[: isi.rfind(b"\n") + 1] + b"ENDSEC;\nEND-ISO-10303-21;\n"
    p = tmp_path / f"duplex_{cara}.ifc"
    p.write_bytes(isi)
    return p


@pytest.mark.parametrize("cara,pesan", [("tengah", "Isi file rusak"), ("potong", "tidak lengkap|IfcProject")])
def test_berkas_rusak_di_tengah_ditolak(tmp_path, cara, pesan):
    from ifc_reader import FileIFCTidakValid, buka_dan_validasi

    with pytest.raises(FileIFCTidakValid, match=pesan):
        buka_dan_validasi(str(_salin_rusak(tmp_path, cara)))


def test_nama_berisi_tanda_pagar_bukan_rujukan_rusak(tmp_path):
    from ifc_reader import buka_dan_validasi

    p = tmp_path / "pagar.ifc"
    p.write_bytes(AC20.read_bytes().replace(b"'Wand-Ext-ERDG-1'", b"'Dinding #999999 sisi luar'", 1))
    assert buka_dan_validasi(str(p)).total_elemen > 0


def test_ukuran_berkas_format_indonesia(ekstrak_cache):
    info, _el, _w = ekstrak_cache(DUPLEX)
    assert info.ukuran_teks.endswith(" MB") and "," in info.ukuran_teks and "." not in info.ukuran_teks


# ---------------------------------------------------------------- KF-11 / KF-19
def test_dimensi_kembali_ke_nilai_model_memulihkan_tulangan_model(db_sementara):
    import json

    from database.estimasi_repository import (
        _connect,
        get_hasil_estimasi_by_proyek,
        get_total_rab,
    )
    from database.proyek_repository import create_proyek, get_proyek
    from estimasi_service import hitung_ulang_elemen, jalankan_estimasi

    pid = create_proyek("Struktural", str(STRUKTURAL))
    jalankan_estimasi(pid)
    conn = _connect()
    kolom = conn.execute(
        "SELECT e.id, e.lebar, e.tebal FROM elemen_proyek e JOIN hasil_estimasi h ON h.elemen_id = e.id "
        "JOIN pekerjaan p ON p.id = h.pekerjaan_id WHERE e.proyek_id = ? AND e.kelas = 'COLUMN' AND e.lebar > 0 "
        "AND e.tebal > 0 AND p.kode_ahsp LIKE 'BTN.KOLOM%' ORDER BY e.id LIMIT 1", (pid,)).fetchone()
    # tulangan model buatan agar pemulihannya dapat diperiksa
    besi = {"16": {"n": 4, "panjang": 12.0, "berat": 18.94}}
    conn.execute("UPDATE elemen_proyek SET besi_model = ? WHERE id = ?", (json.dumps(besi), kolom["id"]))
    conn.commit()
    conn.close()
    from estimasi_service import hitung_ulang_dari_elemen

    hitung_ulang_dari_elemen(pid)
    awal = get_total_rab(pid)
    assert get_proyek(pid)["total_rab"] % 1000 == 0  # KF-11: Daftar Proyek memakai total dibulatkan

    r = hitung_ulang_elemen(kolom["id"], {"lebar": kolom["lebar"] + 0.1})
    assert not r["kembali_ke_model"] and get_total_rab(pid) != pytest.approx(awal)
    beton = next(x for x in get_hasil_estimasi_by_proyek(pid)
                 if x["elemen_id"] == kolom["id"] and x["kode_ahsp"].startswith("BTN"))
    assert "volume hasil ubah dimensi" in (beton["rumus"] or "")

    r = hitung_ulang_elemen(kolom["id"], {"lebar": kolom["lebar"]})
    assert r["kembali_ke_model"]
    assert get_total_rab(pid) == pytest.approx(awal, abs=1e-6)
    conn = _connect()
    row = conn.execute("SELECT besi_model, dimensi_manual, dimensi_asli FROM elemen_proyek WHERE id = ?",
                       (kolom["id"],)).fetchone()
    conn.close()
    assert json.loads(row["besi_model"]) == besi and row["dimensi_manual"] == 0 and row["dimensi_asli"] is None


# ---------------------------------------------------------------- KNF-1: perabot tanpa padanan HSPK tanpa geometri
def test_perabot_dibaca_tanpa_geometri_dan_dihitung_saat_jenis_dikoreksi(db_sementara):
    from database.estimasi_repository import _connect, get_hasil_estimasi_by_proyek
    from database.proyek_repository import create_proyek
    from estimasi_service import _baris_ke_elemen, jalankan_estimasi, ubah_jenis_elemen

    pid = create_proyek("Duplex", str(DUPLEX))
    jalankan_estimasi(pid)
    conn = _connect()
    perabot = [e for e in (_baris_ke_elemen(r) for r in conn.execute(
        "SELECT * FROM elemen_proyek WHERE proyek_id = ? AND ifc_type = 'IfcFurnishingElement'", (pid,)))
        if (e["info_lain"] or {}).get("jenis") == "lain"]
    conn.close()
    assert perabot and all((e["info_lain"] or {}).get("tanpa_geometri") for e in perabot)
    # luas/volume tidak dihitung dari geometri (hanya dari quantity set bila ada)
    assert any(not e.get("luas") and not e.get("volume") for e in perabot)
    perabot.sort(key=lambda e: bool(e.get("luas")))  # perabot tanpa luas lebih dahulu
    baris = [r for r in get_hasil_estimasi_by_proyek(pid) if r["elemen_id"] == perabot[0]["id"]]
    assert len(baris) == 1 and baris[0]["volume_pekerjaan"] == 1.0  # tetap 1 buah, harga diisi pengguna

    ubah_jenis_elemen(pid, {perabot[0]["id"]: "cladding_panel"})
    conn = _connect()
    e = _baris_ke_elemen(conn.execute("SELECT * FROM elemen_proyek WHERE id = ?", (perabot[0]["id"],)).fetchone())
    conn.close()
    assert e["luas"] and e["luas"] > 0 and not e["info_lain"].get("tanpa_geometri")
    baris = [r for r in get_hasil_estimasi_by_proyek(pid) if r["elemen_id"] == e["id"]]
    assert any(r["kode_ahsp"].startswith("CLD.PANEL") and r["volume_pekerjaan"] == pytest.approx(e["luas"])
               for r in baris)


# ---------------------------------------------------------------- urugan kembali footplate dengan lantai kerja model
def test_urugan_kembali_footplate_memakai_lantai_kerja_model():
    from rules import tanah
    from rules.parameter import PARAMETER_DEFAULT as p

    tanpa = {i.kode: i.nilai for i in tanah.footplate(1.0, 1.0, 0.3, 0.3, p)}
    dengan = {i.kode: i.nilai for i in tanah.footplate(1.0, 1.0, 0.3, 0.3, p, v_lk_model=0.0605)}
    galian = next(v for k, v in tanpa.items() if k.startswith("TNH.GALIAN"))
    kode_urug = next(k for k in tanpa if "URUG" in k)
    assert tanpa[kode_urug] == pytest.approx(galian - 0.3 - 0.05)
    assert dengan[kode_urug] == pytest.approx(galian - 0.3 - 0.0605)


# ---------------------------------------------------------------- katalog, ekspor, harga
def test_katalog_keran_mendahulukan_kran():
    from database.katalog import cari_katalog, daftar_katalog

    hasil = cari_katalog(daftar_katalog(), "keran")
    assert hasil[0]["kode"] == "3.18.6.2.1"


def test_pdf_tanpa_bobot_dan_status_harga_khusus(db_sementara, tmp_path):
    from openpyxl import load_workbook
    from pypdf import PdfReader

    from database.estimasi_repository import ubah_harga_baris
    from database.proyek_repository import create_proyek
    from estimasi_service import jalankan_estimasi
    from export_service import OpsiExport, ambil_data_export, export_excel, export_pdf

    pid = create_proyek("AC20", str(AC20))
    jalankan_estimasi(pid)
    data = ambil_data_export(pid)
    pdf = export_pdf(tmp_path / "rab.pdf", data, {"nama_proyek": "AC20"},
                     OpsiExport(kolom=("no", "harga"), rinci=False, besi=False, detail=False, per_lantai=False,
                                bahan=False))
    teks = " ".join(p.extract_text() for p in PdfReader(pdf).pages)
    assert "REKAPITULASI" in teks and "Bobot" not in teks

    baris = next(r for r in data["baris"] if r["kode_ahsp"].startswith("DND"))
    ubah_harga_baris([baris["hasil_id"]], 123_456.0)
    wb = load_workbook(export_excel(tmp_path / "rab.xlsx", ambil_data_export(pid), {"nama_proyek": "AC20"},
                                    OpsiExport()))
    nilai = {c.value for c in wb["Detail_Elemen"].iter_rows() for c in c}
    assert "Harga khusus" in nilai


def test_satuan_semen_analisa_aspal_dikoreksi():
    from database.hspk_bandung_2027 import AHSP

    for kode in ("7.3.1", "7.3.2"):
        semen = [k for k in AHSP[kode][3] if k[1] == "Semen Portland (PC)"]
        assert semen and all(k[2] == "kg" for k in semen)


def test_kotak_harga_menolak_tanda_minus():
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    from gui.harga_page import _spin_harga

    s = _spin_harga()
    s.setValue(2125)
    s.show()
    s.selectAll()
    QTest.keyClicks(s, "-5000")
    assert s.value() == 5000 and "-" not in s.text()
    s.deleteLater()
    app.processEvents()
