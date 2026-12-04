"""K4: pemeriksaan kewajaran harga. Harga janggal hanya ditandai; data harga tidak pernah diubah."""

import re

import pytest


def _sd(i, nama, satuan, harga, tipe="bahan", dipakai=1):
    return {"id": i, "tipe": tipe, "nama": nama, "satuan": satuan, "harga": harga, "harga_bawaan": harga,
            "jumlah_pekerjaan": dipakai}


def _pk(i, kode, nama, satuan, harga):
    return {"id": i, "kode_ahsp": kode, "nama_pekerjaan": nama, "kategori": "Uji", "satuan": satuan,
            "harga_satuan": harga}


def test_rentang_satuan_dan_konsistensi_antarharga():
    from database.kewajaran_harga import periksa_harga

    sd = [
        _sd(1, "Air", "liter", 1_854),                       # salah satuan: harga per m³?
        _sd(2, "Air", "m3", 150_000),                        # wajar
        _sd(3, "Semen Portland (PC)", "kg", 2_125),          # wajar
        _sd(4, "Mortar siap pakai", "kg", 42_800),
        _sd(5, "Fire Stop Mortar", "kg", 117_000),           # bahan khusus: tidak diperiksa rentang mortar
        _sd(6, "Baja Tulangan Polos (BjTP) diameter < 12 mm", "kg", 16_000),
        _sd(7, "Baja Tulangan Sirip (BjTS) diameter < 12 mm", "kg", 23_500),
        _sd(8, "Baja Tulangan Polos (BjTP) diameter >12 mm", "kg", 16_500),
        _sd(9, "Baja Tulangan Sirip (BjTS) diameter >12 mm", "kg", 17_000),  # wajar
        _sd(10, "Cat dasar (cat tembok interior)", "kg", 120_000),
        _sd(11, "Cat penutup (cat tembok interior)", "kg", 80_000),
        _sd(12, "Adukan beton K-100 ready mix", "m3", 1_110_000),
        _sd(13, "Adukan beton K-125 ready mix", "m3", 949_000),
        _sd(14, "Paku 12 cm", "kg", 1_200),                  # terlalu murah: harga per buah?
        _sd(15, "Pekerja", "OH", 206_000, tipe="upah"),      # wajar
        _sd(16, "Mortar siap pakai", "zak", 120_000),        # satuan tanpa rentang: tidak dinilai
        _sd(17, "Air", "liter", 5_000, dipakai=0),           # tidak dipakai analisa: tidak dilaporkan
    ]
    t = {x["id"]: x for x in periksa_harga(sd, [], {})}
    assert set(t) == {1, 4, 7, 10, 12, 14}
    assert t[1]["harga_acuan"] == 200 and "salah satuan" in t[1]["catatan"]
    assert "1,47× BjTP" in t[7]["catatan"]  # 23.500 / 16.000; desimal koma
    assert "cat penutup sejenis" in t[10]["catatan"]
    assert "K-125" in t[12]["catatan"] and t[12]["harga_acuan"] == 949_000
    assert t[14]["harga_acuan"] == 12_000 and "di bawah" in t[14]["catatan"]
    assert all(x["jenis"] == "sumber_daya" for x in t.values())


def test_analisa_mutu_rendah_koefisien_dan_rentang():
    from database.kewajaran_harga import periksa_harga

    pk = [
        _pk(1, "BTN.KOLOM", "Beton Kolom K-250", "m3", 2_350_000),
        _pk(2, "BTN.KOLOM~rm20", "Beton Kolom K-250 (Ready Mix)", "m3", 1_870_000),  # bukan acuan campuran manual
        _pk(3, "LTK.FONDASI", "Lantai Kerja Beton K-100 Bawah Fondasi", "m3", 2_340_000),
        _pk(4, "LTK.LANTAI", "Rabat Beton K-100 Bawah Lantai", "m3", 1_700_000),       # 72%: wajar
        _pk(5, "RLG.PENGAMAN", "Railing Besi Pengaman", "m'", 3_860_000),
        _pk(6, "RLG.TANGGA", "Railing Tangga / Hand Rail Besi", "m'", 2_450_000),
    ]
    komponen = {3: [{"nama": "Batu split 2/3", "satuan": "kg", "koefisien": 1.009},
                    {"nama": "Semen Portland (PC)", "satuan": "kg", "koefisien": 250}],
                1: [{"nama": "Batu split 2/3", "satuan": "kg", "koefisien": 1009}]}
    t = {x["id"]: x for x in periksa_harga([], pk, komponen)}
    assert set(t) == {3, 5}
    assert "100% beton K-250" in t[3]["catatan"] and "koefisien Batu split 2/3 1.009" in t[3]["catatan"]
    assert t[3]["harga_acuan"] == pytest.approx(2_350_000 * 0.80)  # koefisien janggal tidak membawa acuan harga
    assert t[5]["harga_acuan"] == 2_500_000 and t[5]["jenis"] == "pekerjaan"


def _air_liter_lama():
    """Harga Air per liter dikembalikan ke harga HSPK asal (Rp1.854/liter, salah satuan) seperti estimator yang
    mengetik harga janggal: data bawaan sudah dikoreksi (koreksi_hspk.py), K4 tetap menandai harga yang diedit."""
    from database.harga_repository import daftar_sumber_daya, ubah_sumber_daya
    from database.seed_data import seed_pekerjaan

    seed_pekerjaan()
    air = next(s for s in daftar_sumber_daya() if s["nama"] == "Air" and s["satuan"] == "liter")
    ubah_sumber_daya(air["id"], 1_854)
    return air["id"]


def test_data_hspk_bawaan_dan_harga_tidak_diubah(db_sementara):
    from database.harga_repository import daftar_pekerjaan, daftar_sumber_daya, ubah_sumber_daya
    from database.kewajaran_harga import periksa_harga
    from database.seed_data import seed_pekerjaan

    seed_pekerjaan()  # data HSPK bawaan (siapkan_database saat aplikasi dibuka), harga tidak wajar sudah dikoreksi
    sebelum = {s["id"]: s["harga"] for s in daftar_sumber_daya()}
    temuan = periksa_harga()
    nama = {(t["jenis"], t["nama"]) for t in temuan}
    assert ("sumber_daya", "Paku 12 cm") in nama  # sisa temuan yang belum ada harga rekomendasinya
    for n in ("Air", "Mortar siap pakai", "Baja Tulangan Sirip (BjTS) diameter < 12 mm",
              "Cat dasar (cat tembok interior)", "Semen Portland (PC)"):
        assert ("sumber_daya", n) not in nama, n
    kode = {t["kode"] for t in temuan if t["jenis"] == "pekerjaan"}
    assert {"LTK.FONDASI", "LTK.LANTAI"} <= kode  # koefisien batu split 1,009 kg/m³
    assert not kode & {"BTN.KOLOM", "RLG.TANGGA", "RLG.PENGAMAN"}
    assert {s["id"]: s["harga"] for s in daftar_sumber_daya()} == sebelum  # hanya peringatan
    assert len(daftar_pekerjaan()) > 100

    air = _air_liter_lama()
    sebelum = {s["id"]: s["harga"] for s in daftar_sumber_daya()}
    assert ("sumber_daya", air) in {(t["jenis"], t["id"]) for t in periksa_harga()}
    assert {s["id"]: s["harga"] for s in daftar_sumber_daya()} == sebelum
    ubah_sumber_daya(air, 40)  # estimator memperbaiki harga sendiri -> peringatan hilang
    assert ("sumber_daya", air) not in {(t["jenis"], t["id"]) for t in periksa_harga()}


def test_temuan_proyek_dampak_dan_export(db_sementara, tmp_path):
    from openpyxl import load_workbook

    from conftest import AC20
    from database.estimasi_repository import BUK_RATE
    from database.kewajaran_harga import temuan_proyek
    from database.proyek_repository import create_proyek
    from estimasi_service import jalankan_estimasi
    from export_service import OpsiExport, ambil_data_export, export_excel

    _air_liter_lama()
    pid = create_proyek("AC20", str(AC20))
    jalankan_estimasi(pid)
    temuan = temuan_proyek(pid)
    assert temuan and all(t["jumlah"] > 0 for t in temuan)
    air = next(t for t in temuan if t["nama"] == "Air" and t["satuan"] == "liter")
    assert air["biaya"] == pytest.approx(air["jumlah"] * 1_854 * (1 + BUK_RATE), rel=1e-6)
    assert air["selisih"] == pytest.approx(air["jumlah"] * (1_854 - 200) * (1 + BUK_RATE), rel=1e-6)
    assert abs(temuan[0]["selisih"]) >= abs(temuan[-1]["selisih"])  # urut dampak terbesar

    data = ambil_data_export(pid)
    assert data["harga_perlu_dicek"]
    path = tmp_path / "rab.xlsx"
    export_excel(path, data, {"nama_proyek": "AC20"}, OpsiExport())
    teks = [c.value for row in load_workbook(path)["ASUMSI"].iter_rows() for c in row if isinstance(c.value, str)]
    assert any(t.startswith("Harga yang perlu diperiksa") for t in teks)
    assert any(t.startswith("Air (liter):") for t in teks)


@pytest.fixture(scope="module")
def qapp():
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    from gui import tema

    tema.terapkan(app, "gelap")
    return app


def test_halaman_harga_dan_estimasi_menandai_harga_janggal(db_sementara, qapp):
    from PySide6.QtCore import Qt

    from conftest import AC20
    from database.harga_repository import ubah_sumber_daya
    from database.proyek_repository import create_proyek
    from estimasi_service import jalankan_estimasi
    from gui.estimasi_page import EstimasiPage
    from gui.harga_page import HargaPage
    from gui.kewajaran_dialog import KewajaranDialog

    _air_liter_lama()
    pid = create_proyek("AC20", str(AC20))
    jalankan_estimasi(pid)
    hal = HargaPage()
    assert not hal.banner_kewajaran.isHidden() and "perlu diperiksa" in hal.banner_kewajaran.teks.text()
    air = next(t for t in hal._temuan if t["nama"] == "Air" and t["jenis"] == "sumber_daya")
    hal.fokus_sumber_daya(air["id"])
    t = hal.tab_dasar.tabel
    baris = next(i for i in range(t.rowCount()) if t.item(i, 0).data(Qt.UserRole) == air["id"])
    assert "Periksa harga" in t.item(baris, 5).text()
    assert not hal.tab_dasar.editor.label_periksa.isHidden()
    assert "salah satuan" in hal.tab_dasar.editor.label_periksa.text()

    ltk = next(t for t in hal._temuan if t["kode"] == "LTK.FONDASI")
    hal.fokus_pekerjaan(ltk["id"])
    assert not hal.tab_analisa.label_periksa.isHidden()

    dlg = KewajaranDialog(hal._temuan, hal)
    terbuka = []
    dlg.buka.connect(lambda j, i: terbuka.append((j, i)))
    dlg.tabel.selectRow(0)
    dlg._buka()
    assert terbuka and terbuka[0][0] in ("sumber_daya", "pekerjaan")

    est = EstimasiPage(pid, "AC20")
    assert not est.banner_kewajaran.isHidden() and "biaya langsung turun" in est.banner_kewajaran.teks.text()
    # "&" pada label menu/tombol harus ditulis "&&": "& P" dibaca Qt sebagai mnemonic ("Biaya Pendukung _PPN...")
    from PySide6.QtWidgets import QPushButton

    label = [a.text() for a in est.btn_proyek.menu().actions() if not a.isSeparator()] + [b.text() for b in est.findChildren(QPushButton)]
    assert "Biaya Pendukung && PPN..." in label
    assert not [x for x in label if re.search(r"(?<!&)&(?!&)", x.replace("&&", ""))]
    dlg = KewajaranDialog(est._temuan_harga, est, proyek=True)
    assert dlg.tabel.columnCount() == 8 and dlg.tabel.rowCount() == len(est._temuan_harga)

    ubah_sumber_daya(air["id"], 40)  # setelah diperbaiki: tanda hilang
    hal.tab_dasar._setelah_simpan(air["id"], "ok")
    baris = next(i for i in range(t.rowCount()) if t.item(i, 0).data(Qt.UserRole) == air["id"])
    assert "Periksa harga" not in t.item(baris, 5).text()
