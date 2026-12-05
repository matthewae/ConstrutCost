"""
Preprocessor rule engine: membaca kumpulan elemen satu model sekaligus lalu menetapkan fakta
tingkat bangunan yang dibutuhkan aturan, misalnya:
- lantai mana yang merupakan lantai dasar (untuk fondasi turunan),
- apakah model sudah memodelkan fondasi / sloof sendiri (agar elemen turunan tidak dihitung ganda),
- dari mana luas lantai dan plafon diambil (penutup lantai/plafon -> ruang -> pelat),
- jenis fondasi menerus yang dimodelkan (batu kali atau beton bertulang),
- jumlah lantai (ukuran sloof turunan), tebal pelat yang dicor bersama balok, dan keliling dinding luar
  lantai dasar (bowplank).

Fakta per elemen ditulis langsung ke dict elemen (diubah di tempat) supaya bisa dibaca aturan dan
pengelompokan tipe penulangan: `di_lantai_dasar`, `menerus_beton`, `balok_sloof`, `sloof_turunan`,
`tebal_pelat_monolit`, `porsi_bowplank`, `fondasi_kolom` (segmen kolom yang mendapat fondasi turunan),
`bidang_lantai` (pelat yang menjadi sumber luas lantai; rabat di bawah pelat struktur tidak termasuk).
"""

import re
from dataclasses import dataclass, field
from statistics import median

from klasifikasi import ElementType

from .fondasi_kolom import SEMUA
from .fondasi_kolom import siapkan as siapkan_fondasi
from .parameter import LANTAI_DASAR_OTOMATIS, MENERUS_BATU_KALI, MENERUS_BETON, PARAMETER_DEFAULT, ukuran_sloof
from .sifat import (
    balok_sloof,
    beton,
    bordes,
    dinding_pasangan,
    menerus_beton_dari_nama,
    pekerjaan_tanah,
    rabat,
    ruang_nonlantai,
)

# Lantai dengan elevasi di bawah batas ini dianggap level fondasi, bukan lantai dasar.
BATAS_ELEVASI_FONDASI = -0.5  # m
# Level bernama fondasi/sloof bukan lantai dasar walaupun elevasinya di atas batas (mis. level sloof −0,40 m).
_NAMA_LEVEL_FONDASI = re.compile(r"fondasi|pondasi|foundation|footing|sloof|tie[\s_]*beam|pile|pedestal|galian",
                                 re.IGNORECASE)
# Rentang elevasi di sekitar muka tanah: lebih dari satu level berisi elemen struktur di rentang ini = perlu dicek.
RENTANG_MUKA_TANAH = (-1.0, 0.30)  # m
# Penutup lantai/plafon yang luasnya di bawah porsi ini dari luas ruang pada lantai yang sama dianggap parsial.
PORSI_PENUTUP_PARSIAL = 0.6
# Balok ring / latei (b <= 15 cm dan h <= 20 cm) umumnya tidak dicor bersama pelat.
RING_BALOK = (0.15, 0.20)


@dataclass(frozen=True)
class Konteks:
    ada_fondasi_model: bool
    elevasi_lantai_dasar: float | None
    sumber_lantai: str | None  # "covering" | "ruang" | "pelat" | None
    sumber_plafon: str | None  # "covering" | "ruang" | "pelat" | None
    ada_pelat_dasar: bool = False  # lantai dasar sudah berupa pelat beton (tidak perlu rabat beton)
    jumlah_lantai: int = 1
    ada_sloof_model: bool = False  # sloof dimodelkan (IfcFooting FOOTING_BEAM atau balok bernama sloof)
    ada_menerus_beton: bool = False  # fondasi menerus model = beton bertulang (berfungsi sebagai sloof)
    sloof_di_atas_batu_kali: bool = False  # sloof duduk di atas batu kali (tanpa urugan pasir di bawahnya)
    tebal_pelat_monolit: float | None = None  # m, tebal tipikal pelat/dak beton yang dicor bersama balok
    pilihan_fondasi: dict = field(default_factory=dict)  # ringkasan pilihan jenis fondasi kolom (fondasi_kolom.py)
    keliling_luar_dasar: float = 0.0  # m, panjang dinding luar lantai dasar
    ada_info_dinding_luar: bool = False  # model menandai dinding luar (Pset_WallCommon.IsExternal)
    # Pekerjaan yang dimodelkan langsung menggantikan versi turunannya (conflict resolution: model > turunan):
    # kode pekerjaan -> kelas elemen sumber model. Item berkode ini dari kelas lain tidak dihitung.
    kode_dari_model: dict = field(default_factory=dict)
    nama_lantai_dasar: str | None = None
    # Sumber luas lantai/plafon per level (elevasi dibulatkan 3 desimal) yang berbeda dari sumber utama: level yang
    # tidak memiliki penutup lantai/plafon di model memakai luas ruang di level itu.
    sumber_lantai_level: dict = field(default_factory=dict)
    sumber_plafon_level: dict = field(default_factory=dict)
    asumsi: tuple = ()  # keputusan otomatis yang paling berpengaruh, ditampilkan ke pengguna dan sheet ASUMSI
    peringatan: tuple = ()  # kondisi model yang perlu diperiksa pengguna

    def sumber_lantai_untuk(self, e: dict) -> str | None:
        return self.sumber_lantai_level.get(level(e.get("elevasi_lantai")), self.sumber_lantai)

    def sumber_plafon_untuk(self, e: dict) -> str | None:
        return self.sumber_plafon_level.get(level(e.get("elevasi_lantai")), self.sumber_plafon)


def level(elevasi) -> float | None:
    """Kunci level: elevasi lantai dibulatkan ke milimeter (elevasi float dari IFC tidak selalu identik)."""
    return round(elevasi, 3) if elevasi is not None else None


def _m(x: float) -> str:
    return ("±0,00" if abs(x) < 5e-4 else f"{x:+.2f}".replace(".", ",").replace("-", "−")) + " m"


def _luas_m2(x: float) -> str:
    return f"{x:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".") + " m²"


def _ada(elemen, kelas: ElementType) -> bool:
    return any(e["kelas"] == kelas.value for e in elemen)


def _menerus(e) -> bool:
    return e["kelas"] == ElementType.FOOTING.value and (e.get("predefined_type") or "") == "STRIP_FOOTING"


def _jenis_menerus(e, parameter) -> bool:
    """True bila fondasi menerus ini beton bertulang."""
    if parameter.fondasi_menerus_jenis == MENERUS_BETON:
        return True
    if parameter.fondasi_menerus_jenis == MENERUS_BATU_KALI:
        return False
    return menerus_beton_dari_nama(e.get("nama"))


def _pilih_lantai_dasar(elemen: list, parameter) -> tuple:
    """(elevasi lantai dasar, nama level, asumsi, peringatan).

    Otomatis: level terendah di atas BATAS_ELEVASI_FONDASI yang memuat dinding/kolom/pelat, dengan pengecualian
    (1) level bernama fondasi/sloof/pedestal, dan (2) level yang hanya berisi kolom (pedestal) bila 1 m di atasnya ada
    level berisi dinding/pelat. Pengguna dapat menetapkan lantai dasar di Parameter Aturan (elevasi_lantai_dasar)."""
    asumsi, peringatan = [], []
    struktur = (ElementType.WALL.value, ElementType.COLUMN.value, ElementType.SLAB.value)
    isi, nama = {}, {}  # level -> kelas elemen struktur di level itu, nama level
    for e in elemen:
        lv = level(e["elevasi_lantai"])
        if lv is None:
            continue
        nama.setdefault(lv, e.get("lantai") or "")
        if e["kelas"] in struktur:
            isi.setdefault(lv, set()).add(e["kelas"])
    if not isi:
        if any(e["kelas"] in struktur for e in elemen):
            peringatan.append(
                "Model tidak memiliki lantai (IfcBuildingStorey) untuk dinding/kolom/pelat: lantai dasar tidak dapat "
                "ditentukan sehingga fondasi turunan, sloof turunan, pekerjaan persiapan, dan urugan lantai dasar tidak "
                "dihitung. Tambahkan level di model, atau tambahkan pekerjaan tersebut dari katalog."
            )
        return None, None, asumsi, peringatan

    if parameter.elevasi_lantai_dasar != LANTAI_DASAR_OTOMATIS:
        target = parameter.elevasi_lantai_dasar
        lv = min(nama, key=lambda x: abs(x - target))
        if abs(lv - target) > 5e-3:
            peringatan.append(
                f"Lantai dasar yang dipilih (elevasi {_m(target)}) tidak ada di model: dipakai level terdekat "
                f"'{nama[lv]}' ({_m(lv)})."
            )
        asumsi.append(f"Lantai dasar: '{nama[lv]}' ({_m(lv)}), ditetapkan pengguna di Parameter Aturan.")
        return lv, nama[lv], asumsi, peringatan

    semua = sorted(isi)
    calon = [x for x in semua if not _NAMA_LEVEL_FONDASI.search(nama.get(x, ""))] or semua
    di_atas = [x for x in calon if x >= BATAS_ELEVASI_FONDASI] or calon
    lv = di_atas[0]
    if isi[lv] == {ElementType.COLUMN.value}:  # hanya pedestal / kolom pendek: lantai dasar di level berikutnya
        atas = [x for x in di_atas if lv < x <= lv + 1.0 + 1e-9 and isi[x] & {ElementType.WALL.value, ElementType.SLAB.value}]
        if atas:
            lv = atas[0]
    sekitar = [x for x in semua if RENTANG_MUKA_TANAH[0] - 1e-9 <= x <= RENTANG_MUKA_TANAH[1] + 1e-9]
    asumsi.append(
        f"Lantai dasar: '{nama[lv]}' ({_m(lv)}), terdeteksi otomatis. Fondasi turunan, sloof turunan, pembersihan "
        "lahan, bowplank, dan urugan lantai dasar diturunkan dari elemen di level ini."
    )
    if len(sekitar) > 1:
        daftar = ", ".join(f"'{nama[x]}' ({_m(x)})" for x in sekitar)
        peringatan.append(
            f"Ada {len(sekitar)} level berisi elemen struktur di sekitar muka tanah: {daftar}. Lantai dasar dipilih "
            f"'{nama[lv]}'. Bila keliru, ubah di Parameter Aturan > Lantai dasar."
        )
    return lv, nama[lv], asumsi, peringatan


def _sumber_luas(elemen: list, kelas_covering: ElementType, ada_pelat: bool, nama_bidang: str) -> tuple:
    """(sumber utama, sumber per level yang berbeda, asumsi, peringatan) untuk luas lantai atau plafon.

    Sumber utama: penutup (IfcCovering) > ruang (IfcSpace) > pelat. Bila penutup hanya dimodelkan di sebagian level,
    level tanpa penutup memakai luas ruang di level itu (bukan nol). Penutup yang luasnya jauh di bawah luas ruang pada
    level yang sama dilaporkan sebagai kemungkinan dimodelkan sebagian."""
    asumsi, peringatan = [], []
    per_level = {}
    cov, ruang = {}, {}
    nama = {}
    for e in elemen:
        lv = level(e["elevasi_lantai"])
        nama.setdefault(lv, e.get("lantai") or "(tanpa level)")
        if e["kelas"] == kelas_covering.value:
            cov.setdefault(lv, []).append(e)
        elif e["kelas"] == ElementType.SPACE.value and not ruang_nonlantai(e):  # area atap/void bukan sumber luas
            ruang.setdefault(lv, []).append(e)

    def jumlah(daftar):
        return sum(e.get("luas") or 0.0 for e in daftar)

    if cov:
        utama = "covering"
        n = sum(len(v) for v in cov.values())
        asumsi.append(f"Luas {nama_bidang}: dari penutup {nama_bidang} model ({n} elemen, "
                      f"{_luas_m2(sum(jumlah(v) for v in cov.values()))}).")
        for lv, rs in sorted(ruang.items(), key=lambda x: (x[0] is None, x[0] or 0)):
            if lv not in cov:
                per_level[lv] = "ruang"
                peringatan.append(
                    f"Level '{nama[lv]}' tidak memiliki penutup {nama_bidang} di model: luas {nama_bidang} level ini "
                    f"diambil dari luas ruang ({len(rs)} ruang, {_luas_m2(jumlah(rs))})."
                )
            elif jumlah(cov[lv]) < PORSI_PENUTUP_PARSIAL * jumlah(rs):
                peringatan.append(
                    f"Penutup {nama_bidang} level '{nama[lv]}' hanya {_luas_m2(jumlah(cov[lv]))} "
                    f"({len(cov[lv])} elemen), sedangkan luas ruang level itu {_luas_m2(jumlah(rs))}. Bila penutup "
                    f"{nama_bidang} hanya dimodelkan sebagian, tambahkan sisanya secara manual."
                )
    elif ruang:
        utama = "ruang"
        asumsi.append(f"Luas {nama_bidang}: dari luas ruang ({sum(len(v) for v in ruang.values())} ruang); "
                      f"penutup {nama_bidang} tidak dimodelkan.")
    elif ada_pelat:
        utama = "pelat"
        asumsi.append(f"Luas {nama_bidang}: asumsi sama dengan luas pelat beton (model tanpa penutup "
                      f"{nama_bidang} dan tanpa ruang).")
    else:
        utama = None
    return utama, per_level, asumsi, peringatan


def siapkan_konteks(elemen: list, parameter=None) -> Konteks:
    """Bangun Konteks dan tulis fakta per elemen (diubah di tempat)."""
    parameter = parameter or PARAMETER_DEFAULT
    elev_dasar, nama_dasar, asumsi, peringatan = _pilih_lantai_dasar(elemen, parameter)
    # jumlah lantai = level yang memuat dinding/kolom (level dak/atap yang hanya berisi pelat tidak dihitung)
    # level fondasi/sloof di bawah lantai dasar (mis. pedestal di level sloof −0,40 m) bukan lantai bangunan
    batas_bawah = elev_dasar if elev_dasar is not None else BATAS_ELEVASI_FONDASI
    jumlah_lantai = max(1, len({
        level(e["elevasi_lantai"]) for e in elemen
        if e["elevasi_lantai"] is not None and level(e["elevasi_lantai"]) >= batas_bawah - 1e-9
        and e["kelas"] in (ElementType.WALL.value, ElementType.COLUMN.value)
        and not _NAMA_LEVEL_FONDASI.search(e.get("lantai") or "")
    }))

    for e in elemen:
        e["di_lantai_dasar"] = (
            elev_dasar is not None
            and level(e["elevasi_lantai"]) == elev_dasar
            and not bordes(e)  # bordes menggantung di atas tanah: perlu bekisting & tulangan pelat
        )
        e["rabat"] = rabat(e)

    # Bidang lantai (sumber keramik, plafon asumsi, urugan pasir, pembersihan lahan dari pelat): pelat beton struktur,
    # atau rabat beton yang tidak tertutup pelat struktur. Rabat di bawah pelat struktur hanyalah lapisan kerja pelat
    # itu sehingga tidak dihitung lagi sebagai bidang lantai (mencegah hitung ganda). Letaknya dibaca dari denah saat
    # ekstraksi (ifc_reader._rabat_di_bawah_pelat: di_bawah_pelat); tanpa geometri, rabat dianggap di bawah pelat bila
    # di levelnya ada pelat struktur.
    def _lv(e):
        return level(e["elevasi_lantai"])

    lv_pelat_struktur = {
        _lv(e) for e in elemen
        if e["kelas"] == ElementType.SLAB.value and not e["rabat"] and beton(e) and not bordes(e)
    }
    for e in elemen:
        if e["kelas"] == ElementType.SLAB.value:
            tertutup = e.get("di_bawah_pelat")
            if tertutup is None:
                tertutup = _lv(e) in lv_pelat_struktur
            e["bidang_lantai"] = (beton(e) and not e["rabat"]) or (e["rabat"] and not tertutup)

    # Kolom yang dimodelkan per segmen (pedestal + kolom tiap lantai di satu titik): fondasi turunan cukup satu per kolom
    # fisik, pada segmen terbawah yang berada di lantai dasar. Objek ganda tidak mendapat fondasi.
    grup_kolom = {}
    for e in elemen:
        if e["kelas"] == ElementType.COLUMN.value and e.get("kolom_grup"):
            grup_kolom.setdefault(e["kolom_grup"], []).append(e)
    for anggota in grup_kolom.values():
        calon = [e for e in anggota if e["di_lantai_dasar"] and not (e.get("info_kolom") or {}).get("duplikat")]
        pilih = min(calon, key=lambda e: (e.get("info_kolom") or {}).get("urut", 1)) if calon else None
        for e in anggota:
            e["fondasi_kolom"] = e is pilih

    # lapisan finishing yang dimodelkan sebagai IfcSlab bukan sumber luas lantai/plafon
    ada_pelat = any(e["kelas"] == ElementType.SLAB.value and e.get("bidang_lantai") for e in elemen)
    sumber_lantai, lantai_level, a, w = _sumber_luas(elemen, ElementType.FLOOR, ada_pelat, "lantai")
    asumsi += a
    peringatan += w
    sumber_plafon, plafon_level, a, w = _sumber_luas(elemen, ElementType.CEILING, ada_pelat, "plafon")
    asumsi += a
    peringatan += w

    # ---- fondasi menerus dan sloof yang dimodelkan
    ada_fondasi_model = _ada(elemen, ElementType.FOOTING) or _ada(elemen, ElementType.PILE)
    for e in elemen:
        if _menerus(e):
            e["menerus_beton"] = _jenis_menerus(e, parameter)
    ada_menerus_beton = any(e.get("menerus_beton") for e in elemen if _menerus(e))
    ada_menerus_batu = any(not e.get("menerus_beton") for e in elemen if _menerus(e))
    for e in elemen:
        if e["kelas"] == ElementType.BEAM.value:
            e["balok_sloof"] = balok_sloof(e)
    ada_sloof_model = any(
        (e["kelas"] == ElementType.FOOTING.value and (e.get("predefined_type") or "") == "FOOTING_BEAM")
        or balok_sloof(e)
        for e in elemen
    )

    # ---- sloof turunan: di bawah dinding pasangan lantai dasar bila sloof belum dimodelkan dan
    #      fondasi menerus model bukan beton bertulang (fondasi menerus beton sudah berfungsi sebagai sloof)
    perlu_sloof = not ada_sloof_model and not ada_menerus_beton
    b_sloof, h_sloof, ket_sloof = ukuran_sloof(parameter, jumlah_lantai)
    for e in elemen:
        if e["kelas"] != ElementType.WALL.value:
            continue
        e["sloof_turunan"] = (
            [b_sloof, h_sloof, ket_sloof]
            if perlu_sloof and e["di_lantai_dasar"] and dinding_pasangan(e) and e.get("panjang")
            else None
        )

    # ---- tebal pelat yang dicor bersama balok (bekisting sisi balok = h - t)
    tebal = [
        e["tebal"]
        for e in elemen
        if e.get("tebal") and beton(e)
        and (
            (e["kelas"] == ElementType.SLAB.value and not e["di_lantai_dasar"]
             and (e.get("predefined_type") or "") != "BASESLAB")
            or (e["kelas"] == ElementType.ROOF.value and e.get("kemiringan") is not None
                and e["kemiringan"] < parameter.batas_kemiringan_dak)
        )
    ]
    t_monolit = median(tebal) if tebal and parameter.bekisting_balok_monolit else None
    for e in elemen:
        if e["kelas"] != ElementType.BEAM.value:
            continue
        b, h = e.get("lebar"), e.get("tinggi")
        info = e.get("info_balok")
        if info is not None:
            # relasi geometri (relasi.py): pelat yang dicor bersama balok per sisi, alas yang ditopang dinding
            sisi = list(info.get("pelat_sisi") or [None, None])
            if not parameter.bekisting_balok_monolit:
                sisi = [None, None]
            e["pelat_sisi"] = [t if t and h and h - t >= 0.5 * h - 1e-9 else None for t in sisi]
            # alas dinding hanya untuk balok yang dicor di atas pasangan (tanpa pelat): ring balok, balok praktis
            e["alas_ditopang"] = 0.0 if any(e["pelat_sisi"]) else float(info.get("ditopang") or 0.0)
            e["tebal_pelat_monolit"] = None
            continue
        ring = b and h and b <= RING_BALOK[0] + 1e-9 and h <= RING_BALOK[1] + 1e-9
        e["tebal_pelat_monolit"] = (
            t_monolit
            if t_monolit and h and not ring and not balok_sloof(e) and h - t_monolit >= 0.5 * h - 1e-9
            else None
        )

    # ---- bowplank: keliling dinding luar lantai dasar + 8a (berlaku untuk denah siku apa pun)
    luar = [
        e for e in elemen
        if e["kelas"] == ElementType.WALL.value and e["di_lantai_dasar"] and e.get("eksternal")
        and dinding_pasangan(e) and e.get("panjang")
    ]
    keliling = sum(e["panjang"] for e in luar)
    tambahan = 8 * parameter.jarak_bowplank
    id_luar = {id(e) for e in luar}
    for e in elemen:
        if e["kelas"] == ElementType.WALL.value:
            e["porsi_bowplank"] = (
                [e["panjang"], tambahan * e["panjang"] / keliling, keliling]
                if id(e) in id_luar and keliling else None
            )

    # ---- pekerjaan yang dimodelkan (urugan pasir, lantai kerja, keramik dinding) menggantikan versi turunan
    # ---- pilihan jenis fondasi kolom (footplate / cakar ayam) tanpa mengubah model
    pilihan_fondasi = siapkan_fondasi(elemen, parameter, jumlah_lantai)

    kode_dari_model = {}
    for e in elemen:
        kode = pekerjaan_tanah(e)
        if kode and SEMUA not in (e.get("kode_diganti") or ()):
            kode_dari_model[kode] = {ElementType.EARTHWORK.value}
    if _ada(elemen, ElementType.WALL_TILE):
        kode_dari_model["KRM.DINDING"] = {ElementType.WALL_TILE.value}
    if "LTK.LANTAI" in kode_dari_model:  # rabat beton yang dimodelkan sebagai pelat juga sumber model
        kode_dari_model["LTK.LANTAI"].add(ElementType.SLAB.value)
    for kode, kelas in sorted(kode_dari_model.items()):
        model = [e for e in elemen if e["kelas"] in kelas and (pekerjaan_tanah(e) == kode or kode == "KRM.DINDING"
                                                               and e["kelas"] == ElementType.WALL_TILE.value)]
        if model:
            peringatan.append(
                f"{kode} dimodelkan langsung ({len(model)} elemen): versi turunannya dari elemen lain tidak dihitung "
                "untuk seluruh bangunan. Bila pekerjaan ini hanya dimodelkan di sebagian lokasi, tambahkan sisanya "
                "secara manual."
            )

    from material_model import ringkasan as ringkasan_material

    asumsi.extend(ringkasan_material(elemen))  # Q7: bahan dinding / lantai yang dibaca dari nama model

    return Konteks(
        ada_fondasi_model=ada_fondasi_model,
        elevasi_lantai_dasar=elev_dasar,
        nama_lantai_dasar=nama_dasar,
        sumber_lantai=sumber_lantai,
        sumber_plafon=sumber_plafon,
        sumber_lantai_level=lantai_level,
        sumber_plafon_level=plafon_level,
        asumsi=tuple(asumsi),
        peringatan=tuple(peringatan),
        ada_pelat_dasar=any(
            e["kelas"] == ElementType.SLAB.value
            and ((e.get("predefined_type") or "") == "BASESLAB" or e["di_lantai_dasar"])
            and e.get("bidang_lantai")
            for e in elemen
        ),
        jumlah_lantai=jumlah_lantai,
        ada_sloof_model=ada_sloof_model,
        ada_menerus_beton=ada_menerus_beton,
        sloof_di_atas_batu_kali=not ada_fondasi_model or ada_menerus_batu,
        tebal_pelat_monolit=t_monolit,
        keliling_luar_dasar=keliling,
        kode_dari_model=kode_dari_model,
        pilihan_fondasi=pilihan_fondasi,
        ada_info_dinding_luar=any(
            e.get("eksternal") is not None for e in elemen if e["kelas"] == ElementType.WALL.value
        ),
    )
