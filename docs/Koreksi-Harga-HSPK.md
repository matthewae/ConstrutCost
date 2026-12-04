# Koreksi Harga HSPK 2027 dan Harga Baja Tulangan per Diameter

Data harga bawaan aplikasi berasal dari workbook "HSPK Kota Bandung 2027 (update setelah rapat 27 Agustus)".
Tinjauan kewajaran harga (berkas `Tinjauan_Kewajaran_HSPK_Bandung_2027.xlsx`) menemukan harga dasar yang jauh di
atas atau di bawah harga pasar: salah satuan, salah ketik, harga tertinggi yang dipakai padahal sumber lain jauh
lebih rendah, upah di bawah dasar UMK, dan harga nol. Harga tersebut kini diganti di database aplikasi.

## Aturan harga koreksi

| Kelompok | Harga yang dipakai aplikasi |
|---|---|
| Bahan / alat, harga HSPK asal < 2,2× harga pasar | harga rekomendasi (harga pasar) **+ 10%** |
| Bahan / alat, harga HSPK asal ≥ 2,2× harga pasar | harga rekomendasi **+ 15%**, agar selisih dengan HSPK tidak terlalu jauh |
| Upah (OH) | harga rekomendasi **tanpa eskalasi**: rekomendasi upah sudah berdasar UMK 2027 (kenaikan UMK sudah termasuk) |
| Harga nol di HSPK | harga rekomendasi + 10% (upah tanpa eskalasi) |
| Harga "survei ulang" (tanpa rekomendasi) dan lembar "Perlu dicek" | tidak diubah |

Contoh: Pipa Baja dia. 400 mm, HSPK Rp7.833.317/m' = 3,40× rekomendasi Rp2.302.933 → aplikasi
Rp2.302.933 × 1,15 = **Rp2.648.373/m'**. Harga dieskalasi dibulatkan ke rupiah penuh.

Angka eskalasi dapat diubah di `src/database/koreksi_hspk.py` (`ESKALASI`, `ESKALASI_PENCILAN`,
`AMBANG_PENCILAN`, `ESKALASI_UPAH`); naikkan `SEED_VERSI` di `seed_data.py` agar database diperbarui.

## Cara kerja

- `src/database/koreksi_harga_hspk.py`: 734 baris koreksi (lembar Temuan Utama dan Harga Nol yang bahannya ada di data
  aplikasi), berisi (nama, satuan, harga HSPK lama) → harga rekomendasi, dengan nomor baris workbook sebagai jejak.
- `src/database/koreksi_hspk.py` → `terapkan_koreksi(SATUAN, AHSP, HSD)` dipanggil di akhir modul hasil impor
  (`hspk_bandung_2027.py`, ditulis otomatis oleh `tools/impor_hspk.py`). Harga diganti di **daftar harga dasar
  dan di komponen analisa**, sehingga harga satuan pekerjaan ikut terkoreksi. Koreksi hanya berlaku bila harga
  workbook masih sama dengan harga lama yang ditinjau; workbook HSPK yang sudah diperbaiki tidak ikut berubah.
- Halaman Harga Satuan: status sumber daya **HSPK dikoreksi** dan **Harga besi**; catatan pekerjaan menyebut
  bahan yang dikoreksi (harga lama → harga baru). "Kembalikan ke bawaan" memulihkan harga terkoreksi.
- Harga kayu, triplek, dan paku bekisting yang diganti (`bahan_bekisting.py`) memakai harga terkoreksi. Kaso 5/7
  kelas III kini lebih murah daripada kelas II; bawaan tetap kelas II (mutu rangka bekisting) dan dapat diganti
  di Pilihan Material.
- Pemeriksa kewajaran harga (K4) tetap berjalan atas data terkoreksi; temuan yang tersisa dapat ditindaklanjuti
  estimator.

## Baja tulangan per diameter

Sumber: daftar harga besi beton polos & ulir 4 Desember 2026 (Jayasteel daftar harga Desember 2026, Materialku,
Indotrading, Baja Sukses), panjang 12 m. Harga per kg = harga per batang ÷ berat nominal (d² × 0,006165 × 12 m);
harga satu diameter = median merek yang tercantum (`src/database/harga_besi.py`). D12 ulir tidak tercantum →
interpolasi D10–D13. Aturan eskalasi sama dengan bahan lain, dibandingkan dengan harga HSPK yang digantikan di
analisa pembesian: BjTP < 12 mm Rp16.067/kg (< 2,2× → +10%) dan BjTS > 12 mm Rp36.725/kg (≥ 2,2× → +15%).

| Diameter | Merek | Harga pasar/kg | Eskalasi | Harga aplikasi/kg |
|---|---|---|---|---|
| Ø6 polos | 1 | Rp10.289 | +10% | Rp11.318 |
| Ø8 polos | 3 (median) | Rp11.869 | +10% | Rp13.056 |
| Ø10 polos | 2 (median) | Rp11.219 | +10% | Rp12.341 |
| D12 ulir | interpolasi D10–D13 | Rp11.355 | +15% | Rp13.059 |
| D13 ulir | 4 (median) | Rp11.937 | +15% | Rp13.728 |
| D16 ulir | 3 (median) | Rp11.986 | +15% | Rp13.784 |
| D19 ulir | 2 (median) | Rp10.218 | +15% | Rp11.751 |
| D22 ulir | 1 | Rp10.102 | +15% | Rp11.617 |
| D25 ulir | 1 | Rp10.151 | +15% | Rp11.673 |
| D32 ulir | 1 | Rp10.201 | +15% | Rp11.731 |

D19 ke atas hanya bersumber satu–dua harga acuan Jayasteel (merek lain tidak tercantum), sehingga per kg tampak
lebih murah daripada D13/D16; konfirmasi ke pemasok sebelum penawaran.

Harga kelas HSPK mengikuti daftar yang sama (median harga per diameter di kelasnya): BjTP < 12 mm Rp12.341,
BjTP > 12 mm Rp11.029, BjTS < 12 mm Rp12.296, BjTS > 12 mm Rp11.741 per kg. "BjTP", "BjTS", "Tulangan" (sumur
resapan, dianggap BjTP < 12 mm), tie bar D16, dan dowel Ø25 juga disesuaikan.

Penerapan di estimasi:

- Seed membuat sumber daya `Baja Tulangan Polos (BjTP) Ø8`, `Baja Tulangan Sirip (BjTS) D13`, dst., dan pekerjaan
  per diameter untuk setiap grup pembesian rinci (kolom, balok, sloof, pelat lantai, dak, fondasi, cakar ayam),
  mis. `BSI.KOLOM.U13` "Pembesian Kolom Besi Ulir (BjTS) D13". Analisanya sama dengan pekerjaan kelas
  (2.2.1.1.3 / 2.2.1.1.4a / 2.2.1.1.1 / 2.2.1.1.2a); hanya bahan bajanya yang diganti baja diameter itu.
- `estimasi_service._simpan_hasil` memakai `harga_besi.kode_diameter()`: baris tulangan berdiameter masuk ke
  pekerjaan diameternya; diameter tanpa harga sendiri (mis. 14 mm ulir, diameter tidak bulat dari model IFC)
  dan pembesian asumsi rasio tetap memakai pekerjaan kelas.
- RAB menampilkan pembesian per diameter; Kebutuhan Bahan menampilkan baja per diameter dan setara batang 12 m-nya.
- Sheet PERBANDINGAN_FONDASI memakai pekerjaan per diameter yang sama dengan RAB.
- Harga khusus dan catatan baris pembesian tetap terbawa setelah hitung ulang: baris kelas lama dipulihkan ke
  baris per diameter yang uraiannya sama, dan bila diameter tulangan diubah (mis. 6 D13 → 4 D16) harga khusus
  pindah ke baris pembesian sejenis diameter baru di elemen yang sama.

Proyek yang dihitung sebelum pembaruan ini tetap memakai pekerjaan pembesian kelas sampai estimasinya dihitung
ulang; harga dasar terkoreksi berlaku setelah "Terapkan harga ke estimasi" atau hitung ulang.

Tes: `tests/test_harga_koreksi.py`, `tests/test_hspk.py`, `tests/test_penulangan.py`.
