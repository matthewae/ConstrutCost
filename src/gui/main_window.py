"""
Jendela utama CostStruct: sidebar navigasi + halaman (Proyek, Hasil Estimasi, Harga Satuan, Pengaturan).
Semua halaman tinggal di satu jendela, sehingga berpindah halaman tidak membuka jendela baru.
Saat tema diganti (KF-10), isi jendela dibangun ulang dan pengguna kembali ke halaman yang sama.
"""

from PySide6.QtCore import QEasingCurve, Qt, QVariantAnimation
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from aktivitas import catat
from gui import tema
from gui.aktivitas_page import AktivitasPage
from gui.estimasi_page import EstimasiPage
from gui.harga_page import HargaPage
from gui.pengaturan_page import PengaturanPage
from gui.proyek_page import ProyekPage

VERSI_APLIKASI = "v1.6.0"
NAV_PROYEK, NAV_HARGA, NAV_PENGATURAN, NAV_AKTIVITAS = 0, 1, 2, 3
PREF_SIDEBAR_CIUT = "sidebar_ciut"  # "1" = sidebar diciutkan (ikon saja); diingat antar sesi


class MainWindow(QMainWindow):
    LEBAR_SIDEBAR = 236
    LEBAR_SIDEBAR_CIUT = 76

    def __init__(self):
        super().__init__()
        self.setWindowTitle("CostStruct — Estimasi RAB dari Model IFC")
        self.resize(1320, 820)
        self.setMinimumSize(1080, 640)
        self.setAcceptDrops(True)
        self._estimasi = None  # EstimasiPage yang sedang terbuka
        self.toast = None

        self._bangun_isi()

        QShortcut(QKeySequence("Ctrl+N"), self, activated=lambda: self._ke_proyek_lalu_import())
        QShortcut(QKeySequence("Ctrl+1"), self, activated=self.tampilkan_proyek)
        QShortcut(QKeySequence("Ctrl+2"), self, activated=lambda: self.tampilkan_harga())
        # Ctrl+3: Model 3D di halaman Hasil Estimasi, Pengaturan di halaman lain (satu pintasan saja agar tidak ambigu)
        QShortcut(QKeySequence("Ctrl+3"), self, activated=self._pintasan_ctrl3)
        QShortcut(QKeySequence("Ctrl+,"), self, activated=self.tampilkan_pengaturan)
        QShortcut(QKeySequence("Ctrl+4"), self, activated=self.tampilkan_aktivitas)
        QShortcut(QKeySequence("Ctrl+M"), self, activated=lambda: self.atur_sidebar(not self.sidebar_ciut))
        self.tampilkan_proyek()

    @property
    def lebar_sidebar(self) -> int:
        """Lebar sidebar saat ini (posisi toast mengikuti sidebar yang diciutkan / dilebarkan)."""
        bar = getattr(self, "sidebar", None)
        return bar.width() if bar is not None else self.LEBAR_SIDEBAR

    def _bangun_isi(self):
        """Buat sidebar dan semua halaman. Dipanggil ulang saat tema berganti."""
        self._estimasi = None
        pusat = QWidget()
        lay = QHBoxLayout(pusat)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self._buat_sidebar())

        self.stack = QStackedWidget()
        lay.addWidget(self.stack, stretch=1)
        self.hal_proyek = ProyekPage()
        self.hal_harga = HargaPage()
        self.hal_pengaturan = PengaturanPage()
        self.hal_aktivitas = AktivitasPage()
        for hal in (self.hal_proyek, self.hal_harga, self.hal_pengaturan, self.hal_aktivitas):
            self.stack.addWidget(hal)
        self.setCentralWidget(pusat)  # pusat lama (bila ada) dihapus Qt

        self.hal_proyek.minta_buka.connect(self.buka_estimasi)
        self.hal_harga.harga_diterapkan.connect(self._setelah_harga_diterapkan)
        self.hal_pengaturan.tersimpan.connect(self._setelah_pengaturan_disimpan)

        if self.toast is not None:
            self.toast.deleteLater()
        self.toast = tema.Toast(self)

    # ---------------------------------------------------------------- sidebar

    def _buat_sidebar(self) -> QFrame:
        if getattr(self, "_anim_sidebar", None) is not None:  # tema diganti saat animasi: hentikan animasi lama
            self._anim_sidebar.stop()
        bar = QFrame()
        bar.setObjectName("sidebar")
        bar.setFixedWidth(self.LEBAR_SIDEBAR)
        self.sidebar = bar
        self._anim_sidebar = None
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(16, 22, 16, 18)
        lay.setSpacing(6)

        merek = QHBoxLayout()
        merek.setSpacing(10)
        self.logo = tema.Logo(40)
        self.logo.setToolTip("CostStruct — QTO & RAB dari model IFC")
        merek.addWidget(self.logo)
        self._teks_merek = QWidget()
        teks = QVBoxLayout(self._teks_merek)
        teks.setContentsMargins(0, 0, 0, 0)
        teks.setSpacing(0)
        teks.addWidget(tema.label(tema.teks_merek(), "namaAplikasi"))
        teks.addWidget(tema.label("QTO & RAB dari model IFC", "taglineAplikasi"))
        merek.addWidget(self._teks_merek, stretch=1)
        lay.addLayout(merek)
        lay.addSpacing(22)

        # baris "MENU UTAMA" + tombol ciutkan; saat diciutkan diganti tombol lebarkan selebar menu
        self._baris_menu = QWidget()
        bm = QHBoxLayout(self._baris_menu)
        bm.setContentsMargins(0, 0, 0, 0)
        bm.addWidget(tema.label("MENU UTAMA", "bagian"))
        bm.addStretch(1)
        self.btn_ciut = self._tombol_sidebar("ciut", "Ciutkan menu: tampilkan ikon saja (Ctrl+M)")
        self.btn_ciut.clicked.connect(lambda: self.atur_sidebar(True))
        bm.addWidget(self.btn_ciut)
        lay.addWidget(self._baris_menu)
        self.btn_lebar = self._tombol_sidebar("lebar", "Lebarkan menu (Ctrl+M)")
        self.btn_lebar.clicked.connect(lambda: self.atur_sidebar(False))
        lay.addWidget(self.btn_lebar)

        self.grup_nav = QButtonGroup(self)
        self.grup_nav.setExclusive(True)
        self._teks_nav = {}
        for idx, (teks_nav, nama_ikon, pintas) in (
            (NAV_PROYEK, ("Proyek", "proyek", "Ctrl+1")),
            (NAV_HARGA, ("Harga Satuan", "harga", "Ctrl+2")),
            (NAV_AKTIVITAS, ("Riwayat Aktivitas", "file", "Ctrl+4")),
            (NAV_PENGATURAN, ("Pengaturan", "pengaturan", "Ctrl+3")),
        ):
            b = QPushButton(f"  {teks_nav}")
            b.setObjectName("navItem")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIcon(tema.ikon(nama_ikon, tema.W["sidebar_teks_aktif"]))
            b.setToolTip(f"{teks_nav} ({pintas})")
            self.grup_nav.addButton(b, idx)
            self._teks_nav[idx] = f"  {teks_nav}"
            lay.addWidget(b)
        self.grup_nav.idClicked.connect(self._nav_diklik)

        lay.addStretch()

        # Zona seret: petunjuk bahwa file .ifc bisa langsung dijatuhkan ke jendela.
        zona = QFrame()
        zona.setObjectName("zonaSeret")
        zona.setCursor(Qt.PointingHandCursor)
        zona.setToolTip("Klik atau seret file .ifc ke jendela ini (Ctrl+N)")
        zona.mouseReleaseEvent = lambda _e: self._ke_proyek_lalu_import()
        self._zona = zona
        z = QHBoxLayout(zona)
        z.setContentsMargins(12, 10, 12, 10)
        z.setSpacing(10)
        z.addWidget(tema.LencanaIkon("import", "aksen", 30), alignment=Qt.AlignCenter)
        self._teks_zona = QWidget()
        zk = QVBoxLayout(self._teks_zona)
        zk.setContentsMargins(0, 0, 0, 0)
        zk.setSpacing(0)
        zk.addWidget(tema.label("Import file IFC", "zonaJudul"))
        zk.addWidget(tema.label("Seret .ifc ke sini · Ctrl+N", "infoSidebar"))
        z.addWidget(self._teks_zona, stretch=1)
        lay.addWidget(zona)
        lay.addSpacing(10)

        kaki = QHBoxLayout()
        kaki.setContentsMargins(4, 0, 4, 0)
        self._chip_luring = tema.label("● Luring · data lokal", "chipOffline")
        self._chip_luring.setToolTip("Semua data tersimpan di komputer ini; tidak perlu internet")
        kaki.addWidget(self._chip_luring)
        kaki.addStretch()
        kaki.addWidget(tema.label(VERSI_APLIKASI, "versiAplikasi"))
        lay.addLayout(kaki)

        from database.preferensi_repository import get_pref

        self.sidebar_ciut = False
        self._isi_sidebar(get_pref(PREF_SIDEBAR_CIUT) == "1")
        bar.setFixedWidth(self.LEBAR_SIDEBAR_CIUT if self.sidebar_ciut else self.LEBAR_SIDEBAR)
        return bar

    def _tombol_sidebar(self, nama_ikon: str, tip: str) -> QPushButton:
        b = QPushButton()
        b.setObjectName("tombolSidebar")
        b.setIcon(tema.ikon(nama_ikon, tema.W["sidebar_teks"]))
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(tip)
        b.setAccessibleName(tip.split(" (")[0])
        return b

    def _isi_sidebar(self, ciut: bool) -> None:
        """Isi sidebar penuh (ikon + teks) atau ciut (ikon saja, nama menu tampil sebagai tooltip)."""
        self.sidebar_ciut = ciut
        self._teks_merek.setVisible(not ciut)
        self._baris_menu.setVisible(not ciut)
        self.btn_lebar.setVisible(ciut)
        self._teks_zona.setVisible(not ciut)
        self._chip_luring.setVisible(not ciut)
        self._zona.layout().setContentsMargins(*((6, 8, 6, 8) if ciut else (12, 10, 12, 10)))
        for w in [self._zona, *self.grup_nav.buttons()]:
            w.setProperty("ciut", ciut)
            w.style().unpolish(w)
            w.style().polish(w)
        for idx, teks in self._teks_nav.items():
            self.grup_nav.button(idx).setText("" if ciut else teks)

    def atur_sidebar(self, ciut: bool, animasi: bool = True) -> None:
        """Ciutkan / lebarkan sidebar (Ctrl+M). Pilihan diingat untuk sesi berikutnya."""
        from database.preferensi_repository import set_pref

        set_pref(PREF_SIDEBAR_CIUT, "1" if ciut else "0")
        tujuan = self.LEBAR_SIDEBAR_CIUT if ciut else self.LEBAR_SIDEBAR
        if self._anim_sidebar is not None:
            self._anim_sidebar.stop()
            self._anim_sidebar = None
        if ciut:
            self._isi_sidebar(True)  # teks disembunyikan dulu agar tidak terhimpit selama animasi
        if not animasi:
            self.sidebar.setFixedWidth(tujuan)
            self._isi_sidebar(ciut)
            self._setelah_sidebar()
            return
        anim = QVariantAnimation(self)
        anim.setDuration(170)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.setStartValue(self.sidebar.width())
        anim.setEndValue(tujuan)
        anim.valueChanged.connect(lambda v: self.sidebar.setFixedWidth(int(v)))
        anim.finished.connect(lambda: (self._isi_sidebar(ciut), self._setelah_sidebar()))
        self._anim_sidebar = anim
        anim.start()

    def _setelah_sidebar(self):
        self._anim_sidebar = None
        if self.toast is not None and self.toast.isVisible():
            self.toast.posisikan()

    def _nav_diklik(self, idx: int):
        if idx == NAV_PROYEK:
            self.tampilkan_proyek()
        elif idx == NAV_HARGA:
            self.tampilkan_harga()
        elif idx == NAV_AKTIVITAS:
            self.tampilkan_aktivitas()
        else:
            self.tampilkan_pengaturan()

    # ---------------------------------------------------------------- navigasi

    def tampilkan_proyek(self):
        self.grup_nav.button(NAV_PROYEK).setChecked(True)
        self.hal_proyek.muat()
        self.stack.setCurrentWidget(self.hal_proyek)

    def buka_estimasi(self, proyek_id: int, nama: str):
        if self._estimasi is not None:
            self.stack.removeWidget(self._estimasi)
            self._estimasi.deleteLater()
        self._estimasi = EstimasiPage(proyek_id, nama)
        self._estimasi.minta_kembali.connect(self._tutup_estimasi)
        self._estimasi.minta_harga.connect(self.tampilkan_harga)
        self._estimasi.minta_sumber_daya.connect(self.tampilkan_harga_dasar)
        self._estimasi.minta_buka_proyek.connect(self.buka_estimasi)
        self.stack.addWidget(self._estimasi)
        self.grup_nav.button(NAV_PROYEK).setChecked(True)
        self.stack.setCurrentWidget(self._estimasi)

    def _tutup_estimasi(self):
        if self._estimasi is not None:
            self.stack.removeWidget(self._estimasi)
            self._estimasi.deleteLater()
            self._estimasi = None
        self.tampilkan_proyek()

    def tampilkan_harga(self, pekerjaan_id=None):
        self.grup_nav.button(NAV_HARGA).setChecked(True)
        self.hal_harga.muat()
        if pekerjaan_id is not None:
            self.hal_harga.fokus_pekerjaan(pekerjaan_id)
        self.stack.setCurrentWidget(self.hal_harga)

    def tampilkan_harga_dasar(self, sumber_daya_id):
        """K4: buka harga dasar tertentu (dari daftar harga yang perlu diperiksa)."""
        self.tampilkan_harga()
        self.hal_harga.fokus_sumber_daya(sumber_daya_id)

    def tampilkan_aktivitas(self):
        self.grup_nav.button(NAV_AKTIVITAS).setChecked(True)
        self.hal_aktivitas.muat()
        self.stack.setCurrentWidget(self.hal_aktivitas)

    def closeEvent(self, event):
        catat("aplikasi", "Aplikasi ditutup")
        super().closeEvent(event)

    def _pintasan_ctrl3(self):
        if self._estimasi is not None and self.stack.currentWidget() is self._estimasi:
            self._estimasi._pintasan_3d()
        else:
            self.tampilkan_pengaturan()

    def tampilkan_pengaturan(self):
        self.grup_nav.button(NAV_PENGATURAN).setChecked(True)
        self.hal_pengaturan.muat()
        self.stack.setCurrentWidget(self.hal_pengaturan)

    def _setelah_pengaturan_disimpan(self, tema_berubah: bool, pesan: str):
        """UC-07 langkah 5: perubahan langsung diterapkan ke antarmuka."""
        if tema_berubah:
            from PySide6.QtWidgets import QApplication

            tema.terapkan(QApplication.instance(), self.hal_pengaturan.preferensi.tema)
            self._bangun_isi()
            self.tampilkan_pengaturan()
        self.toast.tampilkan(pesan)

    def _setelah_harga_diterapkan(self):
        # UC-04 langkah 10: kembali ke hasil estimasi yang sedang dikerjakan dengan total terbaru
        if self._estimasi is not None:
            # B7: subtotal semua baris berubah di luar halaman estimasi; potret undo lama memuat harga lama
            self._estimasi.kosongkan_riwayat("harga satuan baru diterapkan ke estimasi")
            self._estimasi.muat()
            self.grup_nav.button(NAV_PROYEK).setChecked(True)
            self.stack.setCurrentWidget(self._estimasi)
        else:
            self.hal_proyek.muat()

    def _ke_proyek_lalu_import(self, path=None):
        self.tampilkan_proyek()
        self.hal_proyek.import_ifc(path)

    def buka_berkas(self, path: str):
        """File dari Explorer (klik dua kali / Buka dengan, lihat installer) atau diseret ke jendela: file proyek
        .coststruct dibuka, file lain (.ifc) di-import."""
        from database.berkas_proyek import EKSTENSI

        if str(path).lower().endswith(EKSTENSI):
            self.tampilkan_proyek()
            self.hal_proyek.buka_file(str(path))
        else:
            self._ke_proyek_lalu_import(str(path))

    # ---------------------------------------------------------------- drag & drop

    @staticmethod
    def _path_dari(event):
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        if len(urls) == 1 and urls[0].isLocalFile():
            return urls[0].toLocalFile()
        return None

    def dragEnterEvent(self, event):
        if self._path_dari(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        path = self._path_dari(event)
        if path:
            event.acceptProposedAction()
            self.buka_berkas(path)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.toast is not None and self.toast.isVisible():
            self.toast.posisikan()


def main():
    import multiprocessing
    import sys

    from PySide6.QtWidgets import QApplication

    from database.init_db import siapkan_database

    from database.preferensi_repository import muat_preferensi

    multiprocessing.freeze_support()
    from gui.windows import atur_id_aplikasi

    atur_id_aplikasi()
    app = QApplication(sys.argv)
    siapkan_database()
    tema.terapkan(app, muat_preferensi().tema)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
