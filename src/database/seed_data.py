"""
Seed master pekerjaan + harga satuan (AHSP) dari HSPK Kota Bandung 2027.

SUMBER DATA
- src/database/hspk_bandung_2027.py, hasil impor otomatis workbook
  "HSPK Kota Bandung 2027 (update setelah rapat 27 Agustus)" lewat tools/impor_hspk.py:
    HSD  : seluruh harga satuan dasar upah, material, dan peralatan -> tabel sumber_daya
    AHSP : analisa harga satuan pekerjaan (koefisien x harga dasar)
- PEMETAAN di bawah menentukan item HSPK mana yang dipakai setiap kode pekerjaan aplikasi
  (kode yang dipakai rule engine). Pilihan disesuaikan dengan rumah tinggal <= 2 lantai:
  beton K-250 (f'c 20 MPa) manual, tulangan BjTS < 12 mm manual, bekisting 3 kali pakai, dinding
  1/2 bata 1SP:4PP, keramik lantai 40x40, rangka atap baja ringan pelana, genteng beton.
  Ganti kode HSPK di PEMETAAN untuk memakai item lain (mis. genteng keramik, f'c 25 MPa).

Harga satuan pekerjaan = sum(koefisien x harga dasar) x (1 + BUK 10%); hasilnya sama dengan
harga F di dokumen HSPK (diuji di tests/test_hspk.py), kecuali analisa yang harga dasarnya dikoreksi hasil tinjauan
kewajaran harga (database/koreksi_hspk.py: rekomendasi + 10% / + 15%); koreksinya dicatat pada pekerjaan.

Pembesian rinci memakai pekerjaan per diameter (BSI.KOLOM.U13 dst.) yang bahan bajanya diganti sumber daya
per diameter dari daftar harga besi beton (database/harga_besi.py); estimasi_service memilihnya menurut diameter
baris hasil. Diameter tanpa harga sendiri memakai pekerjaan kelas BjTP / BjTS (BSI.KOLOM.U).

"""

from bahan_bekisting import KAYU_BAWAAN, KODE_BEKISTING, TRIPLEK_BAWAAN, ganti_komponen, urai_varian
from database.estimasi_repository import _connect
from database.harga_besi import kode_diameter
from database.hspk_bandung_2027 import AHSP, HSD, SATUAN, SUMBER
from database.init_db import pastikan_skema
from database.koreksi_hspk import ANALISA_DIKOREKSI, BESI_DIAMETER, DIKOREKSI, SUMBER_BESI, SUMBER_KOREKSI, norm
from database.material import SLOT, SLOT_BAHAN, kode_varian

SEED_VERSI = "18-koreksi-harga-hspk-dan-besi-per-diameter"

SUMBER_HSPK = "HSPK Kota Bandung 2027"

# Seluruh analisa yang bisa dipetakan (semuanya dari workbook HSPK)
ANALISA = AHSP

# kode aplikasi -> (nama pekerjaan di RAB, kategori, satuan, kode HSPK)
PEMETAAN = {
    # ---------------- Pekerjaan persiapan ----------------
    "PSP.BERSIH": ("Pembersihan dan Pengupasan Permukaan Tanah", "Persiapan", "m2", "1.1.3.1"),
    "PSP.BOWPLANK": ("Pengukuran dan Pemasangan Bouwplank", "Persiapan", "m'", "1.1.4.2"),
    # ---------------- Pekerjaan tanah (KF-4) ----------------
    "TNH.GALIAN.1": ("Galian Tanah Biasa Sedalam 0 s.d. 1 m", "Tanah", "m3", "1.2.1.1.1"),
    "TNH.GALIAN.2": ("Galian Tanah Biasa Sedalam > 1 s.d. 2 m", "Tanah", "m3", "1.2.1.1.4"),
    "TNH.GALIAN.3": ("Galian Tanah Biasa Sedalam > 2 s.d. 3 m", "Tanah", "m3", "1.2.1.1.6"),
    "TNH.URUG.KEMBALI": ("Urugan Tanah Kembali Bekas Galian", "Tanah", "m3", "1.3.1.1"),
    "TNH.PASIR.FONDASI": ("Urugan Pasir Bawah Fondasi", "Tanah", "m3", "1.3.1.2"),
    "TNH.PASIR.SLOOF": ("Urugan Pasir Bawah Sloof", "Tanah", "m3", "1.3.1.2"),
    "TNH.PASIR.LANTAI": ("Urugan Pasir Bawah Lantai", "Tanah", "m3", "1.3.1.2"),
    "LTK.FONDASI": ("Lantai Kerja Beton K-100 Bawah Fondasi", "Fondasi", "m3", "2.2.1.4.1"),
    "LTK.LANTAI": ("Rabat Beton K-100 Bawah Lantai", "Lantai", "m3", "2.2.1.4.1"),
    # ---------------- Fondasi ----------------
    "FDN.BATUKALI": ("Pasangan Fondasi Batu Belah 1SP : 4PP", "Fondasi", "m3", "2.2.2.1.6"),
    "FDN.AANSTAMPING": ("Pasangan Batu Kosong (Aanstamping)", "Fondasi", "m3", "2.2.2.1.1"),
    "BTN.SUMURAN": ("Fondasi Sumuran Beton Masif", "Fondasi", "m3", "2.2.2.2.6"),
    "BTN.FONDASI": ("Beton Fondasi Telapak / Menerus K-250", "Fondasi", "m3", "2.2.1.4.5"),
    "BSI.FONDASI": ("Pembesian Fondasi Beton (Asumsi Rasio kg/m³)", "Fondasi", "kg", "2.2.1.1.1a"),
    "BSK.FONDASI": ("Bekisting Fondasi Telapak / Menerus", "Fondasi", "m2", "2.2.1.3.1"),
    # fondasi cakar ayam sistem Sedijatmo (pilihan jenis fondasi, rules/fondasi_kolom.py): beton & bekisting memakai
    # analisa beton f'c 20 MPa dan bekisting fondasi; pipa dicor di tempat (bekisting dalam & luar)
    "BTN.CAKAR.PELAT": ("Beton Pelat Fondasi Cakar Ayam K-250", "Fondasi", "m3", "2.2.1.4.5"),
    "BTN.CAKAR.PIPA": ("Beton Pipa (Cakar) Fondasi Cakar Ayam K-250", "Fondasi", "m3", "2.2.1.4.5"),
    "BSK.CAKAR.PELAT": ("Bekisting Tepi Pelat Fondasi Cakar Ayam", "Fondasi", "m2", "2.2.1.3.1"),
    "BSK.CAKAR.PIPA": ("Bekisting Pipa (Cakar) Fondasi Cakar Ayam, Dalam & Luar", "Fondasi", "m2", "2.2.1.3.1"),
    "BTN.SLOOF": ("Beton Sloof K-250", "Fondasi", "m3", "2.2.1.4.5"),
    "BSI.SLOOF": ("Pembesian Sloof (Asumsi Rasio kg/m³)", "Fondasi", "kg", "2.2.1.1.3a"),
    "BSK.SLOOF": ("Bekisting Sloof", "Fondasi", "m2", "2.2.1.3.2"),
    # ---------------- Struktur beton ----------------
    "BTN.KOLOM": ("Beton Kolom K-250", "Beton", "m3", "2.2.1.4.5"),
    "BTN.BALOK": ("Beton Balok K-250", "Beton", "m3", "2.2.1.4.5"),
    "BTN.PELAT": ("Beton Pelat Lantai K-250", "Beton", "m3", "2.2.1.4.5"),
    "BTN.DAK": ("Beton Pelat Atap (Dak) K-250", "Beton", "m3", "2.2.1.4.5"),
    "BSI.KOLOM": ("Pembesian Kolom (Asumsi Rasio kg/m³)", "Beton", "kg", "2.2.1.1.3a"),
    "BSI.BALOK": ("Pembesian Balok (Asumsi Rasio kg/m³)", "Beton", "kg", "2.2.1.1.3a"),
    "BSI.PELAT": ("Pembesian Pelat Lantai (Asumsi Rasio kg/m³)", "Beton", "kg", "2.2.1.1.1a"),
    "BSI.DAK": ("Pembesian Pelat Atap (Dak) (Asumsi Rasio kg/m³)", "Beton", "kg", "2.2.1.1.1a"),
    "BSK.KOLOM": ("Bekisting Kolom", "Beton", "m2", "2.2.1.3.3"),
    "BSK.BALOK": ("Bekisting Balok", "Beton", "m2", "2.2.1.3.4"),
    "BSK.PELAT": ("Bekisting Pelat Lantai", "Beton", "m2", "2.2.1.3.5"),
    "BSK.DAK": ("Bekisting Pelat Atap (Dak)", "Beton", "m2", "2.2.1.3.5"),
    # ---------------- Dinding ----------------
    "DND.BATA": ("Pasangan Dinding Bata Merah 1/2 Batu 1SP : 4PP", "Dinding", "m2", "3.6.1.8"),
    "PLS.DINDING": ("Plesteran 1SP : 4PP Tebal 15 mm", "Dinding", "m2", "3.7.4"),
    "ACI.DINDING": ("Acian Dinding", "Dinding", "m2", "3.7.8"),
    "KRM.DINDING": ("Pasangan Keramik Dinding 20x20 cm (Ruang Basah)", "Dinding", "m2", "3.10.1.4"),
    # ---------------- Lantai ----------------
    "KRM.LANTAI": ("Pasangan Keramik Lantai 40x40 cm Polished", "Lantai", "m2", "3.9.8.6"),
    # ---------------- Tangga & railing ----------------
    "BTN.TANGGA": ("Beton Tangga K-250", "Tangga & Railing", "m3", "2.2.1.4.5"),
    "BSK.TANGGA": ("Bekisting Tangga", "Tangga & Railing", "m2", "2.2.1.3.7"),
    "BSI.TANGGA": ("Pembesian Tangga", "Tangga & Railing", "kg", "2.2.1.1.1a"),
    "RLG.TANGGA": ("Railing Tangga / Hand Rail Besi", "Tangga & Railing", "m'", "3.13.5"),
    "RLG.PENGAMAN": ("Railing Besi Pengaman Tinggi 1,2 m (Balkon / Void)", "Tangga & Railing", "m'", "3.13.4"),
    # ---------------- Pintu & jendela ----------------
    "PTU.DAUN": ("Daun Pintu Panel Kayu Kelas I/II", "Pintu & Jendela", "m2", "3.11.1.11"),
    "PTU.KUSEN": ("Kusen Pintu Kayu Kelas II/III 6x15 cm", "Pintu & Jendela", "m'", "3.11.3.5"),
    "PTU.KUNCI": ("Kunci Tanam Pintu", "Pintu & Jendela", "buah", "3.11.4.2"),
    "PTU.ENGSEL": ("Engsel Pintu", "Pintu & Jendela", "buah", "3.11.4.5"),
    "JDL.JENDELA": ("Jendela Kaca 6 mm Rangka Aluminium", "Pintu & Jendela", "m2", "3.11.1.6"),
    # ---------------- Atap ----------------
    "ATP.RANGKA": ("Rangka Atap Pelana Baja Ringan C75", "Atap", "m2", "2.1.1.1"),
    "ATP.PENUTUP": ("Penutup Atap Genteng Beton", "Atap", "m2", "3.1.1.4"),
    "ATP.NOK": ("Nok / Bubung Genteng Beton", "Atap", "m'", "3.1.1.8"),
    "ATP.LISPLANG": ("Lisplang Non Kayu (GRC / Serat Semen) Lebar 20 cm", "Atap", "m'", "3.3.6"),
    "ATP.TALANG": ("Talang ½ Lingkaran D-15 cm Seng Plat BJLS 30", "Atap", "m'", "3.3.2"),
    "ATP.TALANG_TEGAK": ("Talang Tegak Pipa PVC D 3\" (Padanan Rantai Hujan)", "Atap", "m'", "6.4.1.21"),
    "WTP.LAPISAN": ("Waterproofing Membran Bakar", "Atap", "m2", "3.4.1"),
    # ---------------- Struktur bukan beton (elemen_lain.item_nonbeton) ----------------
    "BJA.PROFIL": ("Pabrikasi dan Ereksi Baja Profil", "Struktur Baja", "kg", "2.3.1.1"),
    "KYU.KONSTRUKSI": ("Konstruksi Kayu Kelas II (Pendekatan Analisa Gording Kayu)", "Struktur Kayu", "m3", "2.1.2.3"),
    "LNT.PARKET": ("Lantai Parket Kayu Solid", "Lantai", "m2", "3.9.9.4"),
    # ---------------- Fasad (elemen_lain.py) ----------------
    "CLD.BATU": ("Pasangan Cladding Batu Alam (Batu Paras)", "Fasad", "m2", "3.10.4.2"),
    "CLD.BATA": ("Pasangan Cladding Bata Tempel / Bata Pelapis 3x7x24 cm", "Fasad", "m2", "3.10.4.1"),
    "CLD.PANEL": ("Cladding Panel WPC / Kayu (Pendekatan Lambrisering Papan Kayu Kelas I)", "Fasad", "m2", "3.10.5.3"),
    "CLD.KISI": ("Kisi-kisi / Louver Fasad (Profil Jalusi Aluminium)", "Fasad", "m2", "3.13.2"),
    "CLD.RANGKA": ("Rangka Besi Hollow Galvanis 20x40 mm", "Fasad", "m2", "3.10.6.3"),
    "DND.ROSTER": ("Pasangan Roster / Kerawang 20x20 (1SP : 3PP)", "Fasad", "m2", "3.6.3.5"),
    # ---------------- Sanitair & lansekap (elemen_lain.py) ----------------
    "SNT.KLOSET_DUDUK": ("Kloset Duduk / Monoblock", "Sanitair", "buah", "3.18.3.1"),
    "SNT.KLOSET_JONGKOK": ("Kloset Jongkok", "Sanitair", "buah", "3.18.3.2"),
    "SNT.WASTAFEL": ("Wastafel", "Sanitair", "buah", "3.18.1.1"),
    "SNT.BAK_CUCI": ("Bak Cuci Piring Stainless Steel", "Sanitair", "buah", "3.18.2.1"),
    "SNT.URINOIR": ("Urinoir", "Sanitair", "buah", "3.18.4.1"),
    "SNT.FLOOR_DRAIN": ("Floor Drain Stainless Steel", "Sanitair", "buah", "3.18.6.1"),
    "SNT.KRAN": ("Kran Air ½\" atau ¾\"", "Sanitair", "buah", "3.18.6.2.1"),
    "SNT.SHOWER": ("Shower Set", "Sanitair", "buah", "3.18.6.9"),
    "LSK.BETON": ("Beton Planter / Kolam / Bak K-175", "Lansekap", "m3", "2.2.1.4.3"),
    "LSK.BEKISTING": ("Bekisting Dinding Planter / Kolam / Bak", "Lansekap", "m2", "2.2.1.3.6"),
    "LSK.BESI": ("Pembesian Planter / Kolam / Bak Besi Polos (BjTP) Ø < 12 mm", "Lansekap", "kg", "2.2.1.1.1"),
    "LSK.WIREMESH": ("Pembesian Planter / Kolam / Bak Wiremesh M6-M10", "Lansekap", "kg", "2.2.1.1.5"),
    "LSK.MEDIA_TANAM": ("Urugan Tanah Subur / Media Tanam", "Lansekap", "m3", "1.3.1.7"),
    # ---------------- Plafon ----------------
    "PLF.RANGKA": ("Rangka Plafon Besi Hollow 40.40 Modul 60x60 cm", "Plafon", "m2", "3.5.3.1"),
    "PLF.GYPSUM": ("Plafon Papan Gypsum Tebal 9 mm", "Plafon", "m2", "3.5.2.1"),
    # ---------------- Cat ----------------
    "CAT.DINDING": ("Pengecatan Tembok Baru Interior (1 Lapis Cat Dasar, 2 Lapis Cat Penutup)", "Cat", "m2",
                    "3.8.10.1"),
    # Sisi luar dinding luar dipisah sebagai item sendiri. Pilihan bawaan sementara memakai analisa 3.8.10.1
    # (lihat catatan _CAT_EKSTERIOR di database/material.py).
    "CAT.EKSTERIOR": ("Pengecatan Tembok Baru Eksterior (1 Lapis Cat Dasar, 2 Lapis Cat Penutup)", "Cat", "m2",
                      "3.8.10.1"),
    # Q4: plafon gypsum/GRC/kayu lapis perlu dicat; luas = luas plafon (Parameter Aturan > Plafon dicat)
    "CAT.PLAFON": ("Pengecatan Plafon Interior (1 Lapis Cat Dasar, 2 Lapis Cat Penutup)", "Cat", "m2", "3.8.20.1"),
}

# Catatan tambahan pada pekerjaan (ditampilkan di Harga Satuan) bila pemetaan menyimpang dari item HSPK
# aslinya atau harga dasarnya perlu diverifikasi. Diisi dari pilihan material di bawah.
CATATAN_PEMETAAN = {}
# Analisa yang hitungan koefisiennya berbeda dengan harga F dokumen HSPK: aplikasi memakai hitungan koefisien
# (komponen dapat diperiksa dan diubah di Harga Satuan); selisihnya dicatat pada pekerjaan.
SELISIH_DOKUMEN = {
    "3.18.3.1": "hitungan koefisien HSPK = Rp 3.118.171, harga F dokumen = Rp 3.188.599; aplikasi memakai hitungan "
                "koefisien",
}

# Pilihan material (database/material.py): pilihan bawaan memakai kode slot, pilihan lain "slot~kunci".
# Kategori dan satuan varian sama dengan pekerjaan slotnya.
for _slot in SLOT.values():
    if _slot.kode in SLOT_BAHAN:  # kayu / triplek bekisting: bukan pekerjaan sendiri
        continue
    _nama, _kategori, _satuan, _hspk = PEMETAAN[_slot.kode]
    for _o in _slot.opsi:
        _kode = kode_varian(_slot.kode, _o.kunci)
        PEMETAAN[_kode] = (_o.nama, _kategori, _satuan, _o.kode_hspk)
        if _o.catatan:
            CATATAN_PEMETAAN[_kode] = _o.catatan

# kode pekerjaan pembesian per diameter -> (jenis P/U, diameter mm); bahan bajanya sumber daya per diameter
BESI_PEKERJAAN = {}

# Pembesian rinci per jenis baja (rules/penulangan.py): Ø < 12 mm = baja polos BjTP, D >= 12 mm =
# baja ulir/sirip BjTS. Kolom/balok/sloof memakai analisa penulangan kolom-balok, pelat/dak/fondasi
# telapak memakai analisa penulangan slab.
for _grup, _nama, _kategori, _hspk_p, _hspk_u in (
    ("KOLOM", "Kolom", "Beton", "2.2.1.1.3", "2.2.1.1.4a"),
    ("BALOK", "Balok", "Beton", "2.2.1.1.3", "2.2.1.1.4a"),
    ("SLOOF", "Sloof", "Fondasi", "2.2.1.1.3", "2.2.1.1.4a"),
    ("PELAT", "Pelat Lantai", "Beton", "2.2.1.1.1", "2.2.1.1.2a"),
    ("DAK", "Pelat Atap (Dak)", "Beton", "2.2.1.1.1", "2.2.1.1.2a"),
    ("FONDASI", "Fondasi Beton", "Fondasi", "2.2.1.1.1", "2.2.1.1.2a"),
    ("CAKAR", "Fondasi Cakar Ayam", "Fondasi", "2.2.1.1.1", "2.2.1.1.2a"),
):
    PEMETAAN[f"BSI.{_grup}.P"] = (f"Pembesian {_nama} Besi Polos (BjTP) Ø < 12 mm", _kategori, "kg", _hspk_p)
    PEMETAAN[f"BSI.{_grup}.U"] = (f"Pembesian {_nama} Besi Ulir (BjTS) D ≥ 12 mm", _kategori, "kg", _hspk_u)
    for _jenis, _d in BESI_DIAMETER:
        _kode = kode_diameter(f"BSI.{_grup}.{_jenis}", _d)
        _besi = "Besi Ulir (BjTS) D" if _jenis == "U" else "Besi Polos (BjTP) Ø"
        PEMETAAN[_kode] = (f"Pembesian {_nama} {_besi}{_d}", _kategori, "kg", _hspk_u if _jenis == "U" else _hspk_p)
        BESI_PEKERJAAN[_kode] = (_jenis, _d)
    for _jenis in "PU":
        CATATAN_PEMETAAN[f"BSI.{_grup}.{_jenis}"] = (
            "Dipakai untuk diameter yang tidak punya harga sendiri di daftar harga besi; baris berdiameter standar "
            f"memakai pekerjaan per diameter (BSI.{_grup}.{_jenis}<diameter>)")

# Bab 6.2 Sistem Air Limbah (data asli, di luar lingkup rule engine; tersedia untuk input manual)
for _kode in [k for k in AHSP if k.startswith("6.2.")]:
    _sheet, _uraian, _f, _komp = AHSP[_kode]
    _satuan = SATUAN.get(_kode) or "unit"
    PEMETAAN[f"HSPK-{_kode}"] = (_uraian, "Air Limbah", _satuan, _kode)


def _kunci(tipe: str, nama: str, satuan: str):
    return tipe, " ".join(nama.split()).lower(), " ".join(satuan.split()).lower()


def _seed_sumber_daya(conn) -> dict:
    """Masukkan / perbarui seluruh harga dasar HSPK. Return {kunci: (id, harga, harga_dokumen)}.

    Kunci = (tipe, nama, satuan) tanpa membedakan huruf besar/kecil, sehingga 'Semen Portland (PC)'
    dan 'Semen portland (PC)' adalah satu bahan. Bila ada nama ganda, harga pertama yang dipakai.
    Harga yang diubah pengguna (diubah_manual = 1) tidak ditimpa; harga_bawaan tetap diperbarui.

    Bila analisa yang dipakai memakai harga lain untuk nama yang sama (mis. sheet Galian Tanah memakai
    upah Pekerja Rp 219.263,24, sedangkan HSD Rp 206.513,24), dibuat sumber daya varian
    "Pekerja (Galian Tanah)" agar harga satuan pekerjaan tetap sama dengan harga F dokumen.
    """
    ada = {
        _kunci(r["tipe"], r["nama"], r["satuan"]): r
        for r in conn.execute("SELECT id, tipe, nama, satuan, harga, diubah_manual FROM sumber_daya")
    }
    peta = {}

    def simpan(tipe, nama, satuan, harga, sumber=None):
        k = _kunci(tipe, nama, satuan)
        if k in peta:
            return
        sumber = sumber or (SUMBER_KOREKSI if k in DIKOREKSI and abs(DIKOREKSI[k][1] - harga) < 0.005 else SUMBER_HSPK)
        r = ada.get(k)
        if r is None:
            sid = conn.execute(
                "INSERT INTO sumber_daya (tipe, nama, satuan, harga, harga_bawaan, sumber) VALUES (?,?,?,?,?,?)",
                (tipe, " ".join(nama.split()), " ".join(satuan.split()), harga, harga, sumber),
            ).lastrowid
            peta[k] = (sid, harga, harga)
        elif r["diubah_manual"]:
            conn.execute("UPDATE sumber_daya SET harga_bawaan=?, sumber=? WHERE id=?", (harga, sumber, r["id"]))
            peta[k] = (r["id"], r["harga"], harga)
        else:
            conn.execute(
                "UPDATE sumber_daya SET harga=?, harga_bawaan=?, sumber=? WHERE id=?",
                (harga, harga, sumber, r["id"]),
            )
            peta[k] = (r["id"], harga, harga)

    for tipe, nama, satuan, harga in HSD:
        simpan(tipe, nama, satuan, harga)
    for b in BESI_DIAMETER.values():  # baja tulangan per diameter (daftar harga besi beton + eskalasi)
        simpan("bahan", b["nama"], "kg", b["harga"], SUMBER_BESI)
    # Komponen analisa yang tidak tercantum di daftar HSD ikut ditambahkan. Analisa yang dipakai
    # aplikasi diproses lebih dulu: bila nama yang sama punya harga berbeda di analisa lain
    # (mis. 'Pasir beton' per kg), harga milik analisa yang dipakai yang menang.
    dipakai = list(dict.fromkeys(kode for _n, _k, _s, kode in PEMETAAN.values()))
    for kode in dipakai + [k for k in AHSP if k not in set(dipakai)]:
        for tipe, nama, satuan, _koef, harga in ANALISA[kode][3]:
            simpan(tipe, nama, satuan, harga)
    for kode in dipakai:
        sheet = ANALISA[kode][0]
        for tipe, nama, satuan, _koef, harga in ANALISA[kode][3]:
            if _beda_harga(peta, tipe, nama, satuan, harga):
                simpan(tipe, _nama_varian(nama, sheet), satuan, harga)
    return peta


def _ganti_baja(komponen: list, jenis: str, d: int) -> list:
    """Komponen analisa pembesian dengan bahan baja kelas (BjTP < 12 mm / BjTS > 12 mm) diganti baja diameter d."""
    b = BESI_DIAMETER[(jenis, d)]
    return [(t, b["nama"], "kg", koef, b["harga"]) if t == "bahan" and norm(n).startswith("baja tulangan")
            else (t, n, s, koef, h) for t, n, s, koef, h in komponen]


def _rp(x: float) -> str:
    if x >= 100:
        return f"Rp {x:,.0f}".replace(",", ".")
    return f"Rp {x:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _catatan_koreksi(kode_hspk: str, tanpa_baja: bool = False) -> str:
    """Catatan harga dasar yang dikoreksi pada analisa (tinjauan kewajaran HSPK). `tanpa_baja`: pekerjaan per
    diameter, bajanya sudah diganti baja diameter itu."""
    ganti = [g for g in ANALISA_DIKOREKSI.get(kode_hspk, ())
             if not (tanpa_baja and norm(g[0]).startswith("baja tulangan"))]
    if not ganti:
        return ""
    teks = "; ".join(f"{' '.join(n.split())} {_rp(a)} → {_rp(b)}" for n, a, b in ganti[:4])
    if len(ganti) > 4:
        teks += f"; dan {len(ganti) - 4} bahan lain"
    return (" · Harga dasar dikoreksi (tinjauan kewajaran HSPK: rekomendasi +10%, +15% bila HSPK ≥ 2,2× harga pasar,"
            f" upah tanpa eskalasi): {teks}")


def _nama_varian(nama: str, sheet: str) -> str:
    return f"{' '.join(nama.split())} ({sheet})"


def _beda_harga(peta, tipe, nama, satuan, harga) -> bool:
    return abs(peta[_kunci(tipe, nama, satuan)][2] - harga) > 0.005


def _bersihkan_usang(conn, id_dipakai: set, kode_aktif: set) -> None:
    """Hapus data seed versi lama yang tidak dipakai lagi (mis. harga [PLACEHOLDER]).
    Yang diubah / ditambah pengguna, atau masih dirujuk hasil estimasi proyek, dipertahankan."""
    for r in conn.execute("SELECT id, kode_ahsp FROM pekerjaan").fetchall():
        if r["kode_ahsp"] in kode_aktif:
            continue
        if conn.execute("SELECT 1 FROM hasil_estimasi WHERE pekerjaan_id = ? LIMIT 1", (r["id"],)).fetchone():
            continue
        conn.execute("DELETE FROM komponen_harga WHERE pekerjaan_id = ?", (r["id"],))
        conn.execute("DELETE FROM pekerjaan WHERE id = ?", (r["id"],))
    calon = conn.execute(
        """SELECT id FROM sumber_daya sd
           WHERE harga_bawaan IS NOT NULL AND COALESCE(diubah_manual, 0) = 0
             AND NOT EXISTS (SELECT 1 FROM komponen_harga kh WHERE kh.sumber_daya_id = sd.id)"""
    ).fetchall()
    for r in calon:
        if r["id"] not in id_dipakai:
            conn.execute("DELETE FROM riwayat_harga WHERE sumber_daya_id = ?", (r["id"],))
            conn.execute("DELETE FROM sumber_daya WHERE id = ?", (r["id"],))


def seed_pekerjaan():
    """Idempotent. Hanya bekerja bila SEED_VERSI di database berbeda."""
    conn = _connect()
    try:
        pastikan_skema(conn)
        row = conn.execute(
            "SELECT nilai FROM preferensi_pengguna WHERE kunci = 'seed_versi'"
        ).fetchone()
        if row and row["nilai"] == SEED_VERSI:
            return

        peta = _seed_sumber_daya(conn)
        for kode, (nama, kategori, satuan, kode_hspk) in PEMETAAN.items():
            sheet, uraian, harga_f, komponen = ANALISA[kode_hspk]
            catatan = f"{SUMBER} · {kode_hspk} · {uraian} (harga satuan dokumen Rp {harga_f:,.0f})".replace(",", ".")
            if kode in KODE_BEKISTING:  # kayu & triplek termurah, paku sesuai tebal bekisting (bahan_bekisting.py)
                komponen, ganti = ganti_komponen(komponen, KAYU_BAWAAN, TRIPLEK_BAWAAN)
                if ganti:
                    catatan += " · Bahan bekisting disesuaikan: " + "; ".join(ganti)
            if kode in BESI_PEKERJAAN:  # pembesian per diameter: baja kelas diganti baja diameter itu
                b = BESI_DIAMETER[BESI_PEKERJAAN[kode]]
                komponen = _ganti_baja(komponen, *BESI_PEKERJAAN[kode])
                catatan += f" · Bahan baja: {b['nama']} {_rp(b['harga'])}/kg ({b['keterangan']}; {SUMBER_BESI})"
            catatan += _catatan_koreksi(kode_hspk, kode in BESI_PEKERJAAN)
            if kode in CATATAN_PEMETAAN:
                catatan += f" · {CATATAN_PEMETAAN[kode]}"
            if kode_hspk in SELISIH_DOKUMEN:
                catatan += f" · Selisih dokumen: {SELISIH_DOKUMEN[kode_hspk]}"
            ada = conn.execute("SELECT id FROM pekerjaan WHERE kode_ahsp = ?", (kode,)).fetchone()
            if ada:
                pid = ada["id"]
                conn.execute(
                    "UPDATE pekerjaan SET nama_pekerjaan=?, kategori=?, satuan=?, catatan=? WHERE id=?",
                    (nama, kategori, satuan, catatan, pid),
                )
                conn.execute(
                    "DELETE FROM komponen_harga WHERE pekerjaan_id = ? AND COALESCE(diubah_manual, 0) = 0",
                    (pid,),
                )
            else:
                pid = conn.execute(
                    "INSERT INTO pekerjaan (kode_ahsp, nama_pekerjaan, kategori, satuan, catatan) VALUES (?,?,?,?,?)",
                    (kode, nama, kategori, satuan, catatan),
                ).lastrowid
            for tipe, nm, sk, koef, harga_dok in komponen:
                if _beda_harga(peta, tipe, nm, sk, harga_dok):
                    nm = _nama_varian(nm, sheet)
                sid, harga, _ = peta[_kunci(tipe, nm, sk)]
                conn.execute(
                    "INSERT INTO komponen_harga (pekerjaan_id, tipe, nama_komponen, satuan, koefisien, "
                    "harga_satuan, sumber_daya_id) VALUES (?,?,?,?,?,?,?)",
                    (pid, tipe, nm, sk, koef, harga, sid),
                )

        # varian bekisting (kayu / triplek bukan bawaan) yang masih dipakai proyek: komponen disusun ulang
        from database.material_repository import susun_varian_bekisting

        varian = [r for r in conn.execute("SELECT id, kode_ahsp FROM pekerjaan").fetchall()
                  if r["kode_ahsp"] not in PEMETAAN and urai_varian(r["kode_ahsp"])]
        for r in varian:
            susun_varian_bekisting(conn, r["kode_ahsp"], r["id"])
        _bersihkan_usang(conn, {v[0] for v in peta.values()}, set(PEMETAAN) | {r["kode_ahsp"] for r in varian})
        conn.execute(
            "INSERT OR REPLACE INTO preferensi_pengguna (kunci, nilai) VALUES ('seed_versi', ?)",
            (SEED_VERSI,),
        )
        conn.commit()
    finally:
        conn.close()
