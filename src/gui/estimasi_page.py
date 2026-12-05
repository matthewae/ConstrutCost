"""
Halaman Hasil Estimasi QTO & RAB satu proyek (UC-02 / UC-03).

- Mode "Rekap RAB": item pekerjaan digabung per kategori, seperti dokumen RAB.
- Mode "RAB Rinci": beton, bekisting, dan tulangan per tipe elemen (Kolom K1 20/25: 6 D13,
  sengkang Ø10-150, ...), seperti RAB konsultan.
- Mode "Detail per elemen": satu baris per elemen x pekerjaan; volume bisa diedit (KF-6)
  dan subtotal / total dihitung ulang otomatis.
- Ubah Dimensi (KF-19): dimensi elemen diubah lalu QTO elemen itu dihitung ulang oleh rule engine.
- Panel kanan menampilkan rincian baris terpilih: dimensi elemen beserta asalnya dan
  uraian rumus (rekap: analisa harga satuan pekerjaan).
- Banner bila ada harga satuan yang berubah (KF-5) atau harga nol (UC-02 alternatif).
- KF-6: volume, harga satuan, dan catatan per baris bisa diedit; setiap perubahan tersimpan langsung
  ke SQLite dan bisa diurungkan / diulangi (Ctrl+Z / Ctrl+Y).
"""

import json
import logging
import sqlite3
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, Qt, QTimer, Signal
from PySide6.QtGui import QHoverEvent, QKeySequence, QShortcut, QUndoCommand, QUndoStack
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QButtonGroup,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QMenu,
    QSizePolicy,
    QToolButton,
    QSplitter,
    QStackedLayout,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database.biaya_repository import ringkasan_biaya
from database.estimasi_repository import (
    NilaiTidakValid,
    get_harga_satuan_pekerjaan,
    get_hasil_estimasi_by_proyek,
    ubah_catatan,
    ubah_harga_baris,
    update_volume_estimasi,
)
from database.riwayat_repository import potret_proyek, pulihkan_proyek
from database.harga_repository import LABEL_TIPE, analisa_pekerjaan, terapkan_ke_estimasi
from database.proyek_repository import get_proyek
from estimasi_service import ambil_elemen, jalankan_estimasi
from export_service import kelompokkan
from aktivitas import catat
from gui import tema
from gui.galat import tampilkan_galat
from gui.aksi_proyek import InfoProyekDialog, duplikat, simpan_file_proyek
from gui.biaya_dialog import BiayaDialog
from gui.dimensi_dialog import DimensiDialog
from gui.export_dialog import ExportDialog
from gui.import_dialog import tampilkan_hasil_proses
from database.katalog import hapus_item
from database.material_repository import (
    ringkasan_opsi,
    simpan_material_elemen,
    simpan_material_elemen_banyak,
    ubah_pilihan,
)
from gui.katalog_dialog import KatalogDialog
from gui.saring_elemen import SaringElemen
from gui.material_dialog import MaterialDialog, MaterialElemenDialog, angka_bahan
from gui.parameter_dialog import ParameterDialog
from gui.penulangan_dialog import PenulanganDialog
from gui.proses_latar import jalankan_di_latar
from klasifikasi import LABEL, ElementType
from kebutuhan_lantai import (
    jenis_elemen,
    urutan_jenis,
    rumus_zak,
    judul_kategori,
    rab_lantai,
    RASIO_WAJAR,
    TIPE_SUMBER_DAYA,
    jadwal_pengadaan,
    kebutuhan_per_tahap,
    kebutuhan_sumber_daya,
    komponen_pekerjaan,
    penutup_bangunan,
    penutup_lantai,
    pisah_berulang,
    teks_kemasan,
    rasio_wajar,
    rincian_per_lantai,
    ringkas_lantai,
)
import bahan_bekisting as bb
from database.material import SLOT, SLOT_BAHAN, kode_dasar, kode_varian
from rab_rinci import TANPA_LANTAI, cocok_saring, daftar_lantai, susun_rinci, urutan_kategori
from rules.dimensi import kolom_dimensi
from rules.penulangan import label_tipe

# Penjelasan singkat tiap tab, ditampilkan di atas tabel (bahasa sederhana, satu kalimat).
KETERANGAN_MODE = (
    ("RAB",
     "Daftar pekerjaan beserta volume dan harganya, seperti RAB penawaran. Pilih baris untuk melihat analisa harganya."),
    ("RAB RINCI",
     "Sama dengan RAB, tetapi tiap pekerjaan dipecah per tipe elemen (mis. Kolom K1, Dinding luar). Totalnya sama."),
    ("PER LANTAI",
     "Biaya dan kebutuhan setiap lantai. Pilih satu lantai di filter kanan atas untuk rincian lengkapnya."),
    ("PER ELEMEN",
     "Elemen per lantai lalu per jenis (kolom, dinding, ...). Ganti bahan, volume, atau harga di sini; total RAB "
     "langsung ikut berubah. Klik judul lantai / jenis untuk ringkasan & kebutuhan bahannya."),
    ("KEBUTUHAN BAHAN",
     "Jumlah bahan yang perlu dibeli (bata, semen, pasir, cat, besi, ...), tenaga kerja, dan alat untuk seluruh "
     "bangunan atau satu lantai."),
    ("PENGADAAN",
     ("Jumlah beli dalam kemasan utuh (zak, dus, batang, truk, ...) dan biayanya per tahap pekerjaan & lantai sesuai "
      "urutan pelaksanaan; sisa kemasan dipakai tahap berikutnya.")),
)
SEMUA_KATEGORI = "Semua kategori"
SEMUA_LANTAI = "Semua lantai"
LEBAR_SETARA = 200  # px, kolom PENYETARAAN Kebutuhan Bahan (teks lengkap di tooltip & panel Rincian)
TAMPILAN_PAKAI = (  # Kebutuhan Bahan: bahan habis pakai & bahan yang dipakai berulang (bekisting, perancah)
    ("Bahan: gabungan", "gabung"),
    ("Bahan: pisah habis pakai & berulang", "pisah"),
    ("Bahan habis pakai saja", "habis"),
    ("Bahan dipakai berulang saja", "berulang"),
)
PREF_TAMPILAN_PAKAI = "kebutuhan_bahan_tampilan_pakai"
KELOMPOK_PENGADAAN = (  # tab Pengadaan
    ("Per tahap & lantai (urutan pelaksanaan)", "tahap_lantai"),
    ("Per tahap pekerjaan", "tahap"),
    ("Seluruh proyek (beli sekaligus)", "proyek"),
)
PREF_KELOMPOK_PENGADAAN = "pengadaan_kelompok"
LEBAR_KEMASAN = 230  # px, kolom DIBELI (KEMASAN) tab Pengadaan (teks lengkap di tooltip & panel Rincian)
LABEL_DIMENSI = [
    ("panjang", "Panjang (L)", "m"),
    ("lebar", "Lebar (B)", "m"),
    ("tinggi", "Tinggi (H)", "m"),
    ("tebal", "Tebal (t)", "m"),
    ("luas", "Luas (A)", "m²"),
    ("volume_elemen", "Volume (V)", "m³"),
    ("keliling", "Keliling", "m"),
    ("kemiringan", "Kemiringan", "°"),
    ("luas_bukaan", "Luas bukaan", "m²"),
]
LABEL_SUMBER = {
    "qto": "Qto IFC", "qto_bruto-bukaan": "Qto IFC bruto − bukaan", "qto_bruto": "Qto IFC bruto", "geometri": "Geometri", "atribut": "Atribut IFC", "turunan": "Turunan", "manual": "Manual",
}
JENIS_CHIP_SUMBER = {"Qto IFC": "info", "Manual": "peringatan"}


class SpinVolume(QDoubleSpinBox):
    """Kolom volume: rata kanan, tanpa panah, dan tidak berubah karena scroll kecuali sedang difokuskan.

    Di tabel, sel tampil sebagai teks biasa (gaya `QTableWidget QDoubleSpinBox` di tema): kursor yang lewat tidak
    membuatnya tampak terpilih. Kotak isian baru muncul setelah diklik; Enter menyimpan, Esc membatalkan."""

    def __init__(self, nilai: float, satuan: str):
        super().__init__()
        self._nilai_awal = nilai
        self.setRange(0, 10_000_000)
        self.setDecimals(3)
        if satuan:
            self.setSuffix(f" {satuan}")
        self.setGroupSeparatorShown(True)
        self.setValue(nilai)
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setKeyboardTracking(False)
        self.setToolTip("Klik untuk mengubah volume, ketik nilai baru, lalu Enter (Esc = batal)")
        self.lineEdit().setCursor(Qt.PointingHandCursor)  # kursor teks hanya saat sedang diedit

    def wheelEvent(self, event):
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._nilai_awal = self.value()
        self.lineEdit().setCursor(Qt.IBeamCursor)
        QTimer.singleShot(0, self.selectAll)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.lineEdit().setCursor(Qt.PointingHandCursor)

    def event(self, event):
        # Esc dipakai untuk membatalkan isian, bukan pintasan halaman (mis. keluar dari mode 3D / hapus pencarian)
        if event.type() == QEvent.ShortcutOverride and event.key() == Qt.Key_Escape and self.hasFocus():
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.setValue(self._nilai_awal)  # nilai lama: editingFinished saat fokus lepas tidak menyimpan apa pun
            self._selesai_edit()
            return
        super().keyPressEvent(event)
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self._selesai_edit()  # tersimpan (editingFinished); sel kembali tampil sebagai teks

    def _selesai_edit(self):
        w = self.parentWidget()
        while w is not None and not isinstance(w, QAbstractItemView):
            w = w.parentWidget()
        if w is not None:
            w.setFocus()
        else:
            self.clearFocus()


class TabelRab(QTableWidget):
    """Tabel hasil estimasi. Sel yang berisi isian (volume, harga satuan, combo bahan) tidak disorot saat kursor
    lewat, agar tidak tampak terpilih sebelum diklik; sel lain tetap disorot seperti biasa. Sorotan sel digambar
    tabel sebelum isinya (gaya ::item:hover), jadi kursor di atas sel isian diperlakukan seperti keluar tabel."""

    def viewportEvent(self, event):
        if event.type() in (QEvent.HoverEnter, QEvent.HoverMove):
            index = self.indexAt(event.position().toPoint())
            if index.isValid() and self.indexWidget(index) is not None:
                luar = QPointF(-1, -1)
                return super().viewportEvent(QHoverEvent(QEvent.HoverLeave, luar, luar, luar))
        return super().viewportEvent(event)


class SpinHarga(SpinVolume):
    """Kolom harga satuan (Rp) yang bisa diedit (KF-6)."""

    def __init__(self, nilai: float):
        super().__init__(nilai, "")
        self.setRange(0, 1e12)
        self.setDecimals(0)
        self.setPrefix("Rp ")
        self.setValue(nilai)
        self._nilai_awal = nilai
        self.setToolTip("Klik untuk mengubah harga satuan khusus baris ini, ketik nilai baru, lalu Enter (Esc = batal)")


class _PerintahPotret(QUndoCommand):
    """Satu langkah riwayat: potret data proyek sebelum & sesudah perubahan (KF-6)."""

    def __init__(self, halaman, teks: str, sebelum: dict, sesudah: dict):
        super().__init__(teks)
        self.halaman, self.sebelum, self.sesudah = halaman, sebelum, sesudah
        self._baru = True

    def redo(self):
        if self._baru:  # perubahan sudah diterapkan saat dicatat
            self._baru = False
            return
        pulihkan_proyek(self.halaman.proyek_id, self.sesudah)
        catat("riwayat", f"Diulangi: {self.text()}", self.halaman.proyek_id)
        self.halaman._setelah_riwayat(f"Diulangi: {self.text()}")

    def undo(self):
        pulihkan_proyek(self.halaman.proyek_id, self.sebelum)
        catat("riwayat", f"Dibatalkan: {self.text()}", self.halaman.proyek_id)
        self.halaman._setelah_riwayat(f"Dibatalkan: {self.text()}")


class EstimasiPage(QWidget):
    minta_kembali = Signal()
    minta_harga = Signal(object)  # pekerjaan_id atau None
    minta_sumber_daya = Signal(object)  # K4: sumber_daya_id harga dasar yang perlu diperiksa
    minta_buka_proyek = Signal(int, str)  # proyek lain (mis. hasil duplikat)

    MODE_REKAP, MODE_RINCI, MODE_LANTAI, MODE_DETAIL, MODE_BAHAN, MODE_PENGADAAN = 0, 1, 2, 3, 4, 5
    HAL_TABEL, HAL_KOSONG, HAL_TIDAK_ADA = range(3)

    def __init__(self, proyek_id: int, nama_proyek: str, parent=None):
        super().__init__(parent)
        self.setObjectName("halaman")
        self.proyek_id = proyek_id
        self.nama_proyek = nama_proyek
        self._data = []
        self._komponen = None
        self._rincian_tampil = []
        self._index = {}
        self._warna_kategori = {}
        self._volume_terakhir = {}
        self._harga_terakhir = {}
        self.riwayat = QUndoStack(self)
        self.riwayat.setUndoLimit(50)
        self._dialog_3d = None  # jendela Model 3D (gui/penampil3d.py), dibuat saat pertama dibuka

        # Halaman ini berisi dua mode bertumpuk: tabel RAB (halaman_rab) dan Model 3D (dibuat saat pertama dibuka).
        # Keduanya membaca database proyek yang sama, jadi perubahan di satu mode langsung terlihat di mode lain.
        self._tumpuk = QStackedLayout(self)
        self._tumpuk.setContentsMargins(0, 0, 0, 0)
        self.halaman_rab = QWidget()
        self._tumpuk.addWidget(self.halaman_rab)
        root = QVBoxLayout(self.halaman_rab)
        root.setContentsMargins(32, 22, 32, 20)
        root.setSpacing(14)

        # --- Header ---
        kepala = QHBoxLayout()
        kepala.setSpacing(10)
        btn_kembali = tema.tombol("Proyek", "ghost", "kembali", "Kembali ke daftar proyek (Esc)")
        btn_kembali.clicked.connect(self.minta_kembali.emit)
        kol, self.label_judul, self.label_sub = tema.header_halaman(nama_proyek, "", potong=True)
        kepala.addWidget(btn_kembali, alignment=Qt.AlignTop)
        kepala.addSpacing(6)
        kepala.addLayout(kol, stretch=1)  # judul memakai sisa ruang, dipotong "…" bila sempit
        self.btn_ulang = tema.tombol(
            "Hitung Ulang", "secondary", "ulang",
            "Baca ulang file IFC lalu jalankan rule engine. Volume yang diedit manual akan diganti.",
        )
        self.btn_ulang.clicked.connect(self._hitung_ulang)
        self.btn_tulangan = tema.tombol(
            "Penulangan", "secondary", None,
            "Konfigurasi tulangan per tipe elemen dan kebutuhan besi per diameter",
        )
        self.btn_tulangan.clicked.connect(self._buka_penulangan)
        self.btn_biaya = tema.tombol(
            "Biaya Pendukung && PPN", "secondary", None,
            "SMKK, mobilisasi, perencanaan, pengawasan, perizinan, dan status PPN pelaksana (KF-13)",
        )
        self.btn_biaya.clicked.connect(self._buka_biaya)
        self.btn_material = tema.tombol(
            "Ganti Bahan", "secondary", None,
            "Pilih bahan untuk seluruh proyek: bata ringan / bata merah, keramik, atap, plafon, cat, mutu beton, ...",
        )
        self.btn_material.clicked.connect(self._buka_material)
        self.btn_katalog = tema.tombol(
            "+ Tambah Pekerjaan", "secondary", None,
            "Tambah pekerjaan yang tidak ada di model dari katalog HSPK (listrik, plambing, kloset, pagar, ...)",
        )
        self.btn_katalog.clicked.connect(self._buka_katalog)
        self.btn_export = tema.tombol("Export RAB", "primary", "unduh", "Export ke Excel / PDF (Ctrl+E)")
        self.btn_export.clicked.connect(self._buka_export)
        self.btn_3d = tema.tombol(
            "Model 3D", "secondary", "kubus",
            "Lihat bangunan dalam 3D; klik kolom, dinding, fondasi, ... untuk melihat kebutuhan biayanya (Ctrl+3)",
        )
        self.btn_3d.clicked.connect(self._buka_3d)
        # KF-7 / KF-9: menu proyek
        self.btn_proyek = QToolButton()
        self.btn_proyek.setText("Proyek  ▾")
        self.btn_proyek.setObjectName("btnSecondary")
        self.btn_proyek.setCursor(Qt.PointingHandCursor)
        self.btn_proyek.setPopupMode(QToolButton.InstantPopup)
        self.btn_proyek.setToolButtonStyle(Qt.ToolButtonTextOnly)
        menu = QMenu(self.btn_proyek)
        menu.addSection("Tampilan")
        menu.addAction("Model 3D Bangunan...\tCtrl+3", self._buka_3d)
        menu.addSection("Bahan & pekerjaan")
        menu.addAction("Ganti Bahan Proyek...", self._buka_material)
        menu.addAction("Tambah Pekerjaan dari Katalog HSPK...", self._buka_katalog)
        menu.addAction("Koreksi Jenis Elemen Lain...", self._buka_jenis)
        menu.addAction("Biaya Pendukung && PPN...", self._buka_biaya)
        menu.addSection("Pengaturan lanjutan")
        menu.addAction("Tipe Penulangan...", self._buka_penulangan)
        menu.addAction("Parameter Aturan...", self._buka_parameter)
        menu.addAction("Hitung Ulang dari File IFC", self._hitung_ulang)
        menu.addSection("Proyek")
        menu.addAction("Info Proyek...", self._ubah_info)
        menu.addAction("Simpan File Proyek...\tCtrl+S", self._simpan_file)
        menu.addAction("Duplikat Proyek...", self._duplikat)
        self.btn_proyek.setMenu(menu)
        # Header ringkas: hanya aksi yang sering dipakai. Hitung ulang, penulangan, dan biaya pendukung ada di
        # menu Proyek ▾ (biaya pendukung & PPN juga lewat kartu B dan kartu PPN di bawah).
        kepala.addWidget(self.btn_proyek, alignment=Qt.AlignTop)
        kepala.addWidget(self.btn_3d, alignment=Qt.AlignTop)
        kepala.addWidget(self.btn_material, alignment=Qt.AlignTop)
        kepala.addWidget(self.btn_katalog, alignment=Qt.AlignTop)
        kepala.addWidget(self.btn_export, alignment=Qt.AlignTop)
        for b in (self.btn_ulang, self.btn_tulangan, self.btn_biaya):
            b.hide()
        root.addLayout(kepala)

        self.banner_harga = tema.Banner("info")
        self.banner_nol = tema.Banner("peringatan")
        self.banner_kewajaran = tema.Banner("peringatan")  # K4
        self._temuan_harga = []
        root.addWidget(self.banner_harga)
        root.addWidget(self.banner_nol)
        root.addWidget(self.banner_kewajaran)

        # --- Kartu ringkasan ---
        self.baris_kartu = QWidget()
        kartu = QHBoxLayout(self.baris_kartu)
        kartu.setContentsMargins(0, 0, 0, 0)
        kartu.setSpacing(14)
        self.k_subtotal = tema.KartuStat("A. Biaya Langsung")
        self.k_btl = tema.KartuStat("B. Biaya Pendukung")
        self.k_ppn = tema.KartuStat("PPN")
        self.k_total = tema.KartuStat("Total RAB", utama=True)
        self.k_btl.bisa_diklik(lambda: self._buka_biaya(), "Klik untuk mengatur SMKK, mobilisasi, perencanaan, "
                                                           "pengawasan, dan perizinan (KF-13)")
        self.k_ppn.bisa_diklik(lambda: self._buka_biaya(), "Klik untuk mengatur status PPN pelaksana (PKP / bukan "
                                                           "PKP / membangun sendiri)")
        for k in (self.k_subtotal, self.k_btl, self.k_ppn, self.k_total):
            kartu.addWidget(k, stretch=1)
        root.addWidget(self.baris_kartu)

        # --- Toolbar: mode + saringan elemen + kategori ---
        self.baris_alat = QWidget()
        # Dua baris agar tidak berdesakan di laptop / skala tampilan Windows 125-150%:
        # baris 1 = mode tampilan + urungkan/ulangi, baris 2 = saringan elemen (checkbox jenis, radio nama) + kategori
        # & lantai.
        dua_baris = QVBoxLayout(self.baris_alat)
        dua_baris.setContentsMargins(0, 0, 0, 0)
        dua_baris.setSpacing(10)
        alat = QHBoxLayout()
        alat.setSpacing(0)
        alat2 = QHBoxLayout()
        alat2.setSpacing(10)
        dua_baris.addLayout(alat)
        dua_baris.addLayout(alat2)
        self.grup_mode = QButtonGroup(self)
        for i, (teks, posisi, tip) in enumerate((
            ("RAB", "kiri", KETERANGAN_MODE[0][1]),
            ("RAB Rinci", "tengah", KETERANGAN_MODE[1][1]),
            ("Per Lantai", "tengah", KETERANGAN_MODE[2][1]),
            ("Per Elemen", "tengah", KETERANGAN_MODE[3][1]),
            ("Kebutuhan Bahan", "tengah", KETERANGAN_MODE[4][1]),
            ("Pengadaan", "kanan", KETERANGAN_MODE[5][1]),
        )):
            b = QPushButton(teks)
            b.setObjectName("segmen")
            b.setProperty("posisi", posisi)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tip)
            self.grup_mode.addButton(b, i)
            alat.addWidget(b)
        self.grup_mode.button(self.MODE_REKAP).setChecked(True)
        self.grup_mode.idClicked.connect(lambda _: self._isi_ulang())
        alat.addStretch()
        # KF-16: saring per elemen tanpa mengetik: checkbox jenis elemen lalu radio button nama elemen
        self.saring = SaringElemen()
        self.saring.berubah.connect(self._isi_ulang)
        alat2.addWidget(self.saring, stretch=1)
        self.combo_kategori = QComboBox()
        self.combo_kategori.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.combo_kategori.setToolTip("Tampilkan satu kategori pekerjaan saja, mis. Pekerjaan Pengecatan")
        self.combo_kategori.currentIndexChanged.connect(self._isi_ulang)
        alat2.addWidget(self.combo_kategori, 0, Qt.AlignTop)
        self.combo_lantai = QComboBox()  # KF-12
        self.combo_lantai.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.combo_lantai.setToolTip("Tampilkan dan hitung pekerjaan satu lantai saja (KF-12)")
        self.combo_lantai.currentIndexChanged.connect(self._isi_ulang)
        alat2.addWidget(self.combo_lantai, 0, Qt.AlignTop)
        self.combo_pakai = QComboBox()  # hanya di Kebutuhan Bahan
        self.combo_pakai.setObjectName("tampilanPakai")
        self.combo_pakai.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        for teks, kunci in TAMPILAN_PAKAI:
            self.combo_pakai.addItem(teks, kunci)
        self.combo_pakai.setToolTip(
            "Bahan dipakai berulang: kayu, triplek, dan dolken bekisting. Analisa bekisting HSPK berjudul \"3 kali "
            "pakai\": kebutuhannya sudah dibagi 3 pemakaian. Paku & minyak bekisting habis pakai.")
        self.combo_pakai.setCurrentIndex(max(0, self.combo_pakai.findData(self._baca_tampilan_pakai())))
        self.combo_pakai.currentIndexChanged.connect(self._ganti_tampilan_pakai)
        self.combo_pakai.setVisible(False)
        self.combo_kelompok = QComboBox()  # hanya di tab Pengadaan
        self.combo_kelompok.setObjectName("kelompokPengadaan")
        self.combo_kelompok.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        for teks, kunci in KELOMPOK_PENGADAAN:
            self.combo_kelompok.addItem(teks, kunci)
        self.combo_kelompok.setToolTip(
            "Per tahap & lantai: pembelian bertahap sesuai urutan pelaksanaan (fondasi → struktur per lantai → dinding "
            "→ ...); sisa kemasan dipakai tahap berikutnya. Seluruh proyek: semua bahan dibeli sekaligus.")
        self.combo_kelompok.setCurrentIndex(max(0, self.combo_kelompok.findData(
            self._baca_pref(PREF_KELOMPOK_PENGADAAN, "tahap_lantai"))))
        self.combo_kelompok.currentIndexChanged.connect(self._ganti_kelompok_pengadaan)
        self.combo_kelompok.setVisible(False)
        self.label_jumlah = tema.label("", "subjudul")  # ditempatkan di baris bawah tabel
        self.btn_urungkan = tema.tombol("↶ Urungkan", "ghost", None, "Batalkan perubahan terakhir (Ctrl+Z)")
        self.btn_ulangi = tema.tombol("↷ Ulangi", "ghost", None, "Ulangi perubahan yang dibatalkan (Ctrl+Y)")
        self.btn_urungkan.clicked.connect(self.riwayat.undo)
        self.btn_ulangi.clicked.connect(self.riwayat.redo)
        self.btn_urungkan.setEnabled(False)
        self.btn_ulangi.setEnabled(False)
        self.riwayat.canUndoChanged.connect(self.btn_urungkan.setEnabled)
        self.riwayat.canRedoChanged.connect(self.btn_ulangi.setEnabled)
        self.riwayat.undoTextChanged.connect(
            lambda t: self.btn_urungkan.setToolTip(f"Urungkan: {t} (Ctrl+Z)" if t else "Batalkan perubahan terakhir (Ctrl+Z)")
        )
        self.riwayat.redoTextChanged.connect(
            lambda t: self.btn_ulangi.setToolTip(f"Ulangi: {t} (Ctrl+Y)" if t else "Ulangi perubahan yang dibatalkan (Ctrl+Y)")
        )
        alat.addWidget(self.combo_pakai)  # baris tab: tidak mempersempit penyaring jenis elemen
        alat.addWidget(self.combo_kelompok)
        alat.addWidget(self.btn_urungkan)
        alat.addWidget(self.btn_ulangi)
        alat.addSpacing(6)
        self.btn_panel = tema.tombol("Rincian", "ghost", "panel", "Tampilkan / sembunyikan panel Rincian Perhitungan (Ctrl+B)")
        self.btn_panel.setCheckable(True)
        self.btn_panel.setChecked(True)
        self.btn_panel.toggled.connect(self._tampilkan_panel)
        alat.addWidget(self.btn_panel)
        root.addWidget(self.baris_alat)
        self.label_mode = tema.label("")
        self.label_mode.setObjectName("keteranganMode")
        self.label_mode.setWordWrap(True)
        self.label_mode.setTextFormat(Qt.RichText)
        root.addWidget(self.label_mode)

        # --- Konten: tabel + panel rincian ---
        self.stack = QStackedWidget()
        root.addWidget(self.stack, stretch=1)

        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(14)
        self.tabel = TabelRab()
        self._urut = {}  # KF-16: mode -> (kolom, Qt.SortOrder)
        self.tabel.horizontalHeader().setSectionsClickable(True)
        self.tabel.horizontalHeader().sectionClicked.connect(self._klik_judul)
        self.tabel.itemSelectionChanged.connect(self._tampilkan_rincian)
        self.tabel.cellDoubleClicked.connect(self._klik_ganda)
        self.splitter.addWidget(self.tabel)
        self.panel = PanelRincian(self)
        self.panel.minta_harga.connect(self.minta_harga.emit)
        self.panel.minta_ubah_dimensi.connect(self.ubah_dimensi)
        self.panel.minta_harga_baris.connect(self._harga_diubah)
        self.panel.minta_catatan.connect(self._catatan_diubah)
        self.panel.minta_material_elemen.connect(self._buka_material_elemen)
        self.panel.minta_jenis_elemen.connect(self._buka_jenis)
        self.panel.minta_hapus_item.connect(self._hapus_item)
        self.splitter.addWidget(self.panel)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setSizes([840, 320])
        self.stack.addWidget(self.splitter)

        self.stack.addWidget(
            tema.KondisiKosong(
                "Belum ada hasil estimasi",
                "Parsing IFC dan rule engine untuk proyek ini belum dijalankan, atau model tidak "
                "berisi elemen struktural.",
                "Jalankan Estimasi dari File IFC",
                self._jalankan_estimasi,
                simbol="ulang",
            )
        )
        self.kosong_cari = tema.KondisiKosong(
            "Item tidak ditemukan", 'Lepas centang jenis elemen (Hapus Saringan) atau pilih "Semua kategori".',
            simbol="file"
        )
        self.stack.addWidget(self.kosong_cari)

        self.label_petunjuk = tema.label("", "petunjuk")
        self.baris_bawah = QWidget()
        bawah = QHBoxLayout(self.baris_bawah)
        bawah.setContentsMargins(0, 0, 0, 0)
        bawah.addWidget(self.label_petunjuk, stretch=1)
        bawah.addWidget(self.label_jumlah)
        root.addWidget(self.baris_bawah)

        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._fokus_cari)
        QShortcut(QKeySequence("Ctrl+B"), self, activated=lambda: self.mode_3d or self.btn_panel.toggle())
        QShortcut(QKeySequence("Ctrl+E"), self, activated=self._pintasan_export)
        # Ctrl+3 (Model 3D) dipasang di MainWindow agar tidak bentrok dengan Ctrl+3 Pengaturan
        QShortcut(QKeySequence.Undo, self, activated=self.riwayat.undo)
        QShortcut(QKeySequence.Save, self, activated=self._simpan_file)
        QShortcut(QKeySequence("Ctrl+Y"), self, activated=self.riwayat.redo)
        QShortcut(QKeySequence("Ctrl+Shift+Z"), self, activated=self.riwayat.redo)
        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self._esc)

        self.muat()

    # ---------------------------------------------------------------- data

    @property
    def mode(self) -> int:
        return self.grup_mode.checkedId()

    def muat(self):
        self._data = [dict(r) for r in get_hasil_estimasi_by_proyek(self.proyek_id)]
        self._komponen = None  # analisa AHSP untuk kebutuhan bahan per lantai, dimuat saat dibutuhkan
        for r in self._data:
            v = r["volume_pekerjaan"]
            r["harga_satuan"] = r["subtotal_biaya"] / v if v else 0.0
        self._index = {r["hasil_id"]: r for r in self._data}

        proyek = get_proyek(self.proyek_id) or {}
        path = proyek.get("path_file_ifc")
        bagian = [Path(path).name if path else "Tanpa file IFC"]
        if proyek.get("jumlah_elemen"):
            bagian.append(f"{proyek['jumlah_elemen']} elemen")
        self.label_sub.setText("  ·  ".join(bagian) + "  ·  Hasil Quantity Take-Off & RAB")

        ada = bool(self._data)
        for w in (self.baris_kartu, self.baris_alat, self.label_mode, self.baris_bawah):
            w.setVisible(ada)
        self.btn_export.setEnabled(ada)
        for b in (self.btn_material, self.btn_katalog, self.btn_3d):
            b.setEnabled(ada)
        self._segarkan_3d()
        if not ada:
            self.banner_harga.hide()
            self.banner_nol.hide()
            self.banner_kewajaran.hide()
            self.stack.setCurrentIndex(self.HAL_KOSONG)
            return

        kategori = sorted({r["kategori"] for r in self._data if r["kategori"]})
        self._warna_kategori = {
            k: tema.WARNA_KATEGORI[i % len(tema.WARNA_KATEGORI)] for i, k in enumerate(kategori)
        }
        lama = self.combo_kategori.currentText()
        self.combo_kategori.blockSignals(True)
        self.combo_kategori.clear()
        self.combo_kategori.addItem(SEMUA_KATEGORI)
        self.combo_kategori.addItems(kategori)
        idx = self.combo_kategori.findText(lama)
        self.combo_kategori.setCurrentIndex(max(idx, 0))
        self.combo_kategori.blockSignals(False)

        lama = self.combo_lantai.currentText()
        self.combo_lantai.blockSignals(True)
        self.combo_lantai.clear()
        self.combo_lantai.addItem(SEMUA_LANTAI)
        self.combo_lantai.addItems(daftar_lantai(self._data))
        idx = self.combo_lantai.findText(lama)
        self.combo_lantai.setCurrentIndex(max(idx, 0))
        self.combo_lantai.blockSignals(False)
        self.saring.isi_jenis(self._data)

        self._perbarui_banner()
        self._perbarui_ringkasan()
        self._isi_ulang()

    def _perbarui_banner(self):
        from database.harga_repository import daftar_pekerjaan

        harga_kini = {p["id"]: p["harga_satuan"] for p in daftar_pekerjaan()}
        beda = {
            r["pekerjaan_id"] for r in self._data
            if r["volume_pekerjaan"] and not r.get("harga_manual")
            and abs(r["harga_satuan"] - harga_kini.get(r["pekerjaan_id"], 0)) > 0.5
        }
        if beda:
            self.banner_harga.tampilkan(
                f"Harga satuan {len(beda)} item pekerjaan sudah berubah sejak estimasi ini dihitung.",
                "Terapkan Harga Terbaru",
                self._terapkan_harga,
            )
        else:
            self.banner_harga.hide()

        nol = sorted({r["nama_pekerjaan"] for r in self._data if harga_kini.get(r["pekerjaan_id"], 0) <= 0})
        if nol:
            self.banner_nol.tampilkan(
                f"{len(nol)} item pekerjaan belum punya harga satuan: {', '.join(nol[:3])}"
                + ("..." if len(nol) > 3 else ""),
                "Perbaiki Harga",
                lambda: self.minta_harga.emit(None),
            )
        else:
            self.banner_nol.hide()
        self._perbarui_kewajaran()

    def _perbarui_kewajaran(self):
        """K4: harga janggal yang dipakai proyek ini, beserta uji sensitivitasnya."""
        from database.kewajaran_harga import temuan_proyek

        self._temuan_harga = temuan_proyek(self.proyek_id)
        if not self._temuan_harga:
            self.banner_kewajaran.hide()
            return
        selisih = sum(t["selisih"] for t in self._temuan_harga if t["jenis"] == "sumber_daya")
        teks = (f"{len(self._temuan_harga)} harga yang dipakai proyek ini perlu diperiksa kewajarannya "
                "(mis. salah satuan atau salah ketik di data HSPK).")
        if selisih > 0:
            teks += (f" Bila harga dasarnya disamakan dengan acuan, biaya langsung turun ± "
                     f"{tema.format_rupiah(selisih)}.")
        self.banner_kewajaran.tampilkan(teks, "Lihat Daftar", self._lihat_kewajaran)

    def _lihat_kewajaran(self):
        from gui.kewajaran_dialog import KewajaranDialog

        dlg = KewajaranDialog(self._temuan_harga, self, proyek=True)
        dlg.buka.connect(lambda jenis, i: self.minta_sumber_daya.emit(i) if jenis == "sumber_daya"
                         else self.minta_harga.emit(i))
        dlg.exec()

    def _terapkan_harga(self):
        sebelum = potret_proyek(self.proyek_id)
        terapkan_ke_estimasi(self.proyek_id)
        self._catat("Terapkan harga terbaru", sebelum)
        self.muat()
        tema.toast(self, "Harga satuan terbaru diterapkan")

    def _perbarui_ringkasan(self):
        """KF-13: biaya langsung, biaya pendukung (konstruksi + pemilik), PPN, dan total."""
        r = ringkasan_biaya(self.proyek_id)
        n_pekerjaan = len({x["pekerjaan_id"] for x in self._data})
        manual = sum(1 for x in self._data if x["diedit_manual"])
        dimensi = len({x["elemen_id"] for x in self._data if x.get("dimensi_manual")})
        ket = f"{n_pekerjaan} item pekerjaan"
        ket += f", {manual} volume diedit" if manual else ""
        ket += f", {dimensi} dimensi diubah" if dimensi else ""
        self.k_subtotal.set_data(tema.format_rupiah(r["langsung"]), ket)
        n_btl = len(r["item_tidak_langsung"])
        ket_b = f"{n_btl} item" if n_btl else "belum ada"
        ket_b += " · SMKK belum diisi" if not r["ada_smkk"] else ""
        self.k_btl.set_data(tema.format_rupiah(r["tidak_langsung"]), ket_b + " · klik untuk mengubah")
        self.k_btl.setToolTip(
            f"Pekerjaan pendukung konstruksi (SMKK, mobilisasi; kena PPN): {tema.format_rupiah(r['pendukung_konstruksi'])}"
            f"\nBiaya pendukung pemilik (perencanaan, pengawasan, perizinan): {tema.format_rupiah(r['pendukung_pemilik'])}"
            + ("" if r["ada_smkk"] else "\nBiaya Penerapan SMKK wajib dianggarkan (Permen PUPR 8/2023 Pasal 22)."))
        self.k_ppn.set_judul(r["label_ppn"])
        self.k_ppn.set_data(tema.format_rupiah(r["ppn"]), "dari biaya langsung + pendukung konstruksi")
        self.k_ppn.setToolTip(r["keterangan_ppn"] + " · klik untuk mengubah")
        self.k_total.set_data(tema.format_rupiah(r["dibulatkan"]), "termasuk PPN dan biaya pendukung, dibulatkan")
        self.k_total.setToolTip(r["terbilang"])

    def _cocok(self, r, kategori: str, lantai: str = SEMUA_LANTAI) -> bool:
        if kategori and kategori != SEMUA_KATEGORI and r["kategori"] != kategori:
            return False
        return not (lantai and lantai != SEMUA_LANTAI and (r.get("lantai") or TANPA_LANTAI) != lantai)

    def _isi_ulang(self, *_):
        if not self._data:
            return
        kategori = self.combo_kategori.currentText()
        lantai = self.combo_lantai.currentText()
        dasar = [r for r in self._data if self._cocok(r, kategori, lantai)]
        self.saring.perbarui_nama(dasar)  # radio nama elemen: hanya jenis tercentang di kategori & lantai ini
        baris = [r for r in dasar if self.saring.cocok(r)]
        judul_mode, isi_mode = KETERANGAN_MODE[self.mode]
        self.label_mode.setText(f"<b>{judul_mode}</b> — {isi_mode}")
        self.combo_pakai.setVisible(self.mode == self.MODE_BAHAN)
        self.combo_kelompok.setVisible(self.mode == self.MODE_PENGADAAN)
        if self.mode == self.MODE_REKAP:
            n = self._isi_rekap(baris)
            satuan = "item pekerjaan"
            self.label_petunjuk.setText("Volume = jumlah dari semua elemen. Untuk mengganti bahan: tombol Ganti Bahan.")
        elif self.mode == self.MODE_RINCI:
            n = self._isi_rinci(baris)
            satuan = "item"
            self.label_petunjuk.setText("Pilih baris untuk melihat analisa harga satuannya.")
        elif self.mode == self.MODE_LANTAI:
            if lantai and lantai != SEMUA_LANTAI:
                n = self._isi_lantai_rinci(baris)
                satuan = "baris rincian"
                self.label_petunjuk.setText("Pilih \"Semua lantai\" untuk kembali ke ringkasan semua lantai.")
            else:
                n = self._isi_lantai(baris)
                satuan = "lantai"
                self.label_petunjuk.setText("Klik dua kali nama lantai untuk rincian lengkap lantai itu.")
        elif self.mode == self.MODE_PENGADAAN:
            n = self._isi_pengadaan(baris)
            satuan = "baris pembelian"
            self.label_petunjuk.setText(
                "Pilih judul tahap untuk kebutuhan bahan, tenaga kerja, dan alat tahap itu; pilih bahan untuk rincian "
                "pembelian (stok dari tahap sebelumnya, kekurangan, kemasan, sisa, merk)."
            )
        elif self.mode == self.MODE_BAHAN:
            n = self._isi_bahan(baris)
            satuan = ("jenis bahan" if self.combo_pakai.currentData() in ("habis", "berulang")
                      else "jenis bahan, tenaga, & alat")
            self.label_petunjuk.setText(
                "Bahan bertanda ▾ dapat diganti langsung (berlaku untuk elemen tersaring, atau seluruh proyek tanpa "
                "saringan). Pilih baris untuk melihat bahan itu dipakai di pekerjaan & lantai mana."
            )
        else:
            n = self._isi_detail(baris)
            satuan = "baris"
            self.label_petunjuk.setText(
                "Ganti bahan di kolom Bahan, atau ubah Volume / Harga lalu tekan Enter. Total RAB langsung dihitung ulang."
            )
        teks = f"{n} {satuan}"
        if self.saring.aktif():
            teks += f"  ·  disaring: {self.saring.ringkasan()}"
        if lantai and lantai != SEMUA_LANTAI:
            teks += f"  ·  {lantai}: {tema.format_rupiah(sum(r['subtotal_biaya'] for r in baris))}"
        self.label_jumlah.setText(teks)
        self._tampilkan_indikator()
        self.stack.setCurrentIndex(self.HAL_TABEL if baris else self.HAL_TIDAK_ADA)
        if self.mode != self.MODE_LANTAI:
            self._rincian_tampil = []
        self._atur_lebar_panel()
        self._panel_bawaan()

    def _tampilkan_panel(self, tampil: bool):
        """Sembunyikan panel Rincian agar tabel memakai seluruh lebar (laptop / layar 1280 px)."""
        self.panel.setVisible(tampil)
        if tampil:
            self._panel_lebar = None
            self._atur_lebar_panel()

    def _atur_lebar_panel(self):
        """Mode Per Lantai: panel Rincian Perhitungan diperlebar (susunan RAP + backup volume)."""
        lebar = self.mode == self.MODE_LANTAI
        if getattr(self, "_panel_lebar", None) == lebar:
            return
        self._panel_lebar = lebar
        self.panel.setMaximumWidth(760 if lebar else 460)
        total = sum(self.splitter.sizes()) or 1160
        kanan = min(max(int(total * 0.4), 380), 760) if lebar else 320
        self.splitter.setSizes([total - kanan, kanan])

    def _panel_bawaan(self):
        """Panel kanan saat tidak ada baris dipilih. Mode Per Lantai: rincian perhitungan tiap lantai,
        dari lantai terbawah sampai penutup bangunan (atap / dak / plafon)."""
        if self.mode == self.MODE_LANTAI and self._rincian_tampil:
            self.panel.tampilkan_lantai(
                self._rincian_tampil, satu=self.combo_lantai.currentText() != SEMUA_LANTAI, warna=self._warna_kategori,
            )
        else:
            self.panel.kosongkan()

    # ---------------------------------------------------------------- KF-16 pengurutan

    def _klik_judul(self, kolom: int):
        """Klik judul kolom: urutkan naik, klik lagi turun, klik ketiga kembali ke urutan asal."""
        if self.mode == self.MODE_RINCI or (  # RAB rinci & rincian satu lantai mengikuti susunan bagian
            self.mode == self.MODE_LANTAI and self.combo_lantai.currentText() != SEMUA_LANTAI
        ):
            self._tampilkan_indikator()
            return
        lama = self._urut.get(self.mode)
        if lama is None or lama[0] != kolom:
            self._urut[self.mode] = (kolom, Qt.AscendingOrder)
        elif lama[1] == Qt.AscendingOrder:
            self._urut[self.mode] = (kolom, Qt.DescendingOrder)
        else:
            self._urut.pop(self.mode)
        self._isi_ulang()

    def _terurut(self, data: list, kunci: dict) -> list:
        urut = self._urut.get(self.mode)
        if not urut or urut[0] not in kunci:
            return list(data)
        return sorted(data, key=kunci[urut[0]], reverse=urut[1] == Qt.DescendingOrder)

    def _tampilkan_indikator(self):
        h = self.tabel.horizontalHeader()
        urut = self._urut.get(self.mode)
        h.setSortIndicatorShown(urut is not None)
        if urut:
            h.setSortIndicator(*urut)

    # ---------------------------------------------------------------- mode rekap

    def _isi_rekap(self, baris) -> int:
        t = self.tabel
        t.clearSpans()
        t.clear()
        tema.siapkan_tabel(
            t, ["NO", "URAIAN PEKERJAAN", "VOLUME", "SAT", "HARGA SATUAN", "JUMLAH HARGA", "%"],
            rata_kanan=(2, 4, 5, 6), tinggi_baris=38,
        )
        kelompok = kelompokkan(baris) if baris else []
        kunci = {1: lambda it: it["nama"].lower(), 2: lambda it: it["volume"], 3: lambda it: it["satuan"],
                 4: lambda it: it["harga"], 5: lambda it: it["jumlah"], 6: lambda it: it["jumlah"]}
        for k in kelompok:  # KF-16: urutkan item di dalam tiap kategori
            k["items"] = self._terurut(k["items"], kunci)
        total = sum(k["total"] for k in kelompok) or 1.0
        id_pekerjaan = {r["kode_ahsp"]: r["pekerjaan_id"] for r in baris}
        jumlah_baris = sum(len(k["items"]) + 2 for k in kelompok)
        t.setRowCount(jumlah_baris)
        r = 0
        n_item = 0
        for i, k in enumerate(kelompok, 1):
            warna = self._warna_kategori.get(k["kategori"], tema.W["teks"])
            t.setItem(r, 0, tema.sel(_romawi(i), warna=warna, tebal=True))
            t.setItem(r, 1, tema.sel(k["kategori"].upper(), warna=warna, tebal=True))
            t.setSpan(r, 1, 1, 6)
            r += 1
            for n, it in enumerate(k["items"], 1):
                n_item += 1
                pid = id_pekerjaan.get(it["kode"])
                t.setItem(r, 0, tema.sel(str(n), warna=tema.W["teks_samar"], data=("rekap", pid)))
                t.setItem(r, 1, tema.sel(it["nama"], tooltip=f"{it['kode']} — {it['nama']}"))
                t.setItem(r, 2, tema.sel(tema.format_angka(it["volume"], 2), "kanan"))
                t.setItem(r, 3, tema.sel(it["satuan"], "tengah", tema.W["teks_redup"]))
                t.setItem(r, 4, tema.sel(tema.format_rupiah(it["harga"]), "kanan", tema.W["teks_redup"]))
                t.setItem(r, 5, tema.sel(tema.format_rupiah(it["jumlah"]), "kanan", tebal=True))
                t.setItem(r, 6, tema.sel(f"{it['jumlah'] / total:.1%}".replace(".", ","), "kanan", tema.W["teks_samar"]))
                r += 1
            t.setItem(r, 1, tema.sel(f"Jumlah {k['kategori']}", "kanan", tema.W["teks_redup"]))
            t.setItem(r, 5, tema.sel(tema.format_rupiah(k["total"]), "kanan", warna, tebal=True))
            t.setItem(r, 6, tema.sel(f"{k['total'] / total:.1%}".replace(".", ","), "kanan", tema.W["teks_redup"]))
            r += 1
        tema.atur_lebar(t, 1, isi_konten=(0, 2, 3, 4, 5, 6))
        return n_item

    # ---------------------------------------------------------------- mode kebutuhan bahan

    def _isi_bahan(self, baris) -> int:
        t = self.tabel
        t.clearSpans()
        t.clear()
        tema.siapkan_tabel(
            t, ["NO", "BAHAN / TENAGA KERJA / ALAT", "KEBUTUHAN", "SAT", "PENYETARAAN", "HARGA DASAR", "JUMLAH"],
            rata_kanan=(2, 5, 6), tinggi_baris=40,
        )
        kb = kebutuhan_sumber_daya(baris, self.komponen()) if baris else {t_: [] for t_, _ in TIPE_SUMBER_DAYA}
        self._baris_bahan = baris
        pilihan_bahan = self._pilihan_bahan(baris)
        self._bahan = {}
        kunci = {1: lambda d: d["nama"].lower(), 2: lambda d: d["jumlah"], 3: lambda d: d["satuan"],
                 5: lambda d: d["harga"], 6: lambda d: d["biaya"]}
        grup = self._grup_bahan(kb, self.combo_pakai.currentData() or "gabung", kunci)
        pisah = sum(1 for g in grup if g[1].startswith("bahan")) == 2
        t.setRowCount(sum(len(g[3]) + 2 for g in grup) + (1 if pisah else 0))
        r = n = 0
        for label_grup, tipe, judul, items in grup:
            warna = tema.WARNA_TIPE.get(tipe.split("_")[0], tema.W["teks"])
            t.setItem(r, 0, tema.sel(label_grup, warna=warna, tebal=True))
            t.setItem(r, 1, tema.sel(judul.upper(), warna=warna, tebal=True))
            t.setSpan(r, 1, 1, 6)
            r += 1
            for j, d in enumerate(items, 1):
                n += 1
                self._bahan[(tipe, j)] = d
                t.setItem(r, 0, tema.sel(str(j), warna=tema.W["teks_samar"], data=("bahan", (tipe, j))))
                t.setItem(r, 1, tema.sel(d["nama"], tooltip=self._tip_pakai(d)))
                t.setItem(r, 2, tema.sel(angka_bahan(d["jumlah"]), "kanan", tebal=True))
                t.setItem(r, 3, tema.sel(d["satuan"], "tengah", tema.W["teks_redup"]))
                t.setItem(r, 4, tema.sel(d["keterangan"], warna=tema.W["teks_redup"], tooltip=d["keterangan"] or None))
                t.setItem(r, 5, tema.sel(tema.format_rupiah(d["harga"]), "kanan", tema.W["teks_redup"]))
                t.setItem(r, 6, tema.sel(tema.format_rupiah(d["biaya"]), "kanan"))
                slot = pilihan_bahan.get(d["nama"]) if tipe.startswith("bahan") else None
                if slot is not None and pisah and (slot in SLOT_BAHAN) != (tipe == "bahan_berulang"):
                    slot = None  # kayu & triplek bekisting hanya di baris berulang; bahan pekerjaan lain di habis pakai
                if slot is not None:  # nama bahan menjadi combo: klik untuk mengganti bahan ini
                    t.setCellWidget(r, 1, self._combo_ganti_bahan(slot, *pilihan_bahan["_pakai"][slot]))
                elif tipe == "bahan" and d["nama"].lower().startswith("paku") and bb.SLOT_KAYU in pilihan_bahan["_pakai"]:
                    t.item(r, 1).setToolTip(f"{d['nama']}: ukuran paku bekisting mengikuti kayu & triplek yang dipilih "
                                            "(panjangnya tidak melebihi tebal bahan yang disambung)")
                r += 1
            t.setItem(r, 1, tema.sel(f"Jumlah {judul.split(' (')[0].lower()}", "kanan", tema.W["teks_redup"]))
            t.setSpan(r, 1, 1, 5)  # teks jumlah memakai kolom kosong di sebelahnya
            t.setItem(r, 6, tema.sel(tema.format_rupiah(sum(d["biaya"] for d in items)), "kanan", warna, tebal=True))
            r += 1
            if pisah and tipe == "bahan_berulang":
                total = sum(d["biaya"] for g in grup if g[1].startswith("bahan") for d in g[3])
                t.setItem(r, 1, tema.sel("Jumlah bahan / material (A.1 + A.2)", "kanan", tema.W["teks"], tebal=True))
                t.setSpan(r, 1, 1, 5)
                t.setItem(r, 6, tema.sel(tema.format_rupiah(total), "kanan", warna, tebal=True))
                r += 1
        tema.atur_lebar(t, 1, isi_konten=(0, 2, 3, 4, 5, 6))
        if getattr(self, "_sorot_slot", None):  # setelah ganti bahan: baris bahan pengganti dipilih & digulir ke tampilan
            for i in range(t.rowCount()):
                w = t.cellWidget(i, 1)
                if isinstance(w, QComboBox) and w.property("slot") == self._sorot_slot:
                    t.selectRow(i)
                    t.scrollTo(t.model().index(i, 1), QAbstractItemView.PositionAtCenter)
                    break
        h = t.horizontalHeader()  # PENYETARAAN dibatasi (teks lengkap di tooltip) agar nama bahan / combo ganti terbaca
        if h.sectionSize(4) > LEBAR_SETARA:
            h.setSectionResizeMode(4, QHeaderView.Interactive)
            t.setColumnWidth(4, LEBAR_SETARA)
        if h.sectionSize(1) < 230:
            h.setSectionResizeMode(1, QHeaderView.Interactive)
            t.setColumnWidth(1, 230)
        return n

    def _grup_bahan(self, kb: dict, tampilan: str, kunci: dict) -> list:
        """[(label, tipe, judul, items)] Kebutuhan Bahan menurut tampilan: gabungan, pisah habis pakai & berulang
        (A.1 / A.2), atau hanya salah satunya (tanpa tenaga kerja & alat)."""
        grup = []
        for tipe, judul in TIPE_SUMBER_DAYA:
            items = kb.get(tipe) or []
            if tipe == "bahan" and tampilan != "gabung":
                habis, ulang = pisah_berulang(items, kb.get("besi"))
                pakai = max((d["pakai"] for d in ulang), default=0)
                if tampilan in ("pisah", "habis") and habis:
                    grup.append(("bahan", "Bahan habis pakai", habis))
                if tampilan in ("pisah", "berulang") and ulang:
                    judul_ulang = f"Bahan dipakai berulang (bekisting & perancah, {pakai}× pakai sesuai analisa HSPK)"
                    grup.append(("bahan_berulang", judul_ulang, ulang))
            elif tampilan in ("gabung", "pisah") and items:
                grup.append((tipe, judul, items))
        n_bahan = sum(1 for g in grup if g[0].startswith("bahan"))
        hasil, huruf, sub = [], iter("ABCD"), 0
        for tipe, judul, items in grup:
            if n_bahan == 2 and tipe.startswith("bahan"):
                sub += 1
                label = f"A.{sub}"
                if sub == 2:
                    next(huruf)
            else:
                label = next(huruf)
            hasil.append((label, tipe, judul, self._terurut(items, kunci)))
        return hasil

    @staticmethod
    def _tip_pakai(d: dict) -> str:
        if not d.get("pakai") or not d.get("jumlah_berulang"):
            return d["nama"]
        jb, n = d["jumlah_berulang"], d["pakai"]
        bagian = "" if jb >= d["jumlah"] - 1e-9 else f" ({angka_bahan(jb)} {d['satuan']} dari bekisting)"
        return (f"{d['nama']}: dipakai {n}×{bagian}. Analisa bekisting HSPK \"{n} kali pakai\": kebutuhan sudah dibagi "
                f"{n}; tanpa pemakaian ulang dibutuhkan {angka_bahan(jb * n)} {d['satuan']}.")

    def _baca_tampilan_pakai(self) -> str:
        return self._baca_pref(PREF_TAMPILAN_PAKAI, "gabung")

    @staticmethod
    def _baca_pref(kunci: str, bawaan: str) -> str:
        try:
            from database.preferensi_repository import get_pref

            return get_pref(kunci, bawaan) or bawaan
        except (sqlite3.Error, OSError):  # preferensi tidak terbaca: pilihan bawaan
            return bawaan

    def _ganti_kelompok_pengadaan(self, *_):
        try:
            from database.preferensi_repository import set_pref

            set_pref(PREF_KELOMPOK_PENGADAAN, self.combo_kelompok.currentData() or "tahap_lantai")
        except (sqlite3.Error, OSError):
            logging.getLogger(__name__).warning("Kelompok pengadaan gagal disimpan", exc_info=True)
        self._isi_ulang()

    def _isi_pengadaan(self, baris) -> int:
        """Pengadaan: jumlah beli (kemasan utuh) & biaya beli per tahap pekerjaan dan lantai (urutan pelaksanaan),
        per tahap, atau seluruh proyek sekaligus. Sisa kemasan suatu tahap dipakai tahap berikutnya."""
        t = self.tabel
        t.clearSpans()
        t.clear()
        tema.siapkan_tabel(t, ["NO", "BAHAN", "KEBUTUHAN", "SAT", "DIBELI (KEMASAN)", "BIAYA BELI", "SISA"],
                           rata_kanan=(2, 5, 6), tinggi_baris=38)
        kelompok = self.combo_kelompok.currentData() or "tahap_lantai"
        kom = self.komponen()
        grup = []  # (label, judul, kebutuhan kelompok, baris pembelian)
        if baris and kelompok == "proyek":
            kb = kebutuhan_sumber_daya(baris, kom)
            beli = [{"nama": d["nama"], "satuan": d["satuan"], "kebutuhan": d["jumlah"], "stok_awal": 0.0,
                     "kemasan": d["kemasan"], "dibeli": d["jumlah_beli"], "sisa": d["jumlah_beli"] - d["jumlah"],
                     "harga": d["harga"], "biaya_beli": d["biaya_beli"], "merk": d.get("merk") or "",
                     "keterangan": d["keterangan"]} for d in kb["bahan"]]
            grup.append(("A", "Seluruh proyek (beli sekaligus)", kb,
                         sorted(beli, key=lambda x: (-x["biaya_beli"], x["nama"]))))
        elif baris:
            th = kebutuhan_per_tahap(baris, kom, per_lantai=kelompok == "tahap_lantai")
            for g, beli in zip(th, jadwal_pengadaan(th), strict=True):
                if beli:  # tahap tanpa bahan (mis. pekerjaan tanpa analisa) tidak ditampilkan
                    judul = g["tahap"] + (f" · {g['lantai']}" if g["lantai"] else "")
                    grup.append((_romawi(g["nomor"]), judul, g["sumber_daya"], beli))
        kunci = {1: lambda x: x["nama"].lower(), 2: lambda x: x["kebutuhan"], 3: lambda x: x["satuan"],
                 5: lambda x: x["biaya_beli"], 6: lambda x: x["sisa"]}
        grup = [(lb, jd, kb, self._terurut(b, kunci)) for lb, jd, kb, b in grup]
        t.setRowCount(sum(len(g[3]) + 2 for g in grup) + (1 if grup else 0))
        self._pengadaan = {}
        warna = tema.WARNA_TIPE.get("bahan", tema.W["teks"])
        r = n = 0
        for gi, (label, judul, kb, beli) in enumerate(grup):
            self._pengadaan[("grup", gi)] = (judul, kb)
            t.setItem(r, 0, tema.sel(label, warna=warna, tebal=True, data=("grup_beli", gi)))
            t.setItem(r, 1, tema.sel(judul.upper(), warna=warna, tebal=True,
                                     tooltip="Pilih untuk melihat kebutuhan bahan, tenaga kerja, dan alat tahap ini"))
            t.setSpan(r, 1, 1, 6)
            r += 1
            for j, x in enumerate(beli, 1):
                n += 1
                self._pengadaan[("beli", (gi, j))] = x
                kemasan = teks_kemasan(x["kemasan"]) if x["kemasan"] else "– (stok tahap sebelumnya cukup)"
                t.setItem(r, 0, tema.sel(str(j), warna=tema.W["teks_samar"], data=("beli", (gi, j))))
                t.setItem(r, 1, tema.sel(x["nama"], tooltip=x["nama"] + (f" · merk: {x['merk']}" if x["merk"] else "")))
                t.setItem(r, 2, tema.sel(angka_bahan(x["kebutuhan"]), "kanan", tebal=True))
                t.setItem(r, 3, tema.sel(x["satuan"], "tengah", tema.W["teks_redup"]))
                t.setItem(r, 4, tema.sel(kemasan, warna=tema.W["teks"] if x["kemasan"] else tema.W["teks_samar"],
                                         tooltip=kemasan))
                t.setItem(r, 5, tema.sel(tema.format_rupiah(x["biaya_beli"]), "kanan"))
                t.setItem(r, 6, tema.sel(angka_bahan(x["sisa"]) if x["sisa"] > 1e-6 else "–", "kanan",
                                         tema.W["teks_redup"]))
                r += 1
            t.setItem(r, 1, tema.sel(f"Jumlah beli {judul}", "kanan", tema.W["teks_redup"]))
            t.setSpan(r, 1, 1, 4)
            t.setItem(r, 5, tema.sel(tema.format_rupiah(sum(x["biaya_beli"] for x in beli)), "kanan", warna, tebal=True))
            r += 1
        if grup:
            total = sum(x["biaya_beli"] for g in grup for x in g[3])
            t.setItem(r, 1, tema.sel("JUMLAH BIAYA BELI BAHAN (harga dasar, sebelum biaya umum & keuntungan)", "kanan",
                                     tema.W["teks"], tebal=True))
            t.setSpan(r, 1, 1, 4)
            t.setItem(r, 5, tema.sel(tema.format_rupiah(total), "kanan", warna, tebal=True))
        tema.atur_lebar(t, 1, isi_konten=(0, 2, 3, 4, 5, 6))
        h = t.horizontalHeader()
        if h.sectionSize(4) > LEBAR_KEMASAN:
            h.setSectionResizeMode(4, QHeaderView.Interactive)
            t.setColumnWidth(4, LEBAR_KEMASAN)
        return n

    def _ganti_tampilan_pakai(self, *_):
        try:
            from database.preferensi_repository import set_pref

            set_pref(PREF_TAMPILAN_PAKAI, self.combo_pakai.currentData() or "gabung")
        except (sqlite3.Error, OSError):  # preferensi gagal disimpan tidak menghalangi tampilan
            logging.getLogger(__name__).warning("Tampilan bahan berulang gagal disimpan", exc_info=True)
        self._isi_ulang()

    def _pilihan_bahan(self, baris: list) -> dict:
        """{nama bahan: slot} untuk bahan di Kebutuhan Bahan yang dapat diganti langsung, dan "_pakai": {slot: (kunci
        yang paling banyak dipakai, ada pilihan lain, [elemen_id])}. Kayu & triplek bekisting -> slot bahan
        bekisting; bahan utama suatu pekerjaan (bata, keramik, genteng, gypsum, cat, ...) -> slot pekerjaan itu."""
        pakai = {}
        for r in baris:
            kode = r.get("kode_ahsp") or ""
            urai = bb.urai_varian(kode)
            if urai:
                pasangan = ((bb.SLOT_KAYU, urai[1]), (bb.SLOT_TRIPLEK, urai[2]))
            elif kode_dasar(kode) in SLOT:
                sl = kode_dasar(kode)
                pasangan = ((sl, kode.split("~", 1)[1] if "~" in kode else SLOT[sl].bawaan),)
            else:
                continue
            for sl, kunci in pasangan:
                d = pakai.setdefault(sl, {"kunci": {}, "elemen": set()})
                d["kunci"][kunci] = d["kunci"].get(kunci, 0) + 1
                if r.get("elemen_id"):
                    d["elemen"].add(r["elemen_id"])
        if not pakai:
            return {"_pakai": {}}
        opsi = ringkasan_opsi()
        self._opsi_bahan = opsi
        hasil, calon = {"_pakai": {}}, {}
        for sl, d in pakai.items():
            kunci = max(d["kunci"], key=d["kunci"].get)
            hasil["_pakai"][sl] = (kunci, len(d["kunci"]) > 1, sorted(d["elemen"]))
            if sl in SLOT_BAHAN:
                for b in (bb.KAYU if sl == bb.SLOT_KAYU else bb.TRIPLEK):
                    calon.setdefault(b.nama, set()).add(sl)
                continue
            nama_opsi = {o.kunci: {n for n, *_ in (opsi.get(kode_varian(sl, o.kunci)) or {}).get("bahan", [])}
                         for o in SLOT[sl].opsi}
            semua = set.intersection(*nama_opsi.values()) if nama_opsi else set()
            kata = "".join(ch for ch in SLOT[sl].cari(kunci).label.split(" ")[0].lower() if ch.isalpha())
            for n in nama_opsi.get(kunci, set()) - semua:  # bahan pembeda pilihan itu, mis. "Bata ringan ..."
                kata_n = [w.strip("()") for w in n.lower().split()]
                cocok = kata_n and (kata_n[0] == kata or (len(kata_n) > 1 and kata_n[1] == kata and kata_n[0] not in (
                    "lem", "paku", "sekrup", "cat", "minyak", "baut")))  # "Lem kayu" bukan bahan kusen kayu
                if len(kata) >= 3 and cocok:  # mis. "bata", "keramik", "genteng" (bukan "K-250")
                    calon.setdefault(n, set()).add(sl)
        hasil.update({n: next(iter(sl)) for n, sl in calon.items() if len(sl) == 1})
        return hasil

    def _combo_ganti_bahan(self, slot: str, kunci: str, campur: bool, elemen: list) -> QComboBox:
        """Combo "Ganti dengan": pilihan bahan / pekerjaan pengganti beserta harganya. Berlaku untuk elemen yang
        tersaring (Hapus Saringan = seluruh proyek). Dapat diurungkan."""
        cb = QComboBox()
        cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(12)
        cb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        cb.view().setMinimumWidth(480)
        cb.wheelEvent = lambda e: e.ignore()  # roda mouse menggulir tabel, bukan mengganti bahan
        for o in SLOT[slot].opsi:
            data = self._opsi_bahan.get(kode_varian(slot, o.kunci)) or {}
            harga = data.get("dasar", data.get("harga"))
            teks = o.label + (f"  ·  {tema.format_rupiah(harga)}/{data.get('satuan', '')}" if harga else "")
            cb.addItem(teks, o.kunci)
            cb.setItemData(cb.count() - 1, teks, Qt.ToolTipRole)
        cb.setObjectName("gantiBahan")
        cb.setProperty("slot", slot)
        cb.setCurrentIndex(max(0, cb.findData(kunci)))
        lingkup = (f"{len(elemen)} elemen yang tersaring ({self.saring.ringkasan()})" if self.saring.aktif()
                   else "seluruh proyek")
        cb.setToolTip(f"Klik untuk mengganti bahan ini. {SLOT[slot].judul}: berlaku untuk {lingkup}. Harga, "
                      "kebutuhan bahan, dan total RAB dihitung ulang; dapat diurungkan (Ctrl+Z)."
                      + ("\nSebagian elemen memakai pilihan lain." if campur else ""))
        cb.currentIndexChanged.connect(lambda _i, c=cb, sl=slot, el=elemen: self._ganti_dari_kebutuhan(
            sl, c.currentData(), el))
        return cb

    def _ganti_dari_kebutuhan(self, slot: str, kunci: str, elemen: list):
        """Ganti bahan dari tab Kebutuhan Bahan: saringan aktif -> khusus elemen tersaring; tanpa saringan ->
        pilihan proyek."""
        label = SLOT[slot].cari(kunci).label
        if self.saring.aktif() and elemen:
            lingkup = self.saring.ringkasan()

            def aksi():
                return bool(simpan_material_elemen_banyak(elemen, {slot: kunci})["berubah"])
        else:
            lingkup = "seluruh proyek"

            def aksi():  # pilihan bahan lain proyek tetap (bukan kembali ke bawaan)
                return bool(ubah_pilihan(self.proyek_id, {slot: kunci})["berubah"])
        self._sorot_slot = slot  # baris bahan pengganti (nama & urutan bisa berubah) disorot setelah dimuat ulang
        pesan = self.terapkan_perubahan(aksi, f"Ganti {SLOT[slot].judul.lower()}: {label} ({lingkup})",
                                        f"{SLOT[slot].judul} → {label} ({lingkup})")
        self._sorot_slot = None
        if pesan:
            tema.toast(self, pesan)

    # ---------------------------------------------------------------- mode rinci

    def _isi_rinci(self, baris) -> int:
        t = self.tabel
        t.clearSpans()
        t.clear()
        tema.siapkan_tabel(
            t, ["NO", "URAIAN PEKERJAAN", "VOLUME", "SAT", "HARGA SATUAN", "JUMLAH HARGA"],
            rata_kanan=(2, 4, 5), tinggi_baris=36,
        )
        susunan = susun_rinci(baris, per_tipe_elemen=True) if baris else []
        t.setRowCount(sum(2 + sum(len(g["items"]) + (1 if g["judul"] else 0) for g in k["grup"]) for k in susunan))
        r = n_item = 0
        for i, k in enumerate(susunan, 1):
            warna = self._warna_kategori.get(k["kategori"], tema.W["teks"])
            t.setItem(r, 0, tema.sel(_romawi(i), warna=warna, tebal=True))
            t.setItem(r, 1, tema.sel(k["kategori"].upper(), warna=warna, tebal=True))
            t.setSpan(r, 1, 1, 5)
            r += 1
            nomor = 0
            for g in k["grup"]:
                if g["judul"]:
                    nomor += 1
                    t.setItem(r, 0, tema.sel(str(nomor), warna=tema.W["teks_redup"], tebal=True))
                    t.setItem(r, 1, tema.sel(g["judul"], tebal=True))
                    t.setItem(r, 5, tema.sel(tema.format_rupiah(g["total"]), "kanan", tema.W["teks_redup"]))
                    t.setSpan(r, 1, 1, 4)
                    r += 1
                for it in g["items"]:
                    n_item += 1
                    if g["judul"]:
                        no, label = "", f"      –  {it['label']}"
                    else:
                        nomor += 1
                        no, label = str(nomor), it["label"]
                    t.setItem(r, 0, tema.sel(no, warna=tema.W["teks_samar"],
                                             data=("rekap", (it["pekerjaan_id"], it.get("saring")))))
                    t.setItem(r, 1, tema.sel(label, tooltip=f"{it['kode']} — {it['label']}"))
                    t.setItem(r, 2, tema.sel(tema.format_angka(it["volume"], 2), "kanan"))
                    t.setItem(r, 3, tema.sel(it["satuan"], "tengah", tema.W["teks_redup"]))
                    t.setItem(r, 4, tema.sel(tema.format_rupiah(it["harga"]), "kanan", tema.W["teks_redup"]))
                    t.setItem(r, 5, tema.sel(tema.format_rupiah(it["jumlah"]), "kanan", tebal=True))
                    r += 1
            t.setItem(r, 1, tema.sel(f"Jumlah {k['kategori']}", "kanan", tema.W["teks_redup"]))
            t.setItem(r, 5, tema.sel(tema.format_rupiah(k["total"]), "kanan", warna, tebal=True))
            r += 1
        tema.atur_lebar(t, 1, isi_konten=(0, 2, 3, 4, 5))
        return n_item

    # ---------------------------------------------------------------- mode per lantai (KF-12)

    def komponen(self) -> dict:
        """Analisa (koefisien bahan/upah/alat) semua pekerjaan proyek, dimuat sekali per muat()."""
        if self._komponen is None:
            self._komponen = komponen_pekerjaan(r["pekerjaan_id"] for r in self._data)
        return self._komponen

    def _rincian_lantai(self, baris) -> list:
        self._rincian_tampil = rincian_per_lantai(baris, self.komponen())  # urut elevasi, untuk panel kanan
        return list(self._rincian_tampil)

    def _isi_lantai(self, baris) -> int:
        """Ringkasan semua lantai: biaya per kategori beserta beton, bekisting, dan besi (KF-12)."""
        t = self.tabel
        t.clearSpans()
        t.clear()
        tema.siapkan_tabel(
            t, ["NO", "LANTAI / KATEGORI PEKERJAAN", "ELEMEN", "BETON (m³)", "BEKISTING (m²)", "BESI (kg)",
                "JUMLAH HARGA", "%"],
            rata_kanan=(2, 3, 4, 5, 6, 7), tinggi_baris=36,
        )
        rekap = self._rincian_lantai(baris) if baris else []
        for x in rekap:
            x["ringkas"] = ringkas_lantai(x)
            per_kat = {}
            for r in x["baris"]:
                k = per_kat.setdefault(r["kategori"], {"beton": 0.0, "bekisting": 0.0, "besi": 0.0})
                kode = r.get("kode_ahsp") or ""
                kunci = ("beton" if kode.startswith(("BTN.", "LTK.")) else "bekisting" if kode.startswith("BSK.")
                         else "besi" if kode.startswith("BSI.") else None)
                if kunci:
                    k[kunci] += r["volume_pekerjaan"] or 0.0
            for k in x["kategori"]:
                k.update(per_kat.get(k["kategori"], {}))
        kunci_urut = {1: lambda x: x["lantai"].lower(), 2: lambda x: x.get("jumlah_elemen", 0),
                      3: lambda x: x["ringkas"]["beton"], 4: lambda x: x["ringkas"]["bekisting"],
                      5: lambda x: x["ringkas"]["besi"],
                      6: lambda x: x["total"], 7: lambda x: x["total"]}
        rekap = self._terurut(rekap, kunci_urut)
        for x in rekap:
            x["kategori"] = self._terurut(x["kategori"], {
                1: lambda k: k["kategori"].lower(), 3: lambda k: k.get("beton", 0), 4: lambda k: k.get("bekisting", 0),
                5: lambda k: k.get("besi", 0), 6: lambda k: k["total"], 7: lambda k: k["total"]})
        total = sum(x["total"] for x in rekap) or 1.0
        t.setRowCount(sum(1 + len(x["kategori"]) for x in rekap) + (1 if rekap else 0))

        def angka(v, d=2):
            return tema.format_angka(v, d) if v else "-"

        romawi = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV")
        r = 0
        for i, x in enumerate(rekap, 1):
            # nomor bagian RAP (I. PEKERJAAN TANAH, II. ...) mengikuti urutan baku, walau tabel diurutkan
            no_kat = {k: romawi[j] if j < len(romawi) else str(j + 1) for j, k in enumerate(
                sorted((k["kategori"] for k in x["kategori"]), key=urutan_kategori))}
            elev = "" if x["elevasi"] is None else f"  ·  elevasi {tema.format_angka(x['elevasi'], 2)} m"
            tip = "Pilih untuk melihat rincian perhitungan lantai ini di panel kanan; klik dua kali untuk tabel rinci"
            t.setItem(r, 0, tema.sel(str(i), warna=tema.W["aksen"], tebal=True, data=("lantai", x["lantai"])))
            t.setItem(r, 1, tema.sel(f"{x['lantai']}{elev}", warna=tema.W["aksen"], tebal=True, tooltip=tip))
            t.setItem(r, 2, tema.sel(f"{x['jumlah_elemen']} elemen", "kanan", tema.W["teks_redup"]))
            for c, kunci in ((3, "beton"), (4, "bekisting"), (5, "besi")):
                t.setItem(r, c, tema.sel(angka(x["ringkas"][kunci]), "kanan", tema.W["aksen"], tebal=True))
            t.setItem(r, 6, tema.sel(tema.format_rupiah(x["total"]), "kanan", tema.W["aksen"], tebal=True))
            t.setItem(r, 7, tema.sel(f"{x['total'] / total:.1%}".replace(".", ","), "kanan", tebal=True))
            r += 1
            for k in x["kategori"]:
                warna = self._warna_kategori.get(k["kategori"], tema.W["teks"])
                t.setItem(r, 0, tema.sel("", data=("kategori", (x["lantai"], k["kategori"]))))
                t.setItem(r, 1, tema.sel(f"      {no_kat[k['kategori']]}.  {judul_kategori(k['kategori'])}", warna=warna,
                                         tooltip="Pilih untuk melihat rincian & backup volume bagian ini di panel kanan"))
                for c, kunci in ((3, "beton"), (4, "bekisting"), (5, "besi")):
                    t.setItem(r, c, tema.sel(angka(k.get(kunci)), "kanan", tema.W["teks_redup"]))
                t.setItem(r, 6, tema.sel(tema.format_rupiah(k["total"]), "kanan"))
                t.setItem(r, 7, tema.sel(f"{k['total'] / total:.1%}".replace(".", ","), "kanan", tema.W["teks_samar"]))
                r += 1
        if rekap:
            t.setItem(r, 1, tema.sel(f"JUMLAH {len(rekap)} LANTAI", "kanan", tebal=True))
            for c, kunci in ((3, "beton"), (4, "bekisting"), (5, "besi")):
                t.setItem(r, c, tema.sel(angka(sum(x["ringkas"][kunci] for x in rekap)), "kanan", tebal=True))
            t.setItem(r, 6, tema.sel(tema.format_rupiah(sum(x["total"] for x in rekap)), "kanan", tebal=True))
            t.setItem(r, 7, tema.sel("100,0%", "kanan", tebal=True))
        tema.atur_lebar(t, 1, isi_konten=(0, 2, 3, 4, 5, 6, 7), minimum=300)  # judul bagian RAP tetap terbaca
        return len(rekap)

    def _isi_lantai_rinci(self, baris) -> int:
        """Rincian satu lantai: biaya per kategori, struktur beton per tipe, besi per diameter, bahan,
        tenaga kerja, alat (koefisien AHSP), dan RAB rinci lantai."""
        t = self.tabel
        t.clearSpans()
        t.clear()
        tema.siapkan_tabel(
            t, ["NO", "URAIAN", "VOLUME", "SAT", "KETERANGAN", "HARGA SATUAN", "JUMLAH HARGA"],
            rata_kanan=(2, 5, 6), tinggi_baris=34,
        )
        daftar = self._rincian_lantai(baris) if baris else []
        if not daftar:
            t.setRowCount(0)
            return 0
        x = daftar[0]
        isi = []  # (jenis, kolom...) disusun dulu, baru ditulis ke tabel

        def judul(no, teks, jumlah=None):
            isi.append(("judul", no, teks, jumlah))

        def item(no, uraian, volume=None, satuan="", ket="", harga=None, jumlah=None, data=None, warna=None,
                 tebal=False, tooltip=None):
            isi.append(("item", no, uraian, volume, satuan, ket, harga, jumlah, data, warna, tebal, tooltip))

        ring = ringkas_lantai(x)
        elev = "" if x["elevasi"] is None else f"  ·  elevasi {tema.format_angka(x['elevasi'], 2)} m"
        isi.append(("lantai", f"{x['lantai']}{elev}  ·  {x['jumlah_elemen']} elemen", x["total"]))

        judul("I", "REKAP BIAYA PER KATEGORI", x["total"])
        for k in x["kategori"]:
            persen = f"{k['total'] / (x['total'] or 1):.1%} lantai ini".replace(".", ",")
            item("", k["kategori"], ket=persen, jumlah=k["total"], warna=self._warna_kategori.get(k["kategori"]))

        if x["struktur"]:
            judul("II", "STRUKTUR BETON PER TIPE ELEMEN", sum(g["biaya"] for g in x["struktur"]))
            for n, g in enumerate(x["struktur"], 1):
                bagian = [f"{g['jumlah_elemen']} buah"] if g["jumlah_elemen"] else []
                if g["bekisting"]:
                    bagian.append(f"bekisting {tema.format_angka(g['bekisting'], 2)} m²")
                if g["besi"]:
                    bagian.append(f"besi {tema.format_angka(g['besi'], 1)} kg")
                if g["rasio"] is not None:
                    bagian.append(f"{tema.format_angka(g['rasio'], 0)} kg/m³" + ("" if rasio_wajar(g["rasio"]) else " ⚠ periksa"))
                item(str(n), f"{g['label']}  ·  beton {g['mutu']}", g["beton"], "m³", "  ·  ".join(bagian),
                     jumlah=g["biaya"], warna=None if rasio_wajar(g["rasio"]) else tema.W["peringatan"],
                     tooltip=None if rasio_wajar(g["rasio"]) else (
                         f"Rasio besi {tema.format_angka(g['rasio'], 0)} kg/m³ di luar rentang wajar "
                         f"{RASIO_WAJAR[0]:.0f}–{RASIO_WAJAR[1]:.0f} kg/m³. Periksa dimensi elemen di model IFC "
                         "atau konfigurasi tipe penulangannya."))
            for m in x["beton_mutu"]:
                item("", f"Total beton {m['mutu']}", m["volume"], "m³", tebal=True)
            if ring["bekisting"]:
                item("", "Total bekisting", ring["bekisting"], "m²", tebal=True)

        if x["besi"] or x["besi_rasio"]:
            judul("III", "KEBUTUHAN BESI TULANGAN PER DIAMETER")
            for n, k in enumerate(x["besi"], 1):
                item(str(n), f"{k['label']}  ·  {k['jenis']}", k["berat"], "kg",
                     f"{tema.format_angka(k['panjang'], 1)} m'  ·  {k['batang']} batang @ 12 m  ·  "
                     f"{tema.format_angka(k['berat_per_m'], 3)} kg/m'")
            if x["besi_rasio"] > 1e-9:
                item("", "Besi tanpa rincian diameter (asumsi rasio kg/m³)", x["besi_rasio"], "kg",
                     "elemen tanpa tipe penulangan", warna=tema.W["teks_redup"])
            item("", "Total besi", ring["besi"], "kg",
                 f"{sum(k['batang'] for k in x['besi'])} batang @ 12 m (yang berdiameter)", tebal=True)

        sd = x["sumber_daya"]
        romawi = iter(("IV", "V", "VI"))
        for tipe, nama in TIPE_SUMBER_DAYA:
            if not sd[tipe]:
                continue
            judul(next(romawi), f"KEBUTUHAN {nama.upper()} (KOEFISIEN AHSP)", sum(d["biaya"] for d in sd[tipe]))
            for n, d in enumerate(sd[tipe], 1):
                item(str(n), d["nama"], d["jumlah"], d["satuan"], d["keterangan"], d["harga"], d["biaya"])
        if sd["tanpa_analisa"]:
            item("", "Pekerjaan tanpa analisa (tidak masuk kebutuhan): " + ", ".join(sd["tanpa_analisa"]),
                 warna=tema.W["peringatan"])

        judul("VII", "RINCIAN PEKERJAAN (RAB RINCI LANTAI)", x["total"])
        for k in x["rinci"]:
            item("", k["kategori"].upper(), jumlah=k["total"], warna=self._warna_kategori.get(k["kategori"]), tebal=True)
            nomor = 0
            for g in k["grup"]:
                if g["judul"]:
                    nomor += 1
                    item(str(nomor), g["judul"], jumlah=g["total"], tebal=True)
                for it in g["items"]:
                    if not g["judul"]:
                        nomor += 1
                    item("" if g["judul"] else str(nomor), ("      –  " if g["judul"] else "") + it["label"],
                         it["volume"], it["satuan"], it["kode"], it["harga"], it["jumlah"],
                         data=("rekap", (it["pekerjaan_id"], it.get("saring"))))

        t.setRowCount(len(isi))
        n_item = 0
        for r, e in enumerate(isi):
            if e[0] == "lantai":
                t.setItem(r, 0, tema.sel("", data=("lantai", x["lantai"])))
                t.setItem(r, 1, tema.sel(e[1], warna=tema.W["aksen"], tebal=True))
                t.setSpan(r, 1, 1, 5)
                t.setItem(r, 6, tema.sel(tema.format_rupiah(e[2]), "kanan", tema.W["aksen"], tebal=True))
            elif e[0] == "judul":
                _, no, teks, jumlah = e
                t.setItem(r, 0, tema.sel(no, warna=tema.W["aksen"], tebal=True))
                t.setItem(r, 1, tema.sel(teks, warna=tema.W["aksen"], tebal=True))
                t.setSpan(r, 1, 1, 5)
                if jumlah is not None:
                    t.setItem(r, 6, tema.sel(tema.format_rupiah(jumlah), "kanan", tema.W["teks_redup"], tebal=True))
            else:
                _, no, uraian, volume, satuan, ket, harga, jumlah, data, warna, tebal, tooltip = e
                n_item += 1
                t.setItem(r, 0, tema.sel(no, warna=tema.W["teks_samar"], data=data))
                t.setItem(r, 1, tema.sel(uraian, warna=warna, tebal=tebal, tooltip=tooltip or uraian))
                if volume is not None:
                    t.setItem(r, 2, tema.sel(tema.format_angka(volume, 2), "kanan", tebal=tebal))
                t.setItem(r, 3, tema.sel(satuan, "tengah", tema.W["teks_redup"]))
                t.setItem(r, 4, tema.sel(ket, warna=tema.W["teks_redup"], tooltip=tooltip or ket or None))
                if harga is not None:
                    t.setItem(r, 5, tema.sel(tema.format_rupiah(harga), "kanan", tema.W["teks_redup"]))
                if jumlah is not None:
                    t.setItem(r, 6, tema.sel(tema.format_rupiah(jumlah), "kanan", tebal=True))
        tema.atur_lebar(t, 4, isi_konten=(0, 2, 3, 5, 6))  # keterangan (bekisting, besi, batang) melebar
        t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Interactive)
        t.setColumnWidth(1, 400)
        return n_item

    def _buka_lantai(self, nama: str):
        """Tampilkan rincian kebutuhan satu lantai (tetap di mode Per Lantai)."""
        i = self.combo_lantai.findText(nama)
        if i >= 0 and i != self.combo_lantai.currentIndex():
            self.combo_lantai.setCurrentIndex(i)  # memicu _isi_ulang

    # ---------------------------------------------------------------- mode detail

    def _isi_detail(self, baris) -> int:
        """Per Elemen: dikelompokkan per lantai (urut elevasi) lalu per jenis elemen (fondasi, kolom, balok, pelat,
        dinding, ...), masing-masing dengan baris judul berisi jumlah elemen dan biaya. Pengurutan kolom berlaku
        di dalam setiap kelompok. Pilih baris judul untuk ringkasan & kebutuhan bahan kelompok itu."""
        t = self.tabel
        t.clearSpans()
        t.clear()
        tema.siapkan_tabel(
            t, ["PEKERJAAN", "ELEMEN", "BAHAN ▾", "VOLUME ✎", "HARGA SATUAN ✎", "SUBTOTAL", "STATUS"],
            rata_kanan=(3, 4, 5), tinggi_baris=46,
        )
        kunci_urut = {
            0: lambda r: _nama_baris(r).lower(), 1: lambda r: (r["nama_elemen"] or "").lower(),
            2: lambda r: _bahan_baris(r)[1] or "", 3: lambda r: r["volume_pekerjaan"], 4: lambda r: r["harga_satuan"],
            5: lambda r: r["subtotal_biaya"],
            6: lambda r: (bool(r["diedit_manual"] or r.get("harga_manual")), bool(r.get("dimensi_manual"))),
        }
        kelompok = kelompok_lantai_jenis(baris)
        self._kelompok_detail = {}
        n_judul = sum(1 + len(g["jenis"]) for g in kelompok)
        t.setRowCount(len(baris) + n_judul)
        self._volume_terakhir = {}
        self._harga_terakhir = {}
        i = 0
        for g in kelompok:
            kunci_l = ("lantai_el", g["lantai"])
            self._kelompok_detail[kunci_l] = (g["lantai"], g["baris"])
            judul = (f"{g['lantai'].upper()}  —  {g['jumlah_elemen']} elemen  ·  "
                     f"{tema.format_rupiah(g['total'])}")
            t.setItem(i, 0, tema.sel(judul, warna=tema.W["aksen"], tebal=True, data=kunci_l,
                                     tooltip="Pilih untuk ringkasan & kebutuhan bahan lantai ini"))
            t.setSpan(i, 0, 1, 7)
            i += 1
            for j in g["jenis"]:
                kunci_j = ("jenis_el", (g["lantai"], j["jenis"]))
                self._kelompok_detail[kunci_j] = (f"{j['jenis']} · {g['lantai']}", j["baris"])
                t.setItem(i, 0, tema.sel(
                    f"    {j['jenis']}  —  {j['jumlah_elemen']} elemen  ·  {tema.format_rupiah(j['total'])}",
                    warna=tema.W["teks"], tebal=True, data=kunci_j,
                    tooltip=f"Pilih untuk ringkasan & kebutuhan bahan {j['jenis'].lower()} di {g['lantai']}"))
                t.setSpan(i, 0, 1, 7)
                i += 1
                for r in self._terurut(j["baris"], kunci_urut):
                    self._isi_baris_detail(i, r)
                    i += 1
        tema.atur_lebar(t, 0, isi_konten=(5, 6))
        h = t.horizontalHeader()
        h.setSectionResizeMode(1, QHeaderView.Interactive)
        t.setColumnWidth(1, 150)
        h.setSectionResizeMode(2, QHeaderView.Interactive)
        t.setColumnWidth(2, 210)
        h.setSectionResizeMode(3, QHeaderView.Fixed)
        t.setColumnWidth(3, 120)
        h.setSectionResizeMode(4, QHeaderView.Fixed)
        t.setColumnWidth(4, 148)
        return len(baris)

    def _isi_baris_detail(self, i: int, r: dict):
        t = self.tabel
        hid = r["hasil_id"]
        nama = _nama_baris(r)
        t.setItem(i, 0, tema.sel(
            "      " + nama, warna=self._warna_kategori.get(r["kategori"]),
            tooltip=f"{r['kategori']} — {nama}", data=("detail", hid),
        ))
        elemen = r["nama_elemen"] or ("Pekerjaan tambahan" if r.get("item_tambahan") else "-")
        t.setItem(i, 1, tema.sel(elemen, warna=tema.W["teks_redup"], tooltip=_label_elemen(r)))
        combo = self._combo_bahan(r)
        if combo is not None:
            t.setCellWidget(i, 2, combo)
        else:
            t.setItem(i, 2, tema.sel("–", "tengah", tema.W["teks_samar"],
                                     tooltip="Pekerjaan ini tidak punya pilihan bahan"))
        spin = SpinVolume(r["volume_pekerjaan"], r["satuan"])
        self._volume_terakhir[hid] = spin.value()
        spin.editingFinished.connect(
            lambda hid=hid, pid=r["pekerjaan_id"], sp=spin: self._volume_diubah(hid, pid, sp.value())
        )
        t.setCellWidget(i, 3, spin)
        harga = SpinHarga(r["harga_satuan"])
        self._harga_terakhir[hid] = harga.value()
        harga.editingFinished.connect(lambda hid=hid, sp=harga: self._harga_sel_diubah(hid, sp))
        t.setCellWidget(i, 4, harga)
        t.setItem(i, 5, tema.sel(tema.format_rupiah(r["subtotal_biaya"]), "kanan", tebal=True))
        t.setItem(i, 6, _sel_status(r["diedit_manual"], r.get("dimensi_manual"), r.get("harga_manual")))

    def _combo_bahan(self, r: dict):
        """Combo box bahan untuk baris pekerjaan yang punya pilihan material (mis. pasangan dinding), atau None.
        Mengganti bahan di sini hanya berlaku untuk elemen baris ini."""
        slot, kunci = _bahan_baris(r)
        if slot is None or not r.get("elemen_id"):
            return None
        cb = QComboBox()
        cb.setFocusPolicy(Qt.StrongFocus)  # roda mouse saat menggulir tabel tidak mengganti bahan
        cb.wheelEvent = lambda e: e.ignore()
        for o in SLOT[slot].opsi:
            cb.addItem(o.label, o.kunci)
            cb.setItemData(cb.count() - 1, o.label, Qt.ToolTipRole)
        cb.setCurrentIndex(max(0, cb.findData(kunci)))
        cb.setToolTip(f"Bahan {SLOT[slot].judul.lower()} untuk elemen ini saja. Harga, subtotal, kebutuhan bahan, "
                      "dan total RAB langsung dihitung ulang.")
        cb.currentIndexChanged.connect(
            lambda _i, c=cb, eid=r["elemen_id"], sl=slot, nm=r.get("nama_elemen") or "":
            self._ganti_bahan_elemen(eid, sl, c.currentData(), nm)
        )
        return cb

    def _ganti_bahan_elemen(self, elemen_id: int, slot: str, kunci: str, nama: str = ""):
        lama = ringkasan_biaya(self.proyek_id)
        sebelum = potret_proyek(self.proyek_id)
        try:
            simpan_material_elemen(elemen_id, {slot: kunci})
        except ValueError as e:
            tema.toast(self, str(e), "peringatan")
            self.muat()
            return
        label = SLOT[slot].cari(kunci).label
        self._catat(f"Ganti bahan {nama}: {label}".strip(), sebelum)
        kunci_baris = self._kunci_terpilih()
        self.muat()
        self._pilih_kunci(kunci_baris)
        self._umpan_balik_total(lama, f"{SLOT[slot].judul} {nama} → {label}")

    def _pesan_total(self, lama: dict, apa: str) -> str:
        """Pesan setelah bahan diganti: total RAB sebelum → sesudah, agar jelas perubahan ikut ke RAB."""
        baru = ringkasan_biaya(self.proyek_id)
        d = baru["dibulatkan"] - lama["dibulatkan"]
        arah = "naik" if d > 0 else "turun" if d < 0 else "tetap"
        selisih = f" ({arah} {tema.format_rupiah(abs(d))})" if d else ""
        return (f"{apa}. Total RAB {tema.format_rupiah(lama['dibulatkan'])} → "
                f"{tema.format_rupiah(baru['dibulatkan'])}{selisih}")

    def _umpan_balik_total(self, lama: dict, apa: str):
        tema.toast(self, self._pesan_total(lama, apa))

    def _baris_dari_id(self, hasil_id: int) -> int:
        for i in range(self.tabel.rowCount()):
            it = self.tabel.item(i, 0)
            if it is not None and it.data(Qt.UserRole) == ("detail", hasil_id):
                return i
        return -1

    def _volume_diubah(self, hasil_id: int, pekerjaan_id: int, volume_baru: float):
        r0 = self._index.get(hasil_id)
        lama = self._volume_terakhir.get(hasil_id, r0["volume_pekerjaan"] if r0 else volume_baru)
        if abs(volume_baru - lama) < 1e-9:
            return
        sebelum = potret_proyek(self.proyek_id)
        subtotal = update_volume_estimasi(hasil_id, pekerjaan_id, volume_baru)
        self._volume_terakhir[hasil_id] = volume_baru
        r = self._index.get(hasil_id)
        self._catat(f"Ubah volume {r['nama_pekerjaan'] if r else ''}".strip(), sebelum)
        if r is not None:
            r["volume_pekerjaan"] = volume_baru
            r["subtotal_biaya"] = subtotal
            r["diedit_manual"] = 1
            if volume_baru > 0:
                r["harga_satuan"] = subtotal / volume_baru
        i = self._baris_dari_id(hasil_id)
        if i >= 0 and r is not None:
            self.tabel.setItem(i, 5, tema.sel(tema.format_rupiah(subtotal), "kanan", tebal=True))
            self.tabel.setItem(i, 6, _sel_status(True, r.get("dimensi_manual"), r.get("harga_manual")))
        self._perbarui_ringkasan()
        self._tampilkan_rincian()

    # ---------------------------------------------------------------- KF-6 harga, catatan, riwayat

    def _catat(self, teks: str, sebelum: dict):
        """Masukkan perubahan yang sudah tersimpan ke riwayat undo/redo."""
        sesudah = potret_proyek(self.proyek_id)
        if sesudah != sebelum:
            self.riwayat.push(_PerintahPotret(self, teks, sebelum, sesudah))

    def _setelah_riwayat(self, pesan: str):
        self.muat()
        tema.toast(self, pesan)

    def kosongkan_riwayat(self, alasan: str) -> None:
        """B7: data proyek diubah dari luar halaman ini (mis. harga diterapkan ke semua proyek). Potret undo/redo
        lama tidak lagi sesuai (memulihkannya akan mengembalikan subtotal ke harga lama), jadi riwayat dikosongkan."""
        if self.riwayat.count():
            self.riwayat.clear()
            catat("riwayat", f"Riwayat urungkan dikosongkan: {alasan}", self.proyek_id)

    def _harga_sel_diubah(self, hasil_id: int, spin):
        nilai = spin.value()
        lama = self._harga_terakhir.get(hasil_id, nilai)
        if abs(nilai - lama) < 0.5:
            return
        if nilai <= 0:  # UC-03 alternatif A: tolak & kembalikan nilai semula
            spin.blockSignals(True)
            spin.setValue(lama)
            spin.blockSignals(False)
            tema.toast(self, "Harga satuan harus lebih besar dari nol", "peringatan")
            return
        self._harga_terakhir[hasil_id] = nilai
        self._harga_diubah([hasil_id], nilai)

    def _harga_diubah(self, hasil_ids, harga):
        """harga None = kembali ke harga master."""
        sebelum = potret_proyek(self.proyek_id)
        try:
            ubah_harga_baris(hasil_ids, harga)
        except NilaiTidakValid as e:
            tema.toast(self, str(e), "peringatan")
            return
        r = self._index.get(hasil_ids[0]) if hasil_ids else None
        nama = r["nama_pekerjaan"] if r else ""
        teks = f"Harga satuan {nama}" if harga is not None else f"Harga master {nama}"
        self._catat(teks, sebelum)
        terpilih = self._kunci_terpilih()
        self.muat()
        self._pilih_kunci(terpilih)
        tema.toast(self, "Perubahan berhasil disimpan")

    def _catatan_diubah(self, hasil_id: int, teks: str):
        sebelum = potret_proyek(self.proyek_id)
        try:
            ubah_catatan(hasil_id, teks)
        except NilaiTidakValid as e:
            tema.toast(self, str(e), "peringatan")
            return
        self._catat("Ubah catatan", sebelum)
        terpilih = self._kunci_terpilih()
        self.muat()
        self._pilih_kunci(terpilih)
        tema.toast(self, "Catatan disimpan")

    def _kunci_terpilih(self):
        baris = self.tabel.currentRow()
        it = self.tabel.item(baris, 0) if baris >= 0 else None
        return it.data(Qt.UserRole) if it else None

    def _pilih_kunci(self, kunci):
        if not kunci:
            return
        for i in range(self.tabel.rowCount()):
            it = self.tabel.item(i, 0)
            if it is not None and it.data(Qt.UserRole) == kunci:
                self.tabel.selectRow(i)
                self.tabel.scrollToItem(it, QTableWidget.PositionAtCenter)
                return

    # ---------------------------------------------------------------- rincian

    def _tampilkan_rincian(self):
        baris = self.tabel.currentRow()
        it = self.tabel.item(baris, 0) if baris >= 0 else None
        data = it.data(Qt.UserRole) if it else None
        if not data or not self.tabel.selectedItems():
            self._panel_bawaan()
            return
        jenis, kunci = data
        if jenis in ("lantai", "kategori"):
            lantai, kategori = (kunci, None) if jenis == "lantai" else kunci
            terpilih = [x for x in self._rincian_tampil if x["lantai"] == lantai]
            if terpilih:
                self.panel.tampilkan_lantai(terpilih, satu=True, warna=self._warna_kategori,
                                            semua=self._rincian_tampil, kategori=kategori)
            else:
                self._panel_bawaan()
        elif jenis == "beli" and ("beli", kunci) in getattr(self, "_pengadaan", {}):
            self.panel.tampilkan_beli(self._pengadaan[("beli", kunci)])
        elif jenis == "grup_beli" and ("grup", kunci) in getattr(self, "_pengadaan", {}):
            self.panel.tampilkan_tahap(*self._pengadaan[("grup", kunci)])
        elif jenis == "bahan" and kunci in getattr(self, "_bahan", {}):
            self.panel.tampilkan_bahan(self._bahan[kunci], self.combo_lantai.currentText())
        elif jenis in ("lantai_el", "jenis_el") and (jenis, kunci) in getattr(self, "_kelompok_detail", {}):
            judul, baris_g = self._kelompok_detail[(jenis, kunci)]
            self.panel.tampilkan_kelompok(judul, baris_g, self.komponen(), per_jenis=jenis == "lantai_el")
        elif jenis == "detail" and kunci in self._index:
            r = self._index[kunci]
            self.panel.tampilkan_elemen(
                r, [x for x in self._data if r.get("elemen_id") and x["elemen_id"] == r["elemen_id"]], self.komponen())
        elif jenis == "rekap" and kunci is not None:
            # RAB Rinci / rincian lantai: hanya baris tipe elemen yang dipilih, bukan semua tipe pekerjaan itu
            pid, saring = kunci if isinstance(kunci, tuple) else (kunci, None)
            lantai = self.combo_lantai.currentText()  # KF-12: ikut filter lantai
            baris_pekerjaan = [r for r in self._data if r["pekerjaan_id"] == pid and self._cocok(r, "", lantai)
                               and self.saring.cocok(r) and cocok_saring(r, saring)]
            self.panel.tampilkan_pekerjaan(pid, baris_pekerjaan, self.komponen())
        else:
            self._panel_bawaan()

    # ---------------------------------------------------------------- KF-19 ubah dimensi

    def _klik_ganda(self, baris: int, kolom: int):
        if self.mode == self.MODE_LANTAI:
            it = self.tabel.item(baris, 0)
            data = it.data(Qt.UserRole) if it else None
            if data and data[0] == "lantai":
                self._buka_lantai(data[1])
            elif data and data[0] == "kategori":
                self._buka_lantai(data[1][0])
            return
        if self.mode != self.MODE_DETAIL or kolom != 1:
            return
        it = self.tabel.item(baris, 0)
        data = it.data(Qt.UserRole) if it else None
        r = self._index.get(data[1]) if data else None
        if r and r.get("elemen_id") and kolom_dimensi_elemen(r)[0]:
            self.ubah_dimensi(r["elemen_id"])

    def ubah_dimensi(self, elemen_id: int):
        """UC-03 langkah 7-12: dialog dimensi -> konfirmasi -> hitung ulang QTO elemen."""
        elemen = ambil_elemen(elemen_id)
        if elemen is None:
            QMessageBox.warning(self, "Ubah Dimensi", "Elemen tidak ditemukan. Hasil estimasi dimuat ulang.")
            self.muat()
            return
        manual = sum(1 for r in self._data if r["elemen_id"] == elemen_id and (r["diedit_manual"] or r.get("harga_manual")))
        sebelum = potret_proyek(self.proyek_id)
        dialog = DimensiDialog(elemen, manual, self)
        if dialog.exec() != DimensiDialog.Accepted:
            return
        self._catat(f"Ubah dimensi {elemen.get('nama') or ''}".strip(), sebelum)
        self.muat()
        self._pilih_elemen(elemen_id)
        tema.toast(self, "Perubahan berhasil disimpan, QTO elemen dihitung ulang")

    def _pilih_elemen(self, elemen_id: int):
        if self.mode != self.MODE_DETAIL:
            return
        for i in range(self.tabel.rowCount()):
            it = self.tabel.item(i, 0)
            data = it.data(Qt.UserRole) if it else None
            r = self._index.get(data[1]) if data else None
            if r and r["elemen_id"] == elemen_id:
                self.tabel.selectRow(i)
                self.tabel.scrollToItem(it, QTableWidget.PositionAtCenter)
                return

    # ---------------------------------------------------------------- aksi

    def _jalankan_estimasi(self) -> bool:
        sebelum = potret_proyek(self.proyek_id)
        try:
            r = jalankan_di_latar(
                self, "Membaca elemen & menghitung kuantitas...", jalankan_estimasi,
                self.proyek_id, pakai_progress=True,
            )
        except Exception as e:
            tampilkan_galat(self, "Parsing Gagal", e, "Hitung ulang dari IFC", self.proyek_id)
            return False
        self._catat("Hitung ulang dari IFC", sebelum)
        self.muat()
        tampilkan_hasil_proses(self, "Hasil Estimasi", r)
        return True

    def _hitung_ulang(self):
        manual = sum(1 for r in self._data if r["diedit_manual"])
        dimensi = len({r["elemen_id"] for r in self._data if r.get("dimensi_manual")})
        kotak = QMessageBox(self)
        kotak.setIcon(QMessageBox.Question)
        kotak.setWindowTitle("Hitung Ulang dari IFC")
        kotak.setText("Baca ulang file IFC dan hitung ulang seluruh kuantitas?")
        info = "Harga satuan terbaru juga ikut dipakai."
        if dimensi:
            info = f"Dimensi {dimensi} elemen yang diubah manual akan kembali ke dimensi model. " + info
        if manual:
            info = f"{manual} volume yang diedit manual akan diganti hasil perhitungan ulang. " + info
        kotak.setInformativeText(info)
        btn_ya = kotak.addButton("Hitung Ulang", QMessageBox.AcceptRole)
        kotak.addButton("Batal", QMessageBox.RejectRole)
        kotak.exec()
        if kotak.clickedButton() is btn_ya:
            self._jalankan_estimasi()

    def _esc(self):
        """Esc: di mode 3D batal pilih elemen lalu kembali ke RAB; di tabel RAB kembali ke daftar proyek."""
        if self.mode_3d:
            if not self._dialog_3d.esc():
                self.tutup_3d()
        else:
            self.minta_kembali.emit()

    def _fokus_cari(self):
        if self.mode_3d:
            self._dialog_3d.fokus_cari()
        elif self.baris_alat.isVisible():
            self.saring.fokus()

    def _pintasan_export(self):
        if self.btn_export.isEnabled():
            self._buka_export()

    def _buka_penulangan(self):
        sebelum = potret_proyek(self.proyek_id)
        dialog = PenulanganDialog(self.proyek_id, self)
        dialog.exec()
        if dialog.diubah:
            self._catat("Ubah tipe penulangan", sebelum)
            self.muat()
            tema.toast(self, "Pembesian dihitung ulang sesuai tipe penulangan")

    def _buka_biaya(self):
        sebelum = potret_proyek(self.proyek_id)
        dialog = BiayaDialog(self.proyek_id, self)
        dialog.exec()
        if dialog.diubah:
            self._catat("Ubah biaya pendukung & PPN", sebelum)
            self._perbarui_ringkasan()
            tema.toast(self, "Biaya pendukung & PPN diperbarui")

    # ---------------------------------------------------------------- KF-7 / KF-9 proyek

    def _simpan_file(self):
        simpan_file_proyek(self, self.proyek_id)

    def _duplikat(self):
        hasil = duplikat(self, self.proyek_id)
        if hasil:
            tema.toast(self, f'Proyek "{hasil[1]}" dibuat')
            self.minta_buka_proyek.emit(*hasil)

    def _ubah_info(self):
        sebelum = potret_proyek(self.proyek_id)
        dialog = InfoProyekDialog(self.proyek_id, self)
        if dialog.exec() != InfoProyekDialog.Accepted:
            return
        self._catat("Ubah info proyek", sebelum)
        p = get_proyek(self.proyek_id) or {}
        self.nama_proyek = p.get("nama_proyek") or self.nama_proyek
        self.label_judul.setText(self.nama_proyek)
        if dialog.ifc_berubah:
            self._jalankan_estimasi()
        else:
            self.muat()
            tema.toast(self, "Info proyek disimpan")

    def _buka_parameter(self):
        manual = sum(1 for r in self._data if r["diedit_manual"])
        sebelum = potret_proyek(self.proyek_id)
        dialog = ParameterDialog(self.proyek_id, manual, self)
        if dialog.exec() != ParameterDialog.Accepted or not dialog.diubah:
            return
        self._catat("Ubah parameter aturan", sebelum)
        self.muat()
        tema.toast(self, "Parameter disimpan, kuantitas dihitung ulang")

    def _buka_katalog(self):
        sebelum = potret_proyek(self.proyek_id)
        lantai = [x for x in daftar_lantai(self._data) if x != TANPA_LANTAI] if self._data else []
        dialog = KatalogDialog(self.proyek_id, lantai, self)
        dialog.exec()
        if not dialog.ditambah:
            return
        self._catat(f"Tambah {len(dialog.ditambah)} item dari katalog", sebelum)
        self.muat()
        tema.toast(self, f"{len(dialog.ditambah)} item katalog ditambahkan ke RAB")

    def _hapus_item(self, hasil_id: int):
        if not tema.tanya(self, "Hapus Item", "Hapus item tambahan ini dari RAB?", ya="Ya, Hapus"):
            return
        sebelum = potret_proyek(self.proyek_id)
        hapus_item(hasil_id)
        self._catat("Hapus item tambahan", sebelum)
        self.muat()
        tema.toast(self, "Item tambahan dihapus")

    def _buka_material(self):
        lama = ringkasan_biaya(self.proyek_id)
        sebelum = potret_proyek(self.proyek_id)
        dialog = MaterialDialog(self.proyek_id, self._data, self)
        if dialog.exec() != MaterialDialog.Accepted or not dialog.diubah:
            return
        self._catat("Ganti bahan proyek", sebelum)
        self.muat()
        self._umpan_balik_total(lama, f"Bahan diganti ({dialog.hasil['baris']} baris RAB)")

    def _buka_jenis(self, elemen_id: int | None = None):
        """Koreksi jenis elemen lain (cladding, kisi, talang, sanitair, ... atau tidak dihitung); satu langkah urungkan."""
        from estimasi_service import ubah_jenis_elemen
        from gui.jenis_dialog import JenisElemenDialog

        dialog = JenisElemenDialog(self.proyek_id, self, pilih=elemen_id or None)
        perubahan = dialog.perubahan if dialog.exec() == JenisElemenDialog.Accepted else {}
        dialog.deleteLater()
        if not perubahan:
            return
        n = len(perubahan)
        pesan = self.terapkan_perubahan(lambda: bool(ubah_jenis_elemen(self.proyek_id, perubahan)["berubah"]),
                                        f"Ubah jenis {n} elemen", f"Jenis {n} elemen dikoreksi")
        if pesan:
            tema.toast(self, pesan)

    def _buka_material_elemen(self, elemen_id: int, nama: str = ""):
        lama = ringkasan_biaya(self.proyek_id)
        sebelum = potret_proyek(self.proyek_id)
        dialog = MaterialElemenDialog(elemen_id, nama, self)
        if dialog.exec() != MaterialElemenDialog.Accepted or not dialog.diubah:
            return
        self._catat(f"Ganti bahan elemen {nama}".strip(), sebelum)
        kunci = self._kunci_terpilih()
        self.muat()
        self._pilih_kunci(kunci)
        self._umpan_balik_total(lama, f"Bahan {nama} diganti".replace("  ", " "))

    # ---------------------------------------------------------------- Model 3D

    @property
    def mode_3d(self) -> bool:
        return self._dialog_3d is not None and self._tumpuk.currentWidget() is self._dialog_3d

    def _pintasan_3d(self):
        if self.mode_3d:
            self.tutup_3d()
        elif self.btn_3d.isEnabled():
            self._buka_3d()

    def _buka_3d(self):
        """Masuk mode Model 3D: klik elemen untuk melihat kebutuhan biayanya (gui/penampil3d.py). Model dibaca
        sekali; masuk lagi berikutnya langsung tampil dengan data RAB terbaru (perubahan di tabel ikut terlihat)."""
        proyek = get_proyek(self.proyek_id) or {}
        path = proyek.get("path_file_ifc")
        if self._dialog_3d is not None and getattr(self._dialog_3d, "path_ifc", None) != path:
            self._tumpuk.removeWidget(self._dialog_3d)  # file IFC proyek diganti: bentuk 3D dibaca ulang
            self._dialog_3d.deleteLater()
            self._dialog_3d = None
        if self._dialog_3d is None:
            try:
                from gui.penampil3d import buka_penampil
            except ImportError as e:  # modul Qt Quick 3D tidak terpasang
                tema.toast(self, f"Penampil 3D tidak tersedia: {e}", "peringatan")
                return
            tampilan = buka_penampil(self, self.proyek_id, self.nama_proyek, path)
            if tampilan is None:
                return
            tampilan.path_ifc = path
            self._dialog_3d = tampilan
            self._tumpuk.addWidget(tampilan)
        self._dialog_3d.segarkan()
        self._tumpuk.setCurrentWidget(self._dialog_3d)
        self._dialog_3d.setFocus()

    def tutup_3d(self):
        """Kembali dari mode 3D ke tabel RAB. Perubahan dari mode 3D sudah tersimpan dan sudah dimuat di tabel."""
        if self.mode_3d:
            self._tumpuk.setCurrentWidget(self.halaman_rab)
            self.tabel.setFocus()

    def _segarkan_3d(self):
        if self.mode_3d:
            self._dialog_3d.segarkan()  # di mode RAB: disegarkan saat masuk mode 3D lagi

    def terapkan_perubahan(self, aksi, keterangan: str, ringkas: str):
        """Perubahan dari jendela lain (Model 3D): `aksi()` menyimpan perubahan dan mengembalikan True bila ada yang
        berubah. Masuk riwayat urungkan, tabel dimuat ulang. Return pesan total RAB sebelum → sesudah, atau None."""
        lama = ringkasan_biaya(self.proyek_id)
        sebelum = potret_proyek(self.proyek_id)
        if not aksi():
            return None
        self._catat(keterangan, sebelum)
        kunci = self._kunci_terpilih()
        self.muat()
        self._pilih_kunci(kunci)
        return self._pesan_total(lama, ringkas)

    def lihat_elemen(self, nama: str, elemen_id: int | None = None):
        """Tampilkan baris RAB satu elemen: mode Per Elemen, semua kategori & lantai, jenis elemen itu dicentang dan
        radio nama elemennya dipilih."""
        for combo in (self.combo_kategori, self.combo_lantai):
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)
        self.grup_mode.button(self.MODE_DETAIL).setChecked(True)
        r = next((x for x in self._data if elemen_id and x.get("elemen_id") == elemen_id), None) or next(
            (x for x in self._data if x.get("elemen_id") and x.get("nama_elemen") == nama), None)
        if r is not None:
            self.saring.pilih_elemen(r["elemen_id"], jenis_elemen(r))
        self.tutup_3d()
        self._isi_ulang()

    def _buka_export(self):
        dialog = ExportDialog(self.proyek_id, self.nama_proyek, self)
        dialog.exec()
        dialog.deleteLater()  # jangan menumpuk dialog (dan data export-nya) setiap kali Export dibuka


class PanelRincian(QFrame):
    """Panel kanan: jejak perhitungan baris terpilih."""

    minta_harga = Signal(object)
    minta_ubah_dimensi = Signal(int)  # elemen_id
    minta_harga_baris = Signal(object, object)  # [hasil_id], harga (None = harga master)
    minta_catatan = Signal(int, str)  # hasil_id, teks
    minta_material_elemen = Signal(int, str)  # elemen_id, nama elemen
    minta_jenis_elemen = Signal(int)  # elemen_id elemen lain (koreksi jenis)
    minta_hapus_item = Signal(int)  # hasil_id item tambahan katalog

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self.setMinimumWidth(300)
        self.setMaximumWidth(460)
        luar = QVBoxLayout(self)
        luar.setContentsMargins(0, 0, 0, 0)
        self._gulir = QScrollArea()
        self._gulir.setWidgetResizable(True)
        self._gulir.setFrameShape(QFrame.NoFrame)
        self._gulir.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        luar.addWidget(self._gulir)
        self._isi = QWidget()
        self._isi.setObjectName("isiPanel")
        self._gulir.setWidget(self._isi)
        self._lay = QVBoxLayout(self._isi)
        self._lay.setContentsMargins(18, 16, 18, 16)
        self._lay.setSpacing(10)
        self.kosongkan()

    def _bersihkan(self):
        tema.kosongkan_layout(self._lay)
        QTimer.singleShot(0, self._sesuaikan_tinggi)

    def _sesuaikan_tinggi(self):
        """QScrollArea memakai minimumSizeHint, yang tidak memperhitungkan teks terbungkus.
        Tinggi minimum isi disetel dari heightForWidth agar rumus panjang tidak terpotong
        melainkan panel bisa digulir."""
        lebar = self._gulir.viewport().width()
        if lebar > 0:
            self._lay.activate()  # isi baru: layout harus aktif dulu, kalau tidak heightForWidth = -1
            tinggi = self._isi.heightForWidth(lebar)
            self._isi.setMinimumHeight(tinggi if tinggi > 0 else self._isi.minimumSizeHint().height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sesuaikan_tinggi()

    def kosongkan(self):
        self._bersihkan()
        self._lay.addWidget(tema.label("RINCIAN PERHITUNGAN", "bagian"))
        self._lay.addWidget(
            tema.label(
                "Pilih satu baris di tabel untuk melihat dimensi elemen, asal datanya, "
                "dan rumus yang dipakai rule engine.",
                "subjudul", wrap=True,
            )
        )
        self._lay.addStretch()

    def _baris_nilai(self, kiri: str, kanan: str, chip_teks: str | None = None):
        b = QHBoxLayout()
        b.setSpacing(8)
        kiri_l = tema.label(kiri, "formLabel")
        kiri_l.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        b.addWidget(kiri_l, alignment=Qt.AlignTop)
        # nilai panjang (mis. nama elemen Revit) dibungkus, tidak melebarkan panel
        kanan_l = tema.label(kanan, wrap=True)
        kanan_l.setAlignment(Qt.AlignRight | Qt.AlignTop)
        kanan_l.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        kanan_l.setToolTip(kanan)
        b.addWidget(kanan_l, stretch=1)
        if chip_teks:
            b.addWidget(tema.chip(chip_teks, JENIS_CHIP_SUMBER.get(chip_teks, "netral")))
        self._lay.addLayout(b)

    def _sumber_daya_lengkap(self, kb: dict):
        """Bahan (dengan penyetaraan satuan jual), tenaga kerja, dan alat, masing-masing dengan jumlah harganya."""
        for tipe, nama in TIPE_SUMBER_DAYA:
            items = kb.get(tipe) or []
            if not items:
                continue
            self._lay.addSpacing(4)
            judul = tema.label(f"{nama.upper()} · {tema.format_rupiah(sum(d['biaya'] for d in items))}", "formLabel")
            judul.setStyleSheet(f"color: {tema.WARNA_TIPE.get(tipe, tema.W['teks'])};")
            self._lay.addWidget(judul)
            for d in items:
                ket = d["keterangan"] if tipe == "bahan" else tema.format_rupiah(d["biaya"])
                self._baris_kecil(d["nama"], f"{angka_bahan(d['jumlah'])} {d['satuan']}", ket=ket)

    def tampilkan_beli(self, x: dict):
        """Rincian pembelian satu bahan di satu tahap: stok dari tahap sebelumnya, kekurangan, kemasan, sisa."""
        self._bersihkan()
        self._lay.addWidget(tema.label("PENGADAAN BAHAN", "bagian"))
        self._lay.addWidget(tema.label(x["nama"], "judulPanel", wrap=True))
        sat = x["satuan"]
        self._baris_nilai("Kebutuhan", f"{angka_bahan(x['kebutuhan'])} {sat}")
        if x["stok_awal"] > 1e-6:
            self._baris_nilai("Stok tahap sebelumnya", f"{angka_bahan(x['stok_awal'])} {sat}")
            self._baris_nilai("Kekurangan", f"{angka_bahan(max(0.0, x['kebutuhan'] - x['stok_awal']))} {sat}")
        self._baris_nilai("Dibeli", teks_kemasan(x["kemasan"]) if x["kemasan"] else "tidak perlu (stok cukup)")
        if x["kemasan"]:
            self._baris_nilai("Jumlah beli", f"{angka_bahan(x['dibeli'])} {sat}")
        self._baris_nilai("Harga dasar", f"{tema.format_rupiah(x['harga'])} / {sat}")
        self._baris_nilai("Biaya beli", tema.format_rupiah(x["biaya_beli"]))
        self._baris_nilai("Sisa", f"{angka_bahan(x['sisa'])} {sat}" if x["sisa"] > 1e-6 else "–")
        self._baris_nilai("Merk", x["merk"] or "– (isi di halaman Harga Satuan)")
        if x.get("keterangan"):
            self._baris_nilai("Penyetaraan", x["keterangan"])
        self._lay.addWidget(tema.label(
            "Kemasan dibeli utuh; sisanya dipakai tahap berikutnya (pembelian bertahap), sehingga yang dibeli hanya "
            "kekurangannya.", "infoKecil", wrap=True))
        self._lay.addStretch()

    def tampilkan_tahap(self, judul: str, kb: dict):
        """Kebutuhan satu tahap pekerjaan / lantai: bahan, tenaga kerja (OH), dan alat."""
        self._bersihkan()
        self._lay.addWidget(tema.label("KEBUTUHAN TAHAP", "bagian"))
        self._lay.addWidget(tema.label(judul, "judulPanel", wrap=True))
        total = sum(d["biaya"] for t, _ in TIPE_SUMBER_DAYA for d in kb.get(t, []))
        oh = sum(d["jumlah"] for d in kb.get("upah", []) if d["satuan"].lower() == "oh")
        self._baris_nilai("Jumlah harga dasar", tema.format_rupiah(total))
        if oh:
            self._baris_nilai("Tenaga kerja", f"{angka_bahan(oh)} OH")
        self._lay.addWidget(tema.garis())
        self._sumber_daya_lengkap(kb)
        self._lay.addStretch()

    def _daftar_kebutuhan(self, judul: str, baris: list, komponen: dict | None, maks: int = 14,
                          lengkap: bool = False):
        """Kebutuhan bahan (volume x koefisien analisa) untuk baris-baris ini, plus ringkas tenaga kerja. `lengkap`:
        semua bahan, setiap jenis tenaga kerja, dan alat beserta jumlah harganya (item pekerjaan RAB)."""
        if not komponen or not baris:
            return
        kb = kebutuhan_sumber_daya(baris, komponen)
        if not kb["bahan"] and not kb["upah"]:
            return
        if lengkap:
            self._lay.addWidget(tema.garis())
            lbl = tema.label(judul, "bagian", wrap=True)
            lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            self._lay.addWidget(lbl)
            self._sumber_daya_lengkap(kb)
            return
        self._lay.addWidget(tema.garis())
        lbl = tema.label(judul, "bagian", wrap=True)  # judul panjang dibungkus, panel tidak melebar
        lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self._lay.addWidget(lbl)
        for d in kb["bahan"][:maks]:
            self._baris_kecil(d["nama"], f"{angka_bahan(d['jumlah'])} {d['satuan']}", ket=d["keterangan"])
        if len(kb["bahan"]) > maks:
            self._lay.addWidget(tema.label(f"+{len(kb['bahan']) - maks} bahan lain", "infoKecil"))
        oh = sum(d["jumlah"] for d in kb["upah"] if d["satuan"].lower() == "oh")
        if oh:
            self._baris_kecil("Tenaga kerja (semua jenis)", f"{angka_bahan(oh)} OH", ket="orang-hari")

    def tampilkan_elemen(self, r: dict, baris_elemen: list | None = None, komponen: dict | None = None):
        """Urutan dari yang paling sering dicari: harga → bahan & kebutuhannya → detail perhitungan → catatan."""
        self._bersihkan()
        self._lay.addWidget(tema.label("RINCIAN ELEMEN", "bagian"))
        self._lay.addWidget(tema.label(r["nama_pekerjaan"], "judulPanel", wrap=True))
        kelas = r.get("kelas")
        label_kelas = LABEL.get(ElementType(kelas), kelas) if kelas in ElementType._value2member_map_ else (kelas or "-")
        info = QHBoxLayout()
        info.addWidget(tema.chip(r["kategori"] or "-", "netral"))
        if r.get("item_tambahan"):
            info.addWidget(tema.chip("Item tambahan", "info"))
        elif kelas:
            info.addWidget(tema.chip(label_kelas, "info"))
        if r["diedit_manual"]:
            info.addWidget(tema.chip("Volume diedit", "peringatan"))
        if r.get("dimensi_manual"):
            info.addWidget(tema.chip("Dimensi diubah", "peringatan"))
        info.addStretch()
        self._lay.addLayout(info)
        self._baris_nilai("Elemen", r["nama_elemen"] or "-")
        self._baris_nilai("Lantai", r["lantai"] or "-")

        # ---- harga
        self._lay.addWidget(tema.garis())
        self._baris_nilai("Volume", f"{tema.format_angka(r['volume_pekerjaan'], 3)} {r['satuan']}")
        self._baris_nilai("Harga satuan", tema.format_rupiah(r["harga_satuan"]))
        self._baris_nilai("Subtotal", tema.format_rupiah(r["subtotal_biaya"]))
        if r.get("harga_manual"):
            master = get_harga_satuan_pekerjaan(r["pekerjaan_id"])
            self._lay.addWidget(tema.label(
                f"Harga khusus baris ini. Harga normal (analisa): {tema.format_rupiah(master)}.", "peringatan", wrap=True,
            ))
            btn = tema.tombol("Kembalikan Harga Normal", "ghost", "ulang")
            btn.clicked.connect(lambda _=False, hid=r["hasil_id"]: self.minta_harga_baris.emit([hid], None))
            self._lay.addWidget(btn)

        # ---- bahan & kebutuhan bahan seluruh elemen (bata + plester + acian + cat ...)
        baris_elemen = [x for x in (baris_elemen or []) if x.get("elemen_id") == r.get("elemen_id")] or [r]
        slot, kunci = _bahan_baris(r)
        if slot:
            self._lay.addWidget(tema.garis())
            self._baris_nilai("Bahan", SLOT[slot].cari(kunci).label)
        judul = (f"KEBUTUHAN BAHAN ELEMEN INI ({len(baris_elemen)} pekerjaan)" if len(baris_elemen) > 1
                 else f"KEBUTUHAN BAHAN · {tema.format_angka(r['volume_pekerjaan'], 2)} {r['satuan']}")
        self._daftar_kebutuhan(judul, baris_elemen, komponen)
        if r.get("elemen_id") and any(_bahan_baris(x)[0] for x in baris_elemen):
            btn = tema.tombol("Bandingkan && Ganti Bahan...", "secondary", None,
                              "Bandingkan biaya dan kebutuhan semua pilihan bahan untuk elemen ini "
                              "(mis. bata merah vs bata ringan), lalu pilih")
            btn.clicked.connect(lambda _=False, eid=r["elemen_id"], nm=r.get("nama_elemen") or "":
                                self.minta_material_elemen.emit(eid, nm))
            self._lay.addSpacing(2)
            self._lay.addWidget(btn)

        if r.get("item_tambahan"):
            self._lay.addWidget(tema.garis())
            self._lay.addWidget(tema.label(
                "Pekerjaan tambahan dari katalog HSPK (tidak dihitung dari model). Ubah volumenya di kolom Volume; "
                "pekerjaan ini tetap ada saat estimasi dihitung ulang.", "infoKecil", wrap=True))
            hapus = tema.tombol("Hapus Item Tambahan", "danger")
            hapus.clicked.connect(lambda _=False, hid=r["hasil_id"]: self.minta_hapus_item.emit(hid))
            self._lay.addWidget(hapus)

        # ---- detail perhitungan (dimensi dari model + rumus)
        if r.get("elemen_id"):
            self._lay.addWidget(tema.garis())
            self._lay.addWidget(tema.label("DETAIL PERHITUNGAN", "bagian"))
            self._baris_nilai("Entitas IFC", r.get("ifc_type") or "-")
            if r.get("kode_tipe"):
                self._baris_nilai("Tipe", label_tipe(
                    r["kelompok_tipe"], r["kode_tipe"], (r["tipe_b_cm"] or 0) / 100 or None, (r["tipe_h_cm"] or 0) / 100
                ))
            if r.get("uraian") and r.get("diameter"):
                self._baris_nilai("Item", r["uraian"])
            try:
                sumber = json.loads(r.get("sumber_dimensi") or "{}")
            except ValueError:
                sumber = {}
            for kunci_d, nama, sat in LABEL_DIMENSI:
                nilai = r.get(kunci_d)
                if not nilai:
                    continue
                asal = sumber.get("volume" if kunci_d == "volume_elemen" else kunci_d)
                d = 1 if kunci_d == "kemiringan" else 3
                self._baris_nilai(nama, f"{tema.format_angka(nilai, d)} {sat}", LABEL_SUMBER.get(asal))
            rumus = tema.label(r.get("rumus") or "Tidak ada uraian rumus (hasil estimasi versi lama).", "rumus", wrap=True)
            rumus.setTextInteractionFlags(Qt.TextSelectableByMouse)
            rumus.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            self._lay.addWidget(rumus)
            if r["diedit_manual"]:
                self._lay.addWidget(tema.label(
                    f"Volume saat ini {tema.format_angka(r['volume_pekerjaan'], 3)} {r['satuan']} adalah hasil edit "
                    "manual, bukan hasil rumus di atas.", "peringatan", wrap=True))
            if kolom_dimensi_elemen(r)[0]:
                btn = tema.tombol("Ubah Dimensi", "secondary", "ulang",
                                  "Ubah dimensi elemen lalu hitung ulang kuantitas dan biayanya (KF-19)")
                btn.clicked.connect(lambda _=False, eid=r["elemen_id"]: self.minta_ubah_dimensi.emit(eid))
                self._lay.addSpacing(2)
                self._lay.addWidget(btn)
            if kelas == ElementType.LAINNYA.value:
                btn = tema.tombol("Ubah Jenis Elemen...", "secondary", "kubus",
                                  "Koreksi jenis elemen ini bila penamaan model tidak lazim (mis. panel terbaca kisi), "
                                  "atau kecualikan dari RAB")
                btn.clicked.connect(lambda _=False, eid=r["elemen_id"]: self.minta_jenis_elemen.emit(eid))
                self._lay.addWidget(btn)

        self._lay.addWidget(tema.garis())
        self._lay.addWidget(tema.label("CATATAN", "bagian"))
        edit = QLineEdit(r.get("catatan") or "")
        edit.setPlaceholderText("mis. sesuai gambar revisi 2, volume dari opname lapangan")
        edit.setMaxLength(500)
        btn = tema.tombol("Simpan Catatan", "secondary")
        btn.setEnabled(False)
        edit.textChanged.connect(lambda t, asli=(r.get("catatan") or ""), b=btn: b.setEnabled(t.strip() != asli))
        simpan = lambda _=False, hid=r["hasil_id"], e=edit: self.minta_catatan.emit(hid, e.text())  # noqa: E731
        btn.clicked.connect(simpan)
        edit.returnPressed.connect(simpan)
        self._lay.addWidget(edit)
        self._lay.addWidget(btn)
        self._lay.addStretch()

    def _baris_kecil(self, kiri: str, kanan: str, warna: str | None = None, tebal: bool = False, ket: str = ""):
        """Satu baris rincian: uraian (terbungkus) di kiri, nilai di kanan, keterangan kecil di bawahnya."""
        b = QHBoxLayout()
        b.setSpacing(8)
        kiri_l = tema.label(kiri, wrap=True)
        kiri_l.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        gaya = (f"color: {warna};" if warna else "") + ("font-weight: 600;" if tebal else "")
        if gaya:
            kiri_l.setStyleSheet(gaya)
        b.addWidget(kiri_l, stretch=1)
        kanan_l = tema.label(kanan)
        kanan_l.setAlignment(Qt.AlignRight | Qt.AlignTop)
        kanan_l.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
        if tebal:
            kanan_l.setStyleSheet("font-weight: 600;")
        b.addWidget(kanan_l, alignment=Qt.AlignTop)
        self._lay.addLayout(b)
        if ket:
            k = tema.label(ket, "infoKecil", wrap=True)
            k.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            self._lay.addWidget(k)

    def tampilkan_lantai(self, daftar: list, satu: bool = False, warna: dict | None = None, semua: list | None = None,
                         kategori: str | None = None):
        """Rincian perhitungan per lantai dengan susunan RAP (I. PEKERJAAN TANAH, II. PEKERJAAN BETON:
        1 Kolom K1 (20/25) — 12 buah: – Beton, – Bekisting, – Tulangan ...), urut dari lantai terbawah sampai
        penutup bangunan. satu=True: satu lantai, setiap item disertai backup volume (P × L × T × jumlah unit),
        perhitungan besi per diameter, bahan, tenaga kerja, dan alat. kategori: hanya bagian itu."""
        self._bersihkan()
        if not daftar:
            self.kosongkan()
            return
        warna = warna or {}
        semua = semua or daftar
        n = len(semua)
        angka = tema.format_angka
        MAKS_BACKUP = 8

        def label(teks, gaya, warna_teks=None, kiri=0):
            """Label terbungkus yang tidak melebarkan panel (angka di kanan tetap terlihat)."""
            lb = tema.label(teks, gaya, wrap=True)
            lb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            if warna_teks:
                lb.setStyleSheet(f"color: {warna_teks};")
            if kiri:
                lb.setContentsMargins(kiri, 0, 0, 0)
            self._lay.addWidget(lb)
            return lb

        def teks_backup(e, satuan):
            dim = [f"{h} {angka(v, 2)}" for h, v in (("P", e["panjang"]), ("L", e["lebar"]), ("T", e["tinggi"])) if v]
            if not dim and e["luas"]:
                dim = [f"Luas {angka(e['luas'], 2)} m²"]
            return (f"• {e['uraian']}: " + (" × ".join(dim) + "  ·  " if dim else "")
                    + f"{e['unit']} bh × {angka(e['per_unit'], 3)} = {angka(e['volume'], 3)} {satuan}")

        if kategori:
            judul = f"RINCIAN PERHITUNGAN · {judul_kategori(kategori)}"
        elif satu:
            judul = "RINCIAN PERHITUNGAN LANTAI"
        else:
            judul = f"RINCIAN PERHITUNGAN PER LANTAI ({n} LANTAI)"
        label(judul, "bagian")
        if not satu:
            label("Susunan RAP, urut dari lantai terbawah sampai penutup bangunan. Pilih lantai atau bagian "
                  "pekerjaan di tabel untuk melihat backup volume, perhitungan besi, bahan, dan tenaga kerja.", "infoKecil")
        lantai_penutup, unsur_penutup = penutup_bangunan(semua)

        for x in daftar:
            urutan = next((i for i, y in enumerate(semua, 1) if y["lantai"] == x["lantai"]), 1)
            self._lay.addWidget(tema.garis())
            label(x["lantai"].upper(), "judulPanel")
            elev = "" if x["elevasi"] is None else f"  ·  elevasi {angka(x['elevasi'], 2)} m"
            label(f"Lantai {urutan} dari {n}{elev}  ·  {x['jumlah_elemen']} elemen", "infoKecil")
            self._baris_kecil("Biaya langsung lantai", tema.format_rupiah(x["total"]), tebal=True)

            # RAB lantai gaya RAP
            for bag in rab_lantai(x):
                if kategori and bag["kategori"] != kategori:
                    continue
                self._lay.addSpacing(6)
                self._baris_kecil(f"{bag['no']}  {bag['judul']}", tema.format_rupiah(bag["total"]),
                                  warna=warna.get(bag["kategori"], tema.W["aksen"]), tebal=True)
                for g in bag["grup"]:
                    if g["judul"]:
                        self._lay.addSpacing(2)
                        self._baris_kecil(f"{g['no']}   {g['judul']}", tema.format_rupiah(g["total"]), tebal=True)
                    for it in g["items"]:
                        awal = "      –  " if g["judul"] else f"{it['no']}   "
                        ket = ""
                        if satu:
                            ket = (f"{angka(it['volume'], 3)} {it['satuan']} × {tema.format_rupiah(it['harga'])} = "
                                   f"{tema.format_rupiah(it['jumlah'])}  ·  {it['kode']}")
                        self._baris_kecil(awal + it["uraian"], f"{angka(it['volume'], 2)} {it['satuan']}", ket=ket)
                        if not satu:
                            continue
                        for e in it["backup"][:MAKS_BACKUP]:
                            label(teks_backup(e, it["satuan"]), "infoKecil", kiri=18)
                        if len(it["backup"]) > MAKS_BACKUP:
                            label(f"+ {len(it['backup']) - MAKS_BACKUP} kelompok elemen lain (lengkap di export Excel)",
                                  "infoKecil", kiri=18)
                        if it["satuan"] == "kg" and it["backup"] and it["backup"][0]["rumus"]:
                            rm = label("Contoh rumus: " + it["backup"][0]["rumus"], "rumus", kiri=18)
                            rm.setTextInteractionFlags(Qt.TextSelectableByMouse)
            if kategori:
                continue

            # struktur: beton per mutu, bekisting, besi per diameter
            rs = ringkas_lantai(x)
            if rs["beton"] or rs["besi"]:
                self._lay.addSpacing(6)
                label("REKAP STRUKTUR & KEBUTUHAN BESI PER DIAMETER", "formLabel")
                for m in x["beton_mutu"]:
                    self._baris_kecil(f"Beton {m['mutu']}", f"{angka(m['volume'], 3)} m³")
                if rs["bekisting"]:
                    self._baris_kecil("Bekisting", f"{angka(rs['bekisting'], 2)} m²")
                for k in x["besi"]:
                    self._baris_kecil(
                        f"Besi {k['label']} ({k['jenis']})", f"{angka(k['berat'], 2)} kg",
                        ket=f"{angka(k['berat'], 2)} kg ÷ {angka(k['berat_per_m'], 3)} kg/m' = "
                            f"{angka(k['panjang'], 1)} m' → {k['batang']} batang @ 12 m",
                    )
                if x["besi_rasio"] > 1e-9:
                    self._baris_kecil("Besi asumsi rasio (tanpa diameter)", f"{angka(x['besi_rasio'], 2)} kg")
                if rs["besi"]:
                    self._baris_kecil("Total besi", f"{angka(rs['besi'], 2)} kg", tebal=True,
                                      ket=(f"rasio {angka(rs['besi'] / rs['beton'], 0)} kg/m³ beton" if rs["beton"] else ""))
                for g in x["struktur"]:
                    if not rasio_wajar(g["rasio"]):
                        label(f"⚠ {g['label']}: rasio besi {angka(g['rasio'], 0)} kg/m³ di luar "
                              f"{RASIO_WAJAR[0]:.0f}–{RASIO_WAJAR[1]:.0f} kg/m³, periksa dimensi di model.", "peringatan")

            # bahan, tenaga kerja, alat (AHSP)
            for tipe, nama in TIPE_SUMBER_DAYA:
                items = x["sumber_daya"][tipe]
                if not items or (not satu and tipe != "bahan"):
                    continue
                tampil = items if satu else items[:6]
                self._lay.addSpacing(6)
                label(nama.upper() + ("" if satu else " UTAMA") + " (VOLUME × KOEFISIEN AHSP)", "formLabel")
                for d in tampil:
                    ket = rumus_zak(d["jumlah"], d["keterangan"], lambda x: angka(x, 2)) if "zak" in d["keterangan"] else ""
                    self._baris_kecil(d["nama"], f"{angka(d['jumlah'], 2)} {d['satuan']}", ket=ket)
                if len(items) > len(tampil):
                    label(f"+ {len(items) - len(tampil)} bahan lain", "infoKecil")

            # penutup bangunan
            unsur = unsur_penutup if x["lantai"] == lantai_penutup else penutup_lantai(x)
            if unsur and (x["lantai"] == lantai_penutup or satu):
                self._lay.addSpacing(6)
                label("PENUTUP BANGUNAN" if x["lantai"] == lantai_penutup else "ATAP / PLAFON DI LANTAI INI", "formLabel")
                for jenis, uraian in unsur:
                    self._baris_kecil(jenis, "", tebal=True, ket=uraian)

        if not satu and lantai_penutup is None:
            self._lay.addWidget(tema.garis())
            label("Model tidak memuat atap, dak beton, maupun plafon, sehingga penutup bangunan tidak tercatat.",
                  "peringatan")
        self._lay.addStretch()
        QTimer.singleShot(0, self._sesuaikan_tinggi)

    def tampilkan_kelompok(self, judul: str, baris: list, komponen: dict | None, per_jenis: bool = False):
        """Ringkasan satu lantai atau satu jenis elemen di satu lantai (tab Per Elemen): jumlah elemen, biaya,
        volume tiap pekerjaan, dan kebutuhan bahannya (mis. Lantai 1 · Dinding: 12 elemen, 120 m² pasangan,
        1.050 buah bata ringan, ...)."""
        self._bersihkan()
        self._lay.addWidget(tema.label("RINGKASAN KELOMPOK", "bagian"))
        self._lay.addWidget(tema.label(judul, "judulPanel", wrap=True))
        n_el = len({r["elemen_id"] for r in baris if r.get("elemen_id")})
        if n_el:
            self._baris_nilai("Jumlah elemen", f"{n_el}")
        self._baris_nilai("Jumlah biaya", tema.format_rupiah(sum(r["subtotal_biaya"] for r in baris)))
        if per_jenis:
            self._lay.addWidget(tema.garis())
            self._lay.addWidget(tema.label("PER JENIS ELEMEN", "bagian"))
            for j in kelompok_lantai_jenis(baris)[0]["jenis"] if baris else []:
                self._baris_kecil(f"{j['jenis']} ({j['jumlah_elemen']} elemen)", tema.format_rupiah(j["total"]))
        self._lay.addWidget(tema.garis())
        self._lay.addWidget(tema.label("VOLUME PEKERJAAN", "bagian"))
        vol = {}
        for r in baris:
            v = vol.setdefault(r["nama_pekerjaan"], {"volume": 0.0, "satuan": r["satuan"], "jumlah": 0.0})
            v["volume"] += r["volume_pekerjaan"] or 0.0
            v["jumlah"] += r["subtotal_biaya"] or 0.0
        for nama, v in sorted(vol.items(), key=lambda x: -x[1]["jumlah"]):
            self._baris_kecil(nama, f"{tema.format_angka(v['volume'], 2)} {v['satuan']}",
                              ket=tema.format_rupiah(v["jumlah"]))
        self._daftar_kebutuhan("KEBUTUHAN BAHAN KELOMPOK INI", baris, komponen, maks=20)
        self._lay.addStretch()

    def tampilkan_bahan(self, d: dict, lantai: str = ""):
        """Asal satu kebutuhan: pekerjaan (volume x koefisien) dan pembagian per lantai."""
        self._bersihkan()
        self._lay.addWidget(tema.label("KEBUTUHAN BAHAN", "bagian"))
        self._lay.addWidget(tema.label(d["nama"], "judulPanel", wrap=True))
        self._baris_nilai("Total", f"{angka_bahan(d['jumlah'])} {d['satuan']}")
        if d.get("keterangan"):
            self._baris_nilai("Penyetaraan", d["keterangan"])
        self._baris_nilai("Harga dasar", f"{tema.format_rupiah(d['harga'])} / {d['satuan']}")
        self._baris_nilai("Jumlah", tema.format_rupiah(d["biaya"]))
        jb, n = d.get("jumlah_berulang") or 0.0, d.get("pakai") or 0
        if jb > 1e-9 and n:  # bahan bekisting: kebutuhan sudah dibagi n pemakaian
            self._lay.addWidget(tema.garis())
            self._lay.addWidget(tema.label("DIPAKAI BERULANG", "bagian"))
            self._baris_nilai("Pemakaian", f"{n}× (analisa HSPK {n} kali pakai)")
            if jb < d["jumlah"] - 1e-9:
                self._baris_nilai("Bagian berulang", f"{angka_bahan(jb)} {d['satuan']}")
            self._baris_nilai("Bila sekali pakai", f"{angka_bahan(jb * n)} {d['satuan']}")
            self._lay.addWidget(tema.label(
                f"Bekisting dibongkar lalu dipasang lagi {n} kali, sehingga yang dibeli 1/{n} dari kebutuhan bila "
                "setiap bekisting memakai bahan baru. Paku & minyak bekisting habis pada setiap pemakaian.",
                "infoKecil", wrap=True))
        self._lay.addWidget(tema.garis())
        self._lay.addWidget(tema.label("DARI PEKERJAAN", "bagian"))
        for nama, p in sorted(d.get("pekerjaan", {}).items(), key=lambda x: -x[1]["jumlah"]):
            self._baris_kecil(nama, f"{angka_bahan(p['jumlah'])} {d['satuan']}", ket=(
                f"{tema.format_angka(p['volume'], 2)} {p['satuan']} × {tema.format_angka(p['koefisien'], 4)} "
                f"{d['satuan']}/{p['satuan']}" + (f" · dipakai {p['pakai']}×" if p.get("pakai") else "")))
        per_lantai = d.get("lantai", {})
        if len(per_lantai) > 1:
            self._lay.addWidget(tema.garis())
            self._lay.addWidget(tema.label("PER LANTAI", "bagian"))
            for lt, jml in per_lantai.items():
                self._baris_kecil(lt, f"{angka_bahan(jml)} {d['satuan']}")
        self._lay.addStretch()

    def tampilkan_pekerjaan(self, pekerjaan_id: int, baris: list, komponen: dict | None = None):
        self._bersihkan()
        if not baris:
            self.kosongkan()
            return
        r0 = baris[0]
        volume = sum(r["volume_pekerjaan"] for r in baris)
        jumlah = sum(r["subtotal_biaya"] for r in baris)
        self._lay.addWidget(tema.label(f"{r0['kode_ahsp']}  ·  {r0['kategori']}", "bagian"))
        self._lay.addWidget(tema.label(r0["nama_pekerjaan"], "judulPanel", wrap=True))
        self._baris_nilai("Volume total", f"{tema.format_angka(volume, 3)} {r0['satuan']}")
        self._baris_nilai("Dari", f"{len(baris)} elemen")
        self._baris_nilai("Jumlah harga", tema.format_rupiah(jumlah))
        self._daftar_kebutuhan(f"KEBUTUHAN ITEM INI · {tema.format_angka(volume, 2)} {r0['satuan']}", baris, komponen,
                               lengkap=True)

        self._lay.addWidget(tema.garis())
        self._lay.addWidget(tema.label(f"ANALISA HARGA SATUAN PER {r0['satuan'].upper()}", "bagian"))
        komponen = analisa_pekerjaan(pekerjaan_id)
        subtotal = {"bahan": 0.0, "upah": 0.0, "alat": 0.0}
        for k in komponen:
            subtotal[k["tipe"]] += k["jumlah"]
            b = QVBoxLayout()
            b.setSpacing(0)
            atas = QHBoxLayout()
            nama = tema.label(k["nama_komponen"].replace(" [PLACEHOLDER]", ""), wrap=True)
            nama.setStyleSheet(f"color: {tema.WARNA_TIPE[k['tipe']]};")
            atas.addWidget(nama, stretch=1)
            atas.addWidget(tema.label(tema.format_rupiah(k["jumlah"])))
            b.addLayout(atas)
            b.addWidget(tema.label(
                f"{tema.format_angka(k['koefisien'], 4)} {k['satuan']} × {tema.format_rupiah(k['harga_satuan'])}",
                "infoKecil",
            ))
            self._lay.addLayout(b)
        self._lay.addWidget(tema.garis())
        for tipe in ("bahan", "upah", "alat"):
            if subtotal[tipe]:
                self._baris_nilai(f"Jumlah {LABEL_TIPE[tipe].lower()}", tema.format_rupiah(subtotal[tipe]))
        from database.estimasi_repository import BUK_RATE

        dasar = sum(subtotal.values())
        self._baris_nilai(f"Biaya umum & keuntungan {BUK_RATE:.0%}", tema.format_rupiah(dasar * BUK_RATE))
        self._baris_nilai("Harga satuan", tema.format_rupiah(dasar * (1 + BUK_RATE)))
        btn = tema.tombol("Ubah Harga Dasar", "secondary", "harga")
        btn.clicked.connect(lambda: self.minta_harga.emit(pekerjaan_id))
        self._lay.addSpacing(4)
        self._lay.addWidget(btn)

        # KF-6: harga satuan khusus proyek ini (mis. hasil negosiasi), tanpa mengubah harga master
        self._lay.addWidget(tema.garis())
        self._lay.addWidget(tema.label("HARGA KHUSUS PROYEK INI", "bagian"))
        ids = [r["hasil_id"] for r in baris]
        manual = [r for r in baris if r.get("harga_manual")]
        spin = SpinHarga(jumlah / volume if volume else dasar * (1 + BUK_RATE))
        spin.setMinimumHeight(34)
        self._lay.addWidget(spin)
        if manual:
            self._lay.addWidget(tema.label(
                f"{len(manual)} dari {len(baris)} baris memakai harga khusus.", "peringatan", wrap=True,
            ))
        aksi = QHBoxLayout()
        pakai = tema.tombol("Pakai Harga Ini", "primary")
        pakai.clicked.connect(lambda: self.minta_harga_baris.emit(ids, spin.value()))
        aksi.addWidget(pakai)
        if manual:
            master = tema.tombol("Harga Master", "ghost", "ulang")
            master.clicked.connect(lambda: self.minta_harga_baris.emit(ids, None))
            aksi.addWidget(master)
        self._lay.addLayout(aksi)
        self._lay.addStretch()


def _nama_baris(r: dict) -> str:
    """Nama pekerjaan; pembesian rinci ditambah uraian tulangannya (mis. '... — Sengkang Ø8-150')."""
    if r.get("uraian") and r.get("diameter"):
        return f"{r['nama_pekerjaan']} — {r['uraian']}"
    return r["nama_pekerjaan"]


def kelompok_lantai_jenis(baris: list) -> list:
    """[{'lantai', 'jumlah_elemen', 'total', 'baris', 'jenis': [{'jenis', 'jumlah_elemen', 'total', 'baris'}]}],
    lantai urut elevasi (tanpa lantai di akhir), jenis urut fondasi → atap → pekerjaan tambahan."""
    per_lantai = {}
    for r in baris:
        per_lantai.setdefault(r.get("lantai") or TANPA_LANTAI, []).append(r)
    hasil = []
    for nama in daftar_lantai(baris):
        sub = per_lantai[nama]
        per_jenis = {}
        for r in sub:
            per_jenis.setdefault(jenis_elemen(r), []).append(r)
        jenis = []
        for jn in sorted(per_jenis, key=urutan_jenis):
            bj = sorted(per_jenis[jn], key=lambda r: ((r["nama_elemen"] or "").lower(), _nama_baris(r).lower()))
            jenis.append({"jenis": jn, "baris": bj, "total": sum(r["subtotal_biaya"] for r in bj),
                          "jumlah_elemen": len({r["elemen_id"] for r in bj if r.get("elemen_id")}) or len(bj)})
        hasil.append({"lantai": nama, "baris": sub, "jenis": jenis, "total": sum(r["subtotal_biaya"] for r in sub),
                      "jumlah_elemen": len({r["elemen_id"] for r in sub if r.get("elemen_id")})})
    return hasil


def _bahan_baris(r: dict):
    """(slot, kunci pilihan) bila pekerjaan baris ini punya pilihan bahan, mis. ('DND.BATA', 'merah');
    (None, None) bila tidak."""
    kode = r.get("kode_ahsp") or ""
    slot = kode_dasar(kode)
    if slot not in SLOT:
        return None, None
    return slot, (kode.split("~", 1)[1] if "~" in kode else SLOT[slot].bawaan)


def _label_elemen(r: dict) -> str:
    label = r["nama_elemen"] or "-"
    if r["lantai"]:
        label += f"  ·  {r['lantai']}"
    return label


def kolom_dimensi_elemen(r: dict):
    kelas = r.get("kelas")
    if kelas not in ElementType._value2member_map_:
        return (), ()
    return kolom_dimensi(ElementType(kelas))


def _sel_status(manual, dimensi_manual=False, harga_manual=None) -> QTableWidgetItem:
    if manual or harga_manual:
        ket = [t for t, ada in (("volume diubah manual", manual), ("harga satuan khusus", harga_manual)) if ada]
        return tema.sel("●  Manual", warna=tema.W["peringatan"], tebal=True, tooltip=", ".join(ket).capitalize())
    if dimensi_manual:
        return tema.sel(
            "●  Dimensi diubah", warna=tema.W["aksen"], tebal=True,
            tooltip="Dimensi elemen diubah pengguna; volume dihitung ulang oleh rule engine",
        )
    return tema.sel("●  Otomatis", warna=tema.W["sukses"], tooltip="Volume dihitung dari model IFC")


def _romawi(n: int) -> str:
    out = ""
    for nilai, sim in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= nilai:
            out += sim
            n -= nilai
    return out

