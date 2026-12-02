# Perbaikan Temuan Pengujian Black Box (BAB IV)

Pengujian black box putaran pertama (95 kasus, KF-1 s.d. KF-23) menemukan 4 kasus tidak sesuai dan beberapa
ketidaksempurnaan kecil. Semuanya sudah diperbaiki dan dilindungi `tests/test_temuan_pengujian.py`.

| Temuan | Perbaikan |
|---|---|
| KF-3: tulangan model pada sumuran (IfcFooting CAISSON_FOUNDATION) tidak masuk RAB | `penulangan.dari_model(..., kelompok=FONDASI)`: tulangan model fondasi apa pun menjadi `BSI.FONDASI.P/U` per diameter (× 1,05). Model 3 lantai: 4 baris, 59,263 kg, Rp 2.499.219. |
| KF-11: kolom Total RAB di Daftar Proyek memakai total sebelum pembulatan | `proyek_repository` memakai `hitung_ringkasan(...)["dibulatkan"]`, sama dengan halaman Hasil Estimasi dan dialog Export. |
| KF-14: berkas IFC rusak di tengah (header dan penutup utuh) lolos tanpa peringatan | `ifc_reader._cek_keutuhan`: jumlah instans yang terbaca dibandingkan dengan jumlah `#n=` di berkas, lalu rujukan `#n` yang tidak ada (string diabaikan) diperiksa. Pesan: "Isi file rusak: … mulai sekitar baris …" atau "Isi file tidak lengkap: …". |
| KF-19: dimensi yang dikembalikan ke nilai semula tidak memulihkan tulangan model | Kolom baru `elemen_proyek.dimensi_asli` menyimpan dimensi, sumber, dan `besi_model` saat Ubah Dimensi pertama. Bila dimensi utama (dan dimensi turunan yang diketik) sama dengan nilai asli, elemen dipulihkan persis (`kembali_ke_model`). |
| KNF-1: berkas sintetis 53,4 MB (100 perabot ber-mesh padat) 279 s | Perabot `IfcFurnishingElement` jenis "lain" tidak dihitung geometrinya saat dibaca (`tanpa_geometri`); luas/volume dihitung dengan `ukur_elemen_lain()` bila jenisnya dikoreksi. |
| Urugan kembali footplate memakai lantai kerja turunan walau lantai kerja dimodelkan | `_lantai_kerja_fondasi` mencocokkan lantai kerja model di bawah footplate; `tanah.footplate(..., v_lk_model=...)`. |
| Rumus beton tetap "volume elemen dari model" setelah dimensi diubah | Menjadi "(volume hasil ubah dimensi)". |
| Pencarian katalog "keran" mendahulukan "kerang" | Skor kata utuh > sinonim > substring. |
| Rekapitulasi PDF selalu memuat kolom Bobot | Mengikuti pilihan kolom. |
| Baris berharga khusus tetap berstatus Otomatis di Detail_Elemen | Status "Harga khusus". |
| Semen Portland (PC) tercatat dua satuan (analisa 7.3.1 dan 7.3.2) | Satuan komponen dikoreksi menjadi kg. |
| Kotak harga menerima tanda minus | `_SpinHarga` menolak "-". |

Angka model uji setelah perbaikan (biaya langsung / total RAB dibulatkan):

| Model | Biaya langsung | Total RAB |
|---|---|---|
| Tipe 120 1 lantai | Rp 861.954.021 | Rp 956.768.000 |
| Tipe 120 2 lantai courtyard | Rp 1.132.671.431 | Rp 1.257.265.000 |
| Tipe 120 3 lantai modern tropis | Rp 1.335.646.968 | Rp 1.482.568.000 |
