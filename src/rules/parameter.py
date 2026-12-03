"""
Parameter asumsi teknis yang dipakai rule engine (KF-3/KF-4).

Semua angka di sini adalah ASUMSI tipikal rumah tinggal pada kondisi tanah normal
(Batasan Masalah no. 6-8). Angka dikumpulkan di satu tempat supaya mudah diverifikasi,
dikutip di laporan, dan nantinya diubah lewat menu pengaturan.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ParameterEstimasi:
    # --- Rasio pembesian (kg besi per m3 beton), asumsi tipikal rumah tinggal ---
    rasio_besi_kolom: float = 150.0
    rasio_besi_balok: float = 130.0
    rasio_besi_sloof: float = 120.0
    rasio_besi_pelat: float = 90.0
    rasio_besi_fondasi: float = 80.0
    rasio_besi_tangga: float = 100.0  # tangga beton: tulangan pokok + bagi pelat tangga dan bordes

    # --- Fondasi batu kali di bawah dinding lantai dasar (Rumus 2.34) ---
    batu_kali_lebar_atas: float = 0.30  # m
    batu_kali_lebar_bawah: float = 0.70  # m
    batu_kali_tinggi: float = 0.80  # m

    # --- Fondasi sumuran di bawah kolom lantai dasar (Rumus 2.36 - 2.39) ---
    sumuran_diameter: float = 1.00  # m, sama dengan item HSPK 2.2.2.2.6 (sumuran diameter 100 cm masif)
    sumuran_kedalaman: float = 2.00  # m
    sumuran_jumlah_tiang: int = 1  # tiang per titik kolom
    poer_panjang: float = 0.80  # m, pelat penutup (pile cap) di atas sumuran
    poer_lebar: float = 0.80  # m
    poer_tebal: float = 0.25  # m

    # --- Sloof turunan di atas fondasi batu kali / di antara footplate (bila sloof tidak dimodelkan) ---
    # 0 = otomatis menurut jumlah lantai: 1 lantai 15/20, >= 2 lantai 20/30 (lihat SLOOF_OTOMATIS)
    sloof_lebar: float = 0.0  # m
    sloof_tinggi: float = 0.0  # m

    # --- Fondasi menerus (IfcFooting STRIP_FOOTING) yang dimodelkan ---
    # 0 = otomatis dari nama elemen, 1 = pasangan batu kali, 2 = beton bertulang (lihat JENIS_MENERUS)
    fondasi_menerus_jenis: int = 0

    # --- Jenis fondasi kolom (pilihan tanpa mengubah model, rules/fondasi_kolom.py) ---
    # 0 = sesuai model IFC, 1 = footplate, 2 = cakar ayam sistem Sedijatmo (lihat JENIS_FONDASI_KOLOM)
    fondasi_kolom_jenis: int = 0
    footplate_lebar: float = 0.0  # m, 0 = otomatis menurut jumlah lantai (FOOTPLATE_OTOMATIS)
    footplate_tebal: float = 0.0  # m, 0 = otomatis
    cakar_tebal_pelat: float = 0.15  # m, pelat beton bertulang cakar ayam
    cakar_diameter_pipa: float = 0.80  # m, diameter luar pipa beton ("cakar")
    cakar_tebal_pipa: float = 0.08  # m, tebal dinding pipa
    cakar_panjang_pipa: float = 2.00  # m
    cakar_jarak_pipa: float = 2.50  # m, jarak antarpipa maksimum
    # Q8: 2 = otomatis (sloof tetap dihitung untuk bangunan ≥ 2 lantai), 1 = selalu, 0 = digantikan pelat cakar ayam
    cakar_pakai_sloof: int = 2

    # --- Pekerjaan tanah (KF-4): galian, urugan pasir, lantai kerja, urugan kembali ---
    # Q3: ruang kerja = kelonggaran tiap sisi untuk pekerja dan bekisting. Footplate/poer perlu ruang pasang
    # bekisting (0,30 m); fondasi batu kali tanpa bekisting cukup 0,15 m. Talud: m horizontal per 1 m kedalaman
    # (0 = dinding galian tegak; 0,5 = talud 1 : 0,5 untuk tanah lepas / galian > 1,5 m).
    ruang_kerja_galian: float = 0.30  # m, footplate / poer tiap sisi
    ruang_kerja_galian_menerus: float = 0.15  # m, fondasi batu kali / menerus tiap sisi
    kemiringan_galian: float = 0.0  # m horizontal per m kedalaman (talud)
    tebal_pasir_fondasi: float = 0.05  # m, urugan pasir bawah fondasi batu kali
    tebal_pasir_sloof: float = 0.05  # m, urugan pasir bawah sloof
    tebal_pasir_lantai: float = 0.05  # m, urugan pasir bawah lantai dasar
    tebal_lantai_kerja: float = 0.05  # m, lantai kerja f'c 7,5 MPa bawah footplate / rabat lantai
    kedalaman_fondasi_telapak: float = 1.00  # m, muka tanah ke dasar footplate (tanpa lantai kerja)

    # --- Lantai dasar (dasar fondasi turunan, sloof, persiapan, urugan lantai) ---
    # LANTAI_DASAR_OTOMATIS = dideteksi dari model (rules/konteks.py); nilai lain = elevasi level yang dipilih pengguna
    elevasi_lantai_dasar: float = -999.0  # m

    # --- Pekerjaan persiapan ---
    jarak_bowplank: float = 1.50  # m, jarak bowplank dari as dinding luar

    # --- Balok ---
    # 1 = bekisting sisi balok dikurangi tebal pelat yang dicor bersamaan (b + 2(h - t)), 0 = b + 2h
    bekisting_balok_monolit: int = 1

    # --- Dinding ---
    jumlah_sisi_plester: int = 2  # plester dan acian dua sisi
    jumlah_sisi_cat: int = 2  # cat dasar dua sisi (Rumus 2.17 - 2.19)
    cat_plafon: int = 1  # Q4: 1 = plafon dicat (gypsum, GRC, kayu lapis), 0 = tidak (spandrel, akustik, lambrisering)
    material_dari_model: int = 1  # Q7: 1 = bahan dinding / lantai dibaca dari nama/material IFC (material_model.py)

    # --- Atap ---
    # Pelat atap dengan kemiringan di bawah batas ini dianggap dak beton datar,
    # di atasnya dianggap atap miring berangka baja ringan + genteng.
    batas_kemiringan_dak: float = 5.0  # derajat

    # --- Pintu ---
    jumlah_engsel_pintu: int = 3  # per daun pintu

    # --- Ukuran material untuk Rumus 2.13, 2.15, 2.42 (informasi kebutuhan buah per m2;
    #     harga memakai koefisien HSPK) ---
    keramik_lantai: tuple = (0.40, 0.40)  # m
    sisa_keramik_lantai: float = 0.05  # +5% patahan & sisa
    keramik_dinding: tuple = (0.20, 0.20)  # m, sama dengan item HSPK 3.10.1.4
    sisa_keramik_dinding: float = 0.10  # +10%
    genteng_efektif: tuple = (0.30, 0.33)  # m, ukuran efektif (setelah overlap)
    sisa_genteng: float = 0.05

    # --- Keramik dinding pada ruang basah (Rumus 2.14) ---
    # kata kunci nama ruang (huruf kecil) -> tinggi pasangan keramik (m)
    tinggi_keramik_dinding: dict = field(
        default_factory=lambda: {
            "kamar mandi": 1.50,
            "km": 1.50,
            "wc": 1.50,
            "toilet": 1.50,
            "bathroom": 1.50,
            "bath": 1.50,
            "dapur": 0.60,
            "pantry": 0.60,
            "kitchen": 0.60,
        }
    )

    def kebutuhan_per_m2(self, ukuran: tuple, sisa: float) -> float:
        """Jumlah buah per m2 = 1 / (p x l) x (1 + sisa)."""
        p, l = ukuran
        return (1.0 / (p * l)) * (1.0 + sisa)


PARAMETER_DEFAULT = ParameterEstimasi()
LANTAI_DASAR_OTOMATIS = -999.0  # nilai bawaan elevasi_lantai_dasar: deteksi otomatis

# Ukuran sloof turunan bila parameter = 0 (otomatis): (lebar, tinggi) m menurut jumlah lantai bangunan.
SLOOF_OTOMATIS = {1: (0.15, 0.20), 2: (0.20, 0.30)}

MENERUS_OTOMATIS, MENERUS_BATU_KALI, MENERUS_BETON = 0, 1, 2
JENIS_MENERUS = {
    MENERUS_OTOMATIS: "Otomatis dari nama",
    MENERUS_BATU_KALI: "Pasangan batu kali",
    MENERUS_BETON: "Beton bertulang",
}


FONDASI_MODEL, FONDASI_FOOTPLATE, FONDASI_CAKAR = 0, 1, 2
JENIS_FONDASI_KOLOM = {
    FONDASI_MODEL: "Sesuai model IFC",
    FONDASI_FOOTPLATE: "Footplate (fondasi telapak)",
    FONDASI_CAKAR: "Cakar ayam (sistem Sedijatmo)",
}
# Footplate turunan bila parameter = 0 (otomatis): (lebar, tebal) m menurut jumlah lantai bangunan.
FOOTPLATE_OTOMATIS = {1: (0.80, 0.25), 2: (1.00, 0.25), 3: (1.20, 0.30)}
# Tulangan cakar ayam: pelat (diameter mm, jarak m, lapis) dua arah; pipa (diameter mm, jarak m) vertikal & cincin.
CAKAR_TULANGAN_PELAT = (10, 0.20, 2)
CAKAR_TULANGAN_PIPA = (8, 0.20)


def ukuran_footplate(p: ParameterEstimasi, jumlah_lantai: int) -> tuple:
    """(lebar, tebal, keterangan) footplate turunan untuk pilihan jenis fondasi footplate."""
    auto_b, auto_t = FOOTPLATE_OTOMATIS[min(max(jumlah_lantai, 1), 3)]
    b = p.footplate_lebar or auto_b
    t = p.footplate_tebal or auto_t
    ket = "parameter proyek" if p.footplate_lebar and p.footplate_tebal else f"otomatis: bangunan {jumlah_lantai} lantai"
    return b, t, ket


def ukuran_sloof(p: ParameterEstimasi, jumlah_lantai: int) -> tuple:
    """(lebar, tinggi, keterangan) sloof turunan."""
    auto_b, auto_h = SLOOF_OTOMATIS[2 if jumlah_lantai >= 2 else 1]
    b = p.sloof_lebar or auto_b
    h = p.sloof_tinggi or auto_h
    if p.sloof_lebar and p.sloof_tinggi:
        ket = "parameter proyek"
    else:
        ket = f"otomatis: bangunan {jumlah_lantai} lantai"
    return b, h, ket
