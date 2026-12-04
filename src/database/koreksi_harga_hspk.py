"""
Koreksi harga dasar HSPK Kota Bandung 2027 hasil tinjauan kewajaran harga (berkas
"Tinjauan_Kewajaran_HSPK_Bandung_2027.xlsx", lembar Temuan Utama dan Harga Nol).

Isi: (nama, satuan, harga HSPK lama) -> (harga rekomendasi = harga pasar belum dieskalasi, satuan baru atau None,
eskalasi khusus atau None, keterangan). Eskalasi diterapkan di koreksi_hspk.py. Koreksi hanya berlaku bila harga
di workbook masih sama dengan harga lama, sehingga workbook HSPK yang sudah diperbaiki tidak ikut berubah.
Baja tulangan tidak ada di sini: harganya mengikuti daftar harga besi beton (harga_besi.py).

Dibuat dari data tinjauan; jangan diedit satu per satu tanpa memperbarui berkas tinjauannya.
"""

KOREKSI_HARGA = {
    ('1 set handle+kunci', 'buah', 388500.0):
        (133900.0, None, None, 'baris 1969 · Pencilan sumber 2–3×'),
    ('1 set kunci pintu (kw 2)', 'buah', 447330.0):
        (125000.0, None, None, 'baris 1968 · Pencilan sumber ≥3×'),
    ('15x500 mm Aluminium Air Rod', 'Unit', 504107.0):
        (177600.0, None, None, 'baris 2927 · Pencilan sumber 2–3×'),
    ('15x500 mm Copper Air Rod', 'Unit', 1625843.0):
        (771450.0, None, None, 'baris 2928 · Pencilan sumber 2–3×'),
    ('5/8" Rod Coupling', 'unit', 214000.0):
        (40375.0, None, None, 'baris 2919 · Pencilan sumber ≥3×'),
    ('AC Multi-Channel Energy Meter Inc.CT', 'unit', 34623444.0):
        (6035524.0, None, None, 'baris 3805 · Pencilan sumber ≥3×'),
    ('Air', 'liter', 1854.0):
        (90.0, None, None, 'baris 2938 · Tidak wajar terhadap harga pasar'),
    ('Air (m3)', 'm3', 200000.0):
        (90000.0, None, None, 'baris 2940 · Pencilan sumber 2–3×'),
    ('Air Bersih', 'liter', 1854.75):
        (90.0, None, None, 'baris 3363 · Tidak wajar terhadap harga pasar'),
    ('Alarm Printer', 'unit', 3740200.0):
        (1249900.0, None, None, 'baris 2673 · Pencilan sumber 2–3×'),
    ('Alat las listrik 150 A', 'jam', 37500.0):
        (15981.0, None, None, 'baris 3455 · Pencilan sumber 2–3×'),
    ('Alat Penyambung Beton dia. 30 cm', 'buah', 281875.0):
        (125000.0, None, None, 'baris 3517 · Pencilan sumber 2–3×'),
    ('Alat tulis', 'paket', 400000.0):
        (179900.0, None, None, 'baris 2943 · Pencilan sumber 2–3×'),
    ('Amplas', 'lembar', 15246.0):
        (2678.0, None, None, 'baris 2946 · Pencilan sumber ≥3×'),
    ('Announciator', 'unit', 7670700.0):
        (3825000.0, None, None, 'baris 2675 · Pencilan sumber 2–3×'),
    ('Antena UHF', 'Unit', 3885000.0):
        (357250.0, None, None, 'baris 2783 · Pencilan sumber ≥3×'),
    ('Antena VHF', 'Unit', 4440000.0):
        (1200000.0, None, None, 'baris 2784 · Pencilan sumber ≥3×'),
    ('Anti -Fungal Coating', 'Kg', 255294.45):
        (73000.0, None, None, 'baris 4060 · Pencilan sumber ≥3×'),
    ('Anyaman Bambu', 'lembar', 230000.0):
        (51504.0, None, None, 'baris 357 · Sumber saling bertentangan'),
    ('Asbes gelombang kecil 4 mm, 270x105 cm', 'lembar', 321900.0):
        (98800.0, None, None, 'baris 1569 · Pencilan sumber ≥3×'),
    ('Aspal', 'kg', 31270.0):
        (19300.0, None, None, 'baris 2970 · Bahan utama 1,3–2×'),
    ('Asphalt sprayer 850 ℓ', 'jam', 180000.0):
        (78300.0, None, None, 'baris 3380 · Pencilan sumber 2–3×'),
    ('Atap metal berpasir', 'm2', 210000.0):
        (80000.0, None, None, 'baris 1571 · Pencilan sumber 2–3×'),
    ('Atap metal lembaran', 'm2', 394240.0):
        (156900.0, None, None, 'baris 1572 · Pencilan sumber 2–3×'),
    ('Atap metal menerus', 'm2', 394240.0):
        (132200.0, None, None, 'baris 1573 · Pencilan sumber 2–3×'),
    ('Atap Rumbia / Atap Saung 150cmx50cm', 'buah', 15500.0):
        (7500.0, None, None, 'baris 1574 · Pencilan sumber 2–3×'),
    ('Automatic Air Vent ; DN 3“ (80 mm) + Material Bantu', 'unit', 4093680.0):
        (1786900.0, None, None, 'baris 1154 · Pencilan sumber 2–3×'),
    ('Automatic Air Vent ; DN 6“ (150 mm) + Material Bantu', 'unit', 6718275.0):
        (3279100.0, None, None, 'baris 1156 · Pencilan sumber 2–3×'),
    ('Automatic Air Vent dia. 50 mm', 'unit', 2670200.0):
        (1284000.0, None, None, 'baris 521 · Pencilan sumber 2–3×'),
    ('Bak Cuci Piring', 'unit', 935700.0):
        (350000.0, None, None, 'baris 1944 · Pencilan sumber 2–3×'),
    ('Bak fiberglass 70x70x66 cm', 'buah', 1127000.0):
        (438700.0, None, None, 'baris 2042 · Pencilan sumber 2–3×'),
    ('Ball valve ; DN 1-1/2“ (40 mm) + Material Bantu', 'unit', 1165500.0):
        (272900.0, None, None, 'baris 966 · Sumber saling bertentangan'),
    ('Ball valve ; DN 1-1/4“ (32 mm) + Material Bantu', 'unit', 656787.0):
        (203300.0, None, None, 'baris 965 · Pencilan sumber ≥3×'),
    ('Ball valve ; DN 1“ (25 mm) + Material Bantu', 'unit', 494838.0):
        (133200.0, None, None, 'baris 964 · Pencilan sumber ≥3×'),
    ('Ball valve ; DN 3/4“ (20 mm) + Material Bantu', 'unit', 562548.0):
        (61700.0, None, None, 'baris 963 · Pencilan sumber ≥3×'),
    ('Ball valve ; DN 3“ (80 mm) + Material Bantu', 'unit', 1337500.0):
        (199000.0, None, None, 'baris 969 · Pencilan sumber ≥3×'),
    ('Ball valve ; DN 4“ (100 mm) + Material Bantu', 'unit', 2107900.0):
        (555000.0, None, None, 'baris 970 · Pencilan sumber ≥3×'),
    ('Bata Ekspose Tempel warna natural 8x24x2 cm', "m'", 175000.0):
        (120000.0, None, None, 'baris 1666 · Bahan utama 1,3–2×'),
    ('Bata merah', 'buah', 3885.0):
        (1087.0, None, None, 'baris 285 · Pencilan sumber ≥3×'),
    ('Bata merah 5 x 11 x 22 cm (per m3)', 'm3', 1942500.0):
        (665225.0, None, None, 'baris 286 · Pencilan sumber 2–3×'),
    ('Bata ringan t=10 cm', 'm3', 1283129.0):
        (939900.0, None, None, 'baris 288 · Bahan utama 1,3–2×'),
    ('Bata ringan tebal 10 cm', 'buah', 15398.16):
        (11435.0, None, None, 'baris 289 · Bahan utama 1,3–2×'),
    ('Batang Tembaga Pembumian Dia.3/4” (kedalaman min. 12 m)', 'batang', 2720000.0):
        (1447656.0, None, None, 'baris 2912 · Bahan utama 1,3–2×'),
    ('Batang Tembaga Pembumian Dia.5/8” (kedalaman min. 12 m)', 'batang', 5560000.0):
        (856000.0, None, None, 'baris 2906 · Tidak konsisten antarharga'),
    ('Batu', 'm3', 499500.0):
        (160617.0, None, None, 'baris 303 · Pencilan sumber ≥3×'),
    ('Batu belah (quarry)', 'm3', 321291.67):
        (180039.0, None, None, 'baris 298 · Bahan utama 1,3–2×'),
    ('Batu kali (quarry - base camp)', 'm3', 364000.0):
        (277500.0, None, None, 'baris 300 · Bahan utama 1,3–2×'),
    ('Batu kali (quarry)', 'm3', 276640.0):
        (180039.0, None, None, 'baris 301 · Bahan utama 1,3–2×'),
    ('Batu Nisan Marmer Putih 20x30 cm', 'Bh', 265000.0):
        (100000.0, None, None, 'baris 4051 · Pencilan sumber 2–3×'),
    ('Batu paras', 'm2', 735000.0):
        (215760.0, None, None, 'baris 1671 · Pencilan sumber ≥3×'),
    ('Batu pecah', 'kg', 499500.0):
        (253.0, None, None, 'baris 305 · Satuan/konversi keliru'),
    ('Batu split 1/2', 'm3', 566666.0):
        (432900.0, None, None, 'baris 311 · Bahan utama 1,3–2×'),
    ('Batu split 2/3', 'm3', 488400.0):
        (264285.0, None, None, 'baris 312 · Bahan utama 1,3–2×'),
    ('Batu tempel hitam', 'm2', 321983.0):
        (121975.0, None, None, 'baris 1673 · Pencilan sumber 2–3×'),
    ('Baut dan Mur f12, L=6"', 'buah', 7500.0):
        (3480.0, None, None, 'baris 2229 · Pencilan sumber 2–3×'),
    ('Bedhead Unit, Aluminium, L=1200 mm', 'buah', 3086000.0):
        (1340000.0, None, None, 'baris 3850 · Pencilan sumber 2–3×'),
    ('Bekisting', 'm2', 3052500.0):
        (69700.0, None, None, 'baris 2154 · Satuan/konversi keliru'),
    ('Bend 45° Ø 2" (50 mm)', 'Bh', 187600.0):
        (67027.0, None, None, 'baris 1244 · Pencilan sumber 2–3×'),
    ('Bend 90° Ø 3" (80 mm)', 'Bh', 719900.0):
        (277500.0, None, None, 'baris 1238 · Pencilan sumber 2–3×'),
    ('Bend 90° Ø 4" (100 mm)', 'Bh', 1299900.0):
        (375100.0, None, None, 'baris 1237 · Pencilan sumber ≥3×'),
    ('Bend 90° Ø 6" (150 mm)', 'Bh', 3548000.0):
        (537610.0, None, None, 'baris 1236 · Pencilan sumber ≥3×'),
    ('Bend Flange 45° Ø 10" (250 mm)', 'Bh', 6062000.0):
        (2497000.0, None, None, 'baris 1296 · Pencilan sumber 2–3×'),
    ('Bend PVC 45° Ø 2" (50 mm)', 'Bh', 164280.0):
        (23650.0, None, None, 'baris 1256 · Pencilan sumber ≥3×'),
    ('Bend PVC 45° Ø 3" (80 mm)', 'Bh', 199800.0):
        (61741.0, None, None, 'baris 1257 · Pencilan sumber ≥3×'),
    ('Bend PVC 45° Ø 4" (100 mm)', 'Bh', 525252.0):
        (81000.0, None, None, 'baris 1258 · Pencilan sumber ≥3×'),
    ('Bensin', 'liter', 66000.0):
        (17500.0, None, None, 'baris 2173 · Pencilan sumber ≥3×'),
    ('Bensin (industri)', 'liter', 63632.0):
        (24327.0, None, None, 'baris 2174 · Pencilan sumber 2–3×'),
    ('Bentonite', 'kg', 47904.0):
        (4700.0, None, None, 'baris 2176 · Satuan/konversi keliru'),
    ('Besi Hollow 30x60', 'm', 253890.0):
        (42315.0, None, 0.1, 'baris 3367 · harga per batang 6 m ÷ 6 (analisa 4.3.1 per m)'),
    ('Besi Hollow 30x60', 'm3', 253890.0):
        (253890.0, 'batang', None, 'baris 3367 · Satuan/konversi keliru'),
    ('Besi hollow 50.50.3', 'kg', 34571.43):
        (15800.0, None, None, 'baris 1452 · Pencilan sumber 2–3×'),
    ('Besi Siku/UNP', 'kg', 66594.45):
        (15113.0, None, None, 'baris 3597 · Satuan/konversi keliru'),
    ('Bibit Vegetasi (Biji Legume Crop Cover/LCC)', 'kg', 353000.0):
        (44500.0, None, None, 'baris 3358 · Pencilan sumber ≥3×'),
    ('Bilik bambu', 'm2', 125000.0):
        (35287.0, None, None, 'baris 358 · Pencilan sumber ≥3×'),
    ('Bimetallic Connector', 'unit', 124100.0):
        (40000.0, None, None, 'baris 2917 · Pencilan sumber ≥3×'),
    ('BioFilter Anaerobic Aerobic Clarifier Packed Kap. 50 m3', 'unit', 555000000.0):
        (15120893.0, None, None, 'baris 2112 · Pencilan sumber ≥3×'),
    ('Blower Unit (Exhauster/Pusher)', 'unit', 9878889.0):
        (3588062.0, None, None, 'baris 3646 · Pencilan sumber 2–3×'),
    ('Booster Pump', 'set', 58500000.0):
        (16999000.0, None, None, 'baris 3652 · Pencilan sumber ≥3×'),
    ('Bottom Loading Station', 'unit', 25000000.0):
        (4852950.0, None, None, 'baris 3878 · Pencilan sumber ≥3×'),
    ('Box Culvert 200x200x100 cm', 'buah', 17760000.0):
        (7500000.0, None, None, 'baris 2163 · Pencilan sumber 2–3×'),
    ('Box Culvert 300x300x100 cm', 'buah', 23865000.0):
        (8149400.0, None, None, 'baris 2164 · Pencilan sumber 2–3×'),
    ('Box Panel DDC', 'unit', 1850000.0):
        (399500.0, None, None, 'baris 2679 · Pencilan sumber ≥3×'),
    ('BP (Biaya Penyambungan)', 'VA', 35000.0):
        (15000.0, None, None, 'baris 3532 · Pencilan sumber 2–3×'),
    ('Bracket Monitor 43"', 'unit', 400000.0):
        (199000.0, None, None, 'baris 2726 · Pencilan sumber 2–3×'),
    ('Bubung genteng kodok', 'buah', 8103.0):
        (3100.0, None, None, 'baris 1577 · Pencilan sumber 2–3×'),
    ('Buis Beton 1/2 dia. 100 cm', 'buah', 288900.0):
        (59338.0, None, None, 'baris 2144 · Pencilan sumber ≥3×'),
    ('Buis Beton dia. 50 cm', 'buah', 526400.0):
        (226440.0, None, None, 'baris 2147 · Pencilan sumber 2–3×'),
    ('Bulldozer 100-150 HP', 'jam', 659900.0):
        (250000.0, None, None, 'baris 3384 · Pencilan sumber 2–3×'),
    ('Butterfly valve ; DN 14“ (350 mm) + Material Bantu', 'unit', 15475953.0):
        (6980000.0, None, None, 'baris 1081 · Pencilan sumber 2–3×'),
    ('Butterfly valve ; DN 2“ (50 mm) + Material Bantu', 'unit', 1070040.0):
        (438700.0, None, None, 'baris 1072 · Pencilan sumber 2–3×'),
    ('Butterfly valve ; DN 4“ (100 mm) + Material Bantu', 'unit', 2573979.0):
        (802500.0, None, None, 'baris 1075 · Pencilan sumber ≥3×'),
    ('Butterfly valve ; DN 5“ (125 mm) + Material Bantu', 'unit', 3315459.0):
        (984400.0, None, None, 'baris 1076 · Pencilan sumber ≥3×'),
    ('Butterfly valve ; DN 6“ (150 mm) + Material Bantu', 'unit', 3818622.0):
        (1391000.0, None, None, 'baris 1077 · Pencilan sumber 2–3×'),
    ('Butterfly valve ; DN 8“ (200 mm) + Material Bantu', 'unit', 5900427.0):
        (2514500.0, None, None, 'baris 1078 · Pencilan sumber 2–3×'),
    ('Bypass', 'unit', 8000000.0):
        (3800000.0, None, None, 'baris 3864 · Pencilan sumber 2–3×'),
    ('Cable Communication Module', 'unit', 7893350.0):
        (2500000.0, None, None, 'baris 2678 · Pencilan sumber ≥3×'),
    ('Cairan perontok karat', 'kg', 235400.0):
        (28760.0, None, None, 'baris 2178 · Pencilan sumber ≥3×'),
    ('Cat Akhir Finishing Gloss', 'Kg', 104000.0):
        (54250.0, None, None, 'baris 4058 · Bahan utama 1,3–2×'),
    ('Cat Akhir Finishing Semi-Gloss', 'Kg', 104000.0):
        (54250.0, None, None, 'baris 4057 · Bahan utama 1,3–2×'),
    ('Cat antara (cat besi)', 'kg', 222000.0):
        (98800.0, None, None, 'baris 1922 · Pencilan sumber 2–3×'),
    ('Cat dasar (cat kayu)', 'kg', 83250.0):
        (46000.0, None, None, 'baris 1924 · Bahan utama 1,3–2×'),
    ('Cat dasar (cat tembok interior)', 'kg', 173715.0):
        (41000.0, None, None, 'baris 1927 · Tidak konsisten antarharga'),
    ('Cat dinding', 'm2', 86863.0):
        (42800.0, None, None, 'baris 1936 · Pencilan sumber 2–3×'),
    ('Cat genteng', 'kg', 149200.0):
        (93596.0, None, None, 'baris 1920 · Bahan utama 1,3–2×'),
    ('Cat Heritage', 'Kg', 666666.67):
        (500000.0, None, None, 'baris 4066 · Bahan utama 1,3–2×'),
    ('Cat meni', 'kg', 83583.0):
        (63000.0, None, None, 'baris 2205 · Bahan utama 1,3–2×'),
    ('Cat penutup (cat tembok eksterior)', 'kg', 1624000.0):
        (87825.0, None, None, 'baris 1934 · Pencilan sumber ≥3×'),
    ('Cat penutup (cat tembok interior)', 'kg', 103814.0):
        (66600.0, None, None, 'baris 1935 · Bahan utama 1,3–2×'),
    ('Cat Plafond Eksterior', 'kg', 231000.0):
        (78000.0, None, None, 'baris 1929 · Pencilan sumber 2–3×'),
    ('Cat Primer Anti Jamur', 'Kg', 255294.45):
        (73000.0, None, None, 'baris 4061 · Pencilan sumber ≥3×'),
    ('Cat Primer Koservasi', 'Kg', 600000.0):
        (400000.0, None, None, 'baris 4067 · Bahan utama 1,3–2×'),
    ('Cat tembok per 20 kg', 'kg', 2220000.0):
        (66600.0, None, None, 'baris 1921 · Satuan/konversi keliru'),
    ('Cat Thermoplast', 'kg', 46527.0):
        (31800.0, None, None, 'baris 1938 · Bahan utama 1,3–2×'),
    ('Cat/Pelapis Atap (Roof Coating)', 'Kg', 167800.0):
        (115200.0, None, None, 'baris 4053 · Bahan utama 1,3–2×'),
    ('Ceiling Fan Rotary', 'unit', 1743400.0):
        (814572.0, None, None, 'baris 2831 · Pencilan sumber 2–3×'),
    ('Ceiling Fan, 100 CFM', 'unit', 1200000.0):
        (492700.0, None, None, 'baris 2819 · Pencilan sumber 2–3×'),
    ('Check valve 10 K ; DN 2“ (50 mm) + Material Bantu', 'unit', 1958100.0):
        (684901.0, None, None, 'baris 976 · Pencilan sumber 2–3×'),
    ('Check valve 10 K ; DN 3/4“ (20 mm) + Material Bantu', 'unit', 561800.0):
        (64582.0, None, None, 'baris 972 · Pencilan sumber ≥3×'),
    ('Check valve 10 K ; DN 3“ (80 mm) + Material Bantu', 'unit', 2621500.0):
        (571531.0, None, None, 'baris 978 · Pencilan sumber ≥3×'),
    ('Clean Agent NOVEC 99 Kg (ex. 3M)', 'incl', 71830000.0):
        (21721750.0, None, None, 'baris 3820 · Pencilan sumber ≥3×'),
    ('Clean out ; DN 6“ (150 mm) + Material Bantu', 'bh', 417300.0):
        (194250.0, None, None, 'baris 1125 · Pencilan sumber 2–3×'),
    ('Clean out ; DN 8“ (200 mm) + Material Bantu', 'bh', 946719.0):
        (463500.0, None, None, 'baris 1126 · Pencilan sumber 2–3×'),
    ('Coldmix (Aspal Tambal Dingin) 25 kg', 'Zak', 2600001.0):
        (220075.0, None, None, 'baris 2971 · Pencilan sumber ≥3×'),
    ('Colt T-120 (D); R-Blk. 4; 12 m3', 'jam', 250000.0):
        (75308.0, None, None, 'baris 3389 · Pencilan sumber ≥3×'),
    ('Compressor', 'jam', 189847.0):
        (13673.0, None, None, 'baris 1940 · Pencilan sumber ≥3×'),
    ('Concrete mixer 350 ℓ', 'jam', 351438.0):
        (131634.0, None, None, 'baris 3392 · Pencilan sumber 2–3×'),
    ('Connector', 'Unit', 249501.0):
        (23000.0, None, None, 'baris 2779 · Sumber saling bertentangan'),
    ('Control System (Main Controller)', 'unit', 156225500.0):
        (72953800.0, None, None, 'baris 3642 · Pencilan sumber 2–3×'),
    ('Coupling 1 set', 'set', 2099900.0):
        (232000.0, None, None, 'baris 515 · Pencilan sumber ≥3×'),
    ('Crew driller', 'OH', 125000.0):
        (206513.24, None, None, 'baris 44 · Upah di bawah dasar UMK'),
    ('Current Transformer Split Core', 'unit', 4217889.0):
        (1009205.0, None, None, 'baris 3806 · Pencilan sumber ≥3×'),
    ('Dempul jadi', 'kg', 136900.0):
        (67500.0, None, None, 'baris 1946 · Pencilan sumber 2–3×'),
    ('Depresiasi alat compressor', 'hari', 3000000.0):
        (1400000.0, None, None, 'baris 3404 · Pencilan sumber 2–3×'),
    ('Diesel Fire Pump Centrifugal End Suction dan Aksesoris 1250USGPM', 'unit', 882806171.0):
        (316720000.0, None, None, 'baris 546 · Pencilan sumber 2–3×'),
    ('Discharge Pressure Switch', 'incl', 6187196.0):
        (630000.0, None, None, 'baris 3825 · Pencilan sumber ≥3×'),
    ('Diverter 3-Way', 'unit', 13319889.0):
        (635024.0, None, None, 'baris 3877 · Pencilan sumber ≥3×'),
    ('Dokumen Pelaporan Akhir & Cetak As-Built Drawing', 'set', 8000000.0):
        (2499400.0, None, None, 'baris 3747 · Pencilan sumber ≥3×'),
    ('Dokumentasi Teknis (As-Built Document, Buku Panduan Backup)', 'buku', 5500000.0):
        (350000.0, None, None, 'baris 3732 · Pencilan sumber ≥3×'),
    ('Dolken kayu φ 8-10 panjang 400 cm', 'batang', 36400.0):
        (17500.0, None, None, 'baris 361 · Pencilan sumber 2–3×'),
    ('Door Contact', 'unit', 135000.0):
        (65000.0, None, None, 'baris 3792 · Pencilan sumber 2–3×'),
    ('Driller', 'OH', 140000.0):
        (217045.42, None, None, 'baris 45 · Upah di bawah dasar UMK'),
    ('Dump truck 40 ton', 'jam', 1000000.0):
        (375000.0, None, None, 'baris 3412 · Pencilan sumber 2–3×'),
    ('Dynabolt M10', 'buah', 28187.5):
        (4928.0, None, None, 'baris 1489 · Pencilan sumber ≥3×'),
    ('Dynabolt M12', 'buah', 34388.75):
        (15707.0, None, None, 'baris 1488 · Pencilan sumber 2–3×'),
    ('Engsel angin', 'buah', 128171.0):
        (57000.0, None, None, 'baris 1973 · Pencilan sumber 2–3×'),
    ('Engsel jendela', 'buah', 127500.0):
        (38850.0, None, None, 'baris 1974 · Pencilan sumber ≥3×'),
    ('Excavator', 'Hari', 4329600.0):
        (1600000.0, None, None, 'baris 3419 · Pencilan sumber 2–3×'),
    ('Excavator 95 HP', 'jam', 541200.0):
        (190000.0, None, None, 'baris 3418 · Pencilan sumber 2–3×'),
    ('Exhaust Grille 600 x 300 mm', 'unit', 872100.0):
        (281250.0, None, None, 'baris 2853 · Pencilan sumber ≥3×'),
    ('Exhaust Grille dia. 4"', 'unit', 575091.0):
        (176000.0, None, None, 'baris 2856 · Pencilan sumber ≥3×'),
    ('Exothermic Welding', 'buah', 545000.0):
        (102500.0, None, None, 'baris 2934 · Pencilan sumber ≥3×'),
    ('Fire Extinguisher 25 kg dan Aksesoris', 'unit', 6825000.0):
        (3332000.0, None, None, 'baris 541 · Pencilan sumber 2–3×'),
    ('Fire Wall + Anti Virus', 'unit', 1507800.0):
        (531571.0, None, None, 'baris 2764 · Pencilan sumber 2–3×'),
    ('Fischer S6 + Sekrup', 'buah', 17700.0):
        (240.0, None, None, 'baris 2557 · Pencilan sumber ≥3×'),
    ('Flange buta DN 200 mm', 'buah', 888000.0):
        (360000.0, None, None, 'baris 1174 · Pencilan sumber 2–3×'),
    ('Flange End 1.000A', 'unit', 18360000.0):
        (421944.0, None, None, 'baris 2890 · Pencilan sumber ≥3×'),
    ('Flange End 2.000A', 'unit', 29240000.0):
        (605094.0, None, None, 'baris 2891 · Pencilan sumber ≥3×'),
    ('Flexible Conduit 20 mm', 'm', 5550.0):
        (2500.0, None, None, 'baris 2535 · Pencilan sumber 2–3×'),
    ('Flexible joint 10 K ; DN 8“ (200 mm) + Material Bantu', 'unit', 3210000.0):
        (1500000.0, None, None, 'baris 1059 · Pencilan sumber 2–3×'),
    ('Flinkote', 'lot', 222200.0):
        (77500.0, None, None, 'baris 2883 · Pencilan sumber 2–3×'),
    ('Floater valve ; DN 2“ (50 mm) + Material Bantu', 'unit', 2997000.0):
        (1337500.0, None, None, 'baris 1024 · Pencilan sumber 2–3×'),
    ('Floor Clean out ; DN 2-1/2“ (65 mm) + Material Bantu', 'Bh', 300876.0):
        (119000.0, None, None, 'baris 1137 · Pencilan sumber 2–3×'),
    ('Floor Clean out ; DN 2“ (50 mm) + Material Bantu', 'Bh', 240366.0):
        (91000.0, None, None, 'baris 1136 · Pencilan sumber 2–3×'),
    ('Floor Clean out ; DN 4“ (100 mm) + Material Bantu', 'Bh', 460600.0):
        (214999.0, None, None, 'baris 1139 · Pencilan sumber 2–3×'),
    ('Floor Clean out ; DN 6“ (150 mm) + Material Bantu', 'Bh', 1678298.0):
        (800000.0, None, None, 'baris 1140 · Pencilan sumber 2–3×'),
    ('Floor Clean out ; DN 8“ (200 mm) + Material Bantu', 'Bh', 1587078.0):
        (750000.0, None, None, 'baris 1141 · Pencilan sumber 2–3×'),
    ('Floor drain stainles steel', 'buah', 197400.0):
        (55000.0, None, None, 'baris 2050 · Pencilan sumber ≥3×'),
    ('Floor hinge', 'buah', 2039070.0):
        (556100.0, None, None, 'baris 1979 · Pencilan sumber ≥3×'),
    ('Fly ash', 'kg', 2886.0):
        (1204.0, None, None, 'baris 315 · Pencilan sumber 2–3×'),
    ('Foot valve ; DN 1-1/2“ (40 mm) + Material Bantu', 'unit', 832722.0):
        (91550.0, None, None, 'baris 1037 · Pencilan sumber ≥3×'),
    ('Foot valve ; DN 2-1/2“ (65 mm) + Material Bantu', 'unit', 900000.0):
        (374500.0, None, None, 'baris 1039 · Pencilan sumber 2–3×'),
    ('Foot valve ; DN 2“ (50 mm) + Material Bantu', 'unit', 645918.0):
        (120100.0, None, None, 'baris 1038 · Pencilan sumber ≥3×'),
    ('Foot valve ; DN 3“ (80 mm) + Material Bantu', 'unit', 1240171.0):
        (545700.0, None, None, 'baris 1040 · Pencilan sumber 2–3×'),
    ('Foot valve ; DN 6“ (150 mm) + Material Bantu', 'unit', 2354000.0):
        (800156.0, None, None, 'baris 1043 · Pencilan sumber 2–3×'),
    ('Formtie/penjaga jarak bekesting/spacer', 'buah', 12100.0):
        (1525.0, None, None, 'baris 1848 · Pencilan sumber ≥3×'),
    ('Frame aluminium', "m'", 650000.0):
        (64500.0, None, None, 'baris 2209 · Pencilan sumber ≥3×'),
    ('Fungisida/Insektisida', 'kg', 180000.0):
        (73.85, None, None, 'baris 3364 · Pencilan sumber ≥3×'),
    ('Gate Valve / Ball Valve', 'unit', 1125300.0):
        (301727.0, None, None, 'baris 3658 · Pencilan sumber ≥3×'),
    ('Gate valve 10 K ; DN 1/2“ (15 mm) + Material Bantu', 'unit', 2000000.0):
        (787769.0, None, None, 'baris 921 · Pencilan sumber 2–3×'),
    ('Gate valve 10 K ; DN 10“ (250 mm) + Material Bantu', 'unit', 16113315.0):
        (5949000.0, None, None, 'baris 933 · Pencilan sumber 2–3×'),
    ('Gate valve 10 K ; DN 2“ (50 mm) + Material Bantu', 'unit', 3552000.0):
        (1401700.0, None, None, 'baris 926 · Pencilan sumber 2–3×'),
    ('Gate valve 10 K ; DN 3“ (80 mm) + Material Bantu', 'unit', 3885000.0):
        (1786900.0, None, None, 'baris 928 · Pencilan sumber 2–3×'),
    ('Gate valve 16 K ; DN 1-1/4“ (32 mm) + Material Bantu', 'unit', 2646100.0):
        (950000.0, None, None, 'baris 939 · Pencilan sumber 2–3×'),
    ('Gate valve 16 K ; DN 4“ (100 mm) + Material Bantu', 'unit', 55500000.0):
        (5075450.0, None, None, 'baris 944 · Pencilan sumber ≥3×'),
    ('Gate valve 20 K ; DN 2“ (50 mm) + Material Bantu', 'unit', 8025000.0):
        (2085000.0, None, None, 'baris 952 · Pencilan sumber ≥3×'),
    ('Gate valve 25 K ; DN 2“ (50 mm) + Material Bantu', 'unit', 5438889.0):
        (2500000.0, None, None, 'baris 959 · Pencilan sumber 2–3×'),
    ('Gate Valve jenis OS & Y Diameter 25 mm', 'buah', 49877533.0):
        (8737864.0, None, None, 'baris 3902 · Pencilan sumber ≥3×'),
    ('Gate Valve jenis OS & Y Diameter 50 mm', 'buah', 5299900.0):
        (2500000.0, None, None, 'baris 3901 · Pencilan sumber 2–3×'),
    ('Gate Valve jenis OS & Y Diameter 65 mm', 'buah', 11999000.0):
        (2001100.0, None, None, 'baris 3900 · Pencilan sumber ≥3×'),
    ('Genteng beton', 'buah', 11200.0):
        (6438.0, None, None, 'baris 1591 · Bahan utama 1,3–2×'),
    ('Geomembran', 'm2', 575456.0):
        (57650.0, None, None, 'baris 3077 · Pencilan sumber ≥3×'),
    ('Geotextile >100 gr/m2', 'm2', 805000.0):
        (18138.0, None, None, 'baris 3073 · Pencilan sumber ≥3×'),
    ('Geotextile >400 gr/m2', 'm2', 1231600.0):
        (20958.0, None, None, 'baris 3074 · Pencilan sumber ≥3×'),
    ('Globe valve ; DN 1“ (25 mm) + Material Bantu', 'unit', 1578300.0):
        (699078.0, None, None, 'baris 1084 · Pencilan sumber 2–3×'),
    ('Globe valve ; DN 5“ (125 mm) + Material Bantu', 'unit', 12486390.0):
        (5831500.0, None, None, 'baris 1091 · Pencilan sumber 2–3×'),
    ('Globe valve ; DN 6“ (150 mm) + Material Bantu', 'unit', 17265051.0):
        (6313000.0, None, None, 'baris 1092 · Pencilan sumber 2–3×'),
    ('Granit bakar 10x10, t=2cm', 'm2', 217200.0):
        (152579.0, None, None, 'baris 1678 · Bahan utama 1,3–2×'),
    ('Granit tile 40x40 cm (double loading)', 'buah', 55833.0):
        (28085.0, None, None, 'baris 1682 · Bahan utama 1,3–2×'),
    ('Granit tile unpolish / anti skid', 'm2', 393900.0):
        (215000.0, None, None, 'baris 1680 · Bahan utama 1,3–2×'),
    ('Granito 40 x 40 cm', 'm2', 335000.0):
        (160000.0, None, None, 'baris 1685 · Pencilan sumber 2–3×'),
    ('GRCboard (120 cm x 240 cm x 5 mm)', 'm2', 255061.0):
        (126500.0, None, None, 'baris 1645 · Pencilan sumber 2–3×'),
    ('Grendel', 'buah', 42100.0):
        (12876.0, None, None, 'baris 1981 · Pencilan sumber ≥3×'),
    ('Grounding Rod Gip 1" Panjang 2 m', 'buah', 3200000.0):
        (285000.0, None, None, 'baris 2933 · Sumber saling bertentangan'),
    ('Gypsum Board (120 cm x 240 cm x 12 mm)', 'lembar', 162638.0):
        (119500.0, None, None, 'baris 1647 · Bahan utama 1,3–2×'),
    ('Header Pipa Galvanis MED CLASS DN 4” (100 mm)', "m'", 2045120.0):
        (311692.0, None, None, 'baris 1162 · Pencilan sumber ≥3×'),
    ('Header Pipa Galvanis MED CLASS DN 6” (150 mm)', "m'", 2191200.0):
        (953400.0, None, None, 'baris 1163 · Pencilan sumber 2–3×'),
    ('Header Pipa Galvanis MED CLASS DN 8” (200 mm)', "m'", 2337280.0):
        (953400.0, None, None, 'baris 1164 · Pencilan sumber 2–3×'),
    ('Header Pipa PVC AW DN 4” (100 mm) + Material Bantu', "m'", 2496000.0):
        (550000.0, None, None, 'baris 1161 · Sumber saling bertentangan'),
    ('Hendle Jendela', 'buah', 120000.0):
        (13500.0, None, None, 'baris 1984 · Pencilan sumber ≥3×'),
    ('Hilti Pipe Clamp', 'buah', 588000.0):
        (53100.0, None, None, 'baris 3866 · Pencilan sumber ≥3×'),
    ('Hollow galvanis 20x40x0,4 mm', "m'", 42000.0):
        (8872.0, None, None, 'baris 2213 · Pencilan sumber ≥3×'),
    ('Homogenous tile 40x40 cm', 'buah', 60000.0):
        (22833.0, None, None, 'baris 1688 · Pencilan sumber 2–3×'),
    ('Homogenous tile dinding 40x40 cm', 'buah', 22650.0):
        (10833.0, None, None, 'baris 1694 · Pencilan sumber 2–3×'),
    ('Homogenous tile unpolish 40x40 cm', 'buah', 54000.0):
        (19166.0, None, None, 'baris 1691 · Pencilan sumber 2–3×'),
    ('Horn Strobe', 'unit', 7231000.0):
        (234774.0, None, None, 'baris 2693 · Pencilan sumber ≥3×'),
    ('Hose Clamp 120-130', 'buah', 510048.0):
        (96645.0, None, None, 'baris 3868 · Pencilan sumber ≥3×'),
    ('Huruf/letter timbul stainless steel', 'buah', 18000.0):
        (5000.0, None, None, 'baris 2980 · Pencilan sumber ≥3×'),
    ('Instalasi Kabel UTP Cat 5, Dari Panel ACP ke Announciator', "m'", 2134000.0):
        (948000.0, None, None, 'baris 3759 · Pencilan sumber 2–3×'),
    ('Instalasi Ornamen Ducting FFU Hepa Filter 24" x 24" + Cover SUS304 Perforated', 'set', 15508333.0):
        (2924500.0, None, None, 'baris 3956 · Pencilan sumber ≥3×'),
    ('Instalasi Ornamen Ducting Louver Grille 700 x 250 mm', 'bh', 808185.0):
        (373500.0, None, None, 'baris 3955 · Pencilan sumber 2–3×'),
    ('Instalasi Ornamen Ducting Plenum Box Bahan pu duct', 'bh', 14285100.0):
        (4200000.0, None, None, 'baris 3951 · Pencilan sumber ≥3×'),
    ('Instalasi Ornamen Ducting Return Air Grille 500 x 250 mm', 'bh', 578304.0):
        (262000.0, None, None, 'baris 3948 · Pencilan sumber 2–3×'),
    ('Instalasi Ornamen Ducting Volume Damper 200 x 200 mm', 'bh', 507149.0):
        (252000.0, None, None, 'baris 3949 · Pencilan sumber 2–3×'),
    ('Instant On 1930 24G 4SFP+ Switch', 'unit', 27745000.0):
        (7962573.0, None, None, 'baris 3770 · Pencilan sumber ≥3×'),
    ('IPAL MBBR ( moving Bed Biofil Reactor) 38 M3', 'unit', 500000000.0):
        (26250000.0, None, None, 'baris 3906 · Pencilan sumber ≥3×'),
    ('Isolasi Pipa (Armaflex/Styrofoam)', "m'", 99500.0):
        (16504.0, None, None, 'baris 3675 · Pencilan sumber ≥3×'),
    ('Jalusi uPVC', 'buah', 1540000.0):
        (50000.0, None, None, 'baris 2217 · Pencilan sumber ≥3×'),
    ('Jendela Kaca Upvc 2 daun', 'buah', 4662000.0):
        (1892800.0, None, None, 'baris 2004 · Pencilan sumber 2–3×'),
    ('Jendela Nako Rangka Aluminium (rangka+kaca 5 mm)', 'm2', 420000.0):
        (160000.0, None, None, 'baris 2006 · Pencilan sumber 2–3×'),
    ('Kabel FRC 2 x 1,5 mm²', "m'", 71440.0):
        (27000.0, None, None, 'baris 2279 · Pencilan sumber 2–3×'),
    ('Kabel ITC 20 x 2 x 0,6 mm2 + PVC Conduit HI 20 mm dan aksesoris', "m'", 38065.0):
        (10000.0, None, None, 'baris 2409 · Pencilan sumber ≥3×'),
    ('Kabel Kontrol Multicore / Kabel Data LAN', 'm', 156000.0):
        (75000.0, None, None, 'baris 3744 · Pencilan sumber 2–3×'),
    ('Kabel Kontrol Multicore / Kabel Jumper Data', 'm', 135950.0):
        (54000.0, None, None, 'baris 3742 · Pencilan sumber 2–3×'),
    ('Kabel Ladder 600 x100 mm', 'Unit', 1550500.0):
        (580000.0, None, None, 'baris 2413 · Pencilan sumber 2–3×'),
    ('Kabel LAN', "m'", 30345.0):
        (10064.0, None, None, 'baris 3625 · Pencilan sumber ≥3×'),
    ('Kabel NYA 1 x 1,5 mm²', "m'", 6500.0):
        (4956.0, None, None, 'baris 2287 · Bahan utama 1,3–2×'),
    ('Kabel NYA 2 x 1,5 mm²', "m'", 15287.0):
        (11100.0, None, None, 'baris 2293 · Bahan utama 1,3–2×'),
    ('Kabel NYA 3 x 1,5 mm²', "m'", 20000.0):
        (7950.0, None, None, 'baris 2294 · Pencilan sumber 2–3×'),
    ('Kabel NYA 3 x 2,5 mm²', "m'", 26350.0):
        (14773.0, None, None, 'baris 2295 · Bahan utama 1,3–2×'),
    ('Kabel NYFGBY 2 x 10 mm²', "m'", 126400.0):
        (83500.0, None, None, 'baris 2303 · Bahan utama 1,3–2×'),
    ('Kabel NYFGBY 2 x 2,5 mm²', "m'", 68000.0):
        (45700.0, None, None, 'baris 2305 · Bahan utama 1,3–2×'),
    ('Kabel NYFGBY 2 x 4 mm²', "m'", 83100.0):
        (59500.0, None, None, 'baris 2306 · Bahan utama 1,3–2×'),
    ('Kabel NYFGBY 3 x 6 mm²', "m'", 100600.0):
        (73000.0, None, None, 'baris 2313 · Bahan utama 1,3–2×'),
    ('Kabel NYFGBY 4 x 25 mm²', "m'", 547674.0):
        (362500.0, None, None, 'baris 2322 · Bahan utama 1,3–2×'),
    ('Kabel NYFGBY 4 x 300 mm²', "m'", 4602615.0):
        (2807300.0, None, None, 'baris 2323 · Bahan utama 1,3–2×'),
    ('Kabel NYFGBY 4 x 35 mm²', "m'", 559690.0):
        (377000.0, None, None, 'baris 2324 · Bahan utama 1,3–2×'),
    ('Kabel NYM 2 x 1,5 mm²', "m'", 15801.0):
        (11000.0, None, None, 'baris 2330 · Bahan utama 1,3–2×'),
    ('Kabel NYM 2 x 10 mm²', "m'", 95000.0):
        (46000.0, None, None, 'baris 2331 · Pencilan sumber 2–3×'),
    ('Kabel NYM 2 x 4 mm²', "m'", 39500.0):
        (24100.0, None, None, 'baris 2333 · Bahan utama 1,3–2×'),
    ('Kabel NYM 3 x 2,5 mm2 (LSOH)', "M'", 20300.0):
        (15000.0, None, None, 'baris 2339 · Bahan utama 1,3–2×'),
    ('Kabel NYM 3 x 2,5 mm²', "m'", 28900.0):
        (19800.0, None, None, 'baris 2337 · Bahan utama 1,3–2×'),
    ('Kabel NYM 4 x 1,5 mm²', "m'", 28150.0):
        (19250.0, None, None, 'baris 2341 · Bahan utama 1,3–2×'),
    ('Kabel NYM 4 x 10 mm²', "m'", 158175.0):
        (104000.0, None, None, 'baris 2342 · Bahan utama 1,3–2×'),
    ('Kabel NYM 4 x 16 mm²', "m'", 266400.0):
        (185000.0, None, None, 'baris 2343 · Bahan utama 1,3–2×'),
    ('Kabel NYM 4 x 6 mm²', "m'", 96260.0):
        (67000.0, None, None, 'baris 2346 · Bahan utama 1,3–2×'),
    ('Kabel NYMHY 2 x 2,5 mm²', "m'", 17200.0):
        (11000.0, None, None, 'baris 2348 · Bahan utama 1,3–2×'),
    ('Kabel NYMHY 3 x 1,5 mm2 + Conduit PVC HI 20 mm dan aksesoris', "m'", 36400.0):
        (22957.0, None, None, 'baris 2351 · Bahan utama 1,3–2×'),
    ('Kabel NYMHY 3 x 1,5 mm²', "m'", 28335.0):
        (17400.0, None, None, 'baris 2349 · Bahan utama 1,3–2×'),
    ('Kabel NYMHY 4 x 2,5 mm²', "m'", 31700.0):
        (23000.0, None, None, 'baris 2354 · Bahan utama 1,3–2×'),
    ('Kabel NYY 1 x 10 mm²', "m'", 45000.0):
        (32498.0, None, None, 'baris 2355 · Bahan utama 1,3–2×'),
    ('Kabel NYY 1 x 300 mm²', "m'", 959190.0):
        (696900.0, None, None, 'baris 2363 · Bahan utama 1,3–2×'),
    ('Kabel NYY 1 x 35 mm²', "m'", 124320.0):
        (80000.0, None, None, 'baris 2364 · Bahan utama 1,3–2×'),
    ('Kabel NYY 1 x 400 mm²', "m'", 1384170.0):
        (823500.0, None, None, 'baris 2366 · Bahan utama 1,3–2×'),
    ('Kabel NYY 2 x 1,5 mm²', "m'", 40000.0):
        (15207.0, None, None, 'baris 2373 · Pencilan sumber 2–3×'),
    ('Kabel NYY 2 x 6 mm²', "m'", 68400.0):
        (51690.0, None, None, 'baris 2378 · Bahan utama 1,3–2×'),
    ('Kabel NYY 3 x 2,5 mm²', "m'", 42138.0):
        (31612.0, None, None, 'baris 2382 · Bahan utama 1,3–2×'),
    ('Kabel NYY 3 x 6 mm²', "m'", 122100.0):
        (68329.0, None, None, 'baris 2387 · Bahan utama 1,3–2×'),
    ('Kabel NYY 4 x 1,5 mm²', "m'", 39500.0):
        (25075.0, None, None, 'baris 2388 · Bahan utama 1,3–2×'),
    ('Kabel NYY 4 x 10 mm²', "m'", 209790.0):
        (155200.0, None, None, 'baris 2389 · Bahan utama 1,3–2×'),
    ('Kabel NYY 4 x 150 mm²', "m'", 2775000.0):
        (1964444.0, None, None, 'baris 2391 · Bahan utama 1,3–2×'),
    ('Kabel NYY 4 x 185 mm²', "m'", 2970593.0):
        (2249283.0, None, None, 'baris 2393 · Bahan utama 1,3–2×'),
    ('Kabel NYY 4 x 25 mm²', "m'", 379000.0):
        (222600.0, None, None, 'baris 2396 · Bahan utama 1,3–2×'),
    ('Kabel STP AWG 18', "m'", 48000.0):
        (13655.0, None, None, 'baris 2405 · Pencilan sumber ≥3×'),
    ('Kabel Tray (Horizontal) 150 x 100 mm TRC Hot Dip Galvanized dan aksesoris', 'Unit', 965000.0):
        (477189.0, None, None, 'baris 2469 · Pencilan sumber 2–3×'),
    ('Kabel Tray (Horizontal) 300 x 100 mm TRU Hot Dip Galvanized dan aksesoris', 'Unit', 1135000.0):
        (560000.0, None, None, 'baris 2455 · Pencilan sumber 2–3×'),
    ('Kabel Tray (Horizontal) 400 x 100 mm TRU Hot Dip Galvanized dan aksesoris', 'Unit', 1430000.0):
        (587000.0, None, None, 'baris 2450 · Pencilan sumber 2–3×'),
    ('Kabel Tray (Horizontal) 500 x 100 mm TRU Hot Dip Galvanized dan aksesoris', 'Unit', 1630000.0):
        (663000.0, None, None, 'baris 2445 · Pencilan sumber 2–3×'),
    ('Kabel Tray (Vertikal) 300 x 100 mm TRC Hot Dip Galvanized dan aksesoris', 'Unit', 1650000.0):
        (790500.0, None, None, 'baris 2513 · Pencilan sumber 2–3×'),
    ('Kabel Tray (Vertikal) 300 x 100 mm TRU Hot Dip Galvanized dan aksesoris', 'Unit', 11350000.0):
        (744250.0, None, None, 'baris 2510 · Pencilan sumber ≥3×'),
    ('Kabel Tray (Vertikal) 700 x 100 mm TRC Hot Dip Galvanized dan aksesoris', 'Unit', 13410000.0):
        (1938580.0, None, None, 'baris 2493 · Pencilan sumber ≥3×'),
    ('Kabel Tray (Vertikal) 700 x 100 mm TRC OCP dan aksesoris', 'Unit', 9501255.61):
        (1277500.0, None, None, 'baris 2494 · Pencilan sumber ≥3×'),
    ('Kaca buram 12mm', 'm2', 406600.0):
        (275000.0, None, None, 'baris 2007 · Bahan utama 1,3–2×'),
    ('Kaca cermin 6mm', 'm2', 500000.0):
        (380000.0, None, None, 'baris 2009 · Bahan utama 1,3–2×'),
    ('Kaca gravire 5mm', 'm2', 660000.0):
        (415288.0, None, None, 'baris 2013 · Bahan utama 1,3–2×'),
    ('Kaca gravire putih 5mm', 'm2', 800000.0):
        (400000.0, None, None, 'baris 2014 · Pencilan sumber 2–3×'),
    ('Kaca laminated 12 mm', 'm2', 1620000.0):
        (943500.0, None, None, 'baris 2015 · Bahan utama 1,3–2×'),
    ('Kaca lukis alur 5mm', 'm2', 1423700.0):
        (510000.0, None, None, 'baris 2017 · Pencilan sumber 2–3×'),
    ('Kaca tanpa tripel 5mm', 'm2', 225000.0):
        (149800.0, None, None, 'baris 2024 · Bahan utama 1,3–2×'),
    ('Kaca tempered 12 mm', 'm2', 1618400.0):
        (777000.0, None, None, 'baris 2025 · Pencilan sumber 2–3×'),
    ('Kaca Timbal (Lead Glass)', 'unit', 32800000.0):
        (13440000.0, None, None, 'baris 3685 · Pencilan sumber 2–3×'),
    ('Kaca triple 5mm', 'm2', 2805000.0):
        (1500000.0, None, None, 'baris 2026 · Bahan utama 1,3–2×'),
    ('Kaca triple platinum 5mm', 'm2', 2805000.0):
        (1500000.0, None, None, 'baris 2027 · Bahan utama 1,3–2×'),
    ('Kaca wireglass 5 mm', 'm2', 233300.0):
        (175100.0, None, None, 'baris 2028 · Bahan utama 1,3–2×'),
    ('Kamboja Kuning ( Plumeria alba)', 'phn', 750000.0):
        (250000.0, None, None, 'baris 4048 · Pencilan sumber ≥3×'),
    ('Kanstin uk. 10x20x40', 'Buah', 76691.0):
        (28000.0, None, None, 'baris 2155 · Pencilan sumber 2–3×'),
    ('Karpet', 'm2', 157700.0):
        (54999.0, None, None, 'baris 1696 · Pencilan sumber 2–3×'),
    ('Karung goni', 'm2', 83300.0):
        (37000.0, None, None, 'baris 2989 · Pencilan sumber 2–3×'),
    ('Kaso 5/7', 'm3', 2497500.0):
        (1650000.0, None, None, 'baris 372 · Bahan utama 1,3–2×'),
    ('Kaso 5/7 kayu kelas II', 'm3', 2497500.0):
        (1650000.0, None, None, 'baris 373 · Tidak konsisten antarharga'),
    ('Kawat galvanis Ø 5 mm', 'kg', 70408.16):
        (25707.0, None, None, 'baris 1495 · Pencilan sumber 2–3×'),
    ('Kawat Las (Welding Electrode)', 'kg', 152660.0):
        (56537.0, None, None, 'baris 3593 · Pencilan sumber 2–3×'),
    ('Kayu balok 6/15 kelas II (batang)', 'batang', 640000.0):
        (200000.0, None, None, 'baris 369 · Satuan/konversi keliru'),
    ('Kayu kaso 5/7 kelas III', 'm3', 2845931.0):
        (1500000.0, None, None, 'baris 374 · Tidak konsisten antarharga'),
    ('Kayu papan kelas III (m2)', 'm2', 233333.0):
        (112500.0, None, None, 'baris 383 · Pencilan sumber 2–3×'),
    ('Kenek', 'OH', 272000.0):
        (206513.24, None, None, 'baris 40 · Tidak konsisten antarharga'),
    ('Keramik 10 x 20 cm', 'buah', 3960.0):
        (2280.0, None, None, 'baris 1698 · Bahan utama 1,3–2×'),
    ('Keramik 20 x 25 cm', 'buah', 6660.0):
        (3280.0, None, None, 'baris 1697 · Pencilan sumber 2–3×'),
    ('Keramik Lantai uk. 20 x 20 cm, Polished', 'buah', 7432.0):
        (3600.0, None, None, 'baris 1699 · Pencilan sumber 2–3×'),
    ('Keramik Lantai uk. 20 x 20 cm, Unpolished', 'buah', 3520.0):
        (2600.0, None, None, 'baris 1705 · Bahan utama 1,3–2×'),
    ('Keramik Lantai uk. 25 x 25 cm, Polished', 'buah', 10396.0):
        (6531.0, None, None, 'baris 1700 · Bahan utama 1,3–2×'),
    ('Keramik Lantai uk. 25 x 40 cm, Polished', 'buah', 17617.0):
        (8250.0, None, None, 'baris 1701 · Pencilan sumber 2–3×'),
    ('Keramik Lantai uk. 30 x 30 cm, Polished', 'buah', 8577.0):
        (6363.0, None, None, 'baris 1702 · Bahan utama 1,3–2×'),
    ('Keramik Lantai uk. 30 x 30 cm, Unpolished', 'buah', 9818.18):
        (6364.0, None, None, 'baris 1708 · Bahan utama 1,3–2×'),
    ('Keramik Lantai uk. 40 x 40 cm, Polished', 'buah', 15666.67):
        (10953.0, None, None, 'baris 1704 · Bahan utama 1,3–2×'),
    ('Keramik Lantai Variasi uk. 30 x 30 cm, Unpolished', 'buah', 8909.09):
        (3636.0, None, None, 'baris 1711 · Pencilan sumber 2–3×'),
    ('Keramik Lantai Variasi uk. 40 x 40 cm, Polished', 'buah', 13833.0):
        (10200.0, None, None, 'baris 1715 · Bahan utama 1,3–2×'),
    ('Keramik Tactile 30x30 cm', 'buah', 60000.0):
        (28333.0, None, None, 'baris 1718 · Pencilan sumber 2–3×'),
    ('Keramik Tactile 40x40 cm', 'buah', 70000.0):
        (45000.0, None, None, 'baris 1719 · Bahan utama 1,3–2×'),
    ('Klem 20 mm', 'buah', 2475.0):
        (950.0, None, None, 'baris 2553 · Pencilan sumber 2–3×'),
    ('Komponen Breaker & Starter (MCCB, Kontaktor, Overload Relay)', 'set', 2534500.0):
        (1249900.0, None, None, 'baris 3707 · Pencilan sumber 2–3×'),
    ('Komponen Breaker Interior (MCCB+MCB)', 'set', 4625000.0):
        (457500.0, None, None, 'baris 3696 · Pencilan sumber ≥3×'),
    ('Kontra mur type ronsel', 'bh', 240000.0):
        (46000.0, None, None, 'baris 2218 · Pencilan sumber ≥3×'),
    ('Kuas 3 inch', 'buah', 18168.0):
        (9000.0, None, None, 'baris 1951 · Pencilan sumber 2–3×'),
    ('Kuas 4"', 'buah', 35001.0):
        (11000.0, None, None, 'baris 1950 · Pencilan sumber ≥3×'),
    ('Kunci lemari', 'buah', 247200.0):
        (35200.0, None, None, 'baris 1986 · Pencilan sumber ≥3×'),
    ('Kunci silinder', 'buah', 206600.0):
        (94350.0, None, None, 'baris 1987 · Pencilan sumber 2–3×'),
    ('Kunci tanam antik', 'buah', 188000.0):
        (59400.0, None, None, 'baris 1990 · Pencilan sumber ≥3×'),
    ('Kunci Tanam ex lokal 2x slag', 'buah', 394800.0):
        (182500.0, None, None, 'baris 1992 · Pencilan sumber 2–3×'),
    ('Lambersening plafon ˂3', 'm2', 442500.0):
        (188889.0, None, None, 'baris 1652 · Pencilan sumber 2–3×'),
    ('Lampu Baret 20 Watt', 'buah', 375000.0):
        (115000.0, None, None, 'baris 2653 · Pencilan sumber ≥3×'),
    ('Lampu Baret 20 Watt termasuk fitting', 'buah', 375000.0):
        (154183.0, None, None, 'baris 2625 · Pencilan sumber 2–3×'),
    ('Lampu Baret 32 Watt', 'buah', 465000.0):
        (138000.0, None, None, 'baris 2654 · Pencilan sumber ≥3×'),
    ('Lampu Eksit LED 3 Watt c/w Battery', 'buah', 1226800.0):
        (225750.0, None, None, 'baris 2640 · Pencilan sumber ≥3×'),
    ('Lampu Sport Floodlight Led', 'buah', 679900.0):
        (192115.0, None, None, 'baris 2660 · Pencilan sumber ≥3×'),
    ('Lampu Taman 25 Watt +Tiang 1 m', 'buah', 450000.0):
        (192300.0, None, None, 'baris 2649 · Pencilan sumber 2–3×'),
    ('Lampu TL 18 Watt', 'buah', 241300.0):
        (52750.0, None, None, 'baris 2656 · Pencilan sumber ≥3×'),
    ('Lampu TL 36 Watt', 'buah', 286000.0):
        (39678.0, None, None, 'baris 2658 · Pencilan sumber ≥3×'),
    ('Lampu TL LED T8 8 Watt (LM800 per pcs)', 'bh', 694638.0):
        (175800.0, None, None, 'baris 3714 · Pencilan sumber ≥3×'),
    ('Lampu TLED 18 Watt', 'buah', 196000.0):
        (84500.0, None, None, 'baris 2657 · Pencilan sumber 2–3×'),
    ('Lampu TLED 36 Watt', 'buah', 312000.0):
        (45736.0, None, None, 'baris 2659 · Pencilan sumber ≥3×'),
    ('Lem Aibon', 'kg', 127650.0):
        (57000.0, None, None, 'baris 2992 · Pencilan sumber 2–3×'),
    ('Lem vinyl', 'kg', 195500.0):
        (92000.0, None, None, 'baris 2995 · Pencilan sumber 2–3×'),
    ('Lethering akrilik tinggi 25 tebal 5 cm', 'buah', 150000.0):
        (65000.0, None, None, 'baris 2998 · Pencilan sumber 2–3×'),
    ('Lethering akrilik tinggi 45 tebal 20 cm', 'buah', 699300.0):
        (102450.0, None, None, 'baris 2999 · Pencilan sumber ≥3×'),
    ('LG VRV System to KNX Interface 64 Input', 'unit', 49000000.0):
        (9417890.0, None, None, 'baris 3807 · Pencilan sumber ≥3×'),
    ('License Plus Base for DIP AIO 7000', 'unit', 13477500.0):
        (6447350.0, None, None, 'baris 3774 · Pencilan sumber 2–3×'),
    ('Linggis (baja keras)', 'buah', 55000.0):
        (26000.0, None, None, 'baris 3536 · Pencilan sumber 2–3×'),
    ('Listplank GRC lebar 20 cm', "m'", 36600.0):
        (15750.0, None, None, 'baris 1655 · Pencilan sumber 2–3×'),
    ('Listplank GRC lebar 30 cm', "m'", 67350.0):
        (23333.0, None, None, 'baris 1656 · Pencilan sumber 2–3×'),
    ('Logo PU Akrilik 40x40 cm', 'buah', 2074590.0):
        (272500.0, None, None, 'baris 1941 · Pencilan sumber ≥3×'),
    ('Main Switch HUB 12 Port', 'unit', 17663000.0):
        (3222000.0, None, None, 'baris 2762 · Pencilan sumber ≥3×'),
    ('Main Switch HUB 24 Port', 'unit', 2996200.0):
        (1178000.0, None, None, 'baris 2761 · Pencilan sumber 2–3×'),
    ('Marmer', 'buah', 145000.0):
        (59997.0, None, None, 'baris 1745 · Pencilan sumber 2–3×'),
    ('Master Alarm 4 Gas (O, N, A, V)', 'set', 37500000.0):
        (3225000.0, None, None, 'baris 3836 · Pencilan sumber ≥3×'),
    ('Mata bor auger 30 cm', 'hari', 278200.0):
        (125000.0, None, None, 'baris 3429 · Pencilan sumber 2–3×'),
    ('Mata bor auger 40 cm', 'hari', 321000.0):
        (125000.0, None, None, 'baris 3430 · Pencilan sumber 2–3×'),
    ('Material Huruf', 'cm', 125000.0):
        (16000.0, None, None, 'baris 3603 · Pencilan sumber ≥3×'),
    ('MDF 2 x 10 Pair', 'Unit', 1194100.0):
        (139250.0, None, None, 'baris 2754 · Pencilan sumber ≥3×'),
    ('Medical Gas Compressed Air System (A), 2x7.5 kW, Duplex, Oil Free', 'unit', 106880428.0):
        (44693832.0, None, None, 'baris 3834 · Pencilan sumber 2–3×'),
    ('Medical Gas Manifold Oxygen (O), 2x10 Cyl.', 'unit', 73156000.0):
        (13976300.0, None, None, 'baris 3832 · Pencilan sumber ≥3×'),
    ('Medical Gas Vacuum Pump system (V), 2x5.5 kW, Duplex, Oil Sealed', 'unit', 633870407.0):
        (62262124.0, None, None, 'baris 3835 · Sumber saling bertentangan'),
    ('Medical Gas Wall Mounted Outlet Compressed Air (A), pin index, push type', 'buah', 1700000.0):
        (845000.0, None, None, 'baris 3841 · Pencilan sumber 2–3×'),
    ('Mesin poles', 'hari', 500000.0):
        (250000.0, None, None, 'baris 3437 · Pencilan sumber 2–3×'),
    ('Mesin trowel', 'jam', 300000.0):
        (150000.0, None, None, 'baris 3438 · Pencilan sumber 2–3×'),
    ('Metal Hollow 20x40 mm', "m'", 30000.0):
        (15000.0, None, None, 'baris 2214 · Pencilan sumber 2–3×'),
    ('Metal Panel 600 x 1200 mm', 'm2', 70281.5):
        (21667.0, None, None, 'baris 3596 · Pencilan sumber ≥3×'),
    ('Middleware & VoD Server c/w IPTV Application W MONITOR', 'unit', 477900328.0):
        (51586182.0, None, None, 'baris 3784 · Pencilan sumber ≥3×'),
    ('Mini Monitor Module Generator', 'unit', 2950846.0):
        (793428.0, None, None, 'baris 3757 · Pencilan sumber ≥3×'),
    ('Minyak bekisting', 'liter', 85000.0):
        (37900.0, None, None, 'baris 2180 · Pencilan sumber 2–3×'),
    ('Mortar Acian Bata Ringan', 'zak', 107635.0):
        (74650.0, None, None, 'baris 3002 · Bahan utama 1,3–2×'),
    ('Mortar siap pakai', 'kg', 42800.0):
        (4116.0, None, None, 'baris 3005 · Satuan/konversi keliru'),
    ('Mortar Skimcoat', 'kg', 82348.0):
        (2059.0, None, None, 'baris 3006 · Satuan/konversi keliru'),
    ('Mozaik porselen 15 x 15 cm', 'm2', 357777.78):
        (80500.0, None, None, 'baris 1751 · Pencilan sumber ≥3×'),
    ('Multiplek tebal 12 mm', 'lembar', 239233.0):
        (172000.0, None, None, 'baris 391 · Bahan utama 1,3–2×'),
    ('Multiplek tebal 4 mm', 'lembar', 131000.0):
        (91520.0, None, None, 'baris 389 · Bahan utama 1,3–2×'),
    ('Mur baut 1/2" x 4"', 'bh', 11322.0):
        (5294.0, None, None, 'baris 2225 · Pencilan sumber 2–3×'),
    ('Mur baut 5/8" x 4"', 'bh', 33000.0):
        (15883.0, None, None, 'baris 2226 · Pencilan sumber 2–3×'),
    ('Mur baut kabel tray', 'buah', 3200.0):
        (1500.0, None, None, 'baris 2533 · Pencilan sumber 2–3×'),
    ('Mur baut M8 steinless', 'bh', 10600.0):
        (3950.0, None, None, 'baris 2227 · Pencilan sumber 2–3×'),
    ('Mur brons ronsel', 'kg', 150000.0):
        (45111.0, None, None, 'baris 2232 · Pencilan sumber ≥3×'),
    ('Network Video Recorder (NVR) Kapasitas 32 Chanel', 'unit', 14923000.0):
        (4153000.0, None, None, 'baris 2716 · Pencilan sumber ≥3×'),
    ('Nok setel rata 105 cm', 'lembar', 418900.0):
        (66600.0, None, None, 'baris 1607 · Pencilan sumber ≥3×'),
    ('Nok setel rata 108 cm', 'lembar', 536100.0):
        (81880.0, None, None, 'baris 1608 · Pencilan sumber ≥3×'),
    ('Nok setel rata 92 cm', 'lembar', 364200.0):
        (36088.0, None, None, 'baris 1609 · Pencilan sumber ≥3×'),
    ('Nok stel gelombang 105 cm', 'lembar', 120000.0):
        (39164.0, None, None, 'baris 1611 · Pencilan sumber ≥3×'),
    ('Nurse Call Master Station', 'ls', 36000000.0):
        (7439444.0, None, None, 'baris 3623 · Pencilan sumber ≥3×'),
    ('Operator Console', 'unit', 28589000.0):
        (13182775.0, None, None, 'baris 3779 · Pencilan sumber 2–3×'),
    ('Operator pompa', 'OH', 130000.0):
        (217045.42, None, None, 'baris 48 · Upah di bawah dasar UMK'),
    ('OTB', 'Unit', 1750000.0):
        (349450.0, None, None, 'baris 2771 · Pencilan sumber ≥3×'),
    ('Outdoor Air Processing Kap. 38.200 Btu/h', 'unit', 75000000.0):
        (27654000.0, None, None, 'baris 2814 · Pencilan sumber 2–3×'),
    ('Paku 12 cm', 'buah', 1200.0):
        (668.0, None, None, 'baris 1514 · Bahan utama 1,3–2×'),
    ('Paku Beton 5 cm', 'buah', 1127.0):
        (440.0, None, None, 'baris 1524 · Pencilan sumber 2–3×'),
    ('Paku pancing 6x23', 'kg', 85700.0):
        (40415.0, None, None, 'baris 1526 · Pencilan sumber 2–3×'),
    ('Paku sekrup (buah)', 'buah', 300.0):
        (147.0, None, None, 'baris 1530 · Pencilan sumber 2–3×'),
    ('Paku Tripleks', 'kg', 52600.0):
        (24500.0, None, None, 'baris 1522 · Pencilan sumber 2–3×'),
    ('Palem Rumpun (Palem Waregu) di Polybag 11 Liter', 'Polybag', 344643.0):
        (75000.0, None, None, 'baris 3199 · Pencilan sumber ≥3×'),
    ('Panel Heat Pump Standar', 'unit', 9000000.0):
        (3535730.0, None, None, 'baris 3972 · Pencilan sumber 2–3×'),
    ('Panel Kontrol Power Chiller termasuk material bantu', 'unit', 6175000.0):
        (1775000.0, None, None, 'baris 2582 · Pencilan sumber ≥3×'),
    ('Panel Power AC termasuk material bantu', 'unit', 30762500.0):
        (2075000.0, None, None, 'baris 2580 · Pencilan sumber ≥3×'),
    ('Panel Power AHU termasuk material bantu', 'unit', 12077780.0):
        (5922200.0, None, None, 'baris 2579 · Pencilan sumber 2–3×'),
    ('Panel Power Chiller termasuk material bantu', 'unit', 5644300.0):
        (2015000.0, None, None, 'baris 2581 · Pencilan sumber 2–3×'),
    ('Papan semen', 'm2', 165000.0):
        (73667.0, None, None, 'baris 1658 · Pencilan sumber 2–3×'),
    ('Paper tape hardboard', "m'", 16533.0):
        (1392.0, None, None, 'baris 1852 · Pencilan sumber ≥3×'),
    ('Partisi urinoir', 'buah', 1874000.0):
        (912396.0, None, None, 'baris 2066 · Pencilan sumber 2–3×'),
    ('Pasir beton', 'kg', 920.0):
        (312.0, None, None, 'baris 322 · Pencilan sumber 2–3×'),
    ('Pasir beton (quarry)', 'm3', 436800.0):
        (191675.0, None, None, 'baris 327 · Pencilan sumber 2–3×'),
    ('Pasir Pasang / Pasir Plester Halus', 'karung', 34900.0):
        (25000.0, None, None, 'baris 3728 · Bahan utama 1,3–2×'),
    ('Pasir Silika', 'kg', 108000.0):
        (4196.0, None, None, 'baris 4021 · Pencilan sumber ≥3×'),
    ('Patch Cord', 'Unit', 29500.0):
        (12750.0, None, None, 'baris 2766 · Pencilan sumber 2–3×'),
    ('Patch Panel UTP Cat 6 4 Port', 'unit', 5961900.0):
        (113950.0, None, None, 'baris 2713 · Pencilan sumber ≥3×'),
    ('Pekerjaan Elevator Roomless Tipe Bed Lift', 'unit', 1100000000.0):
        (13544500.0, None, None, 'baris 3855 · Pencilan sumber ≥3×'),
    ('Pekerjaan Elevator Tipe Servic dan Pengunjung Lift', 'unit', 750000000.0):
        (4042500.0, None, None, 'baris 3854 · Pencilan sumber ≥3×'),
    ('Pelat Tembaga Murni', 'bh', 585000.0):
        (133500.0, None, None, 'baris 3723 · Pencilan sumber ≥3×'),
    ('Pelindung Lampu', 'unit', 127300.0):
        (38000.0, None, None, 'baris 2638 · Pencilan sumber ≥3×'),
    ('Pemasangan 1 Unit Kabel Tray (Horizontal) 600 x 100 mm TRC OCP', 'Unit', 577000.0):
        (157500.0, None, None, 'baris 2444 · Pencilan sumber ≥3×'),
    ('Pemasangan 1 Unit PABX Kap: 1 Line 10 Extension', 'Unit', 66344919.0):
        (2261464.0, None, None, 'baris 2755 · Pencilan sumber ≥3×'),
    ('Pemasangan 1 Unit PABX Kap: 1 Line 8 Extension', 'Unit', 24294570.0):
        (1742819.0, None, None, 'baris 2756 · Pencilan sumber ≥3×'),
    ('Pembantu driller', 'OH', 130000.0):
        (206513.24, None, None, 'baris 49 · Upah di bawah dasar UMK'),
    ('Pembantu mekanik alat berat', 'OH', 130000.0):
        (206513.24, None, None, 'baris 50 · Upah di bawah dasar UMK'),
    ('Pemipaan Polipropeline (PPR) PN-10 dia. 90 mm', 'm1', 585000.0):
        (162716.0, None, None, 'baris 3913 · Pencilan sumber ≥3×'),
    ('Pen Kuningan titik acuan', 'buah', 22500.0):
        (10000.0, None, None, 'baris 1749 · Pencilan sumber 2–3×'),
    ('Pengelasan', 'cm', 10000.0):
        (425.0, None, None, 'baris 3576 · Pencilan sumber ≥3×'),
    ('Penutup Tanah Widelia di Polybag 0.5 Liter', 'm2', 47540.0):
        (22200.0, None, None, 'baris 3342 · Pencilan sumber 2–3×'),
    ('Penyangga roda gigi', 'bh', 610000.0):
        (235000.0, None, None, 'baris 2235 · Pencilan sumber 2–3×'),
    ('Perapian lokasi kerja', 'ls', 10000000.0):
        (5000000.0, None, None, 'baris 3543 · Pencilan sumber 2–3×'),
    ('Pipa & Fitting High Pressure (PVC/SS)', 'ls', 4500000.0):
        (53724.0, None, None, 'baris 3637 · Pencilan sumber ≥3×'),
    ('Pipa Baja dia. 250 mm', "m'", 3333316.67):
        (1133200.0, None, None, 'baris 711 · Pencilan sumber 2–3×'),
    ('Pipa baja dia. 30 cm', "m'", 4666650.0):
        (1489333.0, None, None, 'baris 1535 · Pencilan sumber ≥3×'),
    ('Pipa Baja dia. 300 mm', "m'", 4666650.0):
        (1489333.0, None, None, 'baris 713 · Pencilan sumber ≥3×'),
    ('Pipa baja dia. 40 cm', "m'", 7833316.67):
        (2302933.0, None, None, 'baris 1536 · Pencilan sumber ≥3×'),
    ('Pipa Baja dia. 400 mm', "m'", 7833316.67):
        (2302933.0, None, None, 'baris 715 · Pencilan sumber ≥3×'),
    ('Pipa Baja dia. 63 mm', "m'", 434373.0):
        (205000.0, None, None, 'baris 693 · Pencilan sumber 2–3×'),
    ('Pipa Baja Karbon, DN. 10" (250 mm)', "m'", 3333316.67):
        (1133200.0, None, None, 'baris 712 · Pencilan sumber 2–3×'),
    ('Pipa Baja Karbon, DN. 12" (300 mm)', "m'", 4666650.0):
        (1489333.0, None, None, 'baris 714 · Pencilan sumber ≥3×'),
    ('Pipa Baja Karbon, DN. 16" (400 mm)', "m'", 7833316.67):
        (2302933.0, None, None, 'baris 716 · Pencilan sumber ≥3×'),
    ('Pipa Baja Karbon, DN. 2-1/2" (65 mm)', "m'", 466200.0):
        (230333.0, None, None, 'baris 702 · Pencilan sumber 2–3×'),
    ('Pipa besi hitam 1 inch', "m'", 171200.0):
        (18749.0, None, None, 'baris 1538 · Pencilan sumber ≥3×'),
    ('Pipa besi hitam 1,5 inch', "m'", 242900.0):
        (34316.0, None, None, 'baris 1539 · Pencilan sumber ≥3×'),
    ('Pipa besi hitam 2 inch', "m'", 316700.0):
        (48750.0, None, None, 'baris 1540 · Pencilan sumber ≥3×'),
    ('Pipa besi hitam 3 inch', "m'", 344000.0):
        (62911.0, None, None, 'baris 1541 · Pencilan sumber ≥3×'),
    ('Pipa Beton dia. 1200 mm', "m'", 9556596.0):
        (1961207.0, None, None, 'baris 1380 · Pencilan sumber ≥3×'),
    ('Pipa Beton dia. 200 mm', "m'", 300000.0):
        (99900.0, None, None, 'baris 1364 · Pencilan sumber ≥3×'),
    ('Pipa Beton dia. 300 mm', "m'", 390000.0):
        (116550.0, None, None, 'baris 1366 · Pencilan sumber ≥3×'),
    ('Pipa Beton dia. 400 mm', "m'", 530000.0):
        (140000.0, None, None, 'baris 1368 · Pencilan sumber ≥3×'),
    ('Pipa Beton dia. 500 mm', "m'", 700000.0):
        (200000.0, None, None, 'baris 1370 · Pencilan sumber ≥3×'),
    ('Pipa Beton dia. 700 mm', "m'", 4324774.0):
        (714270.0, None, None, 'baris 1374 · Pencilan sumber ≥3×'),
    ('Pipa Beton, DN. 12" (300 mm)', "m'", 390000.0):
        (116550.0, None, None, 'baris 1367 · Pencilan sumber ≥3×'),
    ('Pipa Beton, DN. 16" (400 mm)', "m'", 530000.0):
        (140000.0, None, None, 'baris 1369 · Pencilan sumber ≥3×'),
    ('Pipa Beton, DN. 20" (500 mm)', "m'", 700000.0):
        (200000.0, None, None, 'baris 1371 · Pencilan sumber ≥3×'),
    ('Pipa Beton, DN. 28" (700 mm)', "m'", 4324774.0):
        (714270.0, None, None, 'baris 1375 · Pencilan sumber ≥3×'),
    ('Pipa Beton, DN. 48" (1200 mm)', "m'", 9556596.0):
        (1961207.0, None, None, 'baris 1381 · Pencilan sumber ≥3×'),
    ('Pipa Beton, DN. 8" (200 mm)', "m'", 300000.0):
        (99900.0, None, None, 'baris 1365 · Pencilan sumber ≥3×'),
    ('Pipa BS MED CLASS ; DN. 1" (25 mm) + fitting & aksesoris', "m'", 139315.0):
        (49709.0, None, None, 'baris 877 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS ; DN. 1/2" (15 mm) + fitting & aksesoris', "m'", 71481.67):
        (26583.0, None, None, 'baris 873 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS ; DN. 2" (50 mm) + fitting & aksesoris', "m'", 274981.67):
        (131340.0, None, None, 'baris 883 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS ; DN. 3" (80 mm) + fitting & aksesoris', "m'", 458315.0):
        (216993.0, None, None, 'baris 887 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS ; DN. 3/4" (20 mm) + fitting & aksesoris', "m'", 91648.33):
        (33171.0, None, None, 'baris 875 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS ; DN. 4" (100 mm) + fitting & aksesoris', "m'", 678315.0):
        (313812.0, None, None, 'baris 889 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS ; DN. 5" (125 mm) + fitting & aksesoris', "m'", 916648.33):
        (419393.0, None, None, 'baris 891 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS ; DN. 6" (150 mm) + fitting & aksesoris', "m'", 1099981.67):
        (499510.0, None, None, 'baris 893 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS ; DN. 8" (200 mm) + fitting & aksesoris', "m'", 1833315.0):
        (890633.0, None, None, 'baris 895 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS DN. 1-1/2" (40 mm) + fitting & aksesoris', "m'", 201648.33):
        (96048.0, None, None, 'baris 881 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS DN. 1-1/4" (32 mm) + fitting & aksesoris', "m'", 183315.0):
        (83875.0, None, None, 'baris 879 · Pencilan sumber 2–3×'),
    ('Pipa BS MED CLASS DN. 2-1/2" (65 mm) + fitting & aksesoris', "m'", 366648.33):
        (167622.0, None, None, 'baris 885 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 1-1/2" (40 mm) + fitting & aksesoris', "m'", 256648.33):
        (103712.0, None, None, 'baris 907 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 1-1/4" (32 mm) + fitting & aksesoris', "m'", 219981.67):
        (87358.0, None, None, 'baris 906 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 1/2" (15 mm) + fitting & aksesoris', "m'", 89815.0):
        (34118.0, None, None, 'baris 904 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 2" (50 mm) + fitting & aksesoris', "m'", 348315.0):
        (138398.0, None, None, 'baris 908 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 2-1/2" (65 mm) + fitting & aksesoris', "m'", 549981.67):
        (219798.0, None, None, 'baris 909 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 3" (80 mm) + fitting & aksesoris', "m'", 769981.67):
        (286257.0, None, None, 'baris 910 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 3/4" (20 mm) + fitting & aksesoris', "m'", 109981.67):
        (44953.0, None, None, 'baris 905 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 4" (100 mm) + fitting & aksesoris', "m'", 777000.0):
        (332000.0, None, None, 'baris 911 · Pencilan sumber 2–3×'),
    ('Pipa BS SCH 40 ; DN. 8" (200 mm) + fitting & aksesoris', "m'", 5115879.0):
        (832500.0, None, None, 'baris 914 · Pencilan sumber ≥3×'),
    ('Pipa DCI dia. 100 mm', "m'", 1670000.0):
        (538080.0, None, None, 'baris 1335 · Pencilan sumber ≥3×'),
    ('Pipa DCI dia. 125 mm', "m'", 2004000.0):
        (645696.0, None, None, 'baris 1337 · Pencilan sumber ≥3×'),
    ('Pipa DCI dia. 150 mm', "m'", 2785000.0):
        (901750.0, None, None, 'baris 1339 · Pencilan sumber ≥3×'),
    ('Pipa DCI dia. 200 mm', "m'", 4991000.0):
        (1663900.0, None, None, 'baris 1341 · Pencilan sumber 2–3×'),
    ('Pipa DCI dia. 250 mm', "m'", 7570000.0):
        (1490533.0, None, None, 'baris 1343 · Pencilan sumber ≥3×'),
    ('Pipa DCI dia. 300 mm', "m'", 14250000.0):
        (4750000.0, None, None, 'baris 1345 · Pencilan sumber ≥3×'),
    ('Pipa DCI, DN. 10" (250 mm)', "m'", 7570000.0):
        (1490533.0, None, None, 'baris 1344 · Pencilan sumber ≥3×'),
    ('Pipa DCI, DN. 12" (300 mm)', "m'", 14250000.0):
        (4750000.0, None, None, 'baris 1346 · Pencilan sumber ≥3×'),
    ('Pipa DCI, DN. 4" (100 mm)', "m'", 1670000.0):
        (538080.0, None, None, 'baris 1336 · Pencilan sumber ≥3×'),
    ('Pipa DCI, DN. 5" (125 mm)', "m'", 2404800.0):
        (774835.0, None, None, 'baris 1338 · Pencilan sumber ≥3×'),
    ('Pipa DCI, DN. 6" (150 mm)', "m'", 2785000.0):
        (901750.0, None, None, 'baris 1340 · Pencilan sumber ≥3×'),
    ('Pipa DCI, DN. 8" (200 mm)', "m'", 4991000.0):
        (1663900.0, None, None, 'baris 1342 · Pencilan sumber 2–3×'),
    ('Pipa galvanis medium B Ø 1/2" panjang 6 m', "m'", 183400.0):
        (31640.0, None, None, 'baris 747 · Pencilan sumber ≥3×'),
    ('Pipa HDPE dia. 1200 mm', "m'", 16820160.0):
        (3645619.0, None, None, 'baris 679 · Pencilan sumber ≥3×'),
    ('Pipa HDPE dia. 15 mm', "m'", 88293.0):
        (8232.0, None, None, 'baris 681 · Pencilan sumber ≥3×'),
    ('Pipa HDPE dia. 800 mm', "m'", 9184336.0):
        (2346346.0, None, None, 'baris 671 · Pencilan sumber ≥3×'),
    ('Pipa HDPE, DN. 1/2" (15 mm)', "m'", 88293.0):
        (8232.0, None, None, 'baris 682 · Pencilan sumber ≥3×'),
    ('Pipa HDPE, DN. 28" (710 mm)', "m'", 9184336.0):
        (2410800.0, None, None, 'baris 700 · Pencilan sumber ≥3×'),
    ('Pipa HDPE, DN. 32" (800 mm)', "m'", 9184336.0):
        (2346346.0, None, None, 'baris 672 · Pencilan sumber ≥3×'),
    ('Pipa HDPE, DN. 48" (1200 mm)', "m'", 16820160.0):
        (3645619.0, None, None, 'baris 680 · Pencilan sumber ≥3×'),
    ('Pipa HDPE, DN. 9" (225 mm)', "m'", 2325600.0):
        (1016650.0, None, None, 'baris 697 · Pencilan sumber 2–3×'),
    ('Pipa Konduit PVC', 'btg', 95000.0):
        (45500.0, None, None, 'baris 3716 · Pencilan sumber 2–3×'),
    ('Pipa PVC AW ; DN. 1- 1/2" (40 mm) + fitting & aksesoris', "m'", 38725.0):
        (24888.0, None, None, 'baris 424 · Bahan utama 1,3–2×'),
    ('PIPA PVC AW ; DN. 1- 1/2" (40 mm) dan aksesoris', "m'", 38725.0):
        (23703.0, None, None, 'baris 423 · Bahan utama 1,3–2×'),
    ('Pipa PVC AW ; DN. 1- 1/4" (32 mm) + fitting & aksesoris', "m'", 53400.0):
        (20463.0, None, None, 'baris 427 · Pencilan sumber 2–3×'),
    ('Pipa PVC AW ; DN. 10" (250 mm) + fitting & aksesoris', "m'", 1128750.0):
        (787820.0, None, None, 'baris 458 · Bahan utama 1,3–2×'),
    ('Pipa PVC AW ; DN. 12" (300 mm) + fitting & aksesoris', "m'", 1474800.0):
        (1019380.0, None, None, 'baris 429 · Bahan utama 1,3–2×'),
    ('Pipa PVC AW Ø 1-1/4"', "m'", 58841.0):
        (19925.0, None, None, 'baris 425 · Pencilan sumber 2–3×'),
    ('Pipa PVC AW Ø 10"', "m'", 505000.0):
        (240038.0, None, None, 'baris 421 · Pencilan sumber 2–3×'),
    ('Pipa PVC AW Ø 12"', "m'", 737400.0):
        (509690.0, None, None, 'baris 428 · Bahan utama 1,3–2×'),
    ('Pipa PVC AW Ø 2"', "m'", 38850.0):
        (28450.0, None, None, 'baris 434 · Bahan utama 1,3–2×'),
    ('Pipa PVC biopori', 'Btg', 138750.0):
        (88800.0, None, None, 'baris 4025 · Bahan utama 1,3–2×'),
    ('Pipa PVC D ; DN. 1-1/2" (40 mm) + fitting & aksesoris', "m'", 41136.6):
        (28900.0, None, None, 'baris 460 · Bahan utama 1,3–2×'),
    ('Pipa PVC D ; DN. 1-1/4" (32 mm) + fitting & aksesoris', "m'", 39000.0):
        (23900.0, None, None, 'baris 462 · Bahan utama 1,3–2×'),
    ('Pipa PVC D ; DN. 10" (250 mm) + fitting & aksesoris', "m'", 564375.0):
        (393910.0, None, None, 'baris 457 · Bahan utama 1,3–2×'),
    ('Pipa PVC D ; DN. 6" (150 mm) + fitting & aksesoris', "m'", 412021.0):
        (308782.0, None, None, 'baris 480 · Bahan utama 1,3–2×'),
    ('Pipa PVC D ; DN. 8" (200 mm) + fitting & aksesoris', "m'", 453627.6):
        (271838.0, None, None, 'baris 482 · Bahan utama 1,3–2×'),
    ('Pipa PVC D Ø 1-1/2"', "m'", 24198.0):
        (17000.0, None, None, 'baris 459 · Bahan utama 1,3–2×'),
    ('Pipa PVC D Ø 1-1/4"', "m'", 32500.0):
        (23900.0, None, None, 'baris 461 · Bahan utama 1,3–2×'),
    ('Pipa PVC D Ø 10"', "m'", 537500.0):
        (358100.0, None, None, 'baris 456 · Bahan utama 1,3–2×'),
    ('Pipa PVC D Ø 4"', "m'", 87500.0):
        (51338.0, None, None, 'baris 475 · Bahan utama 1,3–2×'),
    ('Pipa PVC D Ø 6"', "m'", 412021.0):
        (237525.0, None, None, 'baris 479 · Bahan utama 1,3–2×'),
    ('Pipa PVC D Ø 8"', "m'", 378023.0):
        (226532.0, None, None, 'baris 481 · Bahan utama 1,3–2×'),
    ('Pipa PVC dia. 300 mm', "m'", 1090750.0):
        (789750.0, None, None, 'baris 565 · Bahan utama 1,3–2×'),
    ('Pipa PVC tipe D Ø 2"', "m'", 48731.0):
        (18000.0, None, None, 'baris 413 · Pencilan sumber 2–3×'),
    ('Pipa PVC, DN. 12" (300 mm)', "m'", 1090750.0):
        (789750.0, None, None, 'baris 566 · Bahan utama 1,3–2×'),
    ('Pipa PVC, DN. 6" (150 mm)', "m'", 113753.25):
        (86850.0, None, None, 'baris 558 · Bahan utama 1,3–2×'),
    ('Pipa stainless steel diameter 2,5 " panjang 6 m', 'batang', 6950000.0):
        (577500.0, None, None, 'baris 3020 · Pencilan sumber ≥3×'),
    ('Pipa Tembaga B280 1"', "m'", 385524.17):
        (183600.0, None, None, 'baris 492 · Pencilan sumber 2–3×'),
    ('Pipa Vent (Udara)', 'unit', 54900.0):
        (22400.0, None, None, 'baris 3665 · Pencilan sumber 2–3×'),
    ('Pisau Gerinda', 'buah', 59163.0):
        (26529.0, None, None, 'baris 3544 · Pencilan sumber 2–3×'),
    ('Plafon akustik 30x30 cm', 'lembar', 149745.0):
        (65149.0, None, None, 'baris 1662 · Pencilan sumber 2–3×'),
    ('Plamir tembok', 'kg', 98000.0):
        (57720.0, None, None, 'baris 1961 · Bahan utama 1,3–2×'),
    ('Plat besi 3 mm', 'kg', 76826.0):
        (30000.0, None, None, 'baris 2241 · Pencilan sumber 2–3×'),
    ('Plint keramik 10 x 30 cm', 'buah', 5000.0):
        (2061.0, None, None, 'baris 1767 · Pencilan sumber 2–3×'),
    ('Plint keramik 5 x 20 cm', 'buah', 3990.0):
        (1040.0, None, None, 'baris 1757 · Pencilan sumber ≥3×'),
    ('Plint keramik uk. 10-15x20 cm', 'buah', 10000.0):
        (5000.0, None, None, 'baris 1768 · Pencilan sumber 2–3×'),
    ('Plint keramik uk. 10-15x40 cm', 'buah', 5400.0):
        (2061.0, None, None, 'baris 1770 · Pencilan sumber 2–3×'),
    ('Plint keramik uk. 10-15x60 cm', 'buah', 12800.0):
        (2061.0, None, None, 'baris 1771 · Pencilan sumber ≥3×'),
    ('Plint teralux kerang uk. 10-15x40 cm', 'buah', 5400.0):
        (2061.0, None, None, 'baris 1773 · Pencilan sumber 2–3×'),
    ('Plint teralux kerang uk. 10-15x60 cm', 'buah', 12800.0):
        (2061.0, None, None, 'baris 1774 · Pencilan sumber ≥3×'),
    ('Plint ubin PC abu-abu uk. 10-15x20 cm', 'buah', 10000.0):
        (5000.0, None, None, 'baris 1781 · Pencilan sumber 2–3×'),
    ('Plint ubin PC abu-abu uk. 10-15x30 cm', 'buah', 10000.0):
        (5000.0, None, None, 'baris 1782 · Pencilan sumber 2–3×'),
    ('Plint ubin warna uk. 10-15x60 cm', 'buah', 13400.0):
        (4095.0, None, None, 'baris 1790 · Pencilan sumber ≥3×'),
    ('Plug in Busway 1.000A', "m'", 4250000.0):
        (1783845.0, None, None, 'baris 2888 · Pencilan sumber 2–3×'),
    ('Plywood 3 mm', 'lembar', 71429.0):
        (44000.0, None, None, 'baris 399 · Bahan utama 1,3–2×'),
    ('Pohon Besar Beringin', 'buah', 650000.0):
        (300000.0, None, None, 'baris 3132 · Pencilan sumber 2–3×'),
    ('Pohon Bintaro di Polybag 50 Liter', 'Buah', 1776000.0):
        (136000.0, None, None, 'baris 3129 · Pencilan sumber ≥3×'),
    ('Pohon Bintaro di Polybag 75 Liter', 'Buah', 18000000.0):
        (287500.0, None, None, 'baris 3130 · Pencilan sumber ≥3×'),
    ('Pohon Biola Cantik di Polybag 100 Liter', 'Buah', 860540.0):
        (390000.0, None, None, 'baris 3178 · Pencilan sumber 2–3×'),
    ('Pohon Biola Cantik di Polybag 75 Liter', 'Buah', 580052.0):
        (160000.0, None, None, 'baris 3177 · Pencilan sumber ≥3×'),
    ('Pohon Bunga Mentega di Polybag 20 Liter', 'buah', 100000.0):
        (13500.0, None, None, 'baris 3083 · Pencilan sumber ≥3×'),
    ('Pohon Bunga Terompet Kuning di Polybag 20 Liter', 'buah', 85000.0):
        (25000.0, None, None, 'baris 3085 · Pencilan sumber ≥3×'),
    ('Pohon Bungur Sakura di Polybag 20 Liter', 'buah', 180000.0):
        (90000.0, None, None, 'baris 3088 · Pencilan sumber 2–3×'),
    ('Pohon Dracaena ‘Song of India’ di Polybag 25 Liter', 'Buah', 120000.0):
        (25515.0, None, None, 'baris 3095 · Pencilan sumber ≥3×'),
    ('Pohon Flamboyan di Polybag 150 Liter', 'Buah', 2500000.0):
        (850000.0, None, None, 'baris 3151 · Pencilan sumber 2–3×'),
    ('Pohon Flamboyan di Polybag 200 Liter', 'Buah', 2631000.0):
        (1000000.0, None, None, 'baris 3152 · Pencilan sumber 2–3×'),
    ('Pohon Flamboyan di Polybag 50 Liter', 'Buah', 1387500.0):
        (172500.0, None, None, 'baris 3147 · Pencilan sumber ≥3×'),
    ('Pohon Flamboyan di Polybag 75 Liter', 'Buah', 1750000.0):
        (550000.0, None, None, 'baris 3149 · Pencilan sumber ≥3×'),
    ('Pohon Flamboyan Kuning di Polybag 75 Liter', 'Buah', 4388000.0):
        (1450000.0, None, None, 'baris 3153 · Pencilan sumber ≥3×'),
    ('Pohon Janda Merana di Polybag 50 Liter', 'Buah', 18300001.0):
        (460000.0, None, None, 'baris 3154 · Pencilan sumber ≥3×'),
    ('Pohon Jarak Batavia di Polybag 25 Liter', 'Buah', 123751.0):
        (25000.0, None, None, 'baris 3099 · Pencilan sumber ≥3×'),
    ('Pohon Kayu Putih Kuning di Polybag 20 Liter', 'Buah', 55000.0):
        (25000.0, None, None, 'baris 3100 · Pencilan sumber 2–3×'),
    ('Pohon kecil Anggur terompet', 'buah', 8662500.0):
        (90000.0, None, None, 'baris 3107 · Pencilan sumber ≥3×'),
    ('Pohon Mahoni di Polybag 150 Liter', 'Pohon', 3607500.0):
        (475000.0, None, None, 'baris 3122 · Pencilan sumber ≥3×'),
    ('Pohon Pandan Bali Polybag 20 Liter', 'buah', 138750.0):
        (50000.0, None, None, 'baris 3145 · Pencilan sumber 2–3×'),
    ('Pohon Pulai di Polybag 150 Liter', 'buah', 7062000.0):
        (2775000.0, None, None, 'baris 3116 · Pencilan sumber 2–3×'),
    ('Pohon Pulai di Polybag 200 Liter', 'Buah', 34810000.0):
        (1233000.0, None, None, 'baris 3117 · Sumber saling bertentangan'),
    ('Pohon Pulai di Polybag 75 Liter', 'Buah', 7062000.0):
        (748000.0, None, None, 'baris 3114 · Sumber saling bertentangan'),
    ('Pohon sedang Ketapang Kencana', 'buah', 217500.0):
        (87200.0, None, None, 'baris 3119 · Pencilan sumber 2–3×'),
    ('Pohon Thevetia di Polybag 20 Liter', 'buah', 156000.0):
        (74050.0, None, None, 'baris 3140 · Pencilan sumber 2–3×'),
    ('Pohon Trembesi di Polybag 100 Liter', 'buah', 350000.0):
        (22500.0, None, None, 'baris 3136 · Pencilan sumber ≥3×'),
    ('Pohon Trembesi di Polybag 150 Liter', 'Buah', 750000.0):
        (29504.0, None, None, 'baris 3137 · Pencilan sumber ≥3×'),
    ('Pohon Trembesi di Polybag 75 Liter', 'buah', 350000.0):
        (26930.0, None, None, 'baris 3135 · Pencilan sumber ≥3×'),
    ('Pompa booster 150 lpm (vertical in line-packaged)', 'unit', 12091000.0):
        (1573296.0, None, None, 'baris 2068 · Pencilan sumber ≥3×'),
    ('Pompa booster 450 lpm (centrifugal end suction)', 'unit', 9095000.0):
        (3330000.0, None, None, 'baris 2069 · Pencilan sumber 2–3×'),
    ('Pompa Dosing Kapasitas 0.5 lpm + Material bantu dan aksesoris', 'unit', 12100000.0):
        (5300000.0, None, None, 'baris 2080 · Pencilan sumber 2–3×'),
    ('Pompa submesible', 'unit', 6659889.0):
        (2885889.0, None, None, 'baris 3553 · Pencilan sumber 2–3×'),
    ('Pressure Gauge 16 K DN 1” (25 mm) + Material Bantu', 'unit', 450000.0):
        (171700.0, None, None, 'baris 1095 · Pencilan sumber 2–3×'),
    ('Pressure Gauge 16 K DN 3” (80 mm) + Material Bantu', 'unit', 1998000.0):
        (500000.0, None, None, 'baris 1098 · Pencilan sumber ≥3×'),
    ('Pressure Gauge 16 K DN 4” (100 mm) + Material Bantu', 'unit', 4440000.0):
        (500900.0, None, None, 'baris 1099 · Pencilan sumber ≥3×'),
    ('Pressure Gauge 25 K DN 3” (80 mm) + Material Bantu', 'unit', 1476300.0):
        (196300.0, None, None, 'baris 1103 · Pencilan sumber ≥3×'),
    ('Pressure switch + Material Bantu', 'unit', 824175.0):
        (267500.0, None, None, 'baris 1159 · Pencilan sumber ≥3×'),
    ('Priming tank fiber 1.000 liter', 'unit', 13910000.0):
        (2150000.0, None, None, 'baris 2088 · Pencilan sumber ≥3×'),
    ('Priming tank fiber 2.000 liter', 'unit', 19260000.0):
        (5500000.0, None, None, 'baris 2089 · Pencilan sumber ≥3×'),
    ('Profil Aluminium ”T”', "m'", 65000.0):
        (23400.0, None, None, 'baris 2243 · Pencilan sumber 2–3×'),
    ('Profil kaca tebal 6 mm', 'm2', 298000.0):
        (47350.0, None, None, 'baris 2030 · Pencilan sumber ≥3×'),
    ('Profil slimar aluminium', "m'", 348800.0):
        (150000.0, None, None, 'baris 2244 · Pencilan sumber 2–3×'),
    ('PSU 24V DC 2.5A', 'unit', 1999900.0):
        (390500.0, None, None, 'baris 3801 · Pencilan sumber ≥3×'),
    ('PVC Ø 1 1/4" s 10 tekanan nominal 10 bar (1,0 mpa) 4m', 'batang', 132742.0):
        (62783.0, None, None, 'baris 733 · Pencilan sumber 2–3×'),
    ('Rabat beton', 'm3', 517930.0):
        (90094.0, None, None, 'baris 4030 · Pencilan sumber ≥3×'),
    ('Rack Cabinet', 'unit', 8117900.0):
        (1429950.0, None, None, 'baris 2747 · Pencilan sumber ≥3×'),
    ('Rak 19" 12 U Lengkap dengan Power Outlet', 'unit', 4486300.0):
        (2040000.0, None, None, 'baris 2718 · Pencilan sumber 2–3×'),
    ('Ramset', 'buah', 9456.0):
        (3885.0, None, None, 'baris 3024 · Pencilan sumber 2–3×'),
    ('Rangka metal hollow 40.40.2 mm', "m'", 210800.0):
        (22770.0, None, None, 'baris 2246 · Pencilan sumber ≥3×'),
    ('Ray Band 3mm', 'm2', 162500.0):
        (76923.0, None, None, 'baris 2031 · Pencilan sumber 2–3×'),
    ('Reducer Ø 10" x 6" (250 x 150 mm)', 'Bh', 1088000.0):
        (507000.0, None, None, 'baris 1189 · Pencilan sumber 2–3×'),
    ('Reducer Ø 3" x 2" (80 x 50 mm)', 'Bh', 101676.0):
        (50000.0, None, None, 'baris 1193 · Pencilan sumber 2–3×'),
    ('Reduction Air Diverter', 'buah', 13319889.0):
        (635024.0, None, None, 'baris 3872 · Pencilan sumber ≥3×'),
    ('Report Printer', 'unit', 4113800.0):
        (646500.0, None, None, 'baris 2674 · Pencilan sumber ≥3×'),
    ('Residu', 'liter', 78300.0):
        (9500.0, None, None, 'baris 2187 · Sumber saling bertentangan'),
    ('Ring Plat', 'buah', 9000.0):
        (241.0, None, None, 'baris 2231 · Pencilan sumber ≥3×'),
    ('Rockwool tebal 50 mm', 'm2', 420000.0):
        (127500.0, None, None, 'baris 1650 · Pencilan sumber ≥3×'),
    ('roda gigi nanas', 'bh', 1300000.0):
        (271900.0, None, None, 'baris 2247 · Pencilan sumber ≥3×'),
    ('Rolling door aluminium', 'm2', 765100.0):
        (350000.0, None, None, 'baris 2249 · Pencilan sumber 2–3×'),
    ('Rolling door besi', 'm2', 1118200.0):
        (450000.0, None, None, 'baris 2250 · Pencilan sumber 2–3×'),
    ('Roof drain ; DN 12“ (300 mm) + Material Bantu', 'Bh', 2335440.0):
        (899000.0, None, None, 'baris 1135 · Pencilan sumber 2–3×'),
    ('Roof drain ; DN 6“ (150 mm) + Material Bantu', 'Bh', 982958.0):
        (280000.0, None, None, 'baris 1132 · Pencilan sumber ≥3×'),
    ('Rubber seal', "m'", 2732000.0):
        (33300.0, None, None, 'baris 2251 · Pencilan sumber ≥3×'),
    ('Rumput Sintetis', 'm2', 289419.0):
        (125000.0, None, None, 'baris 3583 · Pencilan sumber 2–3×'),
    ('Safety Relief Valve : Diameter 40 mm', 'buah', 16705031.0):
        (2708793.0, None, None, 'baris 3903 · Pencilan sumber ≥3×'),
    ('Sand filter kap. 14 m3/hari', 'unit', 29960000.0):
        (2479968.0, None, None, 'baris 2100 · Pencilan sumber ≥3×'),
    ('Sanding', 'kg', 234500.0):
        (106800.0, None, None, 'baris 1962 · Pencilan sumber 2–3×'),
    ('Screen low carbon', 'm¹', 1968000.0):
        (294083.0, None, None, 'baris 3038 · Pencilan sumber ≥3×'),
    ('Sekat kubikel', 'm2', 2441700.0):
        (1200000.0, None, None, 'baris 2101 · Pencilan sumber 2–3×'),
    ('Self Drilling Screw dia-4 x 16 mm (Roof Bottom Screw)', 'buah', 1700.0):
        (694.0, None, None, 'baris 2953 · Pencilan sumber 2–3×'),
    ('Self Drilling Screw dia-6 x 20 mm (Main Truss Screw)', 'buah', 666.0):
        (220.0, None, None, 'baris 2951 · Pencilan sumber ≥3×'),
    ('Semak Akar wangi di Polybag 5 Liter', 'buah', 36000.0):
        (7500.0, None, None, 'baris 3260 · Sumber saling bertentangan'),
    ('Semak Alang-alang Merah di Polybag 5 Liter', 'Buah', 53221.0):
        (7400.0, None, None, 'baris 3267 · Pencilan sumber ≥3×'),
    ('Semak Bakung Lele di Polybag 5 Liter', 'Buah', 16650.0):
        (7000.0, None, None, 'baris 3272 · Pencilan sumber 2–3×'),
    ('Semak Bromelia di Polybag 11 Liter', 'Buah', 30000.0):
        (11100.0, None, None, 'baris 3277 · Pencilan sumber 2–3×'),
    ('Semak Bunga Iris di Polybag 5 Liter', 'Buah', 27500.0):
        (4000.0, None, None, 'baris 3280 · Pencilan sumber ≥3×'),
    ('Semak Cendrawasih di Polybag 5 Liter', 'Buah', 11000.0):
        (5000.0, None, None, 'baris 3286 · Pencilan sumber 2–3×'),
    ('Semak Dracaena ‘Song of India’ di Polybag 11 Liter', 'Buah', 25530.0):
        (10000.0, None, None, 'baris 3289 · Pencilan sumber 2–3×'),
    ('Semen nat', 'kg', 39738.0):
        (19800.0, None, None, 'baris 1862 · Pencilan sumber 2–3×'),
    ('Semen putih 40 Kg', 'zak', 193900.0):
        (130500.0, None, None, 'baris 1864 · Tidak konsisten antarharga'),
    ('Seng gelombang 3x6 inch', 'lembar', 155400.0):
        (87700.0, None, None, 'baris 1617 · Bahan utama 1,3–2×'),
    ('Seng gelombang bjls 0.40 panjang 180 cm', 'lembar', 196200.0):
        (130200.0, None, None, 'baris 1622 · Bahan utama 1,3–2×'),
    ('Seng gelombang bjls 28', 'lembar', 96000.0):
        (67000.0, None, None, 'baris 1623 · Bahan utama 1,3–2×'),
    ('Seng gelombang bljs 30', 'lembar', 197000.0):
        (130480.0, None, None, 'baris 1624 · Bahan utama 1,3–2×'),
    ('Seng Pelat 90x180 cm bjls 28', 'lembar', 95200.0):
        (73000.0, None, None, 'baris 1633 · Bahan utama 1,3–2×'),
    ('Seng plat 3x6 inch bjls 28', 'lembar', 95200.0):
        (73000.0, None, None, 'baris 1631 · Bahan utama 1,3–2×'),
    ('Seng plat BJLS 0.28 lebar 55 cm', "m'", 101818.0):
        (71952.0, None, None, 'baris 1628 · Bahan utama 1,3–2×'),
    ('Seng plat BJLS 0.30 lebar 55 cm', "m'", 153500.0):
        (101818.0, None, None, 'baris 1629 · Bahan utama 1,3–2×'),
    ('Sensor Gerak', 'buah', 109900.0):
        (45732.0, None, None, 'baris 2669 · Pencilan sumber 2–3×'),
    ('Sensor pH Meter', 'unit', 21910300.0):
        (2543705.0, None, None, 'baris 2562 · Pencilan sumber ≥3×'),
    ('Sepatu pancang', 'buah', 125000.0):
        (62000.0, None, None, 'baris 3520 · Pencilan sumber 2–3×'),
    ('Sepatu pancang beton', 'buah', 125000.0):
        (62000.0, None, None, 'baris 3521 · Pencilan sumber 2–3×'),
    ('Septic 2', 'unit', 16800001.0):
        (3784472.0, None, None, 'baris 2105 · Pencilan sumber ≥3×'),
    ('Sewa Mesin Hydroseeding 2000L', 'liter', 1500000.0):
        (210737.0, None, None, 'baris 3528 · Pencilan sumber ≥3×'),
    ('Sewa Scaffolding', 'hari', 75000.0):
        (35000.0, None, None, 'baris 3480 · Pencilan sumber 2–3×'),
    ('Shower Set', 'unit', 2900000.0):
        (875300.0, None, None, 'baris 1945 · Pencilan sumber ≥3×'),
    ('Sirap kayu', 'buah', 9237.0):
        (3000.0, None, None, 'baris 1638 · Pencilan sumber ≥3×'),
    ('Sirtu (quarry)', 'm3', 211536.0):
        (160598.0, None, None, 'baris 341 · Bahan utama 1,3–2×'),
    ('Sistem Integrasi dengan AC Sistem', 'unit', 3999900.0):
        (1779000.0, None, None, 'baris 3795 · Pencilan sumber 2–3×'),
    ('Sistem Integrasi dengan Genset', 'unit', 9942658.0):
        (3500000.0, None, None, 'baris 3797 · Pencilan sumber 2–3×'),
    ('Sistem Sterilisasi (Lampu UV / Ozon)', 'set', 25000000.0):
        (2549500.0, None, None, 'baris 3638 · Pencilan sumber ≥3×'),
    ('Skrup fixer', 'buah', 1998.0):
        (278.0, None, None, 'baris 3053 · Pencilan sumber ≥3×'),
    ('Socket Conduit 20 mm', 'buah', 12600.0):
        (1044.0, None, None, 'baris 2552 · Pencilan sumber ≥3×'),
    ('Software Monitoring dan Panel Control Unit', 'unit', 130000000.0):
        (50000000.0, None, None, 'baris 2561 · Pencilan sumber 2–3×'),
    ('Solar', 'liter', 25000.0):
        (9800.0, None, None, 'baris 2188 · Pencilan sumber 2–3×'),
    ('Solar (industri)', 'liter', 31651.0):
        (10100.0, None, None, 'baris 2189 · Pencilan sumber ≥3×'),
    ('Sounder Beacon', 'unit', 3999900.0):
        (875000.0, None, None, 'baris 3831 · Pencilan sumber ≥3×'),
    ('Splitter TV 7 Port', 'Unit', 287800.0):
        (176600.0, None, None, 'baris 2781 · Bahan utama 1,3–2×'),
    ('Splitzen 3/4"', 'bh', 245500.0):
        (165000.0, None, None, 'baris 3717 · Bahan utama 1,3–2×'),
    ('Spring knip', 'buah', 120700.0):
        (43500.0, None, None, 'baris 1997 · Pencilan sumber 2–3×'),
    ('Sprinkler Thermatic C02 3,5 Kg', 'unit', 3330000.0):
        (525500.0, None, None, 'baris 533 · Pencilan sumber ≥3×'),
    ('Stamper Kodok 150 kg', 'Hari', 250000.0):
        (83333.0, None, None, 'baris 3485 · Pencilan sumber ≥3×'),
    ('Stamper Smooth_Drum', 'hari', 1000000.0):
        (250000.0, None, None, 'baris 3488 · Pencilan sumber ≥3×'),
    ('Stang draft diameter 2" + mur baut', "m'", 3177306.0):
        (1255500.0, None, None, 'baris 2255 · Pencilan sumber 2–3×'),
    ('Strainer 10 K ; DN 1/2“ (15 mm) + Material Bantu', 'unit', 198000.0):
        (62000.0, None, None, 'baris 994 · Pencilan sumber ≥3×'),
    ('Strainer 10 K ; DN 1“ (25 mm) + Material Bantu', 'unit', 777000.0):
        (331700.0, None, None, 'baris 996 · Pencilan sumber 2–3×'),
    ('Strainer 16 K ; DN 2-1/2“ (65 mm) + Material Bantu', 'unit', 2739100.0):
        (1350000.0, None, None, 'baris 1010 · Pencilan sumber 2–3×'),
    ('Strainer 16 K ; DN 3“ (80 mm) + Material Bantu', 'unit', 3818800.0):
        (1395000.0, None, None, 'baris 1011 · Pencilan sumber 2–3×'),
    ('Strainer 16 K ; DN 4“ (100 mm) + Material Bantu', 'unit', 4917100.0):
        (1650750.0, None, None, 'baris 1012 · Pencilan sumber 2–3×'),
    ('Strainer 16 K ; DN 5“ (125 mm) + Material Bantu', 'unit', 7258900.0):
        (2487000.0, None, None, 'baris 1013 · Pencilan sumber 2–3×'),
    ('Strainer 16 K ; DN 6“ (150 mm) + Material Bantu', 'unit', 9754800.0):
        (3000000.0, None, None, 'baris 1014 · Pencilan sumber ≥3×'),
    ('sulfur', 'kg', 15540000.0):
        (30000.0, None, None, 'baris 3362 · Sumber saling bertentangan'),
    ('System Controller (Mixer Pre Amp + Equalizer)', 'unit', 499212700.0):
        (6413394.0, None, None, 'baris 2740 · Pencilan sumber ≥3×'),
    ('Tabebuya Pink Kecil ( Tabebuia pallida )', 'phn', 2000000.0):
        (150000.0, None, None, 'baris 4047 · Pencilan sumber ≥3×'),
    ('Tabung Filter (Sand & Carbon Filter)', 'unit', 6300000.0):
        (2200000.0, None, None, 'baris 3635 · Pencilan sumber 2–3×'),
    ('Talang galvalum lebar 50 cm tebal 0,4 mm', "m'", 120000.0):
        (41000.0, None, None, 'baris 2261 · Pencilan sumber 2–3×'),
    ('Tali Ijuk', "m'", 1800.0):
        (550.0, None, None, 'baris 3057 · Pencilan sumber ≥3×'),
    ('Tanah biasa (quarry)', 'm3', 150000.0):
        (69026.0, None, None, 'baris 343 · Pencilan sumber 2–3×'),
    ('Tanah Pilihan (quarry - lokasi pekerjaan)', 'm3', 388500.0):
        (179600.0, None, None, 'baris 348 · Pencilan sumber 2–3×'),
    ('Tanah Pilihan (quarry)', 'm3', 192034.0):
        (64387.0, None, None, 'baris 349 · Pencilan sumber 2–3×'),
    ('Tandon Air kap. 2 m3', 'hari', 7506000.0):
        (582500.0, None, None, 'baris 3566 · Pencilan sumber ≥3×'),
    ('Tangki Anti Water Hammer', 'unit', 1532770.0):
        (527250.0, None, None, 'baris 2086 · Pencilan sumber 2–3×'),
    ('Tangki Panel FRP kap. 12 m3', 'unit', 71400000.0):
        (23000000.0, None, None, 'baris 2129 · Pencilan sumber ≥3×'),
    ('Tanki RO, kapasitas : 10 M3 ( Stainless Steel )', 'unit', 150000000.0):
        (24281125.0, None, None, 'baris 3851 · Pencilan sumber ≥3×'),
    ('Tee Ø 12" (300 mm)', 'buah', 2100000.0):
        (728000.0, None, None, 'baris 1428 · Pencilan sumber 2–3×'),
    ('Tee Ø 16" (400 mm)', 'buah', 4300000.0):
        (669968.0, None, None, 'baris 1429 · Pencilan sumber ≥3×'),
    ('Tee Ø 24" (600 mm)', 'buah', 10300000.0):
        (866158.0, None, None, 'baris 1411 · Pencilan sumber ≥3×'),
    ('Tee Ø 28" (700 mm)', 'buah', 15000000.0):
        (918158.0, None, None, 'baris 1412 · Pencilan sumber ≥3×'),
    ('Tee Ø 32" (800 mm)', 'buah', 18000000.0):
        (1086262.0, None, None, 'baris 1413 · Pencilan sumber ≥3×'),
    ('Tee Ø 36" (900 mm)', 'buah', 20000000.0):
        (1191926.0, None, None, 'baris 1414 · Pencilan sumber ≥3×'),
    ('Tee Ø 4" (100 mm)', 'buah', 443520.0):
        (78822.0, None, None, 'baris 1427 · Pencilan sumber ≥3×'),
    ('Tee Ø 40" (1000 mm)', 'buah', 23000000.0):
        (1341036.0, None, None, 'baris 1415 · Pencilan sumber ≥3×'),
    ('Tee Ø 44" (1100 mm)', 'buah', 25500000.0):
        (1566147.0, None, None, 'baris 1416 · Pencilan sumber ≥3×'),
    ('Tenaga Terampil Operator', 'OH', 145000.0):
        (217045.42, None, None, 'baris 52 · Upah di bawah dasar UMK'),
    ('Teralis Besi Strip lengkap dengan accessories', 'M2', 500000.0):
        (169125.0, None, None, 'baris 1464 · Pencilan sumber 2–3×'),
    ('Terminal Box Telepon', 'Set', 824300.0):
        (306000.0, None, None, 'baris 2757 · Pencilan sumber 2–3×'),
    ('Timbal / Plumbum (Pb) Sheet', 'm2', 4107000.0):
        (1750000.0, None, None, 'baris 3683 · Pencilan sumber 2–3×'),
    ('Tissue holder', 'buah', 187401.0):
        (92600.0, None, None, 'baris 2167 · Pencilan sumber 2–3×'),
    ('Trafo 2000KVAR', 'unit', 616050000.0):
        (160000000.0, None, None, 'baris 3690 · Pencilan sumber ≥3×'),
    ('Transfer Tube Grey', 'm', 244806.0):
        (83745.0, None, None, 'baris 3873 · Pencilan sumber 2–3×'),
    ('Transfer Tube Transparent', 'm', 8147000.0):
        (299446.0, None, None, 'baris 3874 · Pencilan sumber ≥3×'),
    ('Tube Settler', 'm2', 296033.0):
        (122100.0, None, None, 'baris 2114 · Pencilan sumber 2–3×'),
    ('Tubes PVC - Diam. 110 MM Transparent', 'm', 1097000.0):
        (300000.0, None, None, 'baris 3881 · Pencilan sumber ≥3×'),
    ('Tukang pemelihara taman (115% Pekerja)', 'OH', 217045.42):
        (237490.0, None, None, 'baris 29 · Tidak konsisten antarharga'),
    ('Tutup biopori', 'Buah', 339001.0):
        (34965.0, None, None, 'baris 4026 · Pencilan sumber ≥3×'),
    ('Tutup U-Ditch 51x60x7 (tipe LD)', 'buah', 906537.0):
        (114800.0, None, None, 'baris 1907 · Pencilan sumber ≥3×'),
    ('Tutup U-Ditch 73x60x14 (tipe HD)', 'buah', 853525.0):
        (413900.0, None, None, 'baris 1913 · Pencilan sumber 2–3×'),
    ('Tutup U-Ditch 94x60x10 (tipe LD)', 'buah', 895141.0):
        (328700.0, None, None, 'baris 1910 · Pencilan sumber 2–3×'),
    ('Ubin granit 30x30 cm', 'buah', 45200.0):
        (16354.0, None, None, 'baris 1800 · Pencilan sumber 2–3×'),
    ('Ubin granit 40x40 cm', 'buah', 56500.0):
        (21645.0, None, None, 'baris 1801 · Pencilan sumber 2–3×'),
    ('Unit Fan Inline Type Kap. 2400, SP ; 1,8 inwg', 'unit', 4691375.0):
        (2323029.0, None, None, 'baris 3936 · Pencilan sumber 2–3×'),
    ('Unit Fan Inline Type Kap. 2800, SP ; 1,4 inwg', 'unit', 9908966.0):
        (4906625.0, None, None, 'baris 3937 · Pencilan sumber 2–3×'),
    ('Unit Fan Wall Ceiling type kap. 100', 'unit', 402467.0):
        (145000.0, None, None, 'baris 3932 · Pencilan sumber 2–3×'),
    ('Unit Fan Wall Ceiling type kap. 200', 'unit', 901786.0):
        (289550.0, None, None, 'baris 3933 · Pencilan sumber ≥3×'),
    ('Unit Fan Wall Ceiling type kap. 300', 'unit', 3239076.0):
        (255000.0, None, None, 'baris 3934 · Pencilan sumber ≥3×'),
    ('Unit Fan Wall type kap. 1000', 'unit', 1561773.0):
        (479000.0, None, None, 'baris 3931 · Pencilan sumber ≥3×'),
    ('Unit RO 180 GPD', 'set', 11822828.0):
        (5638479.0, None, None, 'baris 3852 · Pencilan sumber 2–3×'),
    ('Upgrade Blower Set incl. assesories dari 3 ke 4-Line', 'set', 150000000.0):
        (10499000.0, None, None, 'baris 3857 · Sumber saling bertentangan'),
    ('Upgrade Central Control Unit dan Power Supply Unit dari 3 ke 4', 'buah', 7600000.0):
        (2220315.0, None, None, 'baris 3856 · Pencilan sumber ≥3×'),
    ('UPS 2 KVA 1 Jam', 'unit', 6544000.0):
        (2971000.0, None, None, 'baris 2709 · Pencilan sumber 2–3×'),
    ('UPS 2 KVA 2 Jam', 'unit', 8940000.0):
        (3125000.0, None, None, 'baris 2710 · Pencilan sumber 2–3×'),
    ('Urinoir', 'buah', 3413300.0):
        (1090189.0, None, None, 'baris 2169 · Pencilan sumber ≥3×'),
    ('Valve Ø 1" (25 mm)', 'buah', 1030400.0):
        (84920.0, None, None, 'baris 1398 · Pencilan sumber ≥3×'),
    ('Valve Ø 1-1/4" (32 mm)', 'buah', 3640000.0):
        (463622.0, None, None, 'baris 1399 · Pencilan sumber ≥3×'),
    ('Valve Ø 1/2" (15 mm)', 'buah', 694400.0):
        (285000.0, None, None, 'baris 1396 · Pencilan sumber 2–3×'),
    ('Valve Ø 12" (300 mm)', 'buah', 59829000.0):
        (5625444.0, None, None, 'baris 1385 · Pencilan sumber ≥3×'),
    ('Valve Ø 2-1/2" (65 mm)', 'buah', 5600000.0):
        (1174636.0, None, None, 'baris 1402 · Pencilan sumber ≥3×'),
    ('Valve Ø 3" (80 mm)', 'buah', 5487888.0):
        (1750000.0, None, None, 'baris 1403 · Pencilan sumber ≥3×'),
    ('Valve Ø 3/4" (20 mm)', 'buah', 4031888.0):
        (165750.0, None, None, 'baris 1397 · Pencilan sumber ≥3×'),
    ('Valve Ø 40" (1000 mm)', 'buah', 98500000.0):
        (25500000.0, None, None, 'baris 1393 · Pencilan sumber ≥3×'),
    ('Valve Ø 44" (1100 mm)', 'buah', 130000000.0):
        (18450000.0, None, None, 'baris 1394 · Pencilan sumber ≥3×'),
    ('Valve Ø 48" (1200 mm)', 'buah', 385000000.0):
        (18622480.0, None, None, 'baris 1395 · Pencilan sumber ≥3×'),
    ('Valve Ø 5" (125 mm)', 'buah', 11199888.0):
        (2997000.0, None, None, 'baris 1405 · Pencilan sumber ≥3×'),
    ('Vent cap ; DN 2“ (50 mm) + Material Bantu', 'Bh', 183150.0):
        (88000.0, None, None, 'baris 1142 · Pencilan sumber 2–3×'),
    ('Vent cap ; DN 3“ (80 mm) + Material Bantu', 'Bh', 382062.0):
        (73900.0, None, None, 'baris 1143 · Pencilan sumber ≥3×'),
    ('Vernis', 'liter', 232750.0):
        (104200.0, None, None, 'baris 1963 · Pencilan sumber 2–3×'),
    ('Vibratory plate tamper', 'jam', 250000.0):
        (83333.0, None, None, 'baris 3500 · Pencilan sumber ≥3×'),
    ('Vibratory roller 5-8 ton', 'jam', 488400.0):
        (180000.0, None, None, 'baris 3502 · Pencilan sumber 2–3×'),
    ('Wallpaper', "m'", 360750.0):
        (99800.0, None, None, 'baris 3061 · Pencilan sumber ≥3×'),
    ('Wastafel', 'buah', 985000.0):
        (474000.0, None, None, 'baris 2170 · Pencilan sumber 2–3×'),
    ('Water Meter', 'unit', 950000.0):
        (470870.0, None, None, 'baris 3659 · Pencilan sumber 2–3×'),
    ('Water meter ; DN 1-1/2“ (40 mm) + Material Bantu', 'Bh', 1498000.0):
        (619900.0, None, None, 'baris 1108 · Pencilan sumber 2–3×'),
    ('Wiremesh M12', 'kg', 23280.17):
        (12406.0, None, None, 'baris 1545 · Tidak konsisten antarharga'),
    ('Yellow Green Heat Shrink Tube 12mm', 'm', 40000.0):
        (11090.0, None, None, 'baris 3726 · Pencilan sumber ≥3×'),
    ('Zona Valve 2 Gas (O, V)', 'set', 14800000.0):
        (6813922.0, None, None, 'baris 3843 · Pencilan sumber 2–3×'),
}
