"""
KF-13 Ringkasan biaya proyek, disusun mengikuti Permen PUPR No. 8 Tahun 2023 dan PMK No. 131 Tahun 2024.

    A. Biaya langsung                   = Σ (volume x harga satuan)   (biaya umum & keuntungan 10% sudah di harga
                                                                       satuan = "biaya tidak langsung" Pasal 11)
    B. Pekerjaan pendukung konstruksi   = Σ item kelompok "konstruksi": Biaya Penerapan SMKK (Pasal 22),
                                          mobilisasi & demobilisasi (Lampiran butir 5.4), persiapan lain
    C. Jumlah harga konstruksi          = A + B
    D. PPN                              = tarif x C, menurut status pajak pelaksana:
                                          PKP 12% x DPP 11/12 = 11% (bawaan), bukan PKP 0%,
                                          membangun sendiri (KMS, luas >= 200 m²) 12% x 20% = 2,4%
    E. Total biaya konstruksi           = C + D
    F. Biaya pendukung pemilik          = Σ item kelompok "pemilik": perencanaan, pengawasan, pengelolaan,
                                          perizinan (di luar kontrak konstruksi; nilai sudah termasuk pajaknya)
       Total biaya proyek               = E + F, dibulatkan ke bawah per Rp 1.000

Item persen dihitung dari A. Istilah "biaya tidak langsung" tidak lagi dipakai di tampilan karena Permen PUPR
8/2023 Pasal 11 memakainya untuk biaya umum & keuntungan; nama tabel database tetap (biaya_tidak_langsung).
"""

import math
import re

from aktivitas import catat, rp
from database.estimasi_repository import BUK_RATE, _connect
from terbilang import terbilang

JENIS = ("persen", "nilai")
KELOMPOK = {
    "konstruksi": "Pekerjaan pendukung konstruksi (kena PPN)",
    "pemilik": "Biaya pendukung pemilik (di luar kontrak)",
}
# Usulan uraian (nilai diisi pengguna sesuai rincian SMKK, kontrak, atau ketentuan proyek): (uraian, kelompok)
USULAN = (
    ("Biaya Penerapan SMKK (Permen PUPR 8/2023 Pasal 22)", "konstruksi"),
    ("Mobilisasi & demobilisasi", "konstruksi"),
    ("Persiapan lain (direksi keet, air & listrik kerja, papan nama)", "konstruksi"),
    ("Biaya perencanaan teknis", "pemilik"),
    ("Biaya pengawasan konstruksi", "pemilik"),
    ("Biaya pengelolaan kegiatan / operasional", "pemilik"),
    ("Biaya perizinan (PBG / SLF)", "pemilik"),
    ("Biaya administrasi & dokumentasi", "pemilik"),
)
# Item lama (sebelum ada kolom kelompok) dikelompokkan dari uraiannya
_POLA_KONSTRUKSI = re.compile(
    r"smkk|\bk3\b|keselamatan|mobilisasi|demobilisasi|persiapan|direksi\s*keet|gudang|bedeng|los\s*kerja"
    r"|pagar\s*(proyek|sementara)|air\s*kerja|listrik\s*kerja|papan\s*nama|uji\s*(mutu|beton|baja|lab)"
    r"|laboratorium|perancah|scaffold|asuransi|as[\s-]*built|shop\s*drawing", re.I)
_POLA_SMKK = re.compile(r"smkk|\bk3\b|keselamatan", re.I)
_POLA_MOBILISASI = re.compile(r"mobilisasi", re.I)

# Status pajak pelaksana: kode -> (label, tarif efektif atas C, label ringkas)
STATUS_PPN = {
    1: ("Pelaksana PKP: PPN 12% × DPP 11/12 = 11% (PMK 131/2024)", 0.11, "PPN 11%"),
    0: ("Pelaksana bukan PKP: tidak memungut PPN", 0.0, "PPN 0% (bukan PKP)"),
    2: ("Membangun sendiri, luas ≥ 200 m²: PPN KMS 12% × 20% = 2,4%", 0.024, "PPN KMS 2,4%"),
}
PPN_BAWAAN = 1


def kelompok_item(b: dict) -> str:
    """Kelompok item biaya pendukung: kolom kelompok bila diisi, selain itu ditebak dari uraian (data lama)."""
    k = b.get("kelompok")
    if k in KELOMPOK:
        return k
    return "konstruksi" if _POLA_KONSTRUKSI.search(b.get("uraian") or "") else "pemilik"


def status_ppn_sah(status) -> int:
    try:
        status = int(status)
    except (TypeError, ValueError):
        return PPN_BAWAAN
    return status if status in STATUS_PPN else PPN_BAWAAN


class BiayaTidakValid(ValueError):
    """Isian biaya pendukung ditolak. Pesannya siap ditampilkan ke pengguna."""


def _validasi(uraian: str, jenis: str, nilai, kelompok=None) -> tuple:
    uraian = " ".join((uraian or "").split())
    if not uraian:
        raise BiayaTidakValid("Uraian biaya tidak boleh kosong.")
    if jenis not in JENIS:
        raise BiayaTidakValid("Jenis biaya harus persen atau nilai rupiah.")
    try:
        nilai = float(nilai)
    except (TypeError, ValueError):
        raise BiayaTidakValid("Nilai biaya harus berupa angka.") from None
    if math.isnan(nilai) or nilai <= 0:
        raise BiayaTidakValid("Nilai biaya harus lebih besar dari nol.")
    if jenis == "persen" and nilai > 100:
        raise BiayaTidakValid("Persentase tidak boleh lebih dari 100%.")
    if kelompok is None:
        kelompok = kelompok_item({"uraian": uraian})
    if kelompok not in KELOMPOK:
        raise BiayaTidakValid("Kelompok biaya harus pekerjaan pendukung konstruksi atau biaya pendukung pemilik.")
    return uraian, jenis, nilai, kelompok


def _nilai(jenis: str, nilai: float) -> str:
    return f"{nilai:g}% × A" if jenis == "persen" else rp(nilai)


def daftar_biaya(proyek_id: int) -> list:
    conn = _connect()
    try:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM biaya_tidak_langsung WHERE proyek_id = ? ORDER BY urutan, id", (proyek_id,)
        )]
    finally:
        conn.close()


def tambah_biaya(proyek_id: int, uraian: str, jenis: str, nilai, kelompok: str | None = None) -> int:
    """Tambah item biaya pendukung. kelompok None = ditebak dari uraian (SMKK, mobilisasi → konstruksi)."""
    uraian, jenis, nilai, kelompok = _validasi(uraian, jenis, nilai, kelompok)
    conn = _connect()
    try:
        urutan = conn.execute(
            "SELECT COALESCE(MAX(urutan), 0) + 1 FROM biaya_tidak_langsung WHERE proyek_id = ?", (proyek_id,)
        ).fetchone()[0]
        bid = conn.execute(
            "INSERT INTO biaya_tidak_langsung (proyek_id, uraian, jenis, nilai, urutan, kelompok) VALUES (?,?,?,?,?,?)",
            (proyek_id, uraian, jenis, nilai, urutan, kelompok),
        ).lastrowid
        conn.commit()
        catat("biaya", f"Biaya pendukung ditambah: {uraian} ({_nilai(jenis, nilai)}, {KELOMPOK[kelompok].lower()})",
              proyek_id)
        return bid
    finally:
        conn.close()


def ubah_biaya(biaya_id: int, uraian: str, jenis: str, nilai, kelompok: str | None = None) -> None:
    uraian, jenis, nilai, kelompok = _validasi(uraian, jenis, nilai, kelompok)
    conn = _connect()
    try:
        conn.execute(
            "UPDATE biaya_tidak_langsung SET uraian = ?, jenis = ?, nilai = ?, kelompok = ? WHERE id = ?",
            (uraian, jenis, nilai, kelompok, biaya_id),
        )
        conn.commit()
        pid = conn.execute("SELECT proyek_id FROM biaya_tidak_langsung WHERE id = ?", (biaya_id,)).fetchone()
        catat("biaya", f"Biaya pendukung diubah: {uraian} ({_nilai(jenis, nilai)}, {KELOMPOK[kelompok].lower()})",
              pid[0] if pid else None)
    finally:
        conn.close()


def hapus_biaya(biaya_id: int) -> None:
    conn = _connect()
    try:
        r = conn.execute("SELECT proyek_id, uraian FROM biaya_tidak_langsung WHERE id = ?", (biaya_id,)).fetchone()
        conn.execute("DELETE FROM biaya_tidak_langsung WHERE id = ?", (biaya_id,))
        conn.commit()
        if r:
            catat("biaya", f"Biaya pendukung dihapus: {r['uraian']}", r["proyek_id"])
    finally:
        conn.close()


def muat_status_ppn(proyek_id: int) -> int:
    conn = _connect()
    try:
        row = conn.execute("SELECT ppn_status FROM proyek WHERE id = ?", (proyek_id,)).fetchone()
    finally:
        conn.close()
    return status_ppn_sah(row["ppn_status"] if row else None)


def simpan_status_ppn(proyek_id: int, status: int) -> bool:
    """Simpan status pajak pelaksana proyek. Return True bila berubah."""
    if status not in STATUS_PPN:
        raise BiayaTidakValid("Status PPN tidak dikenal.")
    if status == muat_status_ppn(proyek_id):
        return False
    conn = _connect()
    try:
        conn.execute("UPDATE proyek SET ppn_status = ?, tanggal_diubah = CURRENT_TIMESTAMP WHERE id = ?",
                     (None if status == PPN_BAWAAN else status, proyek_id))
        conn.commit()
    finally:
        conn.close()
    catat("biaya", f"Status PPN: {STATUS_PPN[status][0]}", proyek_id)
    return True


def hitung_ringkasan(langsung: float, biaya: list, status_ppn: int = PPN_BAWAAN) -> dict:
    """Ringkasan dari biaya langsung, daftar biaya pendukung, dan status PPN (fungsi murni). Lihat docstring modul."""
    status_ppn = status_ppn_sah(status_ppn)
    item = []
    for b in biaya:
        jumlah = langsung * b["nilai"] / 100 if b["jenis"] == "persen" else b["nilai"]
        item.append({**b, "jumlah": jumlah, "kelompok": kelompok_item(b)})
    konstruksi = [i for i in item if i["kelompok"] == "konstruksi"]
    pemilik = [i for i in item if i["kelompok"] == "pemilik"]
    b_konstruksi = sum(i["jumlah"] for i in konstruksi)
    f_pemilik = sum(i["jumlah"] for i in pemilik)
    harga_konstruksi = langsung + b_konstruksi
    label, tarif, ringkas = STATUS_PPN[status_ppn]
    ppn = harga_konstruksi * tarif
    total_konstruksi = harga_konstruksi + ppn
    total = total_konstruksi + f_pemilik
    dibulatkan = math.floor(total / 1000 + 1e-9) * 1000
    ada_smkk = any(_POLA_SMKK.search(i["uraian"]) for i in konstruksi)
    ada_mobilisasi = any(_POLA_MOBILISASI.search(i["uraian"]) for i in konstruksi)
    return {
        "langsung": langsung,
        "buk": langsung * BUK_RATE / (1 + BUK_RATE),  # porsi BUK di dalam harga satuan (informasi)
        "item_konstruksi": konstruksi,
        "pendukung_konstruksi": b_konstruksi,
        "harga_konstruksi": harga_konstruksi,
        "status_ppn": status_ppn,
        "tarif_ppn": tarif,
        "label_ppn": ringkas,
        "keterangan_ppn": label,
        "ppn": ppn,
        "total_konstruksi": total_konstruksi,
        "item_pemilik": pemilik,
        "pendukung_pemilik": f_pemilik,
        "total": total,
        "dibulatkan": dibulatkan,
        "terbilang": terbilang(dibulatkan) + " rupiah",
        "ada_smkk": ada_smkk,
        "ada_mobilisasi": ada_mobilisasi,
        # nama lama (kompatibel): semua item pendukung dan dasar PPN
        "item_tidak_langsung": item,
        "tidak_langsung": b_konstruksi + f_pemilik,
        "jumlah": harga_konstruksi,
    }


def belum_termasuk(ring: dict) -> list:
    """Q5: pekerjaan / biaya yang belum termasuk dalam estimasi, untuk berkas ekspor (bukan daftar lengkap)."""
    out = []
    if not ring.get("ada_smkk"):
        out.append("Biaya Penerapan SMKK (wajib sebagai pokok pekerjaan tersendiri, Permen PUPR 8/2023 Pasal 22); "
                   "isi rinciannya di Biaya Pendukung.")
    if not ring.get("ada_mobilisasi"):
        out.append("Mobilisasi & demobilisasi (Lampiran Permen PUPR 8/2023 butir 5.4).")
    out += [
        "Pekerjaan persiapan selain bouwplank / pengukuran dan pembersihan lahan (direksi keet, pagar proyek, air & "
        "listrik kerja), kecuali diisi di Biaya Pendukung.",
        "Instalasi mekanikal, elektrikal, dan plambing (MEP), kecuali item yang ditambahkan dari katalog HSPK.",
        "Perancah fasad, uji mutu beton / baja, dan pembuangan tanah galian ke luar lokasi.",
        "Urugan peninggian peil di luar urugan pasir bawah lantai, serta pekerjaan halaman yang tidak dimodelkan.",
    ]
    if not ring.get("item_pemilik"):
        out.append("Biaya pendukung pemilik: perencanaan, pengawasan, pengelolaan kegiatan, perizinan (PBG / SLF).")
    out.append("Kontingensi dan eskalasi harga (estimasi biaya awal memakai harga satuan HSPK tahun berjalan).")
    return out


def ringkasan_biaya(proyek_id: int) -> dict:
    conn = _connect()
    try:
        langsung = conn.execute(
            "SELECT COALESCE(SUM(subtotal_biaya), 0) FROM hasil_estimasi WHERE proyek_id = ?", (proyek_id,)
        ).fetchone()[0]
    finally:
        conn.close()
    return hitung_ringkasan(langsung, daftar_biaya(proyek_id), muat_status_ppn(proyek_id))
