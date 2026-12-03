"""
Q7: pilihan bahan dibaca dari nama / material elemen IFC.

Bahan bawaan proyek (Pilihan Material) berlaku untuk semua elemen. Bila nama atau material IFC sebuah dinding
jelas menyebut bahannya ("Bata ½ Batu", "Hebel 10", "Batako", "Brick"), atau nama penutup lantai / ruang menyebut
area luar atau ruang basah ("Carport", "Teras", "KM/WC"), elemen itu diberi pilihan bahan khusus yang sesuai.

Pilihan dari model ditandai {"_sumber": "model"} di kolom elemen_proyek.material sehingga:
- pilihan yang dibuat pengguna (tanpa penanda) tidak pernah ditimpa;
- saat IFC dihitung ulang, pilihan dari model dievaluasi ulang (bisa dimatikan di Parameter Aturan);
- bila pengguna mengganti bahan itu untuk seluruh proyek (Pilihan Material / Kebutuhan Bahan tanpa saringan),
  elemen dengan bahan tebakan ikut pilihan baru dan slot itu tidak ditebak lagi dari model.
Nama yang menyebut lebih dari satu jenis bahan (mis. "Brick on Block") dianggap ragu dan tidak dipetakan.
"""

import json
import re

PENANDA = "_sumber"
DARI_MODEL = "model"
SLOT_MODEL = ("DND.BATA", "KRM.LANTAI")  # slot yang dapat ditebak dari nama / material model


def _p(pola: str) -> re.Pattern:
    return re.compile(pola, re.I)


# (kunci jenis, pola) untuk dinding; kunci jenis dipetakan ke opsi DND.BATA di _opsi_dinding
_DINDING = (
    ("ringan", _p(r"bata\s*ringan|hebel|celcon|citicon|\baac\b|autoclaved|blok\s*ringan|light\s*weight\s*block"
                  r"|porenbeton|gasbeton|leichtbeton|lightweight\s*concrete\s*block")),
    ("batako", _p(r"batako")),
    ("conblock", _p(r"con\s*block|hollow\s*block|\bhb\s*-?\s*10\b|\bcmu\b|concrete\s*(masonry\s*)?block")),
    ("merah", _p(r"bata\s*merah|batu\s*bata|\bbata\b(?!\s*ringan)|\bbrick\b|ziegel|backstein|klinker")),
)
_SATU_BATU = _p(r"(?<![½/\d])\b(1|satu)\s*(batu|bata)\b(?!\s*/)")

# penutup lantai / ruang: area luar (tidak licin) dan ruang basah
_LANTAI = (
    ("k40u", _p(r"carport|car\s*port|garasi|garage|teras|terrace|\bdeck\b|balkon|balcony|selasar|parkir|parking")),
    ("k30u", _p(r"kamar\s*mandi|\bkm\b|\bwc\b|toilet|\bbath|shower|\bbad\b|badezimmer|dusche|dapur\s*kotor"
                  r"|tempat\s*cuci|laundry|r\.?\s*cuci")),
)
_LABEL_LANTAI = {"k40u": "keramik 40×40 unpolished (area luar)", "k30u": "keramik 30×30 unpolished (ruang basah)"}


def dari_model(teks: str | None) -> bool:
    """True bila pilihan bahan elemen ini dibuat otomatis dari model (bukan oleh pengguna)."""
    try:
        data = json.loads(teks or "{}")
    except (TypeError, ValueError):
        return False
    return isinstance(data, dict) and data.get(PENANDA) == DARI_MODEL


def _teks(e: dict) -> str:
    info = e.get("info_lain") if isinstance(e.get("info_lain"), dict) else {}
    return f"{e.get('nama') or ''} {info.get('material') or ''}"


def _opsi_dinding(jenis: str, e: dict, teks: str) -> str:
    if jenis == "ringan":
        t = e.get("tebal") or 0.10
        return "ringan7" if t <= 0.085 else "ringan20" if t >= 0.15 else "ringan10"
    if jenis == "merah":
        return "merah1" if _SATU_BATU.search(teks) and "½" not in teks and "1/2" not in teks else "merah"
    return {"batako": "batako", "conblock": "hb10"}[jenis]


def tebak(e: dict) -> dict:
    """{slot: kunci} bahan yang disebut nama / material elemen, atau {} bila tidak ada / ragu."""
    teks = _teks(e)
    if e.get("kelas") == "WALL":
        cocok = [j for j, pola in _DINDING if pola.search(teks)]
        return {"DND.BATA": _opsi_dinding(cocok[0], e, teks)} if len(cocok) == 1 else {}
    if e.get("kelas") in ("FLOOR", "SPACE"):
        cocok = [k for k, pola in _LANTAI if pola.search(teks)]
        return {"KRM.LANTAI": cocok[0]} if len(cocok) == 1 else {}
    return {}


def terapkan(elemen: list, aktif: bool = True, kecuali: set | frozenset = frozenset()) -> None:
    """Isi el["material"] untuk elemen tanpa pilihan pengguna (di tempat). Pilihan dari model sebelumnya dievaluasi
    ulang; pilihan pengguna dibiarkan. `kecuali`: slot yang pilihan proyeknya sudah diubah pengguna (tidak ditebak)."""
    for e in elemen:
        lama = e.get("material")
        if lama and not dari_model(lama):
            continue
        pilihan = {k: v for k, v in tebak(e).items() if k not in kecuali} if aktif else {}
        e["material"] = json.dumps({**pilihan, PENANDA: DARI_MODEL}, ensure_ascii=False) if pilihan else None


def ringkasan(elemen: list) -> list:
    """Kalimat asumsi untuk dialog impor / sheet ASUMSI: berapa elemen memakai bahan dari nama model."""
    from database.material import SLOT

    hitung = {}
    for e in elemen:
        if not dari_model(e.get("material")):
            continue
        for slot, kunci in json.loads(e["material"]).items():
            if slot in SLOT:
                hitung[(slot, kunci)] = hitung.get((slot, kunci), 0) + 1
    out = []
    for (slot, kunci), n in sorted(hitung.items()):
        label = _LABEL_LANTAI.get(kunci) or SLOT[slot].cari(kunci).label
        out.append(f"{n} {'dinding' if slot == 'DND.BATA' else 'lantai/ruang'}: bahan dari nama/material model "
                   f"→ {label}. Ubah per elemen atau untuk seluruh proyek, atau matikan di Parameter Aturan.")
    return out
