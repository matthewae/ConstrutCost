"""
Koreksi data workbook HSPK yang diterapkan di atas modul hasil impor otomatis (hspk_bandung_2027.py).

Modul hasil impor dibuat ulang oleh tools/impor_hspk.py dan tidak boleh diedit manual; koreksi disimpan di sini
supaya tidak hilang saat workbook baru diimpor. Generator menulis pemanggilan terapkan_koreksi() di akhir modul.
Data mentah tidak diubah di file sumbernya: koreksi diterapkan saat modul dimuat dan bersifat idempoten.
"""

# Satuan pekerjaan: nok/bubung genteng 3.1.1.5-3.1.1.8 tertulis "m2" padahal uraian analisanya "1 m'"
# (nok diukur per meter panjang, sama dengan nok metal / aspal 3.1.3.13-3.1.3.14).
KOREKSI_SATUAN = {k: "m'" for k in ("3.1.1.5", "3.1.1.6", "3.1.1.7", "3.1.1.8")}

# Satuan komponen: analisa aspal AC-BC / AC-WC (7.3.1, 7.3.2) menulis Semen Portland (PC) dalam "lembar" padahal
# harganya Rp2.125 per kg (sama dengan Semen Portland (PC) per kg di analisa lain), sehingga di daftar harga dasar
# muncul semen kedua bersatuan lembar. Koefisien dan harga tidak berubah.
KOREKSI_SATUAN_KOMPONEN = {("7.3.1", "Semen Portland (PC)"): "kg", ("7.3.2", "Semen Portland (PC)"): "kg"}


def terapkan_koreksi(satuan: dict, ahsp: dict) -> None:
    """Ubah SATUAN dan AHSP modul data HSPK di tempat."""
    satuan.update(KOREKSI_SATUAN)
    for (kode, nama), sat in KOREKSI_SATUAN_KOMPONEN.items():
        if kode in ahsp:
            sheet, uraian, f, komp = ahsp[kode]
            ahsp[kode] = (sheet, uraian, f, [(t, n, sat if n == nama else s, k, h) for t, n, s, k, h in komp])
