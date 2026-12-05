# Katalog HSPK, Pilihan Material, dan Rincian Kebutuhan Bahan

Dokumen ini mencatat empat tambahan yang menindaklanjuti masukan dosen pembimbing:
1. bahan setiap pekerjaan bisa dipilih (mis. bata merah atau bata ringan);
2. bahan bisa dipilih per elemen;
3. kebutuhan bahan dirinci sampai ke jumlah bata, semen, pasir, dan seterusnya;
4. seluruh katalog HSPK tersedia untuk pekerjaan yang tidak bisa dihitung dari model IFC.

## 1. Katalog HSPK lengkap

`tools/impor_hspk.py` kini membaca **semua sheet analisa** workbook HSPK Kota Bandung 2027, tidak hanya 16 sheet
bab arsitektur/struktur. Sheet ringkasan, harga dasar, dan daftar khusus rumah sakit (RSKGM, MOT, Radiologi,
kode bab 11 ke atas) tidak diimpor.

| | Sebelum | Sesudah |
|---|---|---|
| Analisa pekerjaan | 590 | **2.802** (bab 1–10) |
| Satuan per analisa | dari uraian | dari daftar induk sheet "HSPK" |
| Judul bab | – | bab 1–10 (Persiapan, Struktur, Arsitektur, Lansekap, M&E, Plambing, Jalan, Drainase, Pipa Luar Gedung, RISHA) |

- Analisa yang sudah dipakai aplikasi tidak berubah sama sekali (diuji).
- Harga dasar (HSD) juga tidak berubah.

Cakupan per sub-bab dibandingkan daftar induk "HSPK": semua sub-bab bab 1–10 lengkap.

Ada 31 analisa yang jumlah koefisien × harga di sheet analisanya **tidak sama** dengan harga F di dokumen
(mis. 3.18.3.1 kloset duduk, beberapa pipa tembaga dan pipa DCI). Ini ketidakkonsistenan di dalam workbook
HSPK itu sendiri. Aplikasi memakai hitungan komponen, dan daftar lengkapnya dicetak oleh `tools/impor_hspk.py`.

### Tambah item dari katalog (Hasil Estimasi → "+ Tambah Pekerjaan")

Pekerjaan yang tidak bisa diturunkan dari model IFC (instalasi listrik, plambing, sanitair, lisplang, pagar,
dan seterusnya) ditambahkan dengan langkah berikut:
1. Cari kode atau kata kunci, lalu saring per bab.
2. Lihat bahan dan tenaga kerja per satuan item itu.
3. Isi volume, lantai, dan catatan, lalu klik **Tambahkan ke RAB**.

Sifat item tambahan:
- Disimpan sebagai baris RAB tanpa elemen (`item_tambahan = 1`) di kategori sesuai sheet-nya, mis. "Sanitair".
- **Tidak terhapus** saat estimasi dihitung ulang, baik dari elemen tersimpan maupun dari file IFC.
- Ikut file proyek, duplikat, undo/redo, dan export.
- Bisa dihapus dari panel Rincian.

Pekerjaan katalog dibuat di database saat pertama dipakai (kode `HSPK-<kode>`), lengkap dengan komponennya,
sehingga perubahan harga dasar di Harga Satuan juga berlaku untuk item tambahan.

Kemudahan di dialog (versi 1.6):
- **Ejaan lain ikut dicari** (`database/katalog.py`, `SINONIM`): *kloset* juga menemukan *closet*, *kran* juga
  *keran*, *saklar* juga *sakelar*, *wastafel / washtafel*, *toren / tangki*, *kusen / kosen*, dan seterusnya.
  Hasil yang memuat ejaan persis seperti yang diketik ditampilkan lebih dulu.
- Panel **Item terpilih**: sebelum memilih, panel berisi petunjuk singkat. Setelah memilih, panel menampilkan
  **harga satuan yang masuk RAB** (koefisien analisa dikali harga dasar saat ini + BUK 10%). Harga di dokumen HSPK
  tampil di tooltip, karena untuk 31 analisa di atas keduanya berbeda.

## 2. Pilihan material per pekerjaan (Hasil Estimasi → "Ganti Bahan")

Dialog menampilkan pekerjaan yang ada di proyek: dinding, lantai, atap, plafon, cat, pintu & jendela. Mutu beton,
fondasi, dan pekerjaan yang belum ada di proyek disimpan di **Pengaturan lanjutan** agar daftar awal tidak
membingungkan. Panduan pemakaian 5 langkah ada di `docs/Panduan-Singkat.md`.

- Tombol **Lompat ke:** (Bekisting, Dinding, Lantai, Atap, ...) di bawah judul langsung menggulir ke kelompok itu.
- Label pekerjaan di semua kelompok selebar sama, jadi combo bahan tersusun lurus.
- Pilihan yang diubah tetapi belum disimpan ditandai: combo bergaris kuning dan titik ● di depan nama pekerjaan.
  Perkiraan selisih biaya langsung tampil di bawah daftar.

Rule engine menghitung **volume** pekerjaan dari model: dinding dalam m², kolom dalam m³. **Bahan** yang dipilih
menentukan analisa HSPK yang dipakai, sehingga harga satuan dan kebutuhan bahannya ikut berubah. Setiap pilihan
adalah varian pekerjaan dengan kode `slot~kunci`; pilihan bawaan memakai kode slot itu sendiri.

| Kelompok | Pekerjaan | Pilihan bawaan | Pilihan lain |
|---|---|---|---|
| Mutu beton | Kolom, balok, pelat, dak, sloof, fondasi, tangga (masing-masing) | **K-250 campuran manual** (f'c 20 MPa, 2.2.1.4.5) | K-250 (f'c 21 MPa) manual; K-250 / K-300 / K-350 molen; K-250 / K-300 / K-350 ready mix |
| Bekisting | Kayu rangka & triplek untuk **semua** pekerjaan bekisting | **Kaso 5/7 kayu kelas II** + **tripleks 9 mm** (termurah di HSPK) | kaso 5/7 kelas III, balok sengon, balok borneo, balok 6/12 kelas II (analisa HSPK) / kelas I; plywood 9 mm, multiplek 9 / 12 / 18 mm, plywood 12 mm (analisa HSPK) |
| Fondasi | Batu kali | 1SP:4PP (2.2.2.1.6) | 1:3, 1:5, 1:6 |
| Dinding | Pasangan dinding | **Bata ringan 60×20×10 cm** (3.6.4.2) | bata ringan 7,5 / 20 cm; bata merah ½ batu 1:4 / 1:6; bata merah 1 batu; batako; conblock HB10 |
| | Plesteran | 1SP:4PP 15 mm (3.7.4) | 1:2, 1:3, 1:5, 1:6, semen instan 10 mm |
| | Keramik dinding ruang basah | 20×20 (3.10.1.4) | 10×20, porselen 20×20, homogeneous tile 30×30 / 60×60 |
| Lantai | Penutup lantai | Keramik 40×40 polished (3.9.8.6) | keramik 30×30 / 30×60 / 20×20, unpolished, homogeneous tile, granit, teraso, vinyl, parket |
| Atap | Rangka | Baja ringan C75 pelana (2.1.1.1) | C75 jurai/limasan, kayu kelas II |
| | Penutup | Genteng beton (3.1.1.4) | palentong, kodok glazur, metal, seng, serat semen, bitumen, UPVC |
| Plafon | Rangka | Hollow 40.40 (3.5.3.1) | kayu 50×100, 60×100 |
| | Penutup | Gypsum 9 mm (3.5.2.1) | GRC, kayu lapis, lambrisering, spandrel, akustik |
| Cat | Interior | Tembok baru (3.8.10.1) | cat berbasis air, kapur |
| | Eksterior | Analisa interior (sementara) | analisa eksterior HSPK 3.8.10.2, cat berbasis air, breathable mineral paint |
| Pintu & jendela | Daun pintu, kusen, kunci, jendela | Panel kayu; kayu II/III 6×15; kunci tanam biasa; kaca aluminium | plywood, kaca aluminium, PVC, engineering wood, besi; kusen aluminium; kunci silinder/antik/KM; nako, kayu |

### Mutu beton dalam K

Nama pekerjaan dan pilihan mutu ditulis dalam **K** (kuat tekan kubus, kg/cm²) yang lazim di lapangan, mis.
*Beton Kolom K-250* dan *K-250, campuran manual*. Analisa HSPK 2027 memakai f'c (silinder, MPa); konversinya
K ≈ f'c ÷ 0,083 dibulatkan ke kelipatan 25 (`database/material.mutu_k`): f'c 7,5 → K-100, f'c 15 → K-175,
f'c 20 → K-250, f'c 25 → K-300, f'c 30 → K-350. f'c 21 MPa juga K-250, jadi labelnya tetap menyebut f'c 21 MPa.
Uraian analisa di sheet ANALISA tetap memakai teks asli HSPK (f'c) agar dapat ditelusuri.

### Bahan bekisting: kayu, triplek, dan paku (`bahan_bekisting.py`)

Analisa bekisting HSPK (2.2.1.3.3 kolom s.d. 2.2.1.3.7 tangga) memakai kayu balok 6/12 kelas II
(Rp 5,56 jt/m³), plywood 12 mm (Rp 265.468/lembar), dan paku 12 cm (pelat: paku 4 inch). Untuk rumah tinggal
dipakai bahan yang lebih murah:

- **Kayu rangka** dan **triplek** dipilih per proyek di kelompok **Bekisting** dialog Ganti Bahan. Bawaannya adalah
  yang termurah di HSPK: kaso 5/7 kayu kelas II (Rp 2.497.500/m³) dan tripleks 9 mm (Rp 150.000/lembar).
  Pilihan berlaku untuk semua pekerjaan bekisting (kolom, balok, pelat, dak, sloof, tangga, cakar ayam, planter).
- **Koefisien HSPK tetap** (m³ kayu, lembar triplek, kg paku per m²). Hanya jenis dan harga bahannya yang diganti.
  Upah dan bahan lain sama.
- **Ukuran paku menurut kegunaannya**, dan paku tidak boleh lebih panjang dari tebal bahan yang disambung
  (tembus). Dari ukuran paku per kg di HSPK (3 cm, 5 cm/2 inch, 7 cm, 10 cm/4 inch, 5 inch) dipilih yang termurah di
  antara batasnya; bila tidak ada, yang terpanjang tanpa tembus.
  - **Sambungan rangka kayu ke kayu** (tiang, gelagar, klem): koefisien paku HSPK 0,4 kg/m² dipakai untuk ini.
    Panjang 1,5 × s.d. 2 × tebal kayu: kaso 5/7 → 7,5–10 cm → **paku 10 cm (4 inch)**; balok 6/12 → 9–12 cm →
    paku 10 cm (12 cm juga tidak tembus, tetapi paku 12 cm di HSPK berharga per buah).
  - **Triplek ke rangka**: 0,03 kg/m², sama dengan "Paku Tripleks" pada analisa HSPK pemasangan kayu lapis
    (3.5.2.3.x). Panjang 3 × tebal triplek s.d. tebal triplek + tebal kayu: plywood 12 mm + balok 6/12 (tebal
    7,2 cm) → 3,6–7,2 cm → **paku 5 cm** (paku 12 cm akan tembus ± 4,8 cm); tripleks 9 mm + kaso 5/7 (5,9 cm) →
    paku 5 cm.
- Bekisting fondasi dan sloof HSPK (2.2.1.3.1/2) memakai papan kayu kelas III sebagai muka bekisting tanpa triplek,
  sehingga papan dan pakunya tidak diganti.
- Varian kayu/triplek selain bawaan disimpan sebagai pekerjaan `BSK.KOLOM~kayu+triplek` (dibuat saat pertama
  dipilih, dari pekerjaan bawaannya) dan tetap dipakai saat estimasi dihitung ulang dari IFC.
- Catatan data HSPK: analisa bekisting kolom/balok/sloof memakai "Paku 12 cm" 0,4 kg/m² dengan harga Rp 1.200,
  padahal daftar harga dasar HSPK mencatat Paku 12 cm Rp 1.200 **per buah**, bukan per kg.

Setiap combo box menampilkan tiga hal:
- harga satuan dari harga yang berlaku di database;
- bahan per satuan, mis. bata ringan 8,75 buah + mortar 3,43 kg per m²;
- total bahan untuk volume proyek.

Di bawah daftar tampil perkiraan perubahan biaya langsung. Menyimpan pilihan **hanya mengganti analisa pada baris
RAB yang sudah ada**:
- volume tetap, termasuk volume yang diedit manual;
- harga satuan khusus dan catatan tetap;
- rule engine tidak perlu dijalankan ulang.

Pilihan disimpan per proyek (`proyek.material`) dan ikut file proyek, duplikat, serta undo/redo.

### Material khusus satu elemen

Ada dua cara:
- tab **Per Elemen** → kolom **BAHAN ▾** di baris elemen itu: langsung tersimpan;
- panel kanan → **Bandingkan & Ganti Bahan...**: dengan tabel perbandingan.

Setelah diganti, subtotal baris, total RAB (kartu di atas), rekap per lantai, dan kebutuhan bahan ikut dihitung
ulang. Pesan menampilkan "Total RAB Rp lama → Rp baru". Perubahan bisa dibatalkan dengan Urungkan. Alur ini diuji
oleh `test_ganti_bahan_di_tabel_per_elemen_mengubah_total_dan_kebutuhan`.

Contoh: semua dinding bata ringan, tetapi "Dinding A" bata merah. Dialog menampilkan **tabel perbandingan semua
pilihan** untuk volume elemen itu, mis. dinding 18,47 m²:

| Pilihan | Biaya elemen | Kebutuhan bahan elemen ini |
|---|---|---|
| Bata ringan 60×20×10 | Rp 6.852.554 | 162 buah bata ringan · 63,3 kg mortar siap pakai |
| Bata merah ½ batu 1:4 | Rp 7.877.396 | 1.328 buah bata merah · 212 kg semen · 0,794 m³ pasir |

Sifat pilihan khusus elemen:
- Disimpan di `elemen_proyek.material` dan menimpa pilihan proyek untuk elemen itu saja.
- Pilihan proyek yang diganti kemudian tidak mengubah elemen yang punya pilihan sendiri.
- Tetap berlaku saat hitung ulang dari elemen, dan saat file IFC dibaca ulang (dicocokkan lewat GlobalId).

## 3. Rincian kebutuhan bahan: keseluruhan, per lantai, per elemen

Kebutuhan dihitung dengan rumus: **volume pekerjaan × koefisien analisa HSPK yang dipakai**. Karena itu
kebutuhan selalu mengikuti pilihan material proyek dan elemen.

| Tingkat | Di aplikasi | Di export Excel |
|---|---|---|
| **Keseluruhan** | Mode **Kebutuhan Bahan**: bahan, tenaga kerja, alat seluruh bangunan; kolom **PENYETARAAN** (sebelumnya SETARA) menerjemahkan kebutuhan ke satuan beli (lihat di bawah). Pilih satu bahan untuk melihat asalnya per pekerjaan dan per lantai | Sheet **Kebutuhan Bahan** (beserta daftar pilihan material proyek & elemen) |
| **Per lantai** | Mode Kebutuhan Bahan dengan filter lantai, atau mode Per Lantai | Sheet **Kebutuhan per Lantai** (tabel silang bahan × lantai) dan satu sheet per lantai |
| **Per elemen** | Tab **Per Elemen**, dikelompokkan per lantai lalu per jenis elemen. Judul kelompok (mis. Lantai 1 · Dinding) menampilkan jumlah elemen, volume, dan kebutuhan bahan kelompok. Baris elemen menampilkan kebutuhan bahan **seluruh elemen** (bata + plester + acian + cat) | Sheet **Kebutuhan per Elemen** dengan susunan sama: lantai → jenis → elemen → pekerjaan → bahan |

### Kolom PENYETARAAN (`setara.py`)

Kebutuhan dalam satuan analisa HSPK diterjemahkan ke **satuan jual** di toko bangunan, mis. granit 40×40 yang
dihitung per buah menjadi jumlah dus berikut isinya.

| Bahan (satuan analisa) | Penyetaraan | Dasar konversi |
|---|---|---|
| Baja tulangan (kg) | ≈ 4 btg D16 @ 12 m; ≈ 5 btg Ø10 + 3 btg Ø8 @ 12 m | dibagi per diameter sebanding berat penulangan baris yang sama (BBS); berat/m = π/4·d²·7.850; diameter di nama (dowel, tie bar, besi angkur) dipakai langsung; tanpa data diameter: asumsi Ø10 / D13 |
| Semen PC (kg) | ≈ n zak @ 50 kg | berat per zak |
| Semen putih, mortar instan (kg) | ≈ n zak @ 40 kg | berat per zak |
| Semen warna / semen nat / grout (kg) | ≈ n kantong @ 1 kg | kemasan nat |
| Pasir, batu split, kerikil, agregat, sirtu (kg) | ≈ m³ (dan truk @ 7 m³ bila ≥ 3 m³) | berat isi lepas: pasir 1.400, split 1.350, sirtu 1.600 kg/m³ |
| Pasir, kerikil, koral, batu belah / kali, tanah (m³) | ≈ n truk @ 7 m³ (< 3 m³: pick-up @ 1,5 m³) | isi kendaraan |
| Beton ready mix (m³) | ≈ n truk mixer @ 7 m³ | isi truk mixer |
| Kayu kaso / balok / papan / reng / list (m³) | ≈ n btg 5/7 @ 4 m | penampang dari nama (5/7 atau 2x3 cm), panjang 4 m; tanpa ukuran: balok 6/12, papan 2/20 (ditandai *asumsi*) |
| **Keramik, granit / homogenous tile, porselen** (buah atau m²) | ≈ n dus @ k buah (luas per dus), mis. 40×40: ≈ 182 dus @ 6 buah (0,96 m²) | isi per dus: 10×20 = 50, 20×20 = 25, 20×25 = 20, 25×25 = 16, 20×40 = 12, 25×40 = 10, 30×30 = 11, 40×40 = 6, 50×50 = 4, 30×60 = 8, 60×60 = 4, 80×80 = 3, 60×120 = 2 buah |
| Ubin PC / teraso / tegel (buah) | ≈ x m² (6,25 buah/m² untuk 40×40) | 1 m² ÷ luas satu ubin; dijual per buah atau per m² |
| Plint (buah) | ≈ x m' (30 cm/buah) | panjang plint = sisi terpanjang |
| Paku berukuran (kg) | ≈ n btg (± k btg/kg) · eceran per kg; ≥ 15 kg: ≈ n dus @ 30 kg | jumlah per kg menurut panjang; paku tripleks / beton tanpa ukuran: asumsi 2,5 / 5 cm |
| Paku per buah (buah) | ≈ x kg (± k btg/kg) · dijual per kg | paku dijual per kg |
| Paku sekrup (kg / buah) | ≈ n dus @ 500 buah (± 400 buah/kg) | isi dus sekrup kayu ± 3 cm |
| Self drilling screw, paku rivet (buah) | ≈ n dus @ 1.000 buah | isi dus |
| Kawat beton (kg) | beli n rol @ 25 kg (terpakai x%) | berat per rol |
| Cat tembok, plamir tembok, cat dasar, primer (kg) | ≈ n pail @ 25 kg + n galon @ 5 kg | kemasan |
| Cat kayu / besi / meni / zincromate, plamir kayu, dempul (kg) | ≈ n kaleng @ 1 kg | kemasan |
| Cat minyak, thinner, pengencer, vernis, pelitur (liter) | ≈ n kaleng @ 1 liter (≥ 20 liter: jeriken @ 20 liter + kaleng) | kemasan |
| Waterproofing (kg) | ≈ n pail @ 20 kg + n galon @ 4 kg | kemasan |
| Additive, curing compound (liter) | ≈ n jeriken @ 20 liter + n galon @ 5 liter | kemasan |
| Minyak bekisting (liter) | beli n jeriken @ 20 liter | isi jeriken |
| Lem kayu (kg) | ≈ n kaleng @ 2,5 kg | kemasan |
| Lem lain: kuning (Aibon), epoxy, vinyl, karpet (kg) | ≈ n kaleng @ 1 kg | kemasan |
| Wiremesh M6 / M8 (kg) | ≈ n lembar @ 2,1 × 5,4 m (± 33,6 / 59,7 kg) | berat lembar dari diameter, jarak 150 mm dua arah |
| Besi siku / hollow a × b × t (kg) | ≈ n btg @ 6 m (± kg/btg) | luas penampang (mm²) × 0,00785 kg/m; siku t(a+b−t), hollow 2t(a+b−2t) |
| Besi strip a × b mm (kg) | ≈ n btg @ 6 m | berat = a·b·7.850 per m |
| Pelat baja tebal t (kg) | ≈ n lembar 4' × 8' (1,22 × 2,44 m) | berat lembar = luas × t × 7,85 |
| Pipa, profil / kusen aluminium, hollow, besi siku, UNP/CNP, baja ringan (m') | ≈ n btg @ 6 m (pipa PVC @ 4 m, conduit @ 3 m, lisplang GRC @ 3 m, bambu @ 6 m) | panjang batang di pasaran |
| Baja ringan, reng, dolken, bambu (batang) | ≈ n btg @ 6 m / panjang di nama | panjang batang |
| Kabel NYA / NYM / NYY / NYFGBY / FRC ≤ 6 mm² (m') | ≈ n rol @ 50 m | panjang rol; penampang > 6 mm²: dipotong per meter |
| Kabel UTP / LAN (m') | ≈ n box @ 305 m | isi box |
| Membran bakar (m') | ≈ n rol @ 1 × 10 m | ukuran rol |
| Wallpaper (m') | ≈ n rol @ 10 m | panjang rol |
| Plywood, blockboard, papan semen, veneer, ACP, HPL (m²) | ≈ n lembar @ 122 × 244 cm | ukuran lembar; gypsum / GRC board 120 × 240 cm atau ukuran di nama |
| Asbes, seng, fiberglass, plafon berukuran (lembar) | ≈ n lembar @ 210 × 105 cm | ukuran dari nama |
| Bata ringan (buah ↔ m³) | ≈ m³ / ≈ n buah | 60 × 20 × tebal cm |
| Minyak bekisting / paku dalam m³ atau liter (satuan HSPK tidak lazim) | ⚠ kemungkinan liter / kg: … | ditandai |
| Air (liter) | ≈ m³ | 1.000 liter = 1 m³ |
| Bahan yang dijual per satuannya (buah, unit, tube, zak, lembar, ikat) | beli n buah (dibulatkan ke atas), mis. genteng beton 978,7 → beli 979 buah | |
| Bahan tanpa kemasan khusus (kg, m², m', liter) | dijual per kg / m² / m' / liter, mis. batu paras, baja profil | |
| Tenaga kerja (OH) | orang-hari | |

Ukuran kemasan dan berat isi adalah angka yang lazim di pasaran dan dapat berbeda per merek / pemasok. Kolom
dibiarkan kosong hanya untuk komponen yang berupa pekerjaan (bekisting, pasangan, urukan, beton aduk di tempat),
untuk peralatan, dan untuk dynabolt yang dicatat HSPK dalam kg padahal dijual per buah. Rumus zak di panel rincian
dan export memakai berat zak bahan itu (50 kg semen PC, 40 kg semen putih / mortar).

### Bahan habis pakai & bahan dipakai berulang (`bahan_berulang.py`)

**Pemakaian berulang sudah diperhitungkan sejak awal.** Semua analisa bekisting HSPK Kota Bandung 2027 yang dipakai
(2.2.1.3.1 s.d. 2.2.1.3.7) berjudul *"(3 kali pakai)"*. Koefisien kayu, triplek / plywood, dan dolken (perancah) di
analisa itu adalah kebutuhan satu set bekisting dibagi 3 pemakaian; paku dan minyak bekisting habis pada setiap
pemakaian. Jadi harga satuan bekisting di RAB dan jumlah kayu / triplek / dolken di Kebutuhan Bahan sudah berupa
jumlah yang dibeli bila bekisting dibongkar lalu dipasang lagi 3 kali (mis. lantai 1 → lantai 2 → lantai 3).

| Komponen analisa bekisting kolom per m² | Koefisien HSPK | Sifat |
|---|---|---|
| Plywood 12 mm (diganti tripleks 9 mm) | 0,127 lembar | dipakai 3× (satu set ± 0,381 lembar/m² dibagi 3) |
| Kayu balok 6/12 (diganti kaso 5/7) | 0,00465 m³ | dipakai 3× |
| Dolken φ 8–10 cm, 4 m | 0,65 batang | dipakai 3× |
| Paku | 0,4 kg | habis pakai |
| Minyak bekisting | 0,2 liter | habis pakai |

Aturan penandaan:
1. Jumlah pemakaian dibaca dari judul analisa HSPK pekerjaan itu, mis. "(3 kali pakai)"; "(10 - 12 kali pakai)"
   dibaca 10.
2. Pada pekerjaan dengan pemakaian ≥ 2, bahan bekisting/perancah (kayu, kaso, balok, papan, triplek, plywood,
   multiplek, dolken, bambu) ditandai **dipakai berulang**. Paku, minyak, formtie / spacer, kawat, dan lem tetap
   **habis pakai**.
3. Komponen "Bekisting" di analisa lain (mis. sumur resapan HSPK 6.2.4.1) mengikuti analisa bekisting HSPK: 3×.
4. Kayu kusen, rangka atap, plafon, lisplang, dan sejenisnya terpasang permanen: habis pakai. Bahan yang dipakai di
   kedua jenis pekerjaan (mis. kaso untuk bekisting dan rangka plafon) dibagi menjadi dua baris.

**Di aplikasi** (tab Kebutuhan Bahan, combo di baris tab):

| Tampilan | Isi |
|---|---|
| Bahan: gabungan (bawaan) | A Bahan / material, B Tenaga kerja, C Peralatan, seperti sebelumnya |
| Bahan: pisah habis pakai & berulang | A.1 Bahan habis pakai, A.2 Bahan dipakai berulang (bekisting & perancah, 3× pakai), Jumlah bahan (A.1 + A.2), B, C |
| Bahan habis pakai saja / Bahan dipakai berulang saja | hanya kelompok itu |

Pilihan tampilan diingat. Memilih bahan berulang menampilkan di panel Rincian: pemakaian (3× sesuai analisa HSPK),
kebutuhan **bila sekali pakai** (jumlah × 3), dan pekerjaan asalnya. Combo ganti kayu & triplek bekisting tetap
tersedia di baris bahan berulang.

**Di export** (isi *Kebutuhan bahan*): sheet **Kebutuhan Bahan** tetap berisi keseluruhan; sheet baru **Bahan Habis
Pakai & Berulang** berisi A.1 dan A.2 dengan kolom *Dipakai* (3× / habis pakai) dan *Bila Sekali Pakai* (rumus
= Kebutuhan × 3), serta Jumlah A.1 + A.2 yang sama dengan jumlah bahan di sheet Kebutuhan Bahan. PDF memuat tabel yang
sama setelah tabel kebutuhan keseluruhan.

Contoh Tipe 120 3 lantai: bahan Rp 814,1 jt = habis pakai Rp 780,1 jt + dipakai berulang Rp 34,0 jt (dolken 450
batang, tripleks 60 lembar, kaso 2,37 m³, papan kelas III). Tanpa pemakaian ulang dibutuhkan 3 kali lipatnya
(mis. tripleks 181 lembar).

Catatan data HSPK: analisa bekisting sloof (2.2.1.3.2) mencatat "Kayu papan kelas III" bersatuan *buah* padahal
harganya per m³; kolom Penyetaraan menandainya "⚠ satuan HSPK buah, kemungkinan m³".

### Pengadaan, kebutuhan per tahap, dan kebutuhan per item pekerjaan

Untuk tiga keperluan lapangan:

| Keperluan | Di aplikasi | Di export Excel |
|---|---|---|
| **Pengadaan / pembelian** | Tab **Pengadaan**: per bahan *Kebutuhan*, *Dibeli (kemasan)* mis. "140 zak @ 50 kg", *Biaya beli*, *Sisa*; pilih bahan → stok dari tahap sebelumnya, kekurangan, jumlah beli, merk | Sheet **Pengadaan Bahan** (seluruh proyek sekaligus: Dibeli, Jumlah Beli, Biaya Kebutuhan, Biaya Beli, Merk) dan **Jadwal Pengadaan** (per tahap & lantai: Stok Awal, Dibeli, Jumlah Beli, Sisa, Biaya Beli) |
| **Pelaksanaan per tahap** | Tab Pengadaan, kelompok *Per tahap & lantai* / *Per tahap*; pilih judul tahap → bahan, tenaga kerja (OH), dan alat tahap itu. Tab Kebutuhan Bahan dengan filter kategori & lantai | Sheet **Kebutuhan per Tahap**: tahap → lantai → bahan / tenaga kerja / alat, jumlah per lantai & tahap |
| **Per item pekerjaan RAB** | Tab RAB: pilih item → panel *Kebutuhan item ini*: semua bahan (dengan setara), setiap jenis tenaga kerja, dan alat beserta jumlah harganya | Sheet **Kebutuhan per Pekerjaan**: tiap item RAB → koefisien, kebutuhan, setara, harga dasar, jumlah; jumlah harga dasar dan jumlah di RAB |

**Tahap** = kategori pekerjaan RAB (Persiapan, Tanah, Fondasi, Beton, Dinding, Lantai, Tangga & Railing, Pintu &
Jendela, Atap, Plafon, Cat, Fasad, Sanitair, Lansekap, ...), yang sudah tersusun menurut urutan pelaksanaan; di dalam
tahap, lantai dari yang terbawah.

**Kemasan beli (angka).** Setiap aturan penyetaraan juga mencatat kemasannya: jumlah kemasan, nama, dan isi dalam satuan
analisa (`setara_rinci`). Jumlah beli = Σ jumlah kemasan × isi, dan biaya beli = jumlah beli × harga dasar.
- Kemasan utuh dibulatkan ke atas. Sisa yang kecil dibeli dengan kemasan kecil: paku 211,4 kg menjadi 7 dus @ 30 kg
  + 1,5 kg eceran; pasir 35,5 m³ menjadi 5 truk @ 7 m³ + 1 pick-up @ 1,5 m³.
- Eceran (paku, paku per buah → kg) dibulatkan per 0,5 kg. Ready mix dipesan per 0,5 m³.
- Bahan tanpa kemasan khusus dibeli sesuai kebutuhan. Satuan HSPK yang ditandai ⚠ juga tidak dibulatkan.
- Jumlah beli tidak pernah kurang dari kebutuhan; ini diuji untuk seluruh bahan katalog HSPK.

**Pembelian bertahap dengan sisa stok berpindah.** Pada jadwal pengadaan, sisa kemasan suatu tahap dipakai tahap
berikutnya; yang dibeli hanya kekurangannya, dalam kemasan utuh. Contoh semen: Beton Lantai 1 membeli 58 zak dan
bersisa 18,5 kg. Beton Lantai 2 butuh 7.000 kg, tersedia 18,5 kg, sehingga membeli 140 zak (setara keseluruhannya
141 zak). Stok baja tulangan dihitung per diameter (sisa D16 tidak dapat menggantikan D13).

Contoh Tipe 120 3 lantai (bahan, harga dasar):

| | Rp |
|---|---|
| Kebutuhan (RAB) | 814,1 jt |
| Beli sekaligus seluruh proyek | 835,1 jt |
| Beli bertahap per tahap & lantai (stok berpindah) | 831,0 jt |

Selisih beli dengan kebutuhan adalah sisa kemasan. Beli bertahap dapat sedikit lebih murah daripada beli sekaligus,
karena tambahan kecil di tahap akhir cukup diangkut pick-up atau dibeli eceran.

Kebutuhan per item pekerjaan cocok dengan RAB: jumlah harga dasar item × (1 + biaya umum & keuntungan) = jumlah item
di RAB (diuji untuk setiap item). Jumlah seluruh tahap = jumlah bahan + tenaga + alat di sheet Kebutuhan Bahan.

### Ganti bahan langsung di Kebutuhan Bahan

Nama bahan yang dapat diganti tampil sebagai combo (▾), mis. *Kaso 5/7 kayu kelas II ▾*, *Tripleks 9 mm ▾*,
*Bata ringan ▾*, keramik, genteng, gypsum, cat. Pilihan di combo memuat harga per satuan.

- **Tanpa saringan**: berlaku untuk seluruh proyek (sama dengan dialog Ganti Bahan).
- **Dengan saringan** (mis. *Kolom › Kolom K1 30x30 Lt.1 A1*, atau semua kolom yang dicentang): hanya elemen yang
  tersaring yang berubah. Kayu & triplek bekisting juga dapat dipilih per elemen (varian `BSK.KOLOM~kayu+triplek`),
  dan tetap berlaku saat estimasi dihitung ulang dari IFC.
- Bahan yang berubah lewat pilihan pekerjaannya (semen, pasir, split, air: mutu beton / campuran) tidak diberi
  combo; ukuran paku bekisting mengikuti kayu & triplek.
- Setiap penggantian masuk riwayat Urungkan/Ulangi dan menampilkan total RAB sebelum → sesudah.

Laporan PDF memuat kebutuhan seluruh proyek dan daftar pilihan material. Opsi export baru: **Kebutuhan bahan
proyek & per elemen**.

## 4. Catatan data HSPK yang perlu diverifikasi estimator

| Data | Temuan | Dampak | Penanganan |
|---|---|---|---|
| Paku 12 cm (bekisting 2.2.1.3.3/4) | Dipakai 0,4 **kg**/m² dengan harga Rp 1.200, padahal daftar harga dasar mencatat Rp 1.200 **per buah** | Harga paku bekisting terlalu rendah | Paku diganti sesuai tebal bekisting (paku 5 cm/2 inch Rp 21.900/kg) |
| Mortar siap pakai (bata ringan 3.6.4.x) | Rp 42.800/**kg**, padahal "Mortar Perekat Bata Ringan" Rp 198.210/zak 40 kg (± Rp 4.955/kg) | Bata ringan 10 cm Rp 370.956/m²; bila mortar ± Rp 4.955/kg menjadi ± Rp 228.000/m² | Catatan pada pilihan bata ringan. Ubah harga di Harga Satuan bila sudah diverifikasi |
| Cat eksterior 3.8.10.2 | Rp 1.624.000/kg (kemungkinan per pail) | ± 6× cat interior | Bawaan sementara memakai analisa interior; pilihan lain tersedia |
| Jendela nako + tralis 3.11.2.2 | Daftar induk "buah", uraian "1 m²" | Satuan tidak pasti | Tidak dijadikan pilihan jendela |
| 31 analisa | Hitungan koefisien ≠ harga F dokumen | Selisih kecil per item | Aplikasi memakai hitungan komponen |

## 5. Dampak pada model uji

Total biaya langsung dengan pilihan bawaan baru (bata ringan) dibanding bata merah:

| Model | Luas dinding | Bata ringan (bawaan) | Bata merah | Selisih dinding |
|---|---|---|---|---|
| AC20-FZK-Haus | 190,5 m² | Rp 789.833.854 | Rp 800.400.648 | −Rp 10,6 jt |
| Duplex_A | 593,8 m² | Rp 1.158.940.169 | Rp 1.191.885.375 | −Rp 32,9 jt |
| SampleStructuralModel | 325,8 m² | Rp 1.305.474.207 | Rp 1.323.550.152 | −Rp 18,1 jt |

Total bata ringan di atas juga sudah memakai analisa HSPK untuk pembersihan lahan, bouwplank, dan urugan
(lihat `docs/Koreksi-Rule-Engine.md`).

Bahan bekisting bawaan (kaso 5/7 + tripleks 9 mm; paku 10 cm untuk sambungan rangka dan paku 5 cm untuk triplek)
dibanding analisa HSPK asli (balok 6/12 kelas II + plywood 12 mm + paku 12 cm @ Rp 1.200), biaya langsung tiga model
Tipe 120:

| Model | Bekisting | Sebelum | Sesudah | Selisih |
|---|---|---|---|---|
| Tipe 120 1 lantai kupu-kupu | 285,6 m² | Rp 867.290.896 | Rp 861.973.674 | −Rp 5,32 jt |
| Tipe 120 2 lantai courtyard | 414,0 m² | Rp 1.140.198.455 | Rp 1.130.816.059 | −Rp 9,38 jt |
| Tipe 120 3 lantai modern tropis | 528,3 m² | Rp 1.345.347.801 | Rp 1.333.162.336 | −Rp 12,19 jt |

Per m² bekisting kolom (sebelum BUK 10%): kayu −Rp 14.220, triplek −Rp 14.664, paku sambungan rangka +Rp 8.400 (harga
paku dikoreksi ke per kg), paku triplek +Rp 657.

## Pengujian

`tests/test_material_katalog.py` (35 tes) menguji:
- keberadaan dan satuan setiap pilihan;
- penggantian material proyek dan elemen tanpa mengubah volume;
- hitung ulang dan baca ulang IFC;
- file proyek dan duplikat;
- dialog Pilihan Material, Material Elemen, dan Katalog;
- mode Kebutuhan Bahan;
- tambah/hapus item katalog;
- isi sheet export.

`tests/test_bekisting_bahan.py` menguji ukuran paku menurut kegunaan (sambungan rangka kaso 5/7 → 10 cm; triplek
12 mm + balok 6/12 → 5 cm; tidak pernah tembus), penggantian kayu/triplek/paku pada analisa (koefisien tetap, fondasi papan tidak
diganti), pilihan kayu & triplek per proyek (varian, hitung ulang IFC, kembali ke bawaan), dialog Ganti Bahan
kelompok Bekisting, label mutu K, kolom PENYETARAAN (baja → batang per diameter penulangan proyek, lem, wiremesh,
paku per dus, dll.), dan ganti bahan langsung dari Kebutuhan Bahan (proyek / elemen tersaring, kayu per elemen,
urungkan, hitung ulang IFC).
