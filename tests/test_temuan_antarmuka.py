"""Cacat dari pengujian antarmuka per tombol (laporan subbab 4.2): teks kotak pesan terpotong, dialog Katalog HSPK,
penanda Diubah pada Tipe Penulangan, serta pencarian dan panel analisa di halaman Harga Satuan."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication

    from gui import tema

    a = QApplication.instance() or QApplication([])
    tema.terapkan(a, "hitam_kuning")
    return a


# ---------------------------------------------------------------- kotak pesan
# Teks terpotong hanya terjadi di layar lebar (>= 1000 px): di layar sempit Qt selalu memindahkan baris. Layar offscreen
# bawaan 800 px, jadi kotak pesan diperiksa di proses terpisah dengan layar offscreen 1920 x 1080.

_SKRIP_KOTAK = r"""
import json, sys
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
app = QApplication([])
from gui import tema
from gui.galat import _kotak_galat
tema.terapkan(app, "hitam_kuning")


def utuh(lab):
    # True bila seluruh teks label terlihat: tanpa pindah baris, baris terpanjang muat di lebar label;
    # dengan pindah baris, tinggi label cukup untuk semua baris hasil pembungkusan.
    if lab is None or lab.isHidden() or not lab.text():
        return True
    if lab.wordWrap():
        return lab.height() >= lab.heightForWidth(lab.width()) - 1
    fm = lab.fontMetrics()
    return all(fm.horizontalAdvance(b) <= lab.contentsRect().width() for b in lab.text().split("\n"))


def periksa(kotak):
    kotak.show()
    app.processEvents()
    hasil = [utuh(kotak.findChild(QLabel, "qt_msgbox_label")),
             utuh(kotak.findChild(QLabel, "qt_msgbox_informativelabel")), kotak.width()]
    kotak.close()
    return hasil


keluar = {"lebar_layar": app.primaryScreen().availableGeometry().width(), "kasus": []}
for teks, info in json.loads(sys.argv[1]):
    k = QMessageBox(QMessageBox.Question, "Uji", teks)
    if info:
        k.setInformativeText(info)
    k.addButton("Ya, Lanjutkan", QMessageBox.AcceptRole)
    k.addButton("Batal", QMessageBox.RejectRole)
    keluar["kasus"].append(periksa(k))
keluar["pendek"] = periksa(QMessageBox(QMessageBox.Information, "Uji", "Selesai."))
keluar["galat"] = periksa(_kotak_galat(
    None, "Export Gagal",
    "Gagal membaca atau menulis file:\n/home/penguji/Uji_CostStruct/hasil/RAB_Rumah_Tinggal_Tipe_120.xlsx",
    "Periksa folder tujuan dan coba lagi.", "rincian"))
print("HASIL" + json.dumps(keluar))
"""

PESAN_PANJANG = [
    ('Hapus proyek "Rumah Tinggal Tipe 120 - 3 Lantai"?',
     "Semua hasil QTO dan RAB proyek ini ikut terhapus. File IFC tidak dihapus."),
    ("Baca ulang file IFC dan hitung ulang seluruh kuantitas?", ""),
    ("Semua pengaturan akan dikembalikan ke nilai bawaan. Lanjutkan?", ""),
    ("Hapus 'Biaya perencanaan teknis' dari biaya pendukung?", ""),
    ("Parameter baru akan dipakai untuk menghitung ulang seluruh kuantitas proyek ini. Lanjutkan?", ""),
    ("File berhasil dibuat:\n- RAB_Rumah_Tinggal_Tipe_120_-_3_Lantai.xlsx\n- RAB_Rumah_Tinggal_Tipe_120_-_3_Lantai.pdf", ""),
    ("File IFC ini tidak berisi geometri elemen bangunan", "Penampil 3D membaca bentuk bangunan dari file IFC proyek."),
    ("Bentuk 3D bangunan tidak dapat dibaca dari file IFC:\nUnable to parse IFC SPF header", ""),
]


@pytest.fixture(scope="module")
def kotak_layar_lebar(tmp_path_factory):
    import json
    import subprocess
    import sys
    from pathlib import Path

    folder = tmp_path_factory.mktemp("layar")
    konfig = folder / "layar.json"
    konfig.write_text(json.dumps({"screens": [{"name": "uji", "x": 0, "y": 0, "width": 1920, "height": 1080,
                                               "logicalDpi": 96, "logicalBaseDpi": 96, "dpr": 1}]}))
    akar = Path(__file__).resolve().parents[1]
    # nama relatif (cwd=folder): titik dua pada path absolut Windows (C:\...) memecah argumen platform Qt
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen:configfile=layar.json", "PYTHONPATH": str(akar / "src")}
    r = subprocess.run([sys.executable, "-c", _SKRIP_KOTAK, json.dumps(PESAN_PANJANG)], cwd=folder, env=env,
                       capture_output=True, text=True, timeout=120, check=False)
    baris = [b for b in r.stdout.splitlines() if b.startswith("HASIL")]
    assert baris, r.stdout + r.stderr
    hasil = json.loads(baris[-1][5:])
    assert hasil["lebar_layar"] == 1920
    return hasil


@pytest.mark.parametrize("i", range(len(PESAN_PANJANG)), ids=[t[:30] for t, _ in PESAN_PANJANG])
def test_teks_kotak_pesan_tidak_terpotong(kotak_layar_lebar, i):
    utama_utuh, info_utuh, _ = kotak_layar_lebar["kasus"][i]
    assert utama_utuh and info_utuh


def test_kotak_pesan_pendek_tetap_lapang(kotak_layar_lebar):
    """Lebar minimum kotak pesan bertema tetap terjaga untuk teks pendek."""
    assert kotak_layar_lebar["pendek"][2] >= 460


def test_kotak_galat_teks_panjang_tidak_terpotong(kotak_layar_lebar):
    utama_utuh, info_utuh, _ = kotak_layar_lebar["galat"]
    assert utama_utuh and info_utuh


# ---------------------------------------------------------------- Katalog HSPK


def test_katalog_menampilkan_toast_dan_menghapus_galat_lama(app, db_sementara):
    from database.proyek_repository import create_proyek
    from gui.katalog_dialog import KatalogDialog

    pid = create_proyek("Uji", None)
    d = KatalogDialog(pid, ["01 LANTAI 1"])
    d.show()
    try:
        d.kolom_cari.setText("closet duduk")
        d._isi()
        d.tabel.selectRow(0)
        d.spin_volume.setValue(0)
        d._tambah()
        assert d.label_galat.isVisible() and "lebih dari 0" in d.label_galat.text()
        d.spin_volume.setValue(2)
        d._tambah()
        app.processEvents()
        assert len(d.ditambah) == 1
        assert d.label_galat.isHidden()
        assert d.toast.isVisible() and d.toast._teks.text() == "Item ditambahkan ke RAB"
        # toast tampil di atas keterangan "Ditambahkan: ..." (bukan menutupinya)
        assert d.toast.geometry().bottom() < d.label_status.geometry().top()
    finally:
        d.close()
        d.deleteLater()


# ---------------------------------------------------------------- Tipe Penulangan


def test_simpan_penulangan_tanpa_perubahan_tetap_bawaan(app, db_sementara):
    from conftest import AC20

    from database.penulangan_repository import daftar_tipe, ubah_tipe
    from database.proyek_repository import create_proyek
    from estimasi_service import jalankan_estimasi
    from gui.penulangan_dialog import PenulanganDialog
    from rules.penulangan import Penulangan

    pid = create_proyek("AC20", str(AC20))
    jalankan_estimasi(pid)
    d = PenulanganDialog(pid)
    try:
        label = [d.tabel.item(i, 0).text() for i in range(d.tabel.rowCount())]
        for nama in ("Sloof S1 (20/30)", "Pelat Lantai P1 (t = 20 cm)"):
            d.tabel.selectRow(label.index(nama))
            t = d._terpilih()
            ubah_tipe(t["id"], d._dari_form(t))  # isian form apa adanya, tanpa diubah
            assert next(x for x in daftar_tipe(pid) if x["id"] == t["id"])["diubah"] == 0, nama
    finally:
        d.deleteLater()

    sloof = next(x for x in daftar_tipe(pid) if x["kode"] == "S1")
    asli = sloof["penulangan"]
    ubah_tipe(sloof["id"], Penulangan("SLOOF", asli.n_utama + 2, asli.d_utama, d_sengkang=asli.d_sengkang,
                                      jarak_sengkang=asli.jarak_sengkang, selimut=asli.selimut))
    assert next(x for x in daftar_tipe(pid) if x["id"] == sloof["id"])["diubah"] == 1
    # konfigurasi yang sudah diubah tetap Diubah bila disimpan lagi tanpa perubahan
    ubah_tipe(sloof["id"], next(x for x in daftar_tipe(pid) if x["id"] == sloof["id"])["penulangan"])
    assert next(x for x in daftar_tipe(pid) if x["id"] == sloof["id"])["diubah"] == 1
    # diisi kembali sama dengan konfigurasi bawaan -> Bawaan lagi
    ubah_tipe(sloof["id"], asli)
    assert next(x for x in daftar_tipe(pid) if x["id"] == sloof["id"])["diubah"] == 0


# ---------------------------------------------------------------- Harga Satuan


def test_cari_harga_dasar_saat_ada_baris_terpilih_tidak_menghapus_filter(app, db_sementara):
    from database.seed_data import seed_pekerjaan
    from gui.harga_page import TabHargaDasar

    seed_pekerjaan()
    tab = TabHargaDasar()
    try:
        assert tab.cek_dipakai.isChecked()
        semua_dipakai = tab.tabel.rowCount()
        baris = next(i for i in range(tab.tabel.rowCount()) if "paku" not in tab.tabel.item(i, 1).toolTip().lower())
        tab.tabel.selectRow(baris)
        tab.kolom_cari.setText("paku")
        tab._isi_tabel()
        assert tab.kolom_cari.text() == "paku"
        assert tab.cek_dipakai.isChecked()
        n = tab.tabel.rowCount()
        assert 0 < n < semua_dipakai
        assert all("paku" in tab.tabel.item(i, 1).toolTip().lower() for i in range(n))
        assert tab._id_terpilih() is None  # baris terpilih tersaring keluar: panel editor dikosongkan
    finally:
        tab.deleteLater()


def test_panel_analisa_mengikuti_baris_pencarian_dan_perubahan_komponen(app, db_sementara, monkeypatch):
    from database.harga_repository import (
        analisa_pekerjaan,
        daftar_sumber_daya,
        tambah_komponen,
    )
    from database.seed_data import seed_pekerjaan
    from gui import harga_page
    from gui.harga_page import TabAnalisa

    seed_pekerjaan()
    tab = TabAnalisa()
    try:
        tab.tabel.selectRow(0)
        a = tab._pekerjaan
        b = next(p for p in tab._semua if p["id"] != a["id"] and p["kode_ahsp"] != a["kode_ahsp"]
                 and sum(p["kode_ahsp"] in q["kode_ahsp"] for q in tab._semua) == 1)
        tab.kolom_cari.setText(b["kode_ahsp"])
        tab.tabel.selectRow(0)
        assert tab.tabel.item(0, 0).text() == b["kode_ahsp"]
        assert tab._pekerjaan["id"] == b["id"] and tab.label_judul.text() == b["nama_pekerjaan"]
        n = len(analisa_pekerjaan(b["id"]))
        assert tab.tabel_komponen.rowCount() == n

        alat = daftar_sumber_daya("alat")[0]

        class DialogPalsu:
            def __init__(self, pekerjaan, parent=None):
                self.pekerjaan = pekerjaan

            def exec(self):
                tambah_komponen(self.pekerjaan["id"], alat["id"], 0.002)
                return True

        monkeypatch.setattr(harga_page, "TambahKomponenDialog", DialogPalsu)
        tab._tambah()
        assert tab.tabel_komponen.rowCount() == n + 1
        harga_baru = next(p for p in tab._semua if p["id"] == b["id"])["harga_satuan"]
        assert tab._pekerjaan["harga_satuan"] == pytest.approx(harga_baru)

        baris = next(i for i in range(n + 1) if "tambahan" in tab.tabel_komponen.item(i, 0).text())
        tab.tabel_komponen.selectRow(baris)
        assert tab.btn_hapus.isEnabled()
        tab._hapus()
        assert tab.tabel_komponen.rowCount() == n
        assert not any("tambahan" in tab.tabel_komponen.item(i, 0).text() for i in range(n))
    finally:
        tab.deleteLater()


def test_tambah_komponen_menolak_nama_yang_tidak_ada_di_daftar(app, db_sementara):
    from database.harga_repository import analisa_pekerjaan, daftar_pekerjaan
    from database.seed_data import seed_pekerjaan
    from gui.harga_page import TambahKomponenDialog

    seed_pekerjaan()
    p = daftar_pekerjaan()[0]
    n = len(analisa_pekerjaan(p["id"]))
    d = TambahKomponenDialog(p)
    try:
        d.combo_sd.setCurrentIndex(0)
        d.combo_sd.setEditText("zzqx")
        d.spin_koef.setValue(0.01)
        d._ok()
        assert d.result() == 0
        assert not d.label_galat.isHidden() and d.label_galat.text() == "Pilih bahan / upah / alat terlebih dahulu."
        assert d.label_satuan.text() == ""
        assert len(analisa_pekerjaan(p["id"])) == n
        # item dari daftar tetap dapat ditambahkan
        d.combo_sd.setCurrentIndex(1)
        d._ok()
        assert d.result() == 1
        assert len(analisa_pekerjaan(p["id"])) == n + 1
    finally:
        d.deleteLater()
