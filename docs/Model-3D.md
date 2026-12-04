# Penampil Model 3D dan Kebutuhan Biaya per Elemen

Tombol **Model 3D** (kanan atas halaman estimasi, atau Ctrl+3 saat halaman Hasil Estimasi terbuka; di halaman lain Ctrl+3 membuka Pengaturan) mengganti tampilan halaman estimasi ke mode 3D,
di jendela yang sama. Klik sebuah elemen, misalnya Kolom K1 A1, dan panel kanan menampilkan berapa biaya untuk
membangunnya. Isinya dimulai dari pekerjaan tanah dan fondasi di bawahnya, lalu kolom itu sendiri, beserta pilihan
bahannya.

## Kembali, urungkan, dan tersimpan otomatis

Bagian atas mode 3D berisi:

| Kontrol | Fungsi |
|---|---|
| **← Kembali ke RAB** (atau Esc) | Kembali ke tabel RAB. Esc pertama membatalkan pilihan elemen, Esc kedua kembali |
| **✓ Tersimpan otomatis** | Setiap perubahan (bahan, volume, harga) langsung tersimpan ke database proyek. Tidak ada tombol simpan terpisah, dan tidak ada perubahan yang hilang saat kembali. Ctrl+S tetap menyimpan salinan file .coststruct |
| **↶ Urungkan / ↷ Ulangi** (Ctrl+Z / Ctrl+Y) | Riwayatnya sama dengan tabel RAB. Perubahan yang dibuat di mode 3D bisa diurungkan dari tabel, dan sebaliknya. Tooltip menyebut langkah yang akan dibatalkan |
| **Export RAB** (Ctrl+E) | Export Excel / PDF langsung dari mode 3D |

**Sinkron dua arah.** Mode 3D dan tabel RAB membaca data yang sama (`hasil_estimasi`), jadi:
- bahan yang diganti di mode 3D langsung tampil di tabel RAB, rekap, kebutuhan bahan, dan **Export RAB**;
- perubahan di luar mode 3D tampil saat masuk mode 3D lagi, misalnya edit volume, harga khusus, ganti bahan proyek,
  parameter aturan / jenis fondasi, atau hitung ulang.

Mode 3D dibangun sekali per halaman proyek. Masuk lagi berikutnya langsung tampil dengan data terbaru. Bila file
IFC proyek diganti, bentuk 3D dibaca ulang.

Kode program:
- `src/model3d.py`: geometri dari IFC;
- `src/biaya_elemen.py`: biaya elemen dan elemen di bawahnya;
- `src/gui/penampil3d.py` + `penampil3d.qml`: jendela 3D (Qt Quick 3D) dan panel biaya.

## Alur pemakaian

1. **Buka.** Klik **Model 3D**. File IFC proyek dibaca sekali di latar, dengan jendela progres (±3–7 detik untuk
   rumah tipe 120). Membuka lagi berikutnya langsung tampil karena bentuk 3D disimpan selama aplikasi terbuka.
   **Kembali ke RAB** untuk kembali ke tabel.
2. **Lihat.**

   | Aksi | Kontrol |
   |---|---|
   | Putar | seret kiri |
   | Geser | seret kanan / tengah |
   | Zoom | roda mouse, atau tombol − / + (pojok kanan atas, tahan untuk terus) |
   | Pandangan cepat | Iso, Atas, Depan, Samping, Pas (pojok kanan atas tampilan) |

   Label kecil di dekat kursor menyebut nama elemen, jenis, lantai, dan biayanya.
3. **Klik elemen.** Elemen terpilih berwarna **kuning**. Bagian yang ikut dihitung (pedestal, fondasi, lantai
   kerja, sloof) berwarna **hijau**. Panel kanan menampilkan:
   - jenis (mis. *Kolom struktur utama*), lantai, nama, dan dimensi;
   - **kebutuhan biaya** total beserta pembagiannya, mis. *Elemen ini Rp 4,28 jt · Pedestal Rp 1,82 jt ·
     Fondasi Rp 1,70 jt · Pekerjaan tanah Rp 117.347*;
   - **pilihan bahan elemen ini** (combo box). Setiap pilihan menampilkan biayanya untuk elemen itu dan selisihnya
     terhadap pilihan sekarang;
   - untuk elemen lain (cladding, kisi, talang, sanitair, perabot, ...): **jenis elemen** (combo box) untuk
     mengoreksi jenis yang dikenali dari nama model, atau memilih *Tidak dihitung* (`docs/Elemen-Lain.md`);
   - daftar pekerjaan dalam dua tampilan: **Urutan pekerjaan** (per tahap: tanah → fondasi → beton → dinding →
     plesteran → cat) dan **Per bagian** (elemen ini, pedestal, fondasi, pekerjaan tanah). Setiap baris berisi
     volume × harga satuan = jumlah; rumus volume muncul di tooltip.
4. **Tindak lanjut.**
   - Ganti bahan di combo box: RAB langsung dihitung ulang, pesan menunjukkan total RAB lama → baru.
   - **Ctrl+Z** mengurungkan perubahan itu; riwayatnya sama dengan riwayat tabel RAB.
   - **Lihat di Tabel RAB** membuka tab Per Elemen dengan pencarian nama elemen itu.
   - **Ganti Bahan…** membuka dialog bahan lengkap, dengan kebutuhan bata, semen, pasir, dan lain-lain.
   - **Fokus** (atau dobel klik) mendekatkan kamera ke elemen.
   - **Esc** membatalkan pilihan.

## Elemen yang ikut dihitung

Biaya diambil dari hasil estimasi yang tersimpan, termasuk volume yang diedit, harga khusus, dan pilihan bahan.
Karena itu angkanya sama dengan tabel RAB dan export Excel.

| Elemen diklik | Yang ikut dihitung (warna hijau) | Dasar |
|---|---|---|
| Kolom | segmen lain di titik kolom yang sama (pedestal, kolom lantai lain), fondasi di bawah kolom (footplate, sumuran, poer), lalu lantai kerja / urugan pasir yang dimodelkan di bawah fondasi | kolom fisik (`kolom.py`) dan relasi fondasi–kolom (`relasi.py`), dibaca saat import |
| Fondasi | fondasi lain di titik kolom yang sama (mis. sumuran + poer), lalu pekerjaan tanah di bawahnya | relasi fondasi–kolom |
| Dinding | sloof di bawah dinding, fondasi menerus (batu kali) di bawah dinding atau di bawah sloof, lalu pekerjaan tanahnya | kotak pembatas 3D: denah bertumpuk ≥ 50 %, puncak elemen bawah antara kaki dinding dan 60 cm di bawahnya |
| Lainnya (balok, pelat, atap, pintu, ...) | elemen itu saja | — |

Fondasi dan pekerjaan tanah yang **diturunkan** aplikasi, misalnya footplate turunan dari pilihan jenis fondasi,
sumuran turunan, atau galian, sudah menjadi baris RAB elemen itu sendiri. Baris itu ikut tampil tanpa elemen
tambahan. Kotak centang *Termasuk pedestal, fondasi & pekerjaan tanah di bawahnya* dapat dimatikan untuk melihat
biaya elemen itu saja.

Semua elemen model masuk RAB, termasuk cladding, kisi, lisplang, nok, talang, waterproofing, lansekap, dan
sanitair (`docs/Elemen-Lain.md`). Elemen yang **sudah termasuk pekerjaan lain** tampil abu-abu muda: batang rangka
atap, penutup atap, dan bagian tangga. Saat diklik, panel menampilkan pekerjaan yang mencakupnya. Contoh: kasau /
kuda-kuda → baris Rangka Atap per m² pada bidang atap di atasnya, dan atap itu diberi warna hijau. Objek kolom ganda
menyebut kolom tempat biayanya sudah dihitung, jadi tidak dihitung dua kali.

## Pilihan tampilan

| Pilihan | Fungsi |
|---|---|
| **Cari elemen** (Ctrl+F) | dua combo box, tanpa mengetik: **Jenis elemen** (Kolom, Balok, Dinding, Fondasi, Pelat lantai, Atap, …, beserta jumlahnya) lalu **Nama elemen** jenis itu, dikelompokkan per lantai, mis. *Kolom K1 30x30 A1*. Memilih nama menyorot dan memfokuskan elemen. Elemen yang diklik di 3D ikut tampil di kedua combo. Nama kembar di satu lantai diberi nomor #1, #2, … menurut letaknya di denah |
| **Lantai: s.d. …** | sembunyikan lantai di atasnya, mis. *s.d. 00 Fondasi* menampilkan denah fondasi dan sloof saja |
| **Tampilan lengkap / Arsitektur tembus pandang / Struktur saja / Besi beton** | Tembus pandang: dinding, atap, pintu, dan jendela dibuat transparan, dan klik menembus ke kolom/balok di baliknya. Struktur saja: hanya kolom, balok, pelat, fondasi, tangga, dan pekerjaan tanah. Besi beton: beton dibuat tembus pandang sehingga besi beton yang dimodelkan (IfcReinforcingBar) di dalamnya terlihat; lihat bagian di bawah |
| **Warna jenis / Warna biaya** (pojok kiri atas tampilan) | Warna biaya: biru = elemen murah, merah = elemen mahal (peringkat persentil); legenda menampilkan biaya terendah, median, dan tertinggi |
| **Opsi tampilan** (pojok kiri atas) | menu centang: **dimensi / ukuran (meter)**, **elemen tak dihitung** (abu-abu), **garis tepi elemen**, **grid lantai 1 m**, **bayangan di sudut** (oklusi ambien), dan **petunjuk navigasi**. Pilihan diingat untuk sesi berikutnya |
| **Legenda** (pojok kiri bawah) | klik judulnya untuk melipat / membuka; keadaannya diingat |

Tata letak tampilan (versi 1.6):

- Satu baris alat di atas tampilan: cari elemen (Jenis → Nama) di kiri, **Lantai** dan **mode tampilan** di kanan.
- Tombol lain mengambang di atas tampilan 3D (panel tembus pandang): warna & opsi di kiri atas, arah pandang &
  zoom di kanan atas, legenda di kiri bawah, petunjuk mouse di kanan bawah. Di layar sempit, panel kiri atas turun
  ke bawah panel kanan atas agar tidak bertumpuk, dan petunjuk disembunyikan bila tertutup legenda.
- Latar bergradasi (terang di atas, gelap di bawah), grid lantai di muka tanah ±0,00 yang memudar ke tepi (garis
  tebal tiap 5 m), garis tepi gelap tipis di setiap elemen, dan oklusi ambien di sudut pertemuan elemen. Model
  tampak lebih berdimensi dan bentuk elemen terbaca seperti gambar kerja.
- Elemen terpilih berwarna kuning logo CostStruct (`#EEAC16`), garis tepinya cokelat tua.

## Dimensi (ukuran dalam meter)

Saat Model 3D dibuka, garis ukur bangunan langsung tampil, seperti garis ukur pada gambar kerja. Subjudul juga
menyebut ringkasannya, mis. *Ukuran 9,60 × 12,00 m (as kolom), tinggi 12,03 m*.

| Garis ukur | Isi |
|---|---|
| **Panjang dan lebar** (di muka tanah, sisi bangunan yang menghadap kamera) | rantai jarak antar-as kolom, mis. 3,00 / 2,70 / 2,40 m, dan ukuran total as ke as di luarnya (9,60 m). Kolom struktur ≥ 18 cm saja yang menjadi as; kolom praktis dan kolom kanopi/carport yang termasuk pekerjaan lain tidak. Model tanpa kolom memakai batas luar model |
| **Tinggi** (di sudut bangunan yang paling kiri di layar) | tinggi tiap lantai (3,50 / 3,50 / 3,30 m sampai puncak atap), tinggi total dari ±0,00 ke puncak (12,03 m), kedalaman elemen terbawah di bawah muka tanah (fondasi), dan tanda elevasi ±0,00, +3,50, +7,00, … di setiap simpul |
| **Elemen terpilih** (kuning) | **P × L × T** kotak terkecil yang membungkus elemen, mis. dinding *P × L × T = 2,70 × 0,15 × 3,17 m*, beserta garis ukur panjang, lebar, dan tinggi di elemen itu. Dinding atau balok miring diukur sepanjang sumbunya, bukan sumbu X/Z |

- Garis ukur ikut berpindah ke sisi yang menghadap kamera saat model diputar.
- Rantai yang hampir searah arah pandang disembunyikan bersama garis bantunya, mis. rantai sisi samping pada
  pandangan Depan dan rantai tinggi pada pandangan Atas.
- Angka yang bertabrakan dengan angka lain tidak digambar. Urutan prioritasnya: P × L × T elemen terpilih, ukuran
  total, jarak antar-as, lalu elevasi. Angka segmen yang lebih panjang dari garisnya di layar juga tidak digambar;
  angka itu muncul saat diperbesar.
- Garis ukur dapat disembunyikan lewat **Opsi tampilan → Dimensi / ukuran (meter)**; pilihan diingat.
- Garis ukur hanya untuk orientasi. Angkanya diambil dari geometri model 3D, jadi volume dan biaya tetap
  dihitung dari dimensi elemen di hasil estimasi.

## Mode besi beton (pembesian)

Pilih **Besi beton (pembesian)** di combo tampilan:
- kolom, balok, pelat, fondasi, dan tangga menjadi tembus pandang, elemen lain disembunyikan, dan besi beton yang
  dimodelkan terlihat di dalamnya (oranye);
- besi dikelompokkan per elemen induk (relasi agregasi IFC atau properti `HostGlobalId`). Klik besi sebuah kolom →
  besi kolom itu kuning, panel menampilkan rincian biaya kolom (baris pembesian per diameter), dan besi pedestal /
  footplate di bawahnya hijau;
- sorot kursor pada besi menampilkan jumlah batang dan biaya pembesian elemen itu;
- saringan **s.d. lantai** juga berlaku, mis. *s.d. 01 Lantai 1* untuk melihat besi kolom, sloof, dan fondasi
  lantai 1.

Besi dibaca sekali saat mode ini pertama dipilih (±6 detik untuk 5.740 batang model 3 lantai, dengan jendela
progres). Penampang besi digambar sebagai tabung segi-6 langsung dari sumbu segmen dan diameter nominalnya, sekitar
300 ribu segitiga untuk 5.740 batang (bentuk asli 711 ribu segitiga, ±20 detik). Besi berbentuk lain (mis.
IfcSweptDiskSolid lengkung dari Revit) dibaca dengan pembaca geometri IfcOpenShell.

Model yang tidak memuat besi beton menampilkan pesan bahwa pembesiannya dihitung dari Tipe Penulangan, lalu
tampilan kembali ke pilihan sebelumnya.

## Catatan teknis

- **Geometri.** Geometri dibaca dengan `ifcopenshell.geom.iterator` dalam koordinat dunia, paralel di semua inti
  CPU. Setiap elemen menjadi segitiga dengan normal per bidang, lalu diubah ke sumbu Y-atas Qt Quick 3D:
  (x, y, z)<sub>IFC</sub> → (x, z, −y). Tulangan, lubang, dan ruang tidak ditampilkan.
- **Kinerja.** Rumah 1 lantai: 360 elemen / 11.456 segitiga, 6,4 detik. Rumah 3 lantai: 571 elemen /
  19.588 segitiga, 2,8 detik.
- **Garis tepi** (`model3d.garis_tepi`). Sisi segitiga digambar bila hanya dimiliki satu segitiga (tepi terbuka)
  atau bila dua bidang yang bertemu di sisi itu membentuk sudut > 28°, sehingga diagonal hasil pemecahan bidang
  datar tidak ikut tergambar. Garis diangkat 8 mm ke luar bidang agar tidak berkedip (z-fighting). Rumah 3 lantai:
  16.671 garis, dihitung 0,14 detik. Garis digambar sebagai `Model` anak dari setiap elemen, jadi ikut tersembunyi,
  tembus pandang, atau tersorot bersama elemennya.
- **Grid lantai** (`GeometriGrid`). Garis 1 m di bidang muka tanah: elevasi lantai yang paling dekat ke ±0,00
  (`Model3D.tinggi_tanah`, mis. *01 LANTAI 1*, bukan *00 FONDASI*). Garis dibuat sendiri (tanpa modul
  QtQuick3D.Helpers), jadi ukuran build .exe tidak bertambah.
- **Dimensi** (`dimensi3d.py`, modul tanpa Qt). Data garis ukur dihitung sekali per model untuk keempat sisi
  pandang ((±X, ±Z) kamera). Data itu dikirim ke QML lewat `Backend.gambarDimensi`, lalu digambar di `Canvas` 2D di
  atas `View3D`. Proyeksi titik 3D ke layar dihitung sendiri di JavaScript dari posisi kamera (poros, putaran, jarak,
  FOV vertikal), tanpa `mapFrom3DScene`, sehingga garis tetap tepat selama kamera bergerak. As kolom: titik tengah
  denah IfcColumn yang berselisih < 15 cm digabung. Ukuran elemen: kotak terkecil di denah (convex hull + rotating
  calipers; arah sejajar sumbu didahulukan bila luasnya sama).
- **Grafis.** Penampil memakai Direct3D 11 di Windows; OpenGL / Vulkan / Metal di sistem lain. Bila driver grafis
  tidak menyediakannya, jendela menampilkan pesan dan panel biaya tetap dapat dipakai lewat combo pencarian elemen.
- **File IFC.** Penampil membutuhkan file IFC asli proyek. Bila file dipindahkan, aplikasi memberi pesan.
- **Penerjemah tombol Qt.** Penerjemah teks bawaan Qt (`TerjemahanQt` di `gui/galat.py`) ditulis di Python.
  - Masalahnya: QML dimuat secara sinkron. Selama itu thread utama memegang GIL sambil menunggu thread pemuat QML,
    dan thread pemuat QML juga memanggil penerjemah, yang butuh GIL. Keduanya saling menunggu dan aplikasi macet.
  - Solusinya: penerjemah dilepas sementara selama `setSource`, lalu dipasang kembali (`tanpa_terjemahan_python`).
  - Tes 3D dan uji mandiri memasang penerjemah ini seperti aplikasi sungguhan, sehingga masalah ini akan
    tertangkap bila muncul lagi.
- **Build .exe.**
  - `CostStruct.spec` membawa modul QML QtQml, QtQuick, dan QtQuick3D saja, beserta pustaka Qt yang dibutuhkannya.
  - Modul QML lain yang ikut terbawa oleh hook PyInstaller dibuang, mis. WebEngine (±200 MB), Controls, Charts,
    dan Multimedia.
  - Uji mandiri `--uji-mandiri` punya tahap ke-7, **Model 3D (Qt Quick 3D)**. Tahap ini membuka penampil, memilih
    elemen, dan memeriksa bahwa model benar-benar tergambar.

## Pengujian

`tests/test_penampil3d.py` (26 tes) memakai model IFC buatan. Isinya: kolom = pedestal + kolom di atas footplate
dan lantai kerja, dinding di atas sloof, dan perabot. Yang diuji:

- **Geometri:** lantai, koordinat dunia vs koordinat tampilan, dan penghapusan segitiga tanpa luas.
- **Tampilan (1.6):** garis tepi kubus = 12 rusuk tanpa diagonal, muka tanah = lantai dekat ±0,00, grid lantai
  di muka tanah, opsi tampilan dan lipatan legenda diingat, tombol zoom.
- **Elemen yang ikut dihitung:**
  - kolom → pedestal, footplate, lantai kerja (urut);
  - fondasi → lantai kerja;
  - dinding → sloof.
- **Konsistensi biaya:** total = jumlah biaya elemen-elemennya = hasil estimasi.
- **Panel:** urutan pekerjaan vs per bagian, combo bahan, kondisi kosong, dan elemen tak dihitung.
- **Jendela 3D:**
  - warna pilih dan terkait;
  - saringan lantai, struktur saja, dan tembus pandang (klik menembus); saringan lantai juga berlaku untuk rangka
    atap di mode Struktur saja;
  - pencarian lewat combo Jenis elemen → Nama elemen (judul lantai, nama kembar bernomor, sinkron dengan klik 3D)
    dan ganti bahan;
  - koreksi jenis elemen lain dari panel 3D dan dari dialog Koreksi Jenis Elemen Lain, keduanya dapat diurungkan.
- **Mode 3D di halaman estimasi:**
  - Kembali ke RAB, Esc dua tahap, tombol Urungkan / Ulangi, dan Lihat di Tabel RAB;
  - **sinkron dua arah**: ganti bahan di 3D → tabel RAB dan file Excel hasil Export memuat bahan baru; edit volume di
    tabel → panel 3D memuat volume baru.
- **File hilang / grafis tidak tersedia:** pesan file IFC tidak ditemukan; bila API grafis 3D tidak tersedia, pesan
  tampil dan panel biaya tetap dapat dipakai lewat combo pencarian.
- **Dimensi:** garis ukur tampil saat dibuka, P × L × T berganti mengikuti elemen terpilih dan hilang saat pilihan
  dibatalkan, opsi Dimensi diingat. `tests/test_dimensi3d.py` (7 tes) menguji modul dimensi dengan model buatan:
  rantai as kolom dan totalnya per sisi kamera (kolom praktis/kanopi diabaikan), garis bantu tegak lurus garis
  ukurnya, rantai tinggi per lantai dengan kedalaman fondasi dan tanda elevasi, model tanpa kolom (batas luar), dan
  P × L × T dinding miring 30° serta pelat.
- **Besi beton:** tabung segi-6, besi dikelompokkan per elemen induk, mode besi (beton tembus pandang, klik besi →
  pembesian elemen induk), dan model tanpa besi (pesan, tampilan kembali).
