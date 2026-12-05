"""
K4: daftar harga yang perlu diperiksa kewajarannya (lihat database/kewajaran_harga.py).

Dibuka dari halaman Harga Satuan (semua harga yang dipakai analisa) atau dari Hasil Estimasi (hanya yang dipakai
proyek, beserta biaya dan selisih bila harga disamakan dengan acuan). Dialog ini hanya menampilkan; harga diubah
sendiri oleh pengguna di halaman Harga Satuan (klik dua kali baris atau tombol "Buka di Harga Satuan").
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDialog, QHBoxLayout, QTableWidget, QVBoxLayout

from gui import tema

LABEL_JENIS = {"sumber_daya": "Harga dasar", "pekerjaan": "Analisa"}


class KewajaranDialog(QDialog):
    buka = Signal(str, int)  # jenis ('sumber_daya' | 'pekerjaan'), id

    def __init__(self, temuan: list, parent=None, proyek: bool = False):
        super().__init__(parent)
        self._temuan = temuan
        self.setWindowTitle("Harga yang Perlu Diperiksa")
        self.setModal(True)
        self.resize(1180 if proyek else 1060, 560)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 16)
        lay.setSpacing(12)
        sub = (
            "Pemeriksaan otomatis menemukan harga yang janggal, misalnya salah satuan atau salah ketik di data HSPK. "
            "Harga tidak diubah otomatis: periksa sumbernya, lalu ubah sendiri bila memang keliru. "
            "Harga acuan hanya pembanding untuk uji sensitivitas, bukan harga pengganti."
        )
        if proyek:
            sub += (" Kolom Selisih = perubahan biaya langsung proyek bila harga itu disamakan dengan acuan "
                    "(positif = RAB turun). Selisih harga dasar dan analisa yang memakainya dapat tumpang tindih.")
        lay.addWidget(tema.kepala_dialog("Harga yang Perlu Diperiksa", sub, "peringatan", "peringatan")[0])

        kolom = ["JENIS", "NAMA", "SAT", "HARGA", "ACUAN"]
        if proyek:
            kolom += ["BIAYA DI PROYEK", "SELISIH"]
        kolom.append("CATATAN")
        self.tabel = QTableWidget()
        rata = (3, 4, 5, 6) if proyek else (3, 4)
        tema.siapkan_tabel(self.tabel, kolom, rata_kanan=rata, tinggi_baris=38)
        tema.pasang_teks_kosong(self.tabel, "Tidak ada harga yang janggal", "Semua harga yang dipakai lolos pemeriksaan.")
        self.tabel.setRowCount(len(temuan))
        for i, t in enumerate(temuan):
            desimal = 2 if 0 < t["harga"] < 100 else 0
            self.tabel.setItem(i, 0, tema.sel(LABEL_JENIS[t["jenis"]], warna=tema.W["teks_redup"], data=i))
            self.tabel.setItem(i, 1, tema.sel(t["nama"], tooltip=t["nama"], tebal=True))
            self.tabel.setItem(i, 2, tema.sel(t["satuan"], "tengah", tema.W["teks_redup"]))
            self.tabel.setItem(i, 3, tema.sel(tema.format_rupiah(t["harga"], desimal), "kanan", tema.W["peringatan"],
                                              tebal=True, urut=t["harga"]))
            self.tabel.setItem(i, 4, tema.sel(tema.format_rupiah(t["harga_acuan"], desimal), "kanan",
                                              tema.W["teks_redup"], tooltip=t["acuan"], urut=t["harga_acuan"]))
            k = 5
            if proyek:
                self.tabel.setItem(i, 5, tema.sel(tema.format_rupiah(t["biaya"]), "kanan", urut=t["biaya"]))
                self.tabel.setItem(i, 6, tema.sel(tema.format_rupiah(t["selisih"]), "kanan", tebal=True, urut=t["selisih"]))
                k = 7
            ket = t["catatan"] + (f"\nAcuan: {t['acuan']}" if t["acuan"] else "")
            self.tabel.setItem(i, k, tema.sel(t["catatan"], tooltip=ket))
        tema.atur_lebar(self.tabel, len(kolom) - 1, isi_konten=tuple(range(len(kolom) - 1)), minimum=260)
        tema.siapkan_urut(self.tabel)
        self.tabel.cellDoubleClicked.connect(lambda *_: self._buka())
        self.tabel.itemSelectionChanged.connect(self._perbarui)
        lay.addWidget(self.tabel, stretch=1)

        if proyek and temuan:
            atas = sum(t["selisih"] for t in temuan if t["jenis"] == "sumber_daya")
            lay.addWidget(tema.label(
                f"Selisih dari harga dasar saja: {tema.format_rupiah(atas)} (belum termasuk analisa). "
                "Arahkan kursor ke catatan untuk melihat rentang acuannya.", "infoKecil", wrap=True))

        tombol = QHBoxLayout()
        tombol.addStretch()
        tutup = tema.tombol("Tutup", "secondary")
        tutup.clicked.connect(self.reject)
        self.btn_buka = tema.tombol("Buka di Harga Satuan", "primary", "harga")
        self.btn_buka.clicked.connect(self._buka)
        tombol.addWidget(tutup)
        tombol.addWidget(self.btn_buka)
        lay.addLayout(tombol)
        if temuan:
            self.tabel.selectRow(0)
        self._perbarui()

    def _terpilih(self):
        r = self.tabel.currentRow()
        it = self.tabel.item(r, 0) if r >= 0 and self.tabel.selectedItems() else None
        return self._temuan[it.data(Qt.UserRole)] if it else None

    def _perbarui(self):
        self.btn_buka.setEnabled(self._terpilih() is not None)

    def _buka(self):
        t = self._terpilih()
        if t:
            self.accept()
            self.buka.emit(t["jenis"], t["id"])
