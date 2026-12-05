# Perbaikan Temuan Tinjauan Mendalam (sisi aplikasi)

Dokumen "Masukan Mendalam CostStruct" memuat temuan untuk aplikasi dan laporan. Bagian ini mencatat temuan aplikasi
yang sudah diperbaiki. Temuan laporan (penulisan, validasi eksternal, daftar pustaka) dikerjakan terpisah.
Tes: `tests/test_temuan_tinjauan.py`, `tests/test_kf13_biaya.py`, `tests/test_kewajaran_harga.py`.

## Perhitungan (QTO)

| Kode | Masalah | Perbaikan |
|---|---|---|
| B1 | Rabat di bawah pelat struktur lantai dasar dihitung lagi sebagai bidang lantai (keramik, urugan pasir, plafon, pembersihan, cakar ayam ganda) | Rabat hanya dikecualikan bila **denahnya tertutup ≥ 50%** oleh pelat beton struktur selantai tepat di atasnya (`ifc_reader._rabat_di_bawah_pelat`, kolom `elemen_proyek.di_bawah_pelat`). Rabat di samping pelat struktur (mis. rabat ruang dalam di sebelah rabat bertulang carport) tetap bidang lantai, begitu pula rabat di bawah pelat lantai atas (langit-langit). Tanpa geometri: dinilai per lantai |
| B2 | Lantai dasar selalu level terendah | Level bernama fondasi/sloof dan level yang hanya berisi kolom diabaikan; dapat ditetapkan di Parameter Aturan › Lantai dasar; ada peringatan bila ragu |
| B3 | Sumber luas lantai/plafon global untuk seluruh model | Ditentukan per level (penutup lantai > ruang > pelat); level tanpa penutup memakai luas ruang; penutup parsial, ruang atap/void, dan pekerjaan tanah model diperingatkan |
| B4 | Luas dinding Qto bruto tidak dikurangi bukaan | Dikurangi luas pintu/jendela; teks rumus menyebut asal luas dengan jujur |
| B5 | IfcSpace EXTERNAL (IFC2x3) dihitung sebagai ruang dalam | Tidak dihitung keramik/plafon |
| B6 | Ubah Dimensi/Jenis hanya menghitung elemen itu | Elemen lain yang ikut berubah (fondasi turunan, sloof, bowplank) diselaraskan; volume/harga manual dipertahankan |
| B7 | Urungkan setelah "Terapkan harga" memulihkan harga lama; aplikasi bisa dibuka dua kali | Riwayat dikosongkan setelah harga baru diterapkan; aplikasi satu instans |
| Q1 | Berat besi × 1,05 padahal koefisien baja HSPK sudah memuat sisa potong | Berat QTO = berat bersih terpasang; jumlah batang 12 m yang dibeli tetap + 5% |
| Q3 | Galian footplate tanpa ruang kerja | Ruang kerja 0,30 m (footplate/poer) dan 0,15 m (batu kali); opsi kemiringan talud |
| Q4 | Plafon tidak dicat | Pengecatan plafon (HSPK 3.8.20.1) seluas plafon, dapat dimatikan |
| Q7 | Bahan dinding & lantai selalu bawaan proyek walau model menyebutnya | Dibaca dari nama/material IFC (bata merah, bata ringan, batako, conblock; area luar & ruang basah: keramik unpolished). Pilihan pengguna tidak ditimpa; ganti bahan untuk seluruh proyek juga mengganti tebakan model |
| Q8 | Jumlah pipa cakar ayam = luas / s² | Dari grid jarak termasuk tepi |

## Rekap biaya (Permen PUPR 8/2023, PMK 131/2024)

"Biaya tidak langsung" diganti **Biaya Pendukung** dengan dua kelompok: pekerjaan pendukung konstruksi (SMKK
Pasal 22, mobilisasi; dikenai PPN) dan biaya pendukung pemilik (perencanaan, pengawasan, perizinan; di luar
kontrak). Rekap A (langsung) → B (pendukung konstruksi) → C = A + B → D PPN × C → E = C + D → F (pemilik) →
total E + F. Tarif PPN mengikuti status pajak pelaksana: PKP 11% (12% × 11/12), bukan PKP 0%, membangun sendiri
2,4%. Peringatan bila SMKK belum diisi; export mencantumkan "Belum termasuk dalam estimasi ini". Rincian:
`docs/Penulangan-KF13-KF17.md` bagian KF-13.

## K4: pemeriksaan kewajaran harga

`database/kewajaran_harga.py` menandai harga dasar dan analisa yang janggal. Pemeriksaan ini **hanya memberi
peringatan**: data harga tidak pernah diubah otomatis.

1. Rentang acuan per satuan yang sengaja lebar (air, semen, pasir, split, mortar, cat, besi, kawat, paku, bata
   merah, beton ready mix, kayu, upah). Rentang ini hanya menangkap salah satuan/salah ketik.
2. Konsistensi antarharga: BjTS vs BjTP sekelas (> 1,30×), diameter > 12 mm vs < 12 mm (> 1,25×), ready mix mutu
   rendah lebih mahal daripada mutu di atasnya, dan cat dasar lebih mahal daripada cat penutupnya.
3. Analisa: beton K-100 s.d. K-175 ≥ 90% harga K-250, koefisien beton campuran manual di luar rentang SNI 7394,
   dan railing di luar rentang acuan.

Tampilan: pita peringatan + daftar di halaman Harga Satuan (status "▲ Periksa harga", keterangan di panel ubah
harga dan analisa), pita di Hasil Estimasi dengan uji sensitivitas, sheet ASUMSI Excel, dan catatan PDF. Harga
acuan hanya pembanding untuk menghitung selisih bila harga disamakan, bukan harga pengganti.

Pembaruan: harga yang tidak wajar di data HSPK bawaan kini dikoreksi (rekomendasi tinjauan + 10%, + 15% bila HSPK
≥ 2,2× harga pasar, upah tanpa eskalasi) dan baja tulangan dihargai per diameter; lihat `docs/Koreksi-Harga-HSPK.md`.
K4 tetap memeriksa data terkoreksi dan harga yang diubah pengguna.

Temuan pada data HSPK bawaan sebelum koreksi (dipakai analisa aplikasi): air Rp1.854/liter, BjTS < 12 mm (1,46× BjTP), BjTS >
12 mm Rp36.725/kg, bata merah Rp3.885/buah, mortar siap pakai Rp42.800/kg, cat dasar tembok interior
Rp173.715/kg, cat tembok eksterior Rp1.624.000/kg, cat plafon eksterior Rp231.000/kg, pasir beton Rp920/kg, paku
12 cm Rp1.200/kg; analisa lantai kerja/rabat K-100 (104% K-250; koefisien split 1,009 kg/m³) dan beton planter
K-175, serta railing pengaman Rp3.860.770/m'.

## Keamanan dan data

| Kode | Perbaikan |
|---|---|
| G1 | Impor .coststruct menyaring nama kolom, memeriksa tipe nilai, membatasi ukuran isi arsip; galat SQLite/JSON menjadi pesan "berkas rusak" |
| G2 | Teks IFC/isian pengguna berawalan "=" tidak menjadi rumus Excel; rumus di luar daftar fungsi CostStruct disimpan sebagai teks |
| D2 | Koreksi data HSPK dipisah ke `database/koreksi_hspk.py` |
| D4 | Cadangan sebelum migrasi skema, `PRAGMA user_version` (skema 3), database dari versi lebih baru ditolak, indeks kueri |

## Dampak pada model uji Tipe 120

Data HSPK yang sama dan tanpa biaya pendukung (status PPN bawaan 11%).

| Model | Biaya langsung sebelum | Biaya langsung sesudah | Selisih | Total dibulatkan sesudah |
|---|---|---|---|---|
| 1 lantai | Rp 861.954.021 | Rp 885.420.056 | +2,72% | Rp 982.816.000 |
| 2 lantai courtyard | Rp 1.132.671.431 | Rp 1.156.628.687 | +2,12% | Rp 1.283.857.000 |
| 3 lantai modern tropis | Rp 1.335.646.968 | Rp 1.353.732.681 | +1,35% | Rp 1.502.643.000 |

Penyebab utama: dinding "Bata ½ Batu" kini memakai bata merah sesuai nama model (Q7, +Rp11,5–14,4 juta), cat
plafon (Q4, +Rp10,0–13,3 juta), ruang kerja galian dan urugan kembali (Q3, +Rp7,1–8,7 juta), sedangkan besi
turun 4,8% karena tidak lagi dikali 1,05 (Q1, −Rp6,3–14,5 juta). Uji sensitivitas K4: bila harga dasar yang
janggal disamakan dengan batas acuannya, biaya langsung turun ± 5,6% di ketiga model; railing pengaman model 3
lantai menambah ± Rp36,5 juta.
