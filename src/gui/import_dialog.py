"""
Dialog konfirmasi import file IFC (KF-1, UC-01 langkah 7-8).
Menampilkan ringkasan hasil validasi: nama, ukuran, versi IFC, pembuat, lantai, dan jumlah elemen
per kelas, lalu pengguna menekan "Import" untuk mulai parsing.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from klasifikasi import LABEL, ElementType, teks_tidak_dihitung
from kolom import LABEL_FUNGSI
from gui import tema


# Kelas yang menghasilkan pekerjaan struktur/arsitektur utama.
KELAS_UTAMA = {
    ElementType.COLUMN,
    ElementType.BEAM,
    ElementType.SLAB,
    ElementType.ROOF,
    ElementType.WALL,
    ElementType.FOOTING,
    ElementType.PILE,
}


def _elevasi(m: float) -> str:
    tanda = "±" if abs(m) < 0.005 else ("+" if m > 0 else "−")
    return f"{tanda}{abs(m):.2f}".replace(".", ",")


class RingkasanImportDialog(QDialog):
    def __init__(self, info, parent=None):
        super().__init__(parent)
        self.info = info
        self.setWindowTitle("Import File IFC")
        self.setModal(True)
        self.setMinimumWidth(600)

        # Kepala, kolom nama proyek, dan tombol selalu terlihat; ringkasan di tengah dapat digulir
        # sehingga tombol Import tidak terdorong keluar layar pada model dengan banyak jenis elemen.
        luar = QVBoxLayout(self)
        luar.setContentsMargins(28, 24, 28, 22)
        luar.setSpacing(12)

        luar.addWidget(tema.kepala_dialog(
            "Konfirmasi Import File IFC",
            "File valid. Periksa ringkasan di bawah, lalu tekan Import untuk memproses.",
            "sukses", "sukses",
        )[0])

        self.gulir = QScrollArea()
        self.gulir.setWidgetResizable(True)
        self.gulir.setFrameShape(QFrame.NoFrame)
        self.gulir.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        isi = QWidget()
        self.gulir.setWidget(isi)
        root = QVBoxLayout(isi)  # isi ringkasan (dapat digulir)
        root.setContentsMargins(0, 0, 6, 0)
        root.setSpacing(12)
        luar.addWidget(self.gulir, stretch=1)

        # --- Informasi file ---
        kartu = QFrame()
        kartu.setObjectName("kartu")
        form = QFormLayout(kartu)
        form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        form.setContentsMargins(18, 14, 18, 14)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(8)

        def baris(label, nilai):
            kiri = QLabel(label)
            kiri.setObjectName("formLabel")
            kanan = QLabel(nilai)
            kanan.setWordWrap(True)
            kanan.setTextInteractionFlags(Qt.TextSelectableByMouse)
            form.addRow(kiri, kanan)

        baris("Nama file", info.nama_file)
        baris("Ukuran", info.ukuran_teks)
        baris("Versi IFC", info.skema)
        baris("Dibuat dengan", info.aplikasi or "-")
        baris("Satuan panjang", info.satuan_panjang)
        if info.lantai:
            daftar = ", ".join(f"{nama} ({_elevasi(elev)})" for nama, elev in info.lantai)
            baris("Lantai", f"{len(info.lantai)} lantai: {daftar}")
        else:
            baris("Lantai", "Tidak ada IfcBuildingStorey (pemisahan per lantai tidak tersedia)")
        root.addWidget(kartu)

        # --- Jumlah elemen per kelas ---
        bagian = QLabel(f"ELEMEN TERDETEKSI  ·  {info.total_elemen} elemen")
        bagian.setObjectName("bagian")
        root.addWidget(bagian)

        urut = [k for k in ElementType if k in info.jumlah_per_kelas]
        # baris tabel: (label, entitas IFC, jumlah). Kolom dipecah per fungsi (kolom.py): kolom struktur utama,
        # kolom kanopi/carport, kolom praktis, kolom arsitektur; kolom dihitung per titik (pedestal sampai lantai
        # teratas = satu kolom).
        rk = getattr(info, "ringkasan_kolom", None) or {}
        baris_tabel = []
        for kelas in urut:
            if kelas == ElementType.COLUMN and rk.get("per_fungsi"):
                for fungsi, n in rk["per_fungsi"].items():
                    if n:
                        baris_tabel.append((LABEL_FUNGSI[fungsi], kelas.value, n))
            else:
                baris_tabel.append((LABEL[kelas], kelas.value, info.jumlah_per_kelas[kelas]))
        tabel = QTableWidget(len(baris_tabel), 3)
        tabel.setHorizontalHeaderLabels(["KELAS", "ENTITAS IFC", "JUMLAH"])
        tabel.verticalHeader().setVisible(False)
        tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabel.setSelectionMode(QAbstractItemView.NoSelection)
        tabel.setFocusPolicy(Qt.NoFocus)
        tabel.setAlternatingRowColors(True)
        tabel.setShowGrid(False)
        header = tabel.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        tabel.horizontalHeaderItem(2).setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        for r, (label, entitas, n) in enumerate(baris_tabel):
            tabel.setItem(r, 0, QTableWidgetItem(label))
            tabel.setItem(r, 1, QTableWidgetItem(entitas))
            jml = QTableWidgetItem(str(n))
            jml.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            tabel.setItem(r, 2, jml)
        tabel.verticalHeader().setDefaultSectionSize(30)
        # tinggi penuh: satu gulungan saja (area ringkasan), bukan gulungan di dalam tabel
        tabel.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tabel.setFixedHeight(48 + 30 * max(len(baris_tabel), 1))
        root.addWidget(tabel)

        if rk.get("digabung") or rk.get("duplikat") or rk.get("tumpang"):
            catatan = []
            if rk.get("digabung"):
                catatan.append(f"{rk['digabung']} segmen kolom (pedestal / kolom per lantai) digabung menjadi kolom "
                               f"per titik, mis. {rk['contoh_gabung'][0]}")
            if rk.get("duplikat"):
                catatan.append(f"{rk['duplikat']} objek kolom ganda tidak dihitung ulang, mis. {rk['contoh_duplikat'][0]}")
            if rk.get("tumpang"):
                catatan.append(f"{rk['tumpang']} sambungan segmen saling menumpuk "
                               f"({rk['volume_tumpang']:.3f} m³ terhitung dua kali, rapikan di model bila perlu)".replace(".", ",", 1))
            ket = QLabel(f"{rk['objek']} objek IfcColumn: " + "; ".join(catatan) + ". Volume semua segmen tetap dihitung.")
            ket.setObjectName("infoKecil")
            ket.setWordWrap(True)
            root.addWidget(ket)

        tidak = getattr(info, "tidak_dihitung", None) or {}
        if tidak:
            lain = QLabel(
                f"Tidak dihitung otomatis: {teks_tidak_dihitung(tidak)}. Periksa apakah termasuk lingkup RAB, "
                "lalu tambahkan pekerjaannya secara manual bila perlu."
            )
            lain.setObjectName("infoKecil")
            lain.setWordWrap(True)
            root.addWidget(lain)

        ada_utama = any(k in KELAS_UTAMA for k in info.jumlah_per_kelas)
        if not ada_utama:
            peringatan = QLabel(
                "Tidak ada elemen struktural (kolom, balok, pelat, atap, dinding, atau fondasi). "
                "Model MEP biasanya tidak berisi elemen ini, sehingga RAB struktural tidak dapat dihitung."
            )
            peringatan.setObjectName("peringatan")
            peringatan.setWordWrap(True)
            root.addWidget(peringatan)

        root.addStretch()

        # --- Nama proyek (tetap di bawah, di luar area gulir) ---
        label_nama = QLabel("Nama proyek")
        label_nama.setObjectName("formLabel")
        self.edit_nama = QLineEdit(info.nama_file.rsplit(".", 1)[0])
        self.edit_nama.setPlaceholderText("Nama proyek")
        luar.addWidget(label_nama)
        luar.addWidget(self.edit_nama)

        # --- Tombol ---
        tombol = QHBoxLayout()
        tombol.addStretch()
        btn_batal = QPushButton("Batal")
        btn_batal.setObjectName("btnSecondary")
        btn_batal.clicked.connect(self.reject)
        self.btn_import = QPushButton("Import")
        self.btn_import.setObjectName("btnPrimary")
        self.btn_import.setDefault(True)
        self.btn_import.setEnabled(ada_utama)
        self.btn_import.clicked.connect(self.accept)
        self.edit_nama.textChanged.connect(
            lambda t: self.btn_import.setEnabled(ada_utama and bool(t.strip()))
        )
        tombol.addWidget(btn_batal)
        tombol.addWidget(self.btn_import)
        luar.addLayout(tombol)
        self._sesuaikan_ukuran(isi)

    def _sesuaikan_ukuran(self, isi: QWidget) -> None:
        """Tinggi mengikuti isi, tetapi tidak melebihi 88% tinggi layar (sisanya digulir)."""
        layar = (self.parent().screen() if self.parent() is not None else None) or QApplication.primaryScreen()
        tersedia = layar.availableGeometry().height() if layar else 900
        kerangka = self.sizeHint().height() - self.gulir.sizeHint().height()
        ingin = kerangka + isi.sizeHint().height() + 8
        self.resize(max(self.minimumWidth(), 660), min(ingin, int(tersedia * 0.88)))

    def nama_proyek(self) -> str:
        return self.edit_nama.text().strip()


def tampilkan_hasil_proses(parent, judul: str, r: dict) -> None:
    """Pesan ringkas hasil parsing + rule engine; seluruh peringatan bisa dibuka di 'Tampilkan Rincian'."""
    from PySide6.QtWidgets import QMessageBox

    kotak = QMessageBox(parent)
    kotak.setWindowTitle(judul)
    teks = f"{r['elemen']} elemen terbaca, {r['baris_hasil']} baris estimasi dibuat."
    if r["baris_hasil"] == 0:
        kotak.setIcon(QMessageBox.Warning)
        teks += (
            "\n\nTidak ada kuantitas pekerjaan yang dapat dihitung. Pastikan model berisi "
            "kolom, balok, pelat, atap, dinding, atau fondasi."
        )
    else:
        kotak.setIcon(QMessageBox.Information)
    if r.get("asumsi"):  # B2/B3: lantai dasar dan sumber luas lantai/plafon yang dipakai
        teks += "\n\nAsumsi yang dipakai:\n" + "\n".join(f"• {a}" for a in r["asumsi"])
    if r.get("perlu_dicek"):
        kotak.setIcon(QMessageBox.Warning)
        teks += "\n\nPerlu diperiksa:\n" + "\n".join(f"• {a}" for a in r["perlu_dicek"][:4])
        if len(r["perlu_dicek"]) > 4:
            teks += f"\n• … dan {len(r['perlu_dicek']) - 4} lainnya (lihat rincian)."
    if r["peringatan"]:
        teks += (
            f"\n\n{len(r['peringatan'])} catatan (elemen yang dilewati, bukan beton, atau tidak dihitung). "
            "Klik 'Tampilkan Rincian' untuk melihat."
        )
        kotak.setDetailedText("\n".join(r["peringatan"]))
    kotak.setText(teks)
    kotak.exec()
