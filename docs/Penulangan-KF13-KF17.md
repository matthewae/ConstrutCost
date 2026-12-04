# Penulangan Rinci, KF-13 Ringkasan Biaya, dan KF-17 Custom Output

Fitur ini menyusun RAB serinci RAB konsultan. Contohnya *RAP Kontrak SMK N 6 Bandung*: sheet
*Perhitungan Besi* menghitung kebutuhan besi per tipe elemen, lalu RAB per bangunan memecah tiap elemen
menjadi bekisting, tulangan utama, beugel, dan beton.

## Penulangan per tipe elemen (KF-4, Rumus 2.30 – 2.33)

Elemen struktur dikelompokkan menjadi **tipe** berdasarkan penampangnya, seperti daftar tipe pada gambar kerja:

| Kelompok | Kode | Kunci tipe | Contoh |
|---|---|---|---|
| Kolom (struktur utama & praktis) | K1, K2, ... | b × h | Kolom K1 (20/25) |
| Kolom kanopi / carport / teras | C1, ... | b × h | Kolom Sekunder C1 (30/30) |
| Kolom arsitektur (non-struktural) | A1, ... | b × h | Kolom Arsitektur A1 (40/40) |
| Balok | B1, ... | b × h | Balok B1 (15/20) |
| Sloof | S1, ... | b × h | Sloof S1 (20/30) |
| Pelat lantai | P1, ... | tebal | Pelat Lantai P1 (t = 12 cm) |
| Pelat atap (dak) | D1, ... | tebal | Pelat Atap (Dak) D1 (t = 12 cm) |
| Fondasi telapak | F1, ... | tebal | Fondasi Telapak F1 (t = 25 cm) |

Kode diberikan berurutan dari penampang terbesar. Jumlah "— n buah" pada tipe kolom menghitung **kolom fisik**:
kolom dibaca per titik, sehingga pedestal dan kolom semua lantai di satu titik adalah satu buah (`src/kolom.py`). Model IFC arsitektur umumnya tidak memuat `IfcReinforcingBar`,
sehingga konfigurasi tulangan diambil dari tipe. Setiap tipe baru mendapat **konfigurasi bawaan**, yang bisa
diubah di menu **Tipe Penulangan**. Konfigurasi yang sudah diubah tetap dipakai saat *Hitung Ulang dari IFC*.

| Kelompok | Konfigurasi bawaan (asumsi rumah tinggal ≤ 2 lantai) |
|---|---|
| Kolom praktis (sisi ≤ 15 cm) dan kolom arsitektur | 4 Ø10, sengkang Ø6-150 |
| Kolom b·h ≤ 20/20 | 4 D13, sengkang Ø8-150 |
| Kolom b·h ≤ 25/25 (mis. 20/25) | 6 D13, sengkang Ø10-150 |
| Kolom lebih besar | 8 D16, sengkang Ø10-150 |
| Ring balok / latei (b ≤ 15, h ≤ 20) | 4 Ø10, sengkang Ø8-150 |
| Balok h ≤ 30 / ≤ 40 / lebih | 4 D13 Ø8-150 / 6 D13 Ø10-150 / 6 D16 Ø10-150 |
| Sloof b·h ≤ 15/20 / ≤ 20/25 / lebih | 4 D13 Ø8-150 / 6 D13 Ø10-150 / 6 D16 Ø10-150 |
| Pelat & dak t ≤ 15 cm / lebih | Ø10-150 / D13-150 dua arah, 2 lapis |
| Fondasi telapak t ≤ 30 cm / lebih | D13-150 dua arah 1 lapis / D16-150 2 lapis |

Selimut beton mengikuti SNI 2847:2019 Tabel 20.6.1.3.1: kolom, balok, dan sloof 40 mm; pelat 20 mm; fondasi
75 mm. Diameter < 12 mm dianggap baja polos BjTP (Ø), ≥ 12 mm baja ulir BjTS (D).

**Rumus** (`src/rules/penulangan.py`):

```
W_m      = π d² / 4 × 7850 × 10⁻⁶                              kg/m'   (2.30 – 2.31)
Utama    : L_eff = L + 2 × 12d (+ 40d tiap sambungan 12 m)                (2.32)
           kolom per titik (pedestal + kolom tiap lantai): kait 12d hanya di ujung bawah dan atas,
           sambungan antarsegmen / antarlantai = 1 × 40d (dihitung pada segmen atas)
           W = n × L_eff × W_m × 1,05                                      (2.33)
Sengkang : n = L / s + 1 (segmen atas kolom bersegmen: L / s);  p = 2(b − 2c) + 2(h − 2c) + 2 × max(6d, 75 mm)
           W = n × p × W_m × 1,05
Pelat    : persegi  → jumlah batang tiap arah × (bentang − 2c + 2 × 12d) × lapis
           tidak reguler → panjang = 2 × A / s × lapis
           W = panjang × W_m × 1,05
```

Contoh kolom 20/25, tinggi 3,5 m, 6 D13 + Ø10-150:
- Tulangan utama: 6 × (3,5 + 0,312) × 1,042 × 1,05 = 25,0 kg.
- Sengkang: 24 × 0,73 × 0,617 × 1,05 = 11,3 kg.

Elemen dengan tebal < 7 cm (lapisan finishing yang dimodelkan sebagai pelat) atau sisi < 10 cm (gording
kayu/baja) tidak dianggap beton bertulang. Untuk elemen ini, dan elemen tanpa data penampang, sistem
memakai asumsi rasio kg/m³ seperti sebelumnya.

**Harga**: pekerjaan pembesian dipisah per jenis baja agar memakai item HSPK yang tepat:

| Kode | Item HSPK | Harga satuan |
|---|---|---|
| BSI.KOLOM/BALOK/SLOOF.P | 2.2.1.1.3 Penulangan kolom/balok/sloof BjTP < 12 mm | Rp 27.868 /kg |
| BSI.KOLOM/BALOK/SLOOF.U | 2.2.1.1.4a Penulangan kolom/balok/sloof BjTS ≥ 12 mm | Rp 44.288 /kg |
| BSI.PELAT/DAK/FONDASI.P | 2.2.1.1.1 Penulangan slab BjTP < 12 mm | Rp 22.184 /kg |
| BSI.PELAT/DAK/FONDASI.U | 2.2.1.1.2a Penulangan slab BjTS ≥ 12 mm | Rp 42.171 /kg |

**Kebutuhan besi per diameter**: menu *Tipe Penulangan → Kebutuhan Besi per Diameter* menampilkan berat,
panjang total, dan jumlah batang 12 m per Ø/D. Data ini juga tersedia di sheet export *Kebutuhan Besi*.

**Tampilan RAB Rinci** (mode baru di Hasil Estimasi):

```
II. BETON
  1  Balok B1 (18/41) — 6 buah
       –  Beton Balok K-250               0,22 m3
       –  Bekisting Balok                28,58 m2
       –  Tulangan utama 6 D16          309,35 kg
       –  Sengkang Ø10-150              126,88 kg
```

## KF-13 Ringkasan biaya: biaya pendukung, SMKK, dan PPN

Struktur rekap mengikuti Permen PUPR No. 8 Tahun 2023. "Biaya tidak langsung" menurut Pasal 11 adalah biaya umum &
keuntungan, yang sudah ada di dalam setiap harga satuan (10%). Karena itu item yang diisi pengguna sekarang disebut
**Biaya Pendukung** (tombol **Biaya Pendukung & PPN**) dan dibagi dua kelompok:

| Kelompok | Contoh | Perlakuan |
|---|---|---|
| Pekerjaan pendukung konstruksi | Biaya Penerapan SMKK (Pasal 22: pokok pekerjaan tersendiri), mobilisasi & demobilisasi, persiapan lain (direksi keet, air & listrik kerja, papan nama) | Masuk nilai kontrak konstruksi, ikut dikenai PPN |
| Biaya pendukung pemilik | Perencanaan teknis, pengawasan, pengelolaan kegiatan, perizinan (PBG/SLF), administrasi | Di luar kontrak konstruksi, ditambahkan sesudah PPN |

Setiap item berupa **persentase biaya langsung** atau **nilai tetap (Rp)**. Kelompok dapat dipilih; data lama tanpa
kelompok ditebak dari uraiannya (mis. "K3", "SMKK", "mobilisasi" → konstruksi). Bila belum ada item SMKK, kartu
dan dialog menampilkan peringatan dan export mencantumkannya di bagian "Belum termasuk dalam estimasi ini".

```
A. Biaya langsung                         = Σ volume × harga satuan  (BUK 10% sudah di dalam harga satuan)
B. Pekerjaan pendukung konstruksi         = Σ (persen × A, atau nilai Rp), kelompok konstruksi
C. Jumlah harga konstruksi                = A + B
D. PPN                                    = tarif × C
E. Total biaya konstruksi                 = C + D
F. Biaya pendukung pemilik                = Σ (persen × A, atau nilai Rp), kelompok pemilik
   Total biaya proyek                     = E + F, dibulatkan ke bawah per Rp 1.000, beserta terbilang
```

Tarif PPN mengikuti status pajak pelaksana (dipilih di dialog, tersimpan per proyek, ikut berkas .coststruct dan
urungkan):

| Status | Tarif efektif | Dasar |
|---|---|---|
| Pelaksana PKP (bawaan) | 11% | PPN 12% × DPP nilai lain 11/12 (PMK 131/2024) |
| Pelaksana bukan PKP | 0% | tidak memungut PPN |
| Membangun sendiri, luas ≥ 200 m² | 2,4% | PPN kegiatan membangun sendiri 12% × 20% |

Kartu di halaman Hasil Estimasi berisi A, B. Biaya Pendukung, PPN (judul mengikuti tarif), dan Total RAB. Daftar
proyek memakai total yang sama.

## KF-17 Custom Output Formatting

Di dialog **Export RAB**:

| Pilihan | Isi |
|---|---|
| Format | Excel (rumus aktif) / PDF tegak atau mendatar |
| Isi dokumen | Rekapitulasi (REKAP), RAB rinci per tipe elemen, pembesian (Rekap_Besi & BBS), rekap per lantai, rincian per lantai, kebutuhan bahan, detail per elemen (Rekap_Volume & Detail_Elemen) |
| Kolom laporan | No, Kode Analisa, Harga Satuan, Bobot (%), Uraian Rumus (detail). Uraian, Volume, Satuan, dan Jumlah Harga selalu ada |
| Informasi dokumen | Nama pekerjaan, lokasi, pemilik/instansi, tahun anggaran |

Pilihan terakhir diingat sebagai bawaan export berikutnya. Bawaan ini juga bisa diatur di halaman Pengaturan.

### Susunan file Excel (format RAB konsultan, berlaku untuk semua proyek)

```
REKAP ──> RAB ──SUMIFS──> ANALISA ──VLOOKUP──> HARGA
            └── biaya umum & keuntungan, PPN dari ASUMSI
```

| Sheet | Isi | Rumus utama |
|---|---|---|
| REKAP | Per bagian pekerjaan: jumlah, upah, bahan, alat, bobot; B pekerjaan pendukung konstruksi, C = A + B, D PPN, E = C + D, F biaya pendukung pemilik, total E + F, dibulatkan, terbilang, daftar "belum termasuk" | `C = RAB!J{jumlah bagian}`, `D/E/F = SUMPRODUCT(RAB!volume, RAB!HS)×(1+ASUMSI!C5)`, `PPN = C×ASUMSI!C6` |
| RAB | No, Uraian, Kode Analisa (A001…), Volume, Sat., HS Upah, HS Bahan, HS Alat, Harga Satuan, Jumlah, (Bobot), Sumber Volume | `HS Upah = SUMIFS(ANALISA!G, ANALISA!A, kode, ANALISA!H, "Upah")`, `Harga Satuan = (upah+bahan+alat)×(1+ASUMSI!C5)`, `Jumlah = volume × harga satuan` |
| ANALISA | Komponen tiap analisa (kode harga, koefisien biru, harga, jumlah, jenis, acuan HSPK); jumlah upah/bahan/alat, biaya umum & keuntungan, HARGA SATUAN PEKERJAAN | `Harga = VLOOKUP(kode harga, HARGA!A:D, 4, FALSE)`, `Jumlah = koefisien × harga` |
| HARGA | Harga dasar upah (U001…), bahan (B001…), alat (P001…) yang dipakai proyek (input biru) | — |
| VOLUME_TAMBAHAN | Item katalog HSPK yang diisi pengguna (bila ada) | — |
| ASUMSI | Biaya umum & keuntungan 10%, tarif PPN efektif sesuai status pajak (input biru), parameter aturan proyek, asumsi dari model, pilihan material, "belum termasuk", harga yang perlu diperiksa (K4), catatan metode | — |
| PERBANDINGAN_FONDASI | Pekerjaan yang berbeda antar jenis fondasi kolom (sesuai model / footplate / cakar ayam Sedijatmo): volume & jumlah per jenis, biaya langsung, beda, total + PPN (bersama Rekapitulasi; lihat `docs/Fondasi-Pilihan.md`) | `A_jenis = RAB!A − beda(●) + beda(jenis)` |
| Rekap_Volume | Volume tiap item, jumlah elemen, sumber volume | — |
| Rekap_Besi | Berat per kelompok/tipe elemen × diameter, beton, rasio kg/m³, sumber; kebutuhan per diameter + batang 12 m | `SUM`, `ROUNDUP(panjang/12)` |
| BBS | Tulangan per elemen induk: diameter, panjang bersih, berat/m, berat total, sumber (model IFC / tipe penulangan) | `panjang = berat ÷ 1,05 ÷ berat/m` |
| Lampiran | RAB Rinci, Rekap per Lantai, Kebutuhan per Lantai, Rincian Perhitungan Lantai, Lt01…, Kebutuhan Bahan, Kebutuhan per Elemen | — |
| Detail_Elemen | Setiap item dari setiap elemen (lantai, kelas IFC, kode analisa, volume, harga, status, sumber volume, rumus, GlobalId); selalu sheet terakhir | `harga = INDEX/MATCH ke RAB`, baris "Selisih terhadap sheet RAB" = 0 |

Gaya: Arial 9; kepala tabel biru tua (1F3B57) huruf putih; baris bagian biru muda (DCE6F0); harga satuan
pekerjaan kuning muda (FFF2CC); **angka biru = input**, **hijau = rujukan ke sheet lain**, hitam = rumus.
Format angka `#,##0;(#,##0);-` dan volume 3 desimal. Freeze pane C5 (RAB, ANALISA, HARGA), A4 tegak,
lebar menyesuaikan halaman.

- Mengubah harga dasar di HARGA atau koefisien di ANALISA langsung mengubah RAB, REKAP, dan Detail_Elemen.
- Pekerjaan dengan harga khusus pengguna (atau harga yang belum diterapkan ulang) ditulis sebagai nilai biru di
  RAB, bukan rumus analisa.
- Kolom yang tidak dipilih (No, Kode, Harga) disembunyikan, tidak dihapus, sehingga rumus tetap utuh.
- Tanpa REKAP, total B, PPN, total, dan terbilang ditulis di bawah sheet RAB. RAB, ANALISA, HARGA, dan ASUMSI
  selalu disertakan karena menjadi sumber rumus.
- Sheet *RAB Rinci*, *Rekap per Lantai*, dan *Detail_Elemen* memuat baris "Selisih terhadap sheet RAB" yang harus 0.

## Pengujian

| Berkas | Isi |
|---|---|
| `tests/test_penulangan.py` | berat per meter sesuai tabel besi, kolom (utama + sengkang), lewatan > 12 m, pelat persegi/tidak reguler, tipe bawaan, fallback rasio, validasi, tipe per penampang (AC20), ubah tipe → hitung ulang, kebutuhan besi, harga polos/ulir sesuai HSPK |
| `tests/test_kf13_biaya.py` | terbilang, ringkasan A–F/PPN/pembulatan, kelompok konstruksi vs pemilik, status PPN (PKP, bukan PKP, KMS), CRUD + validasi, total proyek termasuk biaya pendukung |
| `tests/test_kf17_export.py` | kolom & sheet sesuai pilihan, rumus REKAP → RAB → ANALISA → HARGA saling terhubung, harga khusus & volume tambahan, RAB rinci & pembesian, rekap biaya pendukung & PPN (Permen PUPR 8/2023), rumus Excel dihitung ulang LibreOffice tanpa galat dengan selisih 0 dan upah + bahan + alat = biaya langsung, ubah harga dasar mengalir ke RAB, PDF tegak/mendatar, pilihan export diingat |
