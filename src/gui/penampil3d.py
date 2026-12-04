"""
Penampil 3D bangunan dengan panel kebutuhan biaya per elemen.

Alur pengguna (tombol "Model 3D" di halaman estimasi):
1. Model IFC proyek dibaca sekali di latar (model3d.py) dan disimpan di cache selama aplikasi terbuka.
2. Klik elemen pada model untuk memilihnya. Panel kanan menampilkan kebutuhan biaya elemen itu, diurutkan
   menurut tahap pekerjaan (tanah, fondasi, beton, dinding, ... cat). Untuk kolom ikut ditampilkan pedestal,
   fondasi, dan pekerjaan tanah di bawahnya; untuk dinding ikut sloof, fondasi menerus, dan pekerjaan tanahnya
   (biaya_elemen.py). Bagian yang ikut dihitung diberi warna hijau di model.
3. Bahan elemen dapat diganti langsung dari panel (combo box, harga per pilihan untuk elemen ini). Perubahan
   tersimpan ke RAB, masuk riwayat Urungkan (Ctrl+Z), dan tabel RAB ikut diperbarui.

Kontrol: seret kiri = putar, seret kanan/tengah = geser, roda = zoom, klik = pilih, dobel klik = fokus,
Esc = batal pilih. Semua angka dibaca dari hasil estimasi tersimpan, sama dengan tabel RAB dan export.
"""

import math
import re
from pathlib import Path

import numpy as np
from PySide6.QtCore import (
    Property, QAbstractListModel, QByteArray, QModelIndex, QObject, QPointF, QRectF, Qt, QTimer, QUrl, Signal, Slot,
)
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QKeySequence, QLinearGradient, QPainter, QPen, QShortcut, QStandardItem,
    QStandardItemModel, QVector3D,
)
from PySide6.QtQuick import QSGRendererInterface
from PySide6.QtQuick3D import QQuick3DGeometry
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QMenu, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)

from biaya_elemen import peta_biaya, rincian
from database.material import SLOT, kode_varian
from database.preferensi_repository import get_pref, set_pref
from dimensi3d import dimensi_bangunan, dimensi_elemen, meter
from gui import tema
from gui.galat import tanpa_terjemahan_python
from klasifikasi import LABEL, ElementType
from kolom import LABEL_FUNGSI
from rab_rinci import urutan_kategori

QML = Path(__file__).with_name("penampil3d.qml")

# ---------------------------------------------------------------- warna & pengelompokan

WARNA_JENIS = {
    "COLUMN": "#c9784a", "BEAM": "#6f8fb3", "SLAB": "#a7adb4", "FLOOR": "#bfc3c8", "ROOF": "#a0503f",
    "WALL": "#ddd3c2", "FOOTING": "#8c7355", "PILE": "#7a6249", "EARTHWORK": "#c2aa80", "DOOR": "#8a6040",
    "WINDOW": "#8fc9e6", "STAIR": "#9d8fc4", "RAILING": "#7b828a", "CEILING": "#ebe7e0", "WALL_TILE": "#cfe3e8",
    "LAINNYA": "#b08968",
}
WARNA_TERMASUK = "#a3a3a3"  # batang rangka atap / bagian tangga: biayanya ada di pekerjaan lain
WARNA_LAIN = "#8d8d8d"  # elemen yang tidak menghasilkan item RAB
WARNA_PILIH = "#eeac16"  # kuning logo CostStruct
WARNA_TERKAIT = "#69db7c"
SKALA_BIAYA = ("#3b4cc0", "#88abfd", "#dddddd", "#f4987a", "#b40426")  # rendah -> tinggi

STRUKTUR = {"COLUMN", "BEAM", "SLAB", "FOOTING", "PILE", "STAIR", "EARTHWORK"}
URUT_LEGENDA = ("FOOTING", "PILE", "EARTHWORK", "COLUMN", "BEAM", "SLAB", "STAIR", "WALL", "FLOOR", "WALL_TILE",
                "DOOR", "WINDOW", "RAILING", "CEILING", "ROOF", "LAINNYA")
KELAS_IFC = {
    "IfcWall": "WALL", "IfcWallStandardCase": "WALL", "IfcCurtainWall": "WALL", "IfcPlate": "WALL",
    "IfcColumn": "COLUMN", "IfcBeam": "BEAM", "IfcMember": "BEAM", "IfcSlab": "SLAB", "IfcRoof": "ROOF",
    "IfcFooting": "FOOTING", "IfcPile": "PILE", "IfcDoor": "DOOR", "IfcWindow": "WINDOW", "IfcStair": "STAIR",
    "IfcStairFlight": "STAIR", "IfcRamp": "STAIR", "IfcRampFlight": "STAIR", "IfcRailing": "RAILING",
    "IfcCovering": "CEILING",
}
TAMPIL_LENGKAP, TAMPIL_TEMBUS, TAMPIL_STRUKTUR, TAMPIL_BESI = range(4)
BETON = {"COLUMN", "BEAM", "SLAB", "FOOTING", "PILE", "STAIR", "ROOF"}  # ditampilkan tembus pandang di mode besi
WARNA_BESI = "#d9480f"
WARNA_JENIS_MODE, WARNA_BIAYA_MODE = range(2)
# opsi tampilan 3D yang diingat antar sesi ("1" = tampil)
PREF_3D = {k: f"3d_{k}" for k in ("tepi", "grid", "oklusi", "dimensi", "petunjuk", "legenda_lipat")}

PERAN_RINGKAS = {
    "Elemen terpilih": "Elemen ini", "Pedestal (bagian kolom ini)": "Pedestal", "Segmen kolom yang sama": "Segmen kolom",
    "Sloof di bawah dinding": "Sloof", "Fondasi di bawah kolom": "Fondasi",
    "Fondasi lain di titik kolom yang sama": "Fondasi", "Fondasi menerus di bawah dinding": "Fondasi menerus",
    "Pekerjaan tanah di bawah fondasi": "Pekerjaan tanah",
}
NAMA_TAHAP = {
    "Persiapan": "Pekerjaan Persiapan", "Tanah": "Pekerjaan Tanah", "Fondasi": "Pekerjaan Fondasi",
    "Beton": "Pekerjaan Beton Bertulang", "Dinding": "Pekerjaan Dinding", "Lantai": "Pekerjaan Lantai",
    "Cat": "Pekerjaan Pengecatan", "Atap": "Pekerjaan Atap", "Plafon": "Pekerjaan Plafon",
}


def tersedia() -> tuple:
    """(True, "") bila penampil dapat dibuka. Modul Qt Quick 3D sudah diimpor di atas (ImportError ditangkap
    pemanggil); yang tersisa adalah file tampilan QML yang harus ikut terpasang (CostStruct.spec)."""
    if QML.exists():
        return True, ""
    return False, f"File tampilan {QML.name} tidak ditemukan di {QML.parent}"


def kelas_tampil(info: dict | None, ifc: str) -> str:
    """Kelas elemen untuk warna & penyaring: kelas hasil klasifikasi bila dihitung, selain itu dari tipe IFC."""
    if info and info.get("kelas"):
        return info["kelas"]
    return KELAS_IFC.get(ifc, "UNKNOWN")


def label_kelas(info: dict | None, ifc: str) -> str:
    kelas = kelas_tampil(info, ifc)
    if kelas == "LAINNYA" and info and (info.get("info_lain") or {}).get("label"):
        return info["info_lain"]["label"]
    if kelas == "COLUMN" and info and (info.get("info_kolom") or {}).get("fungsi"):
        return LABEL_FUNGSI.get(info["info_kolom"]["fungsi"], "Kolom")
    if kelas in ElementType._value2member_map_ and kelas != "UNKNOWN":
        return LABEL[ElementType(kelas)]
    return ifc.replace("Ifc", "") if ifc else "Elemen"


# Urutan combo "Jenis elemen" pencarian 3D: mengikuti urutan pekerjaan (tanah, fondasi, struktur, arsitektur, atap)
URUT_JENIS = ("EARTHWORK", "FOOTING", "PILE", "COLUMN", "BEAM", "SLAB", "STAIR", "WALL", "WALL_TILE", "DOOR", "WINDOW",
              "FLOOR", "CEILING", "ROOF", "RAILING", "LAINNYA")
KELAS_TERMASUK = {"rangka_atap": "ROOF", "penutup_atap": "ROOF", "bagian_tangga": "STAIR"}


def jenis_cari(info: dict | None, ifc: str, termasuk: str | None = None) -> tuple:
    """(urutan, label) kelompok elemen di combo "Jenis elemen" pencarian 3D. Kolom digabung satu kelompok (fungsinya
    terlihat di keterangan elemen); elemen lain dipecah per jenis (cladding, kisi, sanitair, ...) karena isinya beragam;
    batang rangka atap / penutup atap / bagian tangga yang sudah termasuk pekerjaan lain dikelompokkan tersendiri."""
    from elemen_lain import LABEL_TERMASUK

    if termasuk in LABEL_TERMASUK and not (info and info.get("baris")):
        kelas, label = KELAS_TERMASUK.get(termasuk, "LAINNYA"), LABEL_TERMASUK[termasuk]
    else:
        kelas = kelas_tampil(info, ifc)
        label = "Kolom" if kelas == "COLUMN" else label_kelas(info, ifc)
    return (URUT_JENIS.index(kelas) if kelas in URUT_JENIS else len(URUT_JENIS)), label


def urut_alami(teks: str) -> list:
    """Kunci urut nama elemen: angka dibandingkan sebagai angka (K2 sebelum K10, As 2 sebelum As 10)."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", teks or "")]


def warna_skala(t: float) -> QColor:
    """Warna skala biaya, t = 0 (rendah) .. 1 (tinggi)."""
    t = min(max(t, 0.0), 1.0) * (len(SKALA_BIAYA) - 1)
    i = min(int(t), len(SKALA_BIAYA) - 2)
    a, b = QColor(SKALA_BIAYA[i]), QColor(SKALA_BIAYA[i + 1])
    f = t - i
    return QColor.fromRgbF(a.redF() + (b.redF() - a.redF()) * f, a.greenF() + (b.greenF() - a.greenF()) * f,
                           a.blueF() + (b.blueF() - a.blueF()) * f)


def peringkat_biaya(peta: dict) -> dict:
    """{gid: t} posisi persentil biaya elemen (0 termurah, 1 termahal) di antara elemen yang punya biaya."""
    nilai = sorted((x["total"], g) for g, x in peta.items() if x["total"] > 0)
    n = len(nilai)
    return {g: (i / (n - 1) if n > 1 else 1.0) for i, (_t, g) in enumerate(nilai)}


def rupiah_ringkas(x: float) -> str:
    if abs(x) >= 1e9:
        return f"Rp {tema.format_angka(x / 1e9, 2)} M"
    if abs(x) >= 1e6:
        return f"Rp {tema.format_angka(x / 1e6, 2)} jt"
    return tema.format_rupiah(x)


# ---------------------------------------------------------------- objek Qt Quick 3D

class Geometri3D(QQuick3DGeometry):
    """Segitiga satu elemen (posisi + normal, tanpa indeks)."""

    def __init__(self, posisi: np.ndarray, normal: np.ndarray, parent=None):
        super().__init__(parent)
        data = np.ascontiguousarray(np.hstack([posisi, normal]), dtype=np.float32)
        self.setVertexData(QByteArray(data.tobytes()))
        self.setStride(24)
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
        self.addAttribute(QQuick3DGeometry.Attribute.PositionSemantic, 0, QQuick3DGeometry.Attribute.F32Type)
        self.addAttribute(QQuick3DGeometry.Attribute.NormalSemantic, 12, QQuick3DGeometry.Attribute.F32Type)
        mn, mx = posisi.min(axis=0), posisi.max(axis=0)
        self.setBounds(QVector3D(*map(float, mn)), QVector3D(*map(float, mx)))


class GeometriGaris(QQuick3DGeometry):
    """Garis lepas (pasangan titik), mis. garis tepi elemen (model3d.garis_tepi)."""

    def __init__(self, titik: np.ndarray, parent=None):
        super().__init__(parent)
        data = np.ascontiguousarray(titik, dtype=np.float32)
        self.setVertexData(QByteArray(data.tobytes()))
        self.setStride(12)
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Lines)
        self.addAttribute(QQuick3DGeometry.Attribute.PositionSemantic, 0, QQuick3DGeometry.Attribute.F32Type)
        if len(data):
            mn, mx = data.min(axis=0), data.max(axis=0)
            self.setBounds(QVector3D(*map(float, mn)), QVector3D(*map(float, mx)))


class GeometriGrid(QQuick3DGeometry):
    """Grid lantai di bidang Y = `y` (muka tanah): garis tiap 1 m, garis tebal tiap 5 m, memudar ke tepi."""

    def __init__(self, xmin: float, xmax: float, zmin: float, zmax: float, y: float, parent=None):
        super().__init__(parent)
        cx, cz = (xmin + xmax) / 2, (zmin + zmax) / 2
        r = max(xmax - xmin, zmax - zmin) / 2 + 8.0  # sedikit lebih luas dari bangunan
        r = math.ceil(r / 5.0) * 5.0
        x0, z0 = math.floor(cx) - r, math.floor(cz) - r
        n = int(2 * r)
        data = []

        def alpha(x, z, kuat):
            d = math.hypot(x - cx, z - cz) / r
            return max(0.0, 1.0 - d) ** 1.6 * (0.55 if kuat else 0.28)

        for i in range(n + 1):
            for j in range(n):  # tiap garis dipecah per 1 m agar transparansinya dapat memudar
                for (xa, za), (xb, zb), kuat in (((x0 + i, z0 + j), (x0 + i, z0 + j + 1), (int(x0) + i) % 5 == 0),
                                                 ((x0 + j, z0 + i), (x0 + j + 1, z0 + i), (int(z0) + i) % 5 == 0)):
                    data += [xa, y, za, 1, 1, 1, alpha(xa, za, kuat), xb, y, zb, 1, 1, 1, alpha(xb, zb, kuat)]
        arr = np.asarray(data, dtype=np.float32)
        self.setVertexData(QByteArray(arr.tobytes()))
        self.setStride(28)
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Lines)
        self.addAttribute(QQuick3DGeometry.Attribute.PositionSemantic, 0, QQuick3DGeometry.Attribute.F32Type)
        self.addAttribute(QQuick3DGeometry.Attribute.ColorSemantic, 12, QQuick3DGeometry.Attribute.F32Type)
        self.setBounds(QVector3D(x0, y, z0), QVector3D(x0 + n, y, z0 + n))


class AdeganModel(QAbstractListModel):
    """Satu baris per elemen 3D; QML membuat satu Model per baris (Repeater3D)."""

    GID, GEOM, WARNA, BURAM, TAMPIL, KLIK, SINAR, GARIS = range(Qt.UserRole + 1, Qt.UserRole + 9)
    _NAMA = {GID: b"gid", GEOM: b"geom", WARNA: b"warna", BURAM: b"buram", TAMPIL: b"tampil", KLIK: b"klik",
             SINAR: b"sinar", GARIS: b"garis"}
    _KUNCI = {WARNA: "warna", BURAM: "buram", TAMPIL: "tampil", KLIK: "klik", SINAR: "sinar"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._baris = []
        self._indeks = {}

    def roleNames(self):  # noqa: N802 (API Qt)
        return self._NAMA

    def rowCount(self, parent=QModelIndex()):  # noqa: N802
        return 0 if parent.isValid() else len(self._baris)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._baris):
            return None
        b = self._baris[index.row()]
        if role == self.GID:
            return b["gid"]
        if role == self.GEOM:
            return b["geom"]
        if role == self.GARIS:
            return b["garis"]
        kunci = self._KUNCI.get(role)
        return b[kunci] if kunci else None

    def atur(self, elemen: list) -> None:
        """elemen: [(gid, Geometri3D)] atau [(gid, Geometri3D, GeometriGaris | None)]."""
        self.beginResetModel()
        self._baris = [{"gid": x[0], "geom": x[1], "garis": x[2] if len(x) > 2 else None, "warna": QColor(WARNA_LAIN),
                        "buram": 1.0, "tampil": True, "klik": True, "sinar": 0.0} for x in elemen]
        self._indeks = {b["gid"]: i for i, b in enumerate(self._baris)}
        self.endResetModel()

    def gids(self) -> list:
        return [b["gid"] for b in self._baris]

    def keadaan(self, gid: str) -> dict | None:
        i = self._indeks.get(gid)
        return dict(self._baris[i]) if i is not None else None

    def perbarui(self, keadaan: dict) -> int:
        """keadaan: {gid: {"warna", "buram", "tampil", "klik", "sinar"}}; hanya baris yang berubah dikirim ke QML."""
        berubah = []
        for gid, k in keadaan.items():
            i = self._indeks.get(gid)
            if i is None:
                continue
            b = self._baris[i]
            peran = [r for r, nama in self._KUNCI.items() if b[nama] != k[nama]]
            if peran:
                b.update({nama: k[nama] for nama in self._KUNCI.values()})
                berubah.append((i, peran))
        if len(berubah) > 64:
            self.dataChanged.emit(self.index(0), self.index(len(self._baris) - 1), list(self._KUNCI))
        else:
            for i, peran in berubah:
                self.dataChanged.emit(self.index(i), self.index(i), peran)
        return len(berubah)


class Backend(QObject):
    """Kamera orbit, warna adegan, dan penghubung klik/sorot dari QML ke Python."""

    pusatChanged = Signal()
    rotasiChanged = Signal()
    jarakChanged = Signal()
    animasiChanged = Signal()
    teksSorotChanged = Signal()
    warnaChanged = Signal()
    opsiChanged = Signal()
    dimensiChanged = Signal()

    dipilih = Signal(str)
    disorot = Signal(str)
    fokus_diminta = Signal(str)

    FOV = 38.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pusat = QVector3D(0, 3, 0)
        self._rotasi = QVector3D(-28, -35, 0)
        self._jarak = 30.0
        self._animasi = False
        self._teks_sorot = ""
        self._sorot = ""
        gelap = QColor(tema.W["latar"]).lightnessF() < 0.5
        self._warna = {
            "latar": QColor("#1c1d20" if gelap else "#e9ebee"),
            "latar_atas": QColor("#33363d" if gelap else "#fbfcfd"),
            "latar_bawah": QColor("#141518" if gelap else "#d6dbe2"),
            "grid": QColor("#c9ced6" if gelap else "#5d6672"),
            "tepi": QColor(18, 18, 20, 150) if gelap else QColor(30, 34, 40, 120),
            "tepi_pilih": QColor("#6b4e00"),
            "label": QColor(tema.W["permukaan"]),
            "garis": QColor(tema.W["garis_kuat"]),
            "teks": QColor(tema.W["teks"]),
            "dimensi": QColor("#e8eaee" if gelap else "#27303b"),
            "dimensi_pilih": QColor(WARNA_PILIH if gelap else "#9a6a00"),
        }
        self._opsi = {"grid": True, "tepi": True, "oklusi": True, "dimensi": True}
        self._dimensi = {"bangunan": {}, "elemen": {}}
        self._henti = QTimer(self, singleShot=True, interval=520, timeout=lambda: self._set_animasi(False))

    # --- properti untuk QML
    def _get_pusat(self):
        return self._pusat

    def _set_pusat(self, v):
        self._henti_animasi_bila_manual()
        if v != self._pusat:
            self._pusat = QVector3D(v)
            self.pusatChanged.emit()

    def _get_rotasi(self):
        return self._rotasi

    def _set_rotasi(self, v):
        self._henti_animasi_bila_manual()
        if v != self._rotasi:
            self._rotasi = QVector3D(v)
            self.rotasiChanged.emit()

    def _get_jarak(self):
        return self._jarak

    def _set_jarak(self, v):
        v = float(min(max(v, 0.4), 5000.0))
        if abs(v - self._jarak) > 1e-6:
            self._jarak = v
            self.jarakChanged.emit()

    def _get_animasi(self):
        return self._animasi

    def _set_animasi(self, v):
        if v != self._animasi:
            self._animasi = v
            self.animasiChanged.emit()

    def _henti_animasi_bila_manual(self):
        if self._animasi and not self._henti.isActive():
            self._set_animasi(False)

    def atur_opsi(self, nama: str, nilai: bool):
        """Opsi tampilan 3D: "grid" (grid lantai), "tepi" (garis tepi elemen), "oklusi" (bayangan sudut), "dimensi"
        (garis ukur bangunan & elemen terpilih, meter)."""
        if self._opsi.get(nama) != bool(nilai):
            self._opsi[nama] = bool(nilai)
            self.opsiChanged.emit()

    def opsi(self, nama: str) -> bool:
        return self._opsi[nama]

    def atur_dimensi(self, bangunan: dict | None = None, elemen: dict | None = None, ganti_elemen: bool = False):
        """Garis ukur per sisi pandang (dimensi3d): `bangunan` disimpan bila diberikan; `elemen` (None = tanpa elemen
        terpilih) diganti bila ganti_elemen."""
        if bangunan is not None:
            self._dimensi["bangunan"] = bangunan
        if ganti_elemen:
            self._dimensi["elemen"] = elemen or {}
        self.dimensiChanged.emit()

    def gambar_dimensi(self) -> dict:
        return self._dimensi

    def _get_teks(self):
        return self._teks_sorot

    def set_teks_sorot(self, teks: str):
        if teks != self._teks_sorot:
            self._teks_sorot = teks
            self.teksSorotChanged.emit()

    pusat = Property(QVector3D, _get_pusat, _set_pusat, notify=pusatChanged)
    rotasi = Property(QVector3D, _get_rotasi, _set_rotasi, notify=rotasiChanged)
    jarak = Property(float, _get_jarak, _set_jarak, notify=jarakChanged)
    animasi = Property(bool, _get_animasi, _set_animasi, notify=animasiChanged)
    teksSorot = Property(str, _get_teks, notify=teksSorotChanged)
    warnaLatar = Property(QColor, lambda s: s._warna["latar"], notify=warnaChanged)
    warnaLatarAtas = Property(QColor, lambda s: s._warna["latar_atas"], notify=warnaChanged)
    warnaLatarBawah = Property(QColor, lambda s: s._warna["latar_bawah"], notify=warnaChanged)
    warnaGrid = Property(QColor, lambda s: s._warna["grid"], notify=warnaChanged)
    warnaTepi = Property(QColor, lambda s: s._warna["tepi"], notify=warnaChanged)
    warnaTepiPilih = Property(QColor, lambda s: s._warna["tepi_pilih"], notify=warnaChanged)
    grid = Property(bool, lambda s: s._opsi["grid"], notify=opsiChanged)
    tepi = Property(bool, lambda s: s._opsi["tepi"], notify=opsiChanged)
    oklusi = Property(bool, lambda s: s._opsi["oklusi"], notify=opsiChanged)
    dimensi = Property(bool, lambda s: s._opsi["dimensi"], notify=opsiChanged)
    gambarDimensi = Property("QVariant", gambar_dimensi, notify=dimensiChanged)
    warnaDimensi = Property(QColor, lambda s: s._warna["dimensi"], notify=warnaChanged)
    warnaDimensiPilih = Property(QColor, lambda s: s._warna["dimensi_pilih"], notify=warnaChanged)
    warnaPilih = Property(QColor, lambda s: QColor(WARNA_PILIH), notify=warnaChanged)
    warnaLabel = Property(QColor, lambda s: s._warna["label"], notify=warnaChanged)
    warnaGaris = Property(QColor, lambda s: s._warna["garis"], notify=warnaChanged)
    warnaTeks = Property(QColor, lambda s: s._warna["teks"], notify=warnaChanged)
    fov = Property(float, lambda s: s.FOV, constant=True)

    # --- dipanggil QML
    @Slot(str)
    def pilih(self, gid: str):
        self.dipilih.emit(gid)

    @Slot(str)
    def sorot(self, gid: str):
        if gid != self._sorot:
            self._sorot = gid
            self.disorot.emit(gid)

    @Slot(str)
    def fokus(self, gid: str):
        self.fokus_diminta.emit(gid)

    @Slot(float)
    def zoom(self, delta: float):
        self._set_animasi(False)
        self._set_jarak(self._jarak * 0.86 ** (delta / 120.0))

    # --- dipakai Python
    def kamera(self, pusat=None, rotasi=None, jarak=None, animasi: bool = True):
        """Pindahkan kamera; dengan animasi, yaw dipilih yang terdekat agar tidak berputar lebih dari setengah putaran."""
        if rotasi is not None:
            yaw = rotasi.y()
            yaw += 360.0 * round((self._rotasi.y() - yaw) / 360.0)
            rotasi = QVector3D(rotasi.x(), yaw, 0)
        self._set_animasi(animasi)
        if animasi:
            self._henti.start()
        if pusat is not None and pusat != self._pusat:
            self._pusat = QVector3D(pusat)
            self.pusatChanged.emit()
        if rotasi is not None and rotasi != self._rotasi:
            self._rotasi = rotasi
            self.rotasiChanged.emit()
        if jarak is not None:
            self._set_jarak(jarak)

    def jarak_muat(self, radius: float) -> float:
        """Jarak kamera agar bola berjari-jari `radius` mengisi tinggi tampilan."""
        return max(radius, 0.3) / math.sin(math.radians(self.FOV) / 2) * 0.92


# ---------------------------------------------------------------- legenda di atas tampilan 3D

def _gaya_kaca(nama: str, jenis: str = "QFrame") -> str:
    """Panel mengambang di atas tampilan 3D: latar permukaan agak tembus, garis tipis, sudut membulat."""
    latar = QColor(tema.W["permukaan"])
    return (f"{jenis}#{nama} {{ background-color: rgba({latar.red()},{latar.green()},{latar.blue()},228);"
            f" border: 1px solid {tema.W['garis']}; border-radius: 11px; }}")


class Legenda(QFrame):
    """Legenda warna di pojok kiri bawah tampilan 3D. Klik judulnya untuk melipat / membuka."""

    dilipat = Signal(bool)
    TINGGI_JUDUL = 30

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("legenda3d")
        self.setStyleSheet(_gaya_kaca("legenda3d"))
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Klik judul untuk melipat / membuka legenda")
        self._mode = WARNA_JENIS_MODE
        self._judul = "Warna menurut jenis"
        self._entri = []
        self._skala = ("", "", "")
        self._kolom, self._lebar_kolom = 1, 160
        self._lipat = False

    @property
    def terlipat(self) -> bool:
        return self._lipat

    def atur_lipat(self, lipat: bool):
        self._lipat = bool(lipat)
        self._ukur()

    def mousePressEvent(self, event):
        if event.position().y() <= self.TINGGI_JUDUL + 4:
            self.atur_lipat(not self._lipat)
            self.dilipat.emit(self._lipat)
        event.accept()

    def atur_jenis(self, kelas_ada: list, ada_lain: bool, ada_termasuk: bool = False):
        self._mode = WARNA_JENIS_MODE
        self._judul = "Warna menurut jenis"
        nama = {"LAINNYA": "Fasad, atap & lansekap lain"}
        self._entri = [(WARNA_JENIS[k], nama.get(k) or LABEL[ElementType(k)]) for k in URUT_LEGENDA if k in kelas_ada]
        if ada_termasuk:
            self._entri.append((WARNA_TERMASUK, "Termasuk pekerjaan lain"))
        if ada_lain:
            self._entri.append((WARNA_LAIN, "Tidak dihitung di RAB"))
        self._entri += [(WARNA_PILIH, "Elemen dipilih"), (WARNA_TERKAIT, "Ikut dihitung")]
        self._ukur()

    def atur_entri(self, judul: str, entri: list):
        self._mode = WARNA_JENIS_MODE
        self._judul = judul
        self._entri = list(entri)
        self._ukur()

    def atur_biaya(self, rendah: str, tengah: str, tinggi: str):
        self._mode = WARNA_BIAYA_MODE
        self._judul = "Warna menurut biaya elemen"
        self._skala = (rendah, tengah, tinggi)
        self._entri = [(WARNA_LAIN, "Tidak dihitung di RAB"), (WARNA_PILIH, "Elemen dipilih"),
                       (WARNA_TERKAIT, "Ikut dihitung")]
        self._ukur()

    def _ukur(self):
        f = self.font()
        f.setPixelSize(11)
        fm = QFontMetrics(f)
        f.setBold(True)
        lebar_judul = QFontMetrics(f).horizontalAdvance(self._judul) + 44
        if self._lipat:
            self.setFixedSize(lebar_judul, self.TINGGI_JUDUL)
            self.update()
            return
        self._kolom = 2 if len(self._entri) > 9 else 1
        self._lebar_kolom = max([fm.horizontalAdvance(t) for _w, t in self._entri] + [70]) + 30
        baris = math.ceil(len(self._entri) / self._kolom)
        lebar = 20 + self._lebar_kolom * self._kolom
        tinggi = self.TINGGI_JUDUL + 17 * baris + 8 + (50 if self._mode == WARNA_BIAYA_MODE else 0)
        self.setFixedSize(max(lebar, lebar_judul, 210 if self._mode == WARNA_BIAYA_MODE else 0), tinggi)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        f = p.font()
        f.setPixelSize(11)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(tema.W["teks"]))
        p.drawText(12, 19, self._judul)
        # panah lipat di kanan judul
        p.setPen(QPen(QColor(tema.W["teks_samar"]), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x, y = self.width() - 18, 15
        if self._lipat:
            p.drawPolyline([QPointF(x - 4, y - 2), QPointF(x, y + 2), QPointF(x + 4, y - 2)])
        else:
            p.drawPolyline([QPointF(x - 4, y + 2), QPointF(x, y - 2), QPointF(x + 4, y + 2)])
        if self._lipat:
            p.end()
            return
        f.setBold(False)
        p.setFont(f)
        y = self.TINGGI_JUDUL
        if self._mode == WARNA_BIAYA_MODE:
            g = QLinearGradient(12, 0, self.width() - 12, 0)
            for i, w in enumerate(SKALA_BIAYA):
                g.setColorAt(i / (len(SKALA_BIAYA) - 1), QColor(w))
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawRoundedRect(12, y, self.width() - 24, 9, 4, 4)
            p.setPen(QColor(tema.W["teks_redup"]))
            rendah, tengah, tinggi = self._skala
            p.drawText(12, y + 25, rendah)
            p.drawText(self.width() - 12 - p.fontMetrics().horizontalAdvance(tinggi), y + 25, tinggi)
            p.setPen(QColor(tema.W["teks_samar"]))
            p.drawText(12, y + 40, f"median {tengah}")
            y += 50
        baris = math.ceil(len(self._entri) / self._kolom)
        for i, (warna, teks) in enumerate(self._entri):
            x = 12 + (i // baris) * self._lebar_kolom
            yy = y + (i % baris) * 17
            p.setPen(QPen(QColor(0, 0, 0, 70), 1))
            p.setBrush(QColor(warna))
            p.drawRoundedRect(QRectF(x, yy + 2, 11, 11), 3, 3)
            p.setPen(QColor(tema.W["teks_redup"]))
            p.drawText(x + 18, yy + 12, teks)
        p.end()


# ---------------------------------------------------------------- panel kebutuhan biaya

class _Baris(QFrame):
    """Satu item pekerjaan: nama, volume × harga satuan, jumlah."""

    def __init__(self, b: dict, asal: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("baris3d")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(10)
        kiri = QVBoxLayout()
        kiri.setSpacing(1)
        nama = b["nama"] + (f" — {b['uraian']}" if b.get("uraian") and b.get("diameter") else "")
        l_nama = tema.label(nama, wrap=True)
        l_nama.setStyleSheet(f"color: {tema.W['teks']}; font-size: 12px;")
        kiri.addWidget(l_nama)
        rinci = f"{tema.format_angka(b['volume'], 3)} {b['satuan']} × {tema.format_rupiah(b['harga'])}"
        tanda = []
        if b.get("diedit_manual"):
            tanda.append("volume diedit")
        if b.get("harga_manual") is not None:
            tanda.append("harga khusus")
        if asal:
            rinci += f"  ·  {asal}"
        l_rinci = tema.label(rinci + (f"  ·  {', '.join(tanda)}" if tanda else ""), "petunjuk", wrap=True)
        kiri.addWidget(l_rinci)
        lay.addLayout(kiri, stretch=1)
        l_jumlah = tema.label(tema.format_rupiah(b["jumlah"]))
        l_jumlah.setStyleSheet(f"color: {tema.W['teks_kuat']}; font-weight: 700; font-size: 12px;")
        l_jumlah.setAlignment(Qt.AlignRight | Qt.AlignTop)
        lay.addWidget(l_jumlah, alignment=Qt.AlignTop)
        tip = [f"<b>{nama}</b>", f"Kode: {b['kode']}"]
        if b.get("rumus"):
            tip.append(f"Rumus: {b['rumus']}")
        tip.append(f"{tema.format_angka(b['volume'], 3)} {b['satuan']} × {tema.format_rupiah(b['harga'])} "
                   f"= {tema.format_rupiah(b['jumlah'])}")
        self.setToolTip("<br>".join(tip))


class PanelBiaya3D(QFrame):
    """Panel kanan penampil 3D: kondisi kosong, atau rincian kebutuhan biaya elemen terpilih."""

    minta_bahan = Signal(int, str, str, str)  # elemen_id, slot, kunci, nama elemen
    minta_bahan_lengkap = Signal(int, str)  # elemen_id, nama elemen
    minta_jenis = Signal(int, object, str)  # elemen_id, kunci jenis (None = otomatis), nama elemen
    minta_tabel = Signal(str)  # nama elemen
    minta_fokus = Signal()
    terkait_diubah = Signal(bool)

    PER_TAHAP, PER_BAGIAN = 0, 1

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self.setMinimumWidth(380)
        self._data = None
        self._opsi = {}
        self._mode = self.PER_TAHAP
        self.setStyleSheet(
            f"QFrame#baris3d {{ background: transparent; border-radius: 8px; }}"
            f" QFrame#baris3d:hover {{ background-color: {tema.W['permukaan_2']}; }}"
            f" QFrame#seksi3d {{ background-color: {tema.W['permukaan_2']}; border: 1px solid {tema.W['garis']};"
            f" border-radius: 10px; }}"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack, stretch=1)

        # halaman 0: belum ada yang dipilih
        kosong = QWidget()
        lk = QVBoxLayout(kosong)
        lk.setContentsMargins(28, 28, 28, 28)
        lk.addStretch(2)
        lk.addWidget(tema.IkonKosong("kubus"), alignment=Qt.AlignHCenter)
        lk.addSpacing(10)
        j = tema.label("Klik elemen pada model", "judulDialog")
        j.setAlignment(Qt.AlignHCenter)
        lk.addWidget(j)
        d = tema.label("Kebutuhan biaya elemen yang diklik akan muncul di sini, lengkap dengan urutan pekerjaannya "
                       "dan pilihan bahannya.", "subjudul", wrap=True)
        d.setAlignment(Qt.AlignHCenter)
        lk.addWidget(d)
        lk.addSpacing(18)
        for kunci, isi in (("Klik", "pilih elemen (kolom, balok, dinding, fondasi, ...)"),
                           ("Dobel klik", "dekatkan kamera ke elemen"),
                           ("Seret kiri", "putar model"),
                           ("Seret kanan", "geser model"),
                           ("Roda mouse", "perbesar / perkecil"),
                           ("Esc", "batal pilih")):
            baris = QHBoxLayout()
            k = tema.chip(kunci, "netral")
            k.setFixedWidth(96)
            k.setAlignment(Qt.AlignCenter)
            baris.addWidget(k)
            baris.addWidget(tema.label(isi, "subjudul", wrap=True), stretch=1)
            lk.addLayout(baris)
        lk.addStretch(3)
        self.stack.addWidget(kosong)

        # halaman 1: rincian
        isi = QWidget()
        li = QVBoxLayout(isi)
        li.setContentsMargins(0, 0, 0, 0)
        li.setSpacing(0)
        self.gulir = QScrollArea()
        self.gulir.setWidgetResizable(True)
        self.gulir.setFrameShape(QFrame.NoFrame)
        self.gulir.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.konten = QWidget()
        self.lay_konten = QVBoxLayout(self.konten)
        self.lay_konten.setContentsMargins(20, 18, 16, 14)
        self.lay_konten.setSpacing(10)
        self.gulir.setWidget(self.konten)
        li.addWidget(self.gulir, stretch=1)
        bawah = QFrame()
        bawah.setStyleSheet(f"QFrame {{ border-top: 1px solid {tema.W['garis']}; background: transparent; }}")
        lb = QHBoxLayout(bawah)
        lb.setContentsMargins(14, 10, 14, 12)
        lb.setSpacing(8)
        self.btn_fokus = tema.tombol("Fokus", "ghost", "cari", "Dekatkan kamera ke elemen ini (dobel klik)")
        self.btn_fokus.clicked.connect(self.minta_fokus.emit)
        self.btn_tabel = tema.tombol("Lihat di Tabel RAB", "secondary", None,
                                     "Buka tabel RAB mode Per Elemen dengan pencarian nama elemen ini")
        self.btn_tabel.clicked.connect(lambda: self._data and self.minta_tabel.emit(self._data["utama"]["judul"]))
        self.btn_bahan = tema.tombol("Ganti Bahan…", "secondary", None,
                                     "Semua pilihan bahan elemen ini beserta kebutuhan bahannya")
        self.btn_bahan.clicked.connect(
            lambda: self._data and self.minta_bahan_lengkap.emit(self._data["utama"]["elemen_id"],
                                                                 self._data["utama"]["judul"]))
        lb.addWidget(self.btn_fokus)
        lb.addStretch()
        lb.addWidget(self.btn_tabel)
        lb.addWidget(self.btn_bahan)
        li.addWidget(bawah)
        self.stack.addWidget(isi)
        self.bawah = bawah

    # ------------------------------------------------------------ isi

    def kosong(self):
        self._data = None
        self.stack.setCurrentIndex(0)

    def _mulai(self):
        tema.kosongkan_layout(self.lay_konten)
        self.stack.setCurrentIndex(1)

    def tidak_dihitung(self, judul: str, label: str, lantai: str | None, alasan: str, jenis: dict | None = None):
        """Elemen yang ada di model tetapi tidak menghasilkan item RAB. `jenis` (elemen lain): pilihan jenis tetap
        ditampilkan agar elemen yang dikecualikan pengguna dapat dihitung kembali."""
        self._data = None
        self._mulai()
        self._kepala(label, lantai, judul, "")
        kartu = tema.KartuStat("Kebutuhan biaya")
        kartu.set_data("Tidak dihitung", "")
        self.lay_konten.addWidget(kartu)
        self.lay_konten.addWidget(tema.label(alasan, "subjudul", wrap=True))
        if jenis:
            self._seksi_jenis(jenis["elemen_id"], judul, jenis)
        self.lay_konten.addStretch()
        for b in (self.btn_tabel, self.btn_bahan):
            b.hide()

    def termasuk(self, judul: str, label: str, lantai: str | None, data: dict):
        """Elemen yang tidak dihitung tersendiri karena sudah termasuk pekerjaan lain (mis. batang rangka atap)."""
        self._data = None
        self._mulai()
        self._kepala(label, lantai, judul, "")
        kartu = tema.KartuStat("Termasuk dalam pekerjaan lain", utama=True)
        nama = ", ".join(dict.fromkeys(b["baris"][0]["nama"] for b in data["bagian"] if b["baris"]))
        kartu.set_data(tema.format_rupiah(data["total"]), f"{nama} pada {len(data['bagian'])} elemen (diberi warna hijau)")
        kartu._ket.setWordWrap(True)
        self.lay_konten.addWidget(kartu)
        self.lay_konten.addWidget(tema.label(data["keterangan"], "subjudul", wrap=True))
        for b in data["bagian"]:
            self._judul_seksi(b["judul"], tema.format_rupiah(b["total"]))
            for r in b["baris"]:
                self.lay_konten.addWidget(_Baris(r))
        self.lay_konten.addStretch()
        for w in (self.btn_tabel, self.btn_bahan):
            w.hide()

    def tampilkan(self, data: dict, opsi_harga: dict, terkait_aktif: bool, pesan: str = ""):
        self._data = data
        self._opsi = opsi_harga
        self._terkait_aktif = terkait_aktif
        self._pesan = pesan
        self._gambar()

    def _gambar(self):
        data = self._data
        posisi = self.gulir.verticalScrollBar().value()
        self._mulai()
        u = data["utama"]
        self._kepala(u["label_kelas"], u["lantai"], u["judul"], u["dimensi"])

        kartu = tema.KartuStat("Kebutuhan biaya", utama=True)
        per_peran = {}
        for b in data["bagian"]:
            k = PERAN_RINGKAS.get(b["peran"], b["peran"])
            per_peran[k] = per_peran.get(k, 0.0) + b["total"]
        ket = "  ·  ".join(f"{k} {rupiah_ringkas(v)}" for k, v in per_peran.items()) if len(per_peran) > 1 else (
            f"{sum(len(b['baris']) for b in data['bagian'])} item pekerjaan")
        kartu.set_data(tema.format_rupiah(data["total"]), ket)
        kartu._ket.setWordWrap(True)
        self.lay_konten.addWidget(kartu)

        if data["ada_terkait"]:
            # kotak centang + label yang dapat membungkus baris (teks QCheckBox tidak bisa dibungkus)
            baris = QHBoxLayout()
            baris.setSpacing(8)
            cb = QCheckBox()
            cb.setChecked(self._terkait_aktif)
            tip = "Bagian yang ikut dihitung diberi warna hijau di model 3D. Matikan untuk melihat biaya elemen ini saja."
            cb.setToolTip(tip)
            # panel dibangun ulang setelah sinyal widget ini selesai (widget pengirim ikut dihapus)
            cb.toggled.connect(lambda aktif: self._tunda(self.terkait_diubah.emit, aktif))
            teks = tema.label(self._teks_terkait(u["kelas"]), wrap=True)
            teks.setToolTip(tip)
            teks.setCursor(Qt.PointingHandCursor)
            teks.mousePressEvent = lambda _e, c=cb: c.toggle()
            baris.addWidget(cb, alignment=Qt.AlignTop)
            baris.addWidget(teks, stretch=1)
            self.lay_konten.addLayout(baris)
        if self._pesan:
            self.lay_konten.addWidget(tema.label(self._pesan, "petunjuk", wrap=True))

        if data.get("jenis"):
            self._seksi_jenis(u["elemen_id"], u["judul"], data["jenis"])
        if data["slot"]:
            self._seksi_bahan(u, data["slot"])

        if not any(b["baris"] for b in data["bagian"]):
            self.lay_konten.addWidget(tema.label("Elemen ini tidak menghasilkan item pekerjaan.", "subjudul", wrap=True))
        else:
            self._pilihan_mode()
            if self._mode == self.PER_TAHAP:
                self._isi_per_tahap(data)
            else:
                self._isi_per_bagian(data)
        self.lay_konten.addStretch()
        self.btn_tabel.show()
        self.btn_bahan.setVisible(bool(data["slot"]))
        QTimer.singleShot(0, lambda: self.gulir.verticalScrollBar().setValue(posisi))

    def _kepala(self, label_kelas: str, lantai: str | None, judul: str, dimensi: str):
        chips = QHBoxLayout()
        chips.setSpacing(6)
        chips.addWidget(tema.chip(label_kelas, "info"))
        if lantai:
            chips.addWidget(tema.chip(lantai, "netral"))
        chips.addStretch()
        self.lay_konten.addLayout(chips)
        j = tema.label(judul, "judulDialog", wrap=True)
        j.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lay_konten.addWidget(j)
        if dimensi:
            self.lay_konten.addWidget(tema.label(dimensi, "subjudul", wrap=True))

    @staticmethod
    def _teks_terkait(kelas: str) -> str:
        if kelas == "COLUMN":
            return "Termasuk pedestal, fondasi & pekerjaan tanah di bawahnya"
        if kelas == "WALL":
            return "Termasuk sloof, fondasi menerus & pekerjaan tanah di bawahnya"
        if kelas in ("FOOTING", "PILE"):
            return "Termasuk fondasi lain & pekerjaan tanah di titik ini"
        return "Termasuk elemen di bawahnya"

    def _judul_seksi(self, teks: str, kanan: str = ""):
        baris = QHBoxLayout()
        baris.setContentsMargins(0, 8, 0, 0)
        l = tema.label(teks.upper())
        l.setStyleSheet(f"color: {tema.W['teks_samar']}; font-size: 11px; font-weight: 800; letter-spacing: 0.6px;")
        baris.addWidget(l, stretch=1)
        if kanan:
            r = tema.label(kanan)
            r.setStyleSheet(f"color: {tema.W['teks_redup']}; font-size: 11px; font-weight: 700;")
            baris.addWidget(r)
        self.lay_konten.addLayout(baris)

    def _seksi_jenis(self, elemen_id: int, nama: str, jenis: dict):
        """Jenis elemen lain yang dikenali dari nama/teks model, dapat dikoreksi pengguna."""
        from elemen_lain import pilihan_jenis

        self._judul_seksi("Jenis elemen")
        kartu = QFrame()
        kartu.setObjectName("seksi3d")
        lk = QVBoxLayout(kartu)
        lk.setContentsMargins(12, 10, 12, 10)
        lk.setSpacing(6)
        atas = QHBoxLayout()
        atas.addWidget(tema.label("<b>Dikenali dari nama & keterangan model</b>", wrap=True), stretch=1)
        atas.addWidget(tema.chip("dikoreksi pengguna" if jenis["manual"] else "otomatis",
                                 "peringatan" if jenis["manual"] else "netral"))
        lk.addLayout(atas)
        cb = QComboBox()
        cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(12)
        cb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        cb.view().setMinimumWidth(420)
        cb.setFocusPolicy(Qt.StrongFocus)
        cb.wheelEvent = lambda e: e.ignore()
        for kunci, label in pilihan_jenis():
            cb.addItem(label + ("  (otomatis)" if kunci == jenis["otomatis"] else ""), kunci)
        cb.setCurrentIndex(max(0, cb.findData(jenis["kunci"])))
        cb.currentIndexChanged.connect(
            lambda _i, c=cb: self._tunda(self.minta_jenis.emit, elemen_id,
                                         None if c.currentData() == jenis["otomatis"] else c.currentData(), nama))
        cb.setToolTip("Bila penamaan model tidak lazim, pilih jenis yang benar. Kuantitas dihitung ulang tanpa membaca "
                      "file IFC, dapat diurungkan (Ctrl+Z), dan tetap berlaku saat IFC dibaca ulang.")
        lk.addWidget(cb)
        lk.addWidget(tema.label("Pilih \"Tidak dihitung\" bila elemen ini sudah termasuk pekerjaan lain atau di luar "
                                "lingkup RAB.", "petunjuk", wrap=True))
        self.lay_konten.addWidget(kartu)

    def _seksi_bahan(self, u: dict, slot: dict):
        self._judul_seksi("Pilihan bahan elemen ini")
        for kode, s in slot.items():
            info = SLOT[kode]
            kartu = QFrame()
            kartu.setObjectName("seksi3d")
            lk = QVBoxLayout(kartu)
            lk.setContentsMargins(12, 10, 12, 10)
            lk.setSpacing(6)
            atas = QHBoxLayout()
            atas.addWidget(tema.label(f"<b>{info.judul}</b>"), stretch=1)
            atas.addWidget(tema.chip("khusus elemen ini" if s["khusus"] else "ikut pilihan proyek",
                                     "info" if s["khusus"] else "netral"))
            lk.addLayout(atas)
            cb = QComboBox()
            cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            cb.setMinimumContentsLength(12)  # teks pilihan panjang tidak melebarkan panel
            cb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            cb.view().setMinimumWidth(460)
            cb.setFocusPolicy(Qt.StrongFocus)
            cb.wheelEvent = lambda e: e.ignore()  # roda mouse menggulir panel, bukan mengganti bahan
            kini = self._biaya_opsi(kode, s["kunci"], s["volume"])
            for o in info.opsi:
                biaya = self._biaya_opsi(kode, o.kunci, s["volume"])
                teks = o.label
                if biaya is not None:
                    teks += f"  —  {tema.format_rupiah(biaya)}"
                    if o.kunci != s["kunci"] and kini is not None and abs(biaya - kini) >= 1:
                        teks += f"  ({'+' if biaya > kini else '−'}{rupiah_ringkas(abs(biaya - kini))})"
                cb.addItem(teks, o.kunci)
                cb.setItemData(cb.count() - 1, teks, Qt.ToolTipRole)
            cb.setCurrentIndex(max(0, cb.findData(s["kunci"])))
            cb.currentIndexChanged.connect(
                lambda _i, c=cb, k=kode: self._tunda(self.minta_bahan.emit, u["elemen_id"], k, c.currentData(),
                                                     u["judul"]))
            cb.setToolTip("Harga di setiap pilihan = volume elemen ini × harga satuan pilihan itu. Mengganti bahan "
                          "langsung menghitung ulang RAB dan dapat diurungkan (Ctrl+Z).")
            lk.addWidget(cb)
            harga = f"<b>{tema.format_rupiah(kini)}</b> untuk " if kini is not None else ""
            lk.addWidget(tema.label(f"{harga}{tema.format_angka(s['volume'], 2)} {s['satuan']} · hanya elemen ini, "
                                    "total RAB langsung diperbarui", "petunjuk", wrap=True))
            self.lay_konten.addWidget(kartu)

    @staticmethod
    def _tunda(fungsi, *args):
        """Jalankan setelah sinyal widget pengirim selesai: panel dibangun ulang dan widget itu ikut dihapus."""
        QTimer.singleShot(0, lambda: fungsi(*args))

    def _biaya_opsi(self, slot: str, kunci: str, volume: float):
        info = self._opsi.get(kode_varian(slot, kunci))
        return volume * info["harga"] if info else None

    def _pilihan_mode(self):
        baris = QHBoxLayout()
        baris.setContentsMargins(0, 8, 0, 0)
        baris.setSpacing(0)
        grup = QButtonGroup(self.konten)
        for i, (teks, posisi, tip) in enumerate((
            ("Urutan pekerjaan", "kiri", "Item dikelompokkan per tahap pekerjaan: tanah → fondasi → beton → dinding → "
             "finishing"),
            ("Per bagian", "kanan", "Item dikelompokkan per elemen: elemen ini, pedestal, fondasi, pekerjaan tanah"),
        )):
            b = QPushButton(teks)
            b.setObjectName("segmen")
            b.setProperty("posisi", posisi)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tip)
            b.setChecked(i == self._mode)
            grup.addButton(b, i)
            baris.addWidget(b)
        baris.addStretch()
        grup.idClicked.connect(lambda i: self._tunda(self._ganti_mode, i))
        self.lay_konten.addLayout(baris)

    def _ganti_mode(self, i: int):
        if i != self._mode:
            self._mode = i
            self._gambar()

    def _isi_per_tahap(self, data: dict):
        banyak = len([b for b in data["bagian"] if b["baris"]]) > 1
        per_kat = {}
        for b in data["bagian"]:
            asal = b["judul"] if banyak else ""
            for r in b["baris"]:
                per_kat.setdefault(r["kategori"] or "Lainnya", []).append((r, asal))
        for no, kat in enumerate(sorted(per_kat, key=urutan_kategori), start=1):
            isi = per_kat[kat]
            self._judul_seksi(f"{no}. {NAMA_TAHAP.get(kat, 'Pekerjaan ' + kat)}",
                              tema.format_rupiah(sum(r["jumlah"] for r, _a in isi)))
            for r, asal in isi:
                self.lay_konten.addWidget(_Baris(r, asal))

    def _isi_per_bagian(self, data: dict):
        for b in data["bagian"]:
            if not b["baris"]:
                continue
            self._judul_seksi(PERAN_RINGKAS.get(b["peran"], b["peran"]), tema.format_rupiah(b["total"]))
            judul = tema.label(f"<b>{b['judul']}</b>" + (f"  ·  {b['dimensi']}" if b["dimensi"] else ""),
                               "subjudul", wrap=True)
            self.lay_konten.addWidget(judul)
            for r in b["baris"]:
                self.lay_konten.addWidget(_Baris(r))


# ---------------------------------------------------------------- jendela penampil

_CACHE = {}


def _garis(e) -> "GeometriGaris | None":
    """Garis tepi elemen 3D (None bila elemen tidak punya sisi tajam, mis. pipa bulat halus)."""
    from model3d import garis_tepi

    titik = garis_tepi(e.posisi, e.normal)
    return GeometriGaris(titik) if len(titik) else None


def muat_model(path: str, progress=None):
    """Model3D dari cache (kunci: path + waktu ubah file); dibaca ulang bila file IFC berubah."""
    from model3d import muat_model3d

    p = Path(path)
    kunci = (str(p.resolve()), p.stat().st_mtime)
    if kunci not in _CACHE:
        model = muat_model3d(str(p), progress)
        _CACHE.clear()  # simpan satu model saja: model besar memakan memori
        _CACHE[kunci] = model
    return _CACHE[kunci]


def ada_di_cache(path: str) -> bool:
    try:
        p = Path(path)
        return (str(p.resolve()), p.stat().st_mtime) in _CACHE
    except OSError:
        return False


class Penampil3D(QWidget):
    """Mode Model 3D: tampilan 3D (kiri) + panel kebutuhan biaya (kanan).

    Dengan `halaman` (halaman estimasi), widget ini ditanam di halaman itu sebagai mode: tombol Kembali ke RAB,
    Urungkan / Ulangi memakai riwayat halaman (`riwayat`), perubahan bahan lewat `terapkan_perubahan` (tersimpan
    langsung ke database proyek, tabel RAB dan export memakai data yang sama), dan Lihat di Tabel RAB
    (`lihat_elemen`). Tanpa `halaman` (uji mandiri, tes), widget ini dapat dibuka sebagai jendela sendiri."""

    def __init__(self, proyek_id: int, nama_proyek: str, model, halaman=None, parent=None):
        super().__init__(parent)
        self.proyek_id = proyek_id
        self.model3d = model
        self.halaman = halaman
        self.setObjectName("halaman")
        if halaman is None:
            self.setWindowTitle(f"Model 3D — {nama_proyek}")
            self.setWindowIcon(tema.ikon_aplikasi())
            self.resize(1380, 860)

        self._e3d = model.per_gid()
        self._kotak = {g: e.kotak for g, e in self._e3d.items()}
        self._peta = {}
        self._peringkat = {}
        self._pilih = ""
        self._sorot = ""
        self._terkait = set()
        self._termasuk_terkait = True
        self._opsi = None

        root = QVBoxLayout(self)
        if halaman is not None:
            root.setContentsMargins(32, 22, 32, 20)  # sama dengan halaman estimasi
        else:
            root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)
        kepala = QHBoxLayout()
        kepala.setSpacing(10)
        riwayat = getattr(halaman, "riwayat", None)
        if halaman is not None:
            self.btn_kembali = tema.tombol("Kembali ke RAB", "ghost", "kembali",
                                           "Kembali ke tabel RAB (Esc). Semua perubahan sudah tersimpan.")
            self.btn_kembali.clicked.connect(self.kembali)
            kepala.addWidget(self.btn_kembali, alignment=Qt.AlignTop)
            kepala.addSpacing(6)
        kol, _j, self.label_sub = tema.header_halaman(
            f"Model 3D — {nama_proyek}", "Klik elemen untuk melihat kebutuhan biayanya.", potong=True)
        kepala.addLayout(kol, stretch=1)
        self.chip_simpan = tema.chip("✓ Tersimpan otomatis", "sukses")
        self.chip_simpan.setToolTip(
            "Setiap perubahan (bahan, volume, harga) langsung tersimpan ke database proyek. Tabel RAB, rekap, dan "
            "Export RAB memakai data yang sama, jadi hasilnya selalu sama dengan yang tampil di sini. "
            "Ctrl+S menyimpan salinan file proyek (.coststruct).")
        kepala.addWidget(self.chip_simpan, alignment=Qt.AlignVCenter)
        self.btn_urungkan = tema.tombol("↶ Urungkan", "ghost", None, "Batalkan perubahan terakhir (Ctrl+Z)")
        self.btn_ulangi = tema.tombol("↷ Ulangi", "ghost", None, "Ulangi perubahan yang dibatalkan (Ctrl+Y)")
        self.btn_urungkan.clicked.connect(self.urungkan)
        self.btn_ulangi.clicked.connect(self.ulangi)
        for b in (self.btn_urungkan, self.btn_ulangi):
            kepala.addWidget(b, alignment=Qt.AlignTop)
            b.setVisible(riwayat is not None)
        if riwayat is not None:
            # sinyal riwayat langsung ke tombol (tanpa memanggil riwayat lagi: aman saat halaman ditutup)
            riwayat.canUndoChanged.connect(self.btn_urungkan.setEnabled)
            riwayat.canRedoChanged.connect(self.btn_ulangi.setEnabled)
            riwayat.undoTextChanged.connect(
                lambda t: self.btn_urungkan.setToolTip(f"Batalkan: {t} (Ctrl+Z)" if t else "Belum ada perubahan"))
            riwayat.redoTextChanged.connect(
                lambda t: self.btn_ulangi.setToolTip(f"Ulangi: {t} (Ctrl+Y)" if t else "Tidak ada yang diulangi"))
            self._perbarui_riwayat()
        if halaman is not None and hasattr(halaman, "_buka_export"):
            self.btn_export = tema.tombol("Export RAB", "primary", "unduh",
                                          "Export ke Excel / PDF (Ctrl+E), termasuk perubahan dari mode 3D")
            self.btn_export.clicked.connect(halaman._buka_export)
            kepala.addWidget(self.btn_export, alignment=Qt.AlignTop)
        root.addLayout(kepala)

        # --- baris alat: cari elemen (kiri) + lantai & mode tampilan (kanan), satu baris
        alat = QHBoxLayout()
        alat.setSpacing(10)
        ikon_cari = QLabel()
        ikon_cari.setPixmap(tema.ikon("cari", tema.W["teks_samar"]).pixmap(20, 20))
        ikon_cari.setToolTip("Cari elemen: pilih jenis elemen, lalu nama elemennya; elemen disorot dan kamera "
                             "mendekat (Ctrl+F)")
        alat.addWidget(ikon_cari)
        self._daftar_cari, self._cari_per_gid = [], {}
        self.combo_jenis = QComboBox()
        self.combo_jenis.setToolTip("Jenis elemen yang dicari, mis. Kolom, Balok, Dinding, Fondasi (Ctrl+F).\n"
                                    "Daftar nama elemen di sebelahnya hanya berisi jenis ini.")
        self.combo_jenis.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.combo_jenis.setMinimumContentsLength(18)
        self.combo_jenis.setMaxVisibleItems(24)
        self.combo_jenis.currentIndexChanged.connect(self._ganti_jenis_cari)
        alat.addWidget(self.combo_jenis)
        self.combo_elemen = QComboBox()
        self.combo_elemen.setToolTip("Nama elemen di model, dikelompokkan per lantai, mis. Kolom K1 30x30 A1.\n"
                                     "Memilih nama menyorot elemen di 3D dan menampilkan kebutuhan biayanya.")
        self.combo_elemen.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.combo_elemen.setMinimumContentsLength(24)
        self.combo_elemen.setMaxVisibleItems(18)
        self.combo_elemen.activated.connect(self._pilih_dari_cari)
        alat.addWidget(self.combo_elemen, stretch=1)
        alat.addSpacing(8)
        self.combo_lantai = QComboBox()
        self.combo_lantai.setToolTip("Sembunyikan lantai di atasnya untuk melihat isi bangunan")
        self.combo_lantai.addItem("Semua lantai", None)
        for nama, elev in model.lantai:
            self.combo_lantai.addItem(f"s.d. {nama}", elev)
        self.combo_lantai.currentIndexChanged.connect(lambda _i: (self._warnai(), self._warnai_besi()))
        alat.addWidget(self.combo_lantai)
        self.combo_tampil = QComboBox()
        self.combo_tampil.addItem("Tampilan lengkap", TAMPIL_LENGKAP)
        self.combo_tampil.addItem("Arsitektur tembus pandang", TAMPIL_TEMBUS)
        self.combo_tampil.addItem("Struktur saja", TAMPIL_STRUKTUR)
        self.combo_tampil.addItem("Besi beton (pembesian)", TAMPIL_BESI)
        self.combo_tampil.setToolTip(
            "Tembus pandang: dinding, atap, pintu, jendela dibuat transparan dan klik menembus ke kolom/balok di "
            "baliknya.\nBesi beton: beton dibuat tembus pandang sehingga besi beton yang dimodelkan "
            "(IfcReinforcingBar) di dalamnya terlihat; klik besi untuk melihat pembesian elemennya.")
        self._tampil_lama = TAMPIL_LENGKAP
        self.combo_tampil.currentIndexChanged.connect(self._ganti_tampilan)
        alat.addWidget(self.combo_tampil)
        root.addLayout(alat)

        # --- tampilan 3D + panel
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.backend = Backend(self)
        self.adegan = AdeganModel(self)
        self.adegan.atur([(e.gid, Geometri3D(e.posisi, e.normal), _garis(e)) for e in model.elemen])
        mn, mx = model.batas()
        self.grid_lantai = GeometriGrid(float(mn[0]), float(mx[0]), float(mn[2]), float(mx[2]), model.tinggi_tanah())
        self.adegan_besi = AdeganModel(self)  # diisi saat mode Besi beton pertama kali dipilih
        self.ukuran = dimensi_bangunan(model)  # garis ukur bangunan (as kolom, tinggi per lantai)
        self.backend.atur_dimensi({"sisi": self.ukuran["sisi"], "tinggi": self.ukuran["tinggi"]})
        self._besi = None  # {gid "besi:<induk>": Besi3D}; None = belum dibaca
        self._pilih_besi = ""
        self.path_ifc = None
        self.quick = QQuickWidget()
        self.quick.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.quick.setMinimumWidth(520)
        # backend & adegan anak QQuickWidget: dihapus setelah mesin QML, bukan sebelumnya
        self.backend.setParent(self.quick)
        self.adegan.setParent(self.quick)
        self.adegan_besi.setParent(self.quick)
        self.grid_lantai.setParent(self.quick)
        self.quick.rootContext().setContextProperty("gridLantai", self.grid_lantai)
        self.quick.rootContext().setContextProperty("backend", self.backend)
        self.quick.rootContext().setContextProperty("adegan", self.adegan)
        self.quick.rootContext().setContextProperty("adeganBesi", self.adegan_besi)
        with tanpa_terjemahan_python():  # cegah macet: lihat gui/galat.py
            self.quick.setSource(QUrl.fromLocalFile(str(QML)))
        self.galat_qml = [e.toString() for e in self.quick.errors()]
        self.legenda = Legenda(self.quick)
        self.legenda.dilipat.connect(lambda lipat: (set_pref(PREF_3D["legenda_lipat"], "1" if lipat else "0"),
                                                    self._posisikan_overlay()))
        self.petunjuk = QLabel("Seret kiri: putar  ·  Seret kanan: geser  ·  Roda: zoom  ·  Dobel klik: fokus",
                               self.quick)
        self.petunjuk.setObjectName("petunjuk3d")
        self.petunjuk.setStyleSheet(_gaya_kaca("petunjuk3d", "QLabel")
                                    + f" QLabel#petunjuk3d {{ color: {tema.W['teks_redup']}; padding: 5px 10px;"
                                    f" font-size: 11px; }}")
        self.petunjuk.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.petunjuk.adjustSize()

        # kiri atas: warna elemen + opsi tampilan
        self.alat_kiri = QFrame(self.quick)
        self.alat_kiri.setObjectName("alat3d")
        self.alat_kiri.setStyleSheet(_gaya_kaca("alat3d"))
        lk = QHBoxLayout(self.alat_kiri)
        lk.setContentsMargins(6, 6, 6, 6)
        lk.setSpacing(6)
        self.grup_warna = QButtonGroup(self)
        warna = QHBoxLayout()
        warna.setSpacing(0)
        for i, (teks, posisi, tip) in enumerate((
            ("Warna jenis", "kiri", "Warna menurut jenis elemen (kolom, balok, dinding, ...)"),
            ("Warna biaya", "kanan", "Biru = elemen murah, merah = elemen mahal"),
        )):
            b = QPushButton(teks)
            b.setObjectName("segmen")
            b.setProperty("posisi", posisi)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tip)
            self.grup_warna.addButton(b, i)
            warna.addWidget(b)
        self.grup_warna.button(WARNA_JENIS_MODE).setChecked(True)
        self.grup_warna.idClicked.connect(lambda _i: self._warnai())
        lk.addLayout(warna)
        self.btn_opsi = QToolButton()
        self.btn_opsi.setObjectName("tombolKaca")
        self.btn_opsi.setText("Opsi tampilan")
        self.btn_opsi.setIcon(tema.ikon("parameter", tema.W["teks"]))
        self.btn_opsi.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.btn_opsi.setPopupMode(QToolButton.InstantPopup)
        self.btn_opsi.setCursor(Qt.PointingHandCursor)
        self.btn_opsi.setToolTip("Atur yang ditampilkan: elemen tak dihitung, dimensi (meter), garis tepi, "
                                 "grid lantai, bayangan")
        menu = QMenu(self.btn_opsi)
        self.cb_lain = menu.addAction("Tampilkan elemen tak dihitung (abu-abu)")
        self.cb_lain.setCheckable(True)
        self.cb_lain.setChecked(True)
        self.cb_lain.setToolTip("Elemen model yang tidak menghasilkan item RAB")
        self.cb_lain.toggled.connect(lambda _b: self._warnai())
        menu.addSeparator()
        self.aksi_opsi = {}
        for kunci, teks in (("dimensi", "Dimensi / ukuran (meter)"), ("tepi", "Garis tepi elemen"),
                            ("grid", "Grid lantai (1 m)"), ("oklusi", "Bayangan di sudut (oklusi)"),
                            ("petunjuk", "Petunjuk navigasi mouse")):
            a = menu.addAction(teks)
            a.setCheckable(True)
            a.setChecked(get_pref(PREF_3D[kunci], "1") != "0")
            a.toggled.connect(lambda on, k=kunci: self._atur_opsi(k, on))
            self.aksi_opsi[kunci] = a
            if kunci == "dimensi":
                a.setToolTip("Ukuran bangunan (as kolom ke as kolom, tinggi per lantai, elevasi) dan panjang × "
                             "lebar × tinggi elemen yang dipilih, dalam meter")
            if kunci in ("tepi", "grid", "oklusi", "dimensi"):
                self.backend.atur_opsi(kunci, a.isChecked())
        self.legenda.atur_lipat(get_pref(PREF_3D["legenda_lipat"], "0") == "1")
        self.btn_opsi.setMenu(menu)
        lk.addWidget(self.btn_opsi)
        self.alat_kiri.adjustSize()

        # kanan atas: arah pandang + zoom
        self.pandang = QFrame(self.quick)
        self.pandang.setObjectName("pandang3d")
        self.pandang.setStyleSheet(_gaya_kaca("pandang3d"))
        lp = QHBoxLayout(self.pandang)
        lp.setContentsMargins(6, 6, 6, 6)
        lp.setSpacing(0)
        daftar = (("Iso", "Pandangan isometrik (3D)"), ("Atas", "Pandangan dari atas (denah)"),
                  ("Depan", "Pandangan depan"), ("Samping", "Pandangan samping kanan"),
                  ("Pas", "Tampilkan seluruh bangunan tanpa mengubah arah pandang"))
        for i, (teks, tip) in enumerate(daftar):
            b = QPushButton(teks)
            b.setObjectName("segmen")
            b.setProperty("posisi", "kiri" if i == 0 else "kanan" if i == len(daftar) - 1 else "tengah")
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tip)
            b.clicked.connect(lambda _c=False, t=teks: self.pandangan(t))
            lp.addWidget(b)
        lp.addSpacing(6)
        zoom = (("\u2212", -1, "Perkecil (roda mouse ke belakang)"), ("+", 1, "Perbesar (roda mouse ke depan)"))
        for teks, arah, tip in zoom:
            b = QPushButton(teks)
            b.setObjectName("tombolKaca")
            b.setFixedSize(32, 32)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tip)
            b.setAutoRepeat(True)
            b.clicked.connect(lambda _c=False, a=arah: self.backend.zoom(120 * a))
            lp.addWidget(b)
        self.pandang.adjustSize()
        self.petunjuk.setVisible(self.aksi_opsi["petunjuk"].isChecked())
        self.quick.installEventFilter(self)
        self.splitter.addWidget(self.quick)
        self.panel = PanelBiaya3D()
        self.panel.minta_bahan.connect(self._ganti_bahan)
        self.panel.minta_bahan_lengkap.connect(self._bahan_lengkap)
        self.panel.minta_jenis.connect(self._ubah_jenis)
        self.panel.minta_tabel.connect(self._lihat_tabel)
        self.panel.minta_fokus.connect(lambda: self._pilih and self.fokus(self._pilih))
        self.panel.terkait_diubah.connect(self._atur_terkait)
        self.splitter.addWidget(self.panel)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setSizes([920, 460])
        root.addWidget(self.splitter, stretch=1)

        self._toast_sendiri = tema.Toast(self) if halaman is None else None
        self.backend.dipilih.connect(self.pilih)
        self.backend.disorot.connect(self._sorot_elemen)
        self.backend.fokus_diminta.connect(self.fokus)
        if halaman is None:  # tertanam: pintasan (Ctrl+Z, Ctrl+F, Esc) ditangani halaman agar tidak bentrok
            QShortcut(QKeySequence("Ctrl+F"), self, activated=self.fokus_cari)

        self.segarkan()
        self.pandangan("Iso", animasi=False)

    # ------------------------------------------------------------ navigasi & riwayat

    def kembali(self):
        if self.halaman is not None and hasattr(self.halaman, "tutup_3d"):
            self.halaman.tutup_3d()

    def fokus_cari(self):
        """Ctrl+F: buka daftar jenis elemen (langkah pertama pencarian)."""
        self.combo_jenis.setFocus()
        self.combo_jenis.showPopup()

    def toast(self, teks: str, jenis: str = "sukses"):
        """Pesan singkat: di jendela utama bila tertanam, atau di widget ini bila berdiri sendiri."""
        if self._toast_sendiri is not None:
            self._toast_sendiri.tampilkan(teks, jenis)
        else:
            tema.toast(self, teks, jenis)

    def _perbarui_riwayat(self):
        r = getattr(self.halaman, "riwayat", None)
        if r is None:
            return
        self.btn_urungkan.setEnabled(r.canUndo())
        self.btn_ulangi.setEnabled(r.canRedo())
        self.btn_urungkan.setToolTip(f"Batalkan: {r.undoText()} (Ctrl+Z)" if r.canUndo() else "Belum ada perubahan")
        self.btn_ulangi.setToolTip(f"Ulangi: {r.redoText()} (Ctrl+Y)" if r.canRedo() else "Tidak ada yang diulangi")

    # ------------------------------------------------------------ data

    def segarkan(self):
        """Baca ulang biaya dari database (dipanggil setelah RAB berubah) lalu perbarui warna dan panel."""
        self._peta = peta_biaya(self.proyek_id)
        self._peringkat = peringkat_biaya(self._peta)
        self._opsi = None
        n_hitung = sum(1 for g in self._e3d if g in self._peta and self._peta[g]["baris"])
        self.label_sub.setText(
            f"{len(self._e3d)} elemen di model, {n_hitung} menghasilkan item RAB. {self._teks_ukuran()}Klik elemen "
            "untuk melihat kebutuhan biayanya.")
        if self._pilih:
            self._isi_panel()
        self._warnai()
        self._siapkan_cari()  # jenis elemen lain dapat diubah pengguna: daftar pencarian ikut diperbarui

    def _teks_ukuran(self) -> str:
        """'Ukuran 9,60 × 12,00 m (as kolom), tinggi 12,03 m. ' untuk subjudul."""
        r = self.ukuran.get("ringkasan")
        if not r:
            return ""
        p, lb = (meter(r[k])[:-2] for k in ("panjang", "lebar"))
        return f"Ukuran {p} × {lb} m ({r['dasar']}), tinggi {meter(r['tinggi'])}. "

    def _opsi_harga(self) -> dict:
        if self._opsi is None:
            from database.material_repository import ringkasan_opsi

            self._opsi = ringkasan_opsi()
        return self._opsi

    def _siapkan_cari(self):
        """Isi combo pencarian: "Jenis elemen" (Kolom, Balok, Dinding, ...) dan nama elemen jenis itu per lantai.
        Nama yang sama di satu lantai diberi nomor urut menurut letaknya di denah (#1, #2, ...)."""
        jenis_lama = self.combo_jenis.currentData()
        daftar = []
        for e in self.model3d.elemen:
            if e.gid not in self._e3d:
                continue
            info = self._peta.get(e.gid)
            urut, jenis = jenis_cari(info, e.ifc, e.termasuk)
            tip = [label_kelas(info, e.ifc), e.ifc]
            if e.lantai:
                tip.append(e.lantai)
            if not (info and info["baris"]):
                tip.append("tidak menghasilkan item RAB sendiri")
            daftar.append({
                "gid": e.gid, "nama": (info or {}).get("nama") or e.nama, "jenis": jenis, "urut": urut,
                "lantai": e.lantai, "elevasi": e.elevasi if e.elevasi is not None else 1e9, "kotak": e.kotak,
                "tip": "  ·  ".join(tip),
            })
        kembar = {}
        for x in daftar:
            kembar.setdefault((x["jenis"], x["lantai"], x["nama"]), []).append(x)
        for sama in kembar.values():
            if len(sama) > 1:
                for i, x in enumerate(sorted(sama, key=lambda x: (round(x["kotak"][1], 2), round(x["kotak"][0], 2))), 1):
                    x["nama_tampil"] = f"{x['nama']}  #{i}"
        for x in daftar:
            x.setdefault("nama_tampil", x["nama"])
        daftar.sort(key=lambda x: (x["elevasi"], x["lantai"] or "", x["urut"], urut_alami(x["nama_tampil"])))
        self._daftar_cari = daftar
        self._cari_per_gid = {x["gid"]: x for x in daftar}

        jumlah = {}
        for x in daftar:
            jumlah.setdefault((x["urut"], x["jenis"]), 0)
            jumlah[(x["urut"], x["jenis"])] += 1
        cb = self.combo_jenis
        cb.blockSignals(True)
        cb.clear()
        cb.addItem(f"Semua jenis elemen ({len(daftar)})", None)
        for (_urut, jenis), n in sorted(jumlah.items()):
            cb.addItem(f"{jenis} ({n})", jenis)
        cb.setCurrentIndex(max(0, cb.findData(jenis_lama)) if jenis_lama is not None else 0)
        cb.blockSignals(False)
        cb.view().setMinimumWidth(cb.view().sizeHintForColumn(0) + 32)
        self._isi_combo_elemen()

    def _isi_combo_elemen(self):
        """Daftar nama elemen untuk jenis terpilih, dengan judul lantai (tidak dapat dipilih) sebagai pemisah."""
        jenis = self.combo_jenis.currentData()
        entri = [x for x in self._daftar_cari if jenis is None or x["jenis"] == jenis]
        model = QStandardItemModel(self.combo_elemen)
        model.appendRow(QStandardItem(f"Pilih elemen ({len(entri)})"))
        tebal = QFont(self.combo_elemen.font())
        tebal.setBold(True)
        lantai = object()
        for x in entri:
            if x["lantai"] != lantai:
                lantai = x["lantai"]
                judul = QStandardItem(lantai or "Tanpa lantai")
                judul.setFlags(Qt.NoItemFlags)
                judul.setFont(tebal)
                model.appendRow(judul)
            item = QStandardItem(x["nama_tampil"] if jenis is not None else f"{x['nama_tampil']}  ·  {x['jenis']}")
            item.setData(x["gid"], Qt.UserRole)
            item.setToolTip(x["tip"])
            model.appendRow(item)
        cb = self.combo_elemen
        cb.blockSignals(True)
        cb.setModel(model)  # model lama (anak combo) dihapus Qt
        cb.setCurrentIndex(0)
        cb.blockSignals(False)
        cb.view().setMinimumWidth(min(cb.view().sizeHintForColumn(0) + 32, 720))
        self._sinkron_cari(ikut_jenis=False)

    def _ganti_jenis_cari(self, _i: int):
        self._isi_combo_elemen()

    def _pilih_dari_cari(self, i: int):
        gid = self.combo_elemen.itemData(i)
        if not gid:
            return
        self.pilih(gid)
        self.fokus(gid)
        k = self.adegan.keadaan(gid)
        if k is not None and not k["tampil"]:
            self.toast("Elemen ini tersembunyi oleh pilihan lantai / tampilan; rinciannya ada di panel kanan",
                       "peringatan")

    def _sinkron_cari(self, ikut_jenis: bool = True):
        """Tampilkan elemen terpilih (mis. diklik di 3D) di combo pencarian tanpa memicu pemilihan ulang. Bila
        jenisnya berbeda dengan saringan jenis yang aktif, saringan pindah ke jenis elemen itu (ikut_jenis)."""
        x = self._cari_per_gid.get(self._pilih) if self._pilih else None
        jenis = self.combo_jenis.currentData()
        if ikut_jenis and x is not None and jenis is not None and jenis != x["jenis"]:
            self.combo_jenis.blockSignals(True)
            self.combo_jenis.setCurrentIndex(max(0, self.combo_jenis.findData(x["jenis"])))
            self.combo_jenis.blockSignals(False)
            self._isi_combo_elemen()
            return
        i = self.combo_elemen.findData(x["gid"]) if x is not None else 0
        self.combo_elemen.blockSignals(True)
        self.combo_elemen.setCurrentIndex(max(0, i))
        self.combo_elemen.blockSignals(False)

    def cari_elemen(self, jenis: str | None, nama: str) -> bool:
        """Pilih elemen lewat combo pencarian seperti pengguna: jenis (label combo, None = semua) lalu nama elemen
        (awal nama yang tampil). Dipakai tes dan skrip; False bila tidak ditemukan."""
        self.combo_jenis.setCurrentIndex(max(0, self.combo_jenis.findData(jenis)) if jenis is not None else 0)
        for i in range(self.combo_elemen.count()):
            if self.combo_elemen.itemData(i) and self.combo_elemen.itemText(i).lower().startswith(nama.lower()):
                self.combo_elemen.setCurrentIndex(i)
                self._pilih_dari_cari(i)
                return True
        return False

    # ------------------------------------------------------------ pilih, sorot, warna

    @Slot(str)
    def pilih(self, gid: str):
        if self._besi and gid in self._besi:  # klik besi beton -> elemen induknya (pembesian ada di rinciannya)
            self._pilih_besi = gid
            gid = self._besi[gid].host or ""
        else:
            self._pilih_besi = ""
        gid = gid if gid in self._e3d else ""
        if gid != self._pilih:
            self.backend.atur_dimensi(elemen=dimensi_elemen(self._e3d[gid].posisi)["sisi"] if gid else None,
                                      ganti_elemen=True)
        self._pilih = gid
        if not gid:
            self._terkait = set()
            self.panel.kosong()
        else:
            self._isi_panel()
        self._warnai()
        self._warnai_besi()
        self._sinkron_cari()

    def _isi_panel(self):
        gid = self._pilih
        e = self._e3d[gid]
        info = self._peta.get(gid)
        if info is None or not info["baris"]:
            from elemen_lain import LABEL_TERMASUK, POLA_LANTAI_ATAP, RANGKA_ATAP

            self._terkait = set()
            termasuk = e.termasuk
            if termasuk is None and info and info["kelas"] in ("BEAM", "COLUMN") and POLA_LANTAI_ATAP.search(e.lantai or ""):
                termasuk = RANGKA_ATAP  # gording / kuda-kuda bukan beton di lantai atap
            if termasuk:
                from biaya_elemen import rincian_termasuk

                data = rincian_termasuk(self.proyek_id, termasuk, e.kotak, self._peta, self._kotak)
                if data:
                    self._terkait = set(data["gids"])
                    self.panel.termasuk(e.nama, LABEL_TERMASUK.get(termasuk, "Termasuk pekerjaan lain"), e.lantai,
                                        data)
                    return
            self.panel.tidak_dihitung(
                (info or {}).get("nama") or e.nama, label_kelas(info, e.ifc), e.lantai, self._alasan(info, e),
                self._info_jenis(info))
            return
        data = rincian(self.proyek_id, gid, self._kotak, self._termasuk_terkait, self._peta)
        data["jenis"] = self._info_jenis(info)
        self._terkait = set(data["terkait"]) if self._termasuk_terkait else set()
        pesan = ""
        if self._pilih_besi and self._besi and self._pilih_besi in self._besi:
            pesan = (f"Besi beton elemen ini: {self._besi[self._pilih_besi].n_batang} batang dimodelkan "
                     "(IfcReinforcingBar). Baris pembesiannya ada di tahap Pekerjaan Beton / Fondasi di bawah.")
        elif info.get("kolom_grup") and (info.get("info_kolom") or {}).get("n", 1) > 1:
            pesan = ("Kolom ini tersusun dari beberapa objek IFC (pedestal dan kolom tiap lantai di titik yang sama) "
                     "dan dihitung sebagai satu kolom per titik, dari atas fondasi sampai lantai teratas. Fondasinya "
                     "tetap dihitung tersendiri.")
        self.panel.tampilkan(data, self._opsi_harga(), self._termasuk_terkait, pesan)

    @staticmethod
    def _info_jenis(info) -> dict | None:
        """Jenis elemen lain (kelas LAINNYA) untuk panel: kunci dipakai, otomatis, dan apakah dikoreksi pengguna."""
        if not info or info.get("kelas") != "LAINNYA":
            return None
        from elemen_lain import kunci_pilihan

        i = info.get("info_lain") or {}
        kunci = kunci_pilihan(i)
        return {"elemen_id": info["id"], "kunci": kunci, "otomatis": i.get("jenis_otomatis") or kunci,
                "manual": bool(i.get("manual"))}

    @staticmethod
    def _alasan(info, e) -> str:
        if info is None and e.termasuk:
            from elemen_lain import TERMASUK

            return TERMASUK[e.termasuk][1]
        if info is None:
            return (f"{e.ifc.replace('Ifc', '')} ini ada di model tetapi tidak tersimpan di estimasi proyek. Jalankan "
                    "Hitung Ulang dari File IFC agar elemen ini ikut dihitung.")
        if info["kelas"] == "SLAB":
            return ("Pelat ini lapisan finishing (penutup lantai). Penutup lantainya sudah dihitung dari penutup lantai, "
                    "ruang, atau luas pelat struktur, jadi tidak dihitung dua kali.")
        if info["kelas"] == "LAINNYA" and (info.get("info_lain") or {}).get("jenis") == "tidak_dihitung":
            return ("Elemen ini dikecualikan dari RAB oleh pengguna (jenis: Tidak dihitung). Pilih jenis lain di bawah "
                    "untuk menghitungnya kembali.")
        ik = info.get("info_kolom") or {}
        if ik.get("peran") == "duplikat":
            return (f"Objek ganda: menempati tempat yang sama dengan {ik.get('nama_duplikat') or 'kolom lain'}. "
                    "Biayanya sudah dihitung pada kolom itu, jadi tidak dihitung dua kali.")
        return ("Elemen ini dikenali tetapi tidak menghasilkan item pekerjaan, misalnya karena pekerjaannya sudah "
                "diwakili elemen lain atau digantikan pilihan jenis fondasi.")

    def _baris_besi(self, host: str) -> list:
        """Baris pembesian (BSI.*) elemen induk, dari hasil estimasi tersimpan."""
        info = self._peta.get(host)
        if not info:
            return []
        from biaya_elemen import _connect

        conn = _connect()
        try:
            return [dict(r) for r in conn.execute(
                """SELECT he.subtotal_biaya AS jumlah FROM hasil_estimasi he JOIN pekerjaan p ON p.id = he.pekerjaan_id
                   WHERE he.elemen_id = ? AND p.kode_ahsp LIKE 'BSI.%'""", (info["id"],))]
        finally:
            conn.close()

    def _atur_terkait(self, aktif: bool):
        self._termasuk_terkait = aktif
        if self._pilih:
            self._isi_panel()
            self._warnai()

    def _sorot_elemen(self, gid: str):
        lama = self._sorot
        if self._besi and gid in self._besi:
            self._sorot = gid
            b = self._besi[gid]
            info = self._peta.get(b.host) or {}
            besi = sum(r["jumlah"] for r in self._baris_besi(b.host)) if b.host else 0
            self.backend.set_teks_sorot(f"<b>Besi beton: {_html(info.get('nama') or b.nama)}</b><br>{b.n_batang} batang "
                                        f"dimodelkan<br>pembesian {tema.format_rupiah(besi)}")
            self._warnai_besi({lama, gid} - {""})
            self._warnai({lama} & set(self._e3d))
            return
        self._sorot = gid if gid in self._e3d else ""
        if lama and self._besi and lama in self._besi:
            self._warnai_besi({lama})
        if self._sorot:
            e = self._e3d[self._sorot]
            info = self._peta.get(self._sorot)
            nama = (info or {}).get("nama") or e.nama
            bagian = [label_kelas(info, e.ifc)] + ([e.lantai] if e.lantai else [])
            biaya = tema.format_rupiah(info["total"]) if info and info["baris"] else (
                "termasuk pekerjaan lain" if e.termasuk else "tidak dihitung di RAB")
            self.backend.set_teks_sorot(f"<b>{_html(nama)}</b><br>{_html(' · '.join(bagian))}<br>{biaya}")
        else:
            self.backend.set_teks_sorot("")
        self._warnai({lama, self._sorot} - {""})

    # ------------------------------------------------------------ besi beton

    def _ganti_tampilan(self, _i=None):
        mode = self.combo_tampil.currentData()
        if mode == TAMPIL_BESI and self._besi is None and not self._siapkan_besi():
            self.combo_tampil.blockSignals(True)
            self.combo_tampil.setCurrentIndex(self.combo_tampil.findData(self._tampil_lama))
            self.combo_tampil.blockSignals(False)
            return
        self._tampil_lama = mode
        self._warnai_besi()
        self._warnai()

    def _siapkan_besi(self) -> bool:
        """Baca besi beton yang dimodelkan (sekali, di latar). False bila model tidak memuatnya."""
        from gui.proses_latar import jalankan_di_latar
        from model3d import muat_besi

        path = self.path_ifc
        if path is None and self.halaman is not None:
            from database.proyek_repository import get_proyek

            path = (get_proyek(self.proyek_id) or {}).get("path_file_ifc")
        try:
            besi = jalankan_di_latar(self, "Menyiapkan besi beton 3D (sekali saja)...", muat_besi, path,
                                     self.model3d.geser, pakai_progress=True) if path else []
        except Exception as e:
            self.toast(f"Besi beton tidak dapat dibaca dari file IFC: {e}", "peringatan")
            return False
        if not besi:
            QMessageBox.information(
                self, "Besi beton",
                "Model ini tidak memuat besi beton (IfcReinforcingBar), jadi tidak ada besi yang dapat ditampilkan.\n\n"
                "Pembesiannya tetap dihitung di RAB dari Tipe Penulangan (menu Proyek ▾ › Tipe Penulangan).")
            self._besi = {}
            return False
        self._besi = {b.gid: b for b in besi}
        self.adegan_besi.atur([(b.gid, Geometri3D(b.posisi, b.normal)) for b in besi])
        return True

    def _warnai_besi(self, gids=None):
        if not self._besi:
            return
        mode_besi = self.combo_tampil.currentData() == TAMPIL_BESI
        batas = self.combo_lantai.currentData()
        keadaan = {}
        for g in (self._besi if gids is None else gids):
            b = self._besi.get(g)
            if b is None:
                continue
            induk = self._e3d.get(b.host)
            tampil = mode_besi and not (batas is not None and induk is not None and induk.elevasi is not None
                                        and induk.elevasi > batas + 0.01)
            sinar = 0.0
            if g == self._pilih_besi or (b.host and b.host == self._pilih):
                warna, sinar = QColor(WARNA_PILIH), 0.30
            elif b.host and b.host in self._terkait:
                warna, sinar = QColor(WARNA_TERKAIT), 0.20
            else:
                warna = QColor(WARNA_BESI)
                if g == self._sorot:
                    warna = warna.lighter(135)
            keadaan[g] = {"warna": warna, "buram": 1.0, "tampil": tampil, "klik": tampil, "sinar": sinar}
        self.adegan_besi.perbarui(keadaan)

    def _keadaan(self, gid: str) -> dict:
        e = self._e3d[gid]
        info = self._peta.get(gid)
        kelas = kelas_tampil(info, e.ifc)
        dihitung = bool(info and info["baris"])
        tampil_mode = self.combo_tampil.currentData()
        batas = self.combo_lantai.currentData()
        di_lantai = not (batas is not None and e.elevasi is not None and e.elevasi > batas + 0.01)
        tampil = di_lantai
        if tampil_mode == TAMPIL_STRUKTUR and kelas not in STRUKTUR:
            tampil = False
        if tampil_mode == TAMPIL_BESI and kelas not in BETON:
            tampil = False
        if not dihitung and not e.termasuk and not self.cb_lain.isChecked():
            tampil = False
        if e.termasuk == "rangka_atap" and tampil_mode == TAMPIL_STRUKTUR:
            tampil = di_lantai  # rangka atap bagian struktur; saringan lantai tetap berlaku
        buram, klik, sinar = 1.0, True, 0.0
        if gid == self._pilih and tampil_mode == TAMPIL_BESI:
            warna, sinar, buram, klik = QColor(WARNA_PILIH), 0.10, 0.22, False  # besinya yang disorot
        elif gid in self._terkait and tampil_mode == TAMPIL_BESI:
            warna, sinar, buram, klik = QColor(WARNA_TERKAIT), 0.05, 0.22, False
        elif gid == self._pilih:
            warna, sinar = QColor(WARNA_PILIH), 0.14
        elif gid in self._terkait:
            warna, sinar = QColor(WARNA_TERKAIT), 0.13
        else:
            if not dihitung:
                warna = QColor(WARNA_TERMASUK if e.termasuk else WARNA_LAIN)
            elif self.grup_warna.checkedId() == WARNA_BIAYA_MODE:
                warna = warna_skala(self._peringkat.get(gid, 0.0))
            else:
                warna = QColor(WARNA_JENIS.get(kelas, WARNA_LAIN))
            if kelas == "WINDOW":
                buram = 0.55
            if tampil_mode == TAMPIL_TEMBUS and kelas not in STRUKTUR:
                buram, klik = 0.12, False
            if tampil_mode == TAMPIL_BESI:  # beton tembus pandang: besi di dalamnya terlihat dan dapat diklik
                buram, klik = 0.10, False
            if gid == self._sorot and klik:
                warna = warna.lighter(128)
        return {"warna": warna, "buram": buram, "tampil": tampil, "klik": tampil and klik, "sinar": sinar}

    def _warnai(self, gids=None):
        """Hitung ulang warna/visibilitas semua elemen (gids=None) atau sebagian (mis. dua elemen saat sorot)."""
        semua = gids is None
        self.adegan.perbarui({g: self._keadaan(g) for g in (self._e3d if semua else gids) if g in self._e3d})
        if semua:
            self._perbarui_legenda()

    def _perbarui_legenda(self):
        if self.combo_tampil.currentData() == TAMPIL_BESI and self._besi:
            self.legenda.atur_entri("Besi beton (dimodelkan)", [
                (WARNA_BESI, f"Besi beton ({sum(b.n_batang for b in self._besi.values())} batang)"),
                ("#a7adb4", "Beton (tembus pandang)"), (WARNA_PILIH, "Elemen dipilih"),
                (WARNA_TERKAIT, "Ikut dihitung")])
        elif self.grup_warna.checkedId() == WARNA_BIAYA_MODE:
            nilai = sorted(x["total"] for g, x in self._peta.items() if x["total"] > 0 and g in self._e3d)
            if nilai:
                self.legenda.atur_biaya(rupiah_ringkas(nilai[0]), rupiah_ringkas(nilai[len(nilai) // 2]),
                                        rupiah_ringkas(nilai[-1]))
            else:
                self.legenda.atur_biaya("-", "-", "-")
        else:
            kelas = {kelas_tampil(self._peta.get(g), e.ifc) for g, e in self._e3d.items()
                     if g in self._peta and self._peta[g]["baris"]}
            lain = any(not (g in self._peta and self._peta[g]["baris"]) and not e.termasuk for g, e in self._e3d.items())
            termasuk = any(e.termasuk for e in self._e3d.values())
            self.legenda.atur_jenis(sorted(kelas), lain, termasuk)
        self._posisikan_overlay()

    # ------------------------------------------------------------ kamera

    def pandangan(self, nama: str, animasi: bool = True):
        mn, mx = self.model3d.batas()
        pusat = QVector3D(*map(float, (mn + mx) / 2))
        radius = float(np.linalg.norm(mx - mn) / 2)
        rot = {"Iso": (-28, -35), "Atas": (-89.5, 0), "Depan": (-6, 0), "Samping": (-6, 90)}.get(nama)
        if rot is None:  # "Pas": arah pandang tetap, seluruh bangunan masuk layar
            self.backend.kamera(pusat, None, self.backend.jarak_muat(radius), animasi)
        else:
            self.backend.kamera(pusat, QVector3D(rot[0], rot[1], 0), self.backend.jarak_muat(radius), animasi)

    @Slot(str)
    def fokus(self, gid: str):
        e = self._e3d.get(gid)
        if e is None:
            return
        if gid != self._pilih:
            self.pilih(gid)
        mn, mx = e.batas()
        radius = float(np.linalg.norm(mx - mn) / 2)
        self.backend.kamera(QVector3D(*map(float, (mn + mx) / 2)), None,
                            max(self.backend.jarak_muat(radius) * 1.8, 3.0), True)

    # ------------------------------------------------------------ perubahan bahan

    def _terapkan(self, aksi, keterangan: str, ringkas: str):
        """Jalankan perubahan lewat halaman estimasi (riwayat urungkan + muat ulang tabel); tanpa halaman, langsung."""
        lewat_halaman = self.halaman is not None and hasattr(self.halaman, "terapkan_perubahan")
        try:
            # halaman.muat() memanggil segarkan() jendela ini; tanpa halaman, segarkan sendiri
            pesan = self.halaman.terapkan_perubahan(aksi, keterangan, ringkas) if lewat_halaman else (
                ringkas if aksi() else None)
        except ValueError as e:
            self.toast(str(e), "peringatan")
            self.segarkan()
            return
        if pesan:
            if not lewat_halaman:
                self.segarkan()
            self.toast(pesan)

    def _ganti_bahan(self, elemen_id: int, slot: str, kunci: str, nama: str):
        from database.material_repository import simpan_material_elemen

        label = SLOT[slot].cari(kunci).label

        def aksi():  # True hanya bila bahan benar-benar berubah (tanpa pesan / riwayat untuk pilihan yang sama)
            return bool(simpan_material_elemen(elemen_id, {slot: kunci})["berubah"])

        self._terapkan(aksi, f"Ganti bahan {nama}: {label}".strip(), f"{SLOT[slot].judul} {nama} → {label}")

    def _ubah_jenis(self, elemen_id: int, kunci, nama: str):
        from elemen_lain import kunci_pilihan, label_pilihan
        from estimasi_service import ubah_jenis_elemen

        info = next((x for x in self._peta.values() if x["id"] == elemen_id), {})
        label = label_pilihan(kunci or (info.get("info_lain") or {}).get("jenis_otomatis")
                              or kunci_pilihan(info.get("info_lain")))

        def aksi():
            return bool(ubah_jenis_elemen(self.proyek_id, {elemen_id: kunci})["berubah"])

        self._terapkan(aksi, f"Ubah jenis {nama}: {label}".strip(), f"Jenis {nama} → {label}")

    def _bahan_lengkap(self, elemen_id: int, nama: str):
        from gui.material_dialog import MaterialElemenDialog

        def aksi():
            dialog = MaterialElemenDialog(elemen_id, nama, self)
            ok = dialog.exec() == QDialog.Accepted and dialog.diubah
            dialog.deleteLater()
            return ok

        self._terapkan(aksi, f"Ganti bahan elemen {nama}".strip(), f"Bahan {nama} diganti")

    def urungkan(self):
        r = getattr(self.halaman, "riwayat", None)
        if r is not None and r.canUndo():
            r.undo()  # halaman memulihkan data, memuat ulang RAB (segarkan() widget ini), dan menampilkan pesan

    def ulangi(self):
        r = getattr(self.halaman, "riwayat", None)
        if r is not None and r.canRedo():
            r.redo()

    def _lihat_tabel(self, nama: str):
        if self.halaman is not None and hasattr(self.halaman, "lihat_elemen"):
            utama = (self.panel._data or {}).get("utama") or {}
            self.halaman.lihat_elemen(nama, utama.get("elemen_id"))

    # ------------------------------------------------------------ Qt

    def eventFilter(self, obj, event):  # noqa: N802
        if obj is self.quick and event.type() == event.Type.Resize:
            self._posisikan_overlay()
        return super().eventFilter(obj, event)

    def _atur_opsi(self, kunci: str, aktif: bool):
        set_pref(PREF_3D[kunci], "1" if aktif else "0")
        if kunci in ("tepi", "grid", "oklusi", "dimensi"):
            self.backend.atur_opsi(kunci, aktif)
        elif kunci == "petunjuk":
            self.petunjuk.setVisible(aktif)
        self._posisikan_overlay()

    def _posisikan_overlay(self):
        w, h = self.quick.width(), self.quick.height()
        m = 12
        self.pandang.move(max(w - self.pandang.width() - m, m), m)
        y_kiri = m
        if self.alat_kiri.width() + self.pandang.width() + 3 * m > w:  # sempit: alat kiri turun di bawah
            y_kiri = m + self.pandang.height() + 8
        self.alat_kiri.move(m, y_kiri)
        self.legenda.move(m, max(h - self.legenda.height() - m, m))
        self.petunjuk.move(max(w - self.petunjuk.width() - m, m), max(h - self.petunjuk.height() - m, m))
        # petunjuk disembunyikan bila tertutup legenda (tampilan sempit)
        tabrak = self.legenda.x() + self.legenda.width() + 8 > self.petunjuk.x()
        self.petunjuk.setVisible(self.aksi_opsi["petunjuk"].isChecked() and not tabrak)
        for wgt in (self.legenda, self.petunjuk, self.alat_kiri, self.pandang):
            wgt.raise_()

    def render_3d_aktif(self) -> bool | None:
        """True bila Qt Quick memakai API grafis 3D (Direct3D / OpenGL / Vulkan / Metal); False bila memakai
        perender perangkat lunak 2D (View3D tidak menggambar apa pun); None bila jendela belum siap."""
        jendela = self.quick.quickWindow()
        ri = jendela.rendererInterface() if jendela is not None else None
        if ri is None:
            return None
        return QSGRendererInterface.isApiRhiBased(ri.graphicsApi())

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(400, self._cek_render)

    def _cek_render(self):
        if self.render_3d_aktif() is not False or getattr(self, "_label_galat", None) is not None:
            return
        self._label_galat = tema.label(
            "<b>Tampilan 3D tidak dapat digambar di komputer ini.</b><br>Driver kartu grafis tidak menyediakan "
            "Direct3D 11 / OpenGL 3.3. Perbarui driver grafis, atau cari elemen lewat kotak pencarian: "
            "kebutuhan biayanya tetap tampil di panel kanan.", wrap=True)
        self._label_galat.setParent(self.quick)
        self._label_galat.setStyleSheet(
            f"background-color: {tema.W['peringatan_lembut']}; color: {tema.W['teks']}; border: 1px solid "
            f"{tema.W['peringatan_garis']}; border-radius: 10px; padding: 14px;")
        self._label_galat.setFixedWidth(min(520, self.quick.width() - 40))
        self._label_galat.adjustSize()
        self._label_galat.move((self.quick.width() - self._label_galat.width()) // 2, 70)
        self._label_galat.show()

    def esc(self) -> bool:
        """Esc: batal pilih elemen. Return False bila tidak ada yang dipilih (halaman lalu kembali ke RAB)."""
        if self._pilih:
            self.pilih("")
            return True
        return False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and self.halaman is None and self.esc():
            return
        super().keyPressEvent(event)


def _html(teks: str) -> str:
    return (teks or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def buka_penampil(halaman, proyek_id: int, nama_proyek: str, path_ifc: str | None):
    """Siapkan model 3D (di latar, dengan progres) lalu kembalikan jendela Penampil3D, atau None bila gagal."""
    from gui.proses_latar import jalankan_di_latar

    ok, galat = tersedia()
    if not ok:
        QMessageBox.warning(halaman, "Model 3D", f"Penampil 3D tidak dapat dibuka di komputer ini.\n\n{galat}")
        return None
    if not path_ifc or not Path(path_ifc).is_file():
        QMessageBox.warning(
            halaman, "Model 3D",
            "File IFC proyek ini tidak ditemukan"
            + (f":\n{path_ifc}" if path_ifc else ".")
            + "\n\nPenampil 3D membaca bentuk bangunan dari file IFC asli. Pindahkan file ke lokasi semula atau "
              "jalankan Hitung Ulang dari File IFC.")
        return None
    try:
        if ada_di_cache(path_ifc):
            model = muat_model(path_ifc)
        else:
            model = jalankan_di_latar(halaman, "Menyiapkan model 3D bangunan...", muat_model, path_ifc,
                                      pakai_progress=True)
    except Exception as e:  # file rusak / geometri tidak terbaca
        QMessageBox.warning(halaman, "Model 3D", f"Bentuk 3D bangunan tidak dapat dibaca dari file IFC.\n\n{e}")
        return None
    if not model.elemen:
        QMessageBox.information(halaman, "Model 3D", "File IFC ini tidak berisi geometri elemen bangunan.")
        return None
    jendela = Penampil3D(proyek_id, nama_proyek, model, halaman)
    jendela.path_ifc = path_ifc
    if jendela.galat_qml:
        QMessageBox.warning(halaman, "Model 3D", "Tampilan 3D gagal disiapkan:\n\n" + "\n".join(jendela.galat_qml[:5]))
        jendela.deleteLater()
        return None
    return jendela
