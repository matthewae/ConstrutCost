"""Rule engine: elemen (dict dari ifc_reader) + konteks bangunan -> daftar kuantitas pekerjaan."""

from dataclasses import dataclass

from klasifikasi import LABEL, ElementType

from .definitions import RULES, catatan_bukan_beton
from .fondasi_kolom import SEMUA
from .konteks import Konteks, siapkan_konteks
from .parameter import PARAMETER_DEFAULT

KONTEKS_KOSONG = Konteks(
    ada_fondasi_model=False, elevasi_lantai_dasar=None, sumber_lantai=None, sumber_plafon=None
)


@dataclass
class HasilRule:
    kode: str
    volume: float
    rumus: str
    keterangan: str = ""
    uraian: str = ""  # rincian item, mis. "Tulangan utama 6 D13"
    diameter: float | None = None  # mm, khusus pembesian


def _cocok(rule, elemen, konteks, parameter) -> bool:
    if rule.kelas.value != elemen["kelas"]:
        return False
    return rule.syarat is None or rule.syarat(elemen, konteks, parameter)


def terapkan_rules(elemen: dict, konteks: Konteks = None, parameter=PARAMETER_DEFAULT, rules=RULES):
    """Return (hasil, dilewati). dilewati = alasan aturan cocok tetapi dimensinya kosong."""
    konteks = konteks or KONTEKS_KOSONG
    hasil, dilewati = [], []
    diganti = elemen.get("kode_diganti") or set()
    if SEMUA in diganti:  # elemen diganti pilihan jenis fondasi (ringkasannya dilaporkan sekali oleh konteks)
        return hasil, dilewati
    catatan = catatan_bukan_beton(elemen, konteks, parameter)
    if catatan:
        dilewati.append(catatan)
    for rule in rules:
        if not _cocok(rule, elemen, konteks, parameter):
            continue
        kosong = [b for b in rule.butuh if not elemen.get(b) or elemen[b] <= 0]
        if kosong:
            label = LABEL.get(ElementType(elemen["kelas"]), elemen["kelas"])
            dilewati.append(
                f"{label} '{elemen.get('nama')}': {rule.kode} tidak dihitung karena {', '.join(kosong)} "
                "tidak terbaca dari model"
            )
            continue
        keluaran = rule.hitung(elemen, parameter)
        model = konteks.kode_dari_model
        if isinstance(keluaran, list):  # satu aturan -> beberapa item (pembesian per diameter)
            for it in keluaran:  # ItemBesi (berat) atau ItemHasil (nilai)
                nilai = it.berat if hasattr(it, "berat") else it.nilai
                if _kode_diganti(it.kode, diganti):
                    continue
                if nilai and nilai > 0 and (getattr(it, "pengganti", False) or not _diganti_model(it.kode, elemen, model)):
                    hasil.append(HasilRule(it.kode, nilai, it.rumus, rule.keterangan, it.uraian, it.diameter))
            continue
        nilai, uraian = keluaran
        if nilai is None or nilai <= 0 or _diganti_model(rule.kode, elemen, model) or _kode_diganti(rule.kode, diganti):
            continue
        hasil.append(HasilRule(rule.kode, nilai, uraian, rule.keterangan))
    return hasil, dilewati


def _kode_diganti(kode: str, diganti) -> bool:
    """Pekerjaan elemen yang digantikan pilihan jenis fondasi (mis. BTN.PELAT pelat lantai dasar -> pelat cakar ayam)."""
    return any(kode == d or kode.startswith(d + ".") for d in diganti)


def _diganti_model(kode: str, elemen: dict, model: dict) -> bool:
    """True bila pekerjaan ini juga dimodelkan langsung (mis. urugan pasir, lantai kerja, keramik dinding)
    dan item ini berasal dari elemen lain sebagai turunan: yang dihitung adalah versi model."""
    sumber = model.get(kode)
    return sumber is not None and elemen["kelas"] not in sumber


def proses_semua(elemen: list, parameter=PARAMETER_DEFAULT, rules=RULES):
    """Jalankan preprocessor + rule engine untuk seluruh elemen satu model.
    Return (konteks, [(elemen, [HasilRule])], dilewati)."""
    konteks = siapkan_konteks(elemen, parameter)
    keluaran, dilewati = [], list(konteks.peringatan)
    if konteks.pilihan_fondasi.get("teks"):
        dilewati.append(konteks.pilihan_fondasi["teks"])
    ada_dinding = any(e["kelas"] == ElementType.WALL.value for e in elemen)
    if ada_dinding and not konteks.ada_info_dinding_luar:
        dilewati.append(
            "Model tidak menandai dinding luar (Pset_WallCommon.IsExternal): bowplank dan cat eksterior "
            "tidak dihitung, seluruh sisi dinding dihitung cat interior."
        )
    for el in elemen:
        hasil, lewat = terapkan_rules(el, konteks, parameter, rules)
        keluaran.append((el, hasil))
        dilewati.extend(lewat)
    return konteks, keluaran, dilewati
