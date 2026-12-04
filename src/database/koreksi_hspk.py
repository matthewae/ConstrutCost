"""
Koreksi data workbook HSPK yang diterapkan di atas modul hasil impor otomatis (hspk_bandung_2027.py).

Modul hasil impor dibuat ulang oleh tools/impor_hspk.py dan tidak boleh diedit manual; koreksi disimpan di sini
supaya tidak hilang saat workbook baru diimpor. Generator menulis pemanggilan terapkan_koreksi() di akhir modul.
Data mentah tidak diubah di file sumbernya: koreksi diterapkan saat modul dimuat.

Koreksi harga (tinjauan kewajaran HSPK 2027):
- Harga dasar yang tidak wajar (lembar Temuan Utama dan Harga Nol berkas tinjauan, koreksi_harga_hspk.py) diganti
  harga rekomendasi (harga pasar) ditambah eskalasi: +10%, atau +15% bila harga HSPK asal >= 2,2x harga pasar
  supaya selisih dengan HSPK tidak terlalu jauh. Upah tanpa eskalasi: rekomendasi upah sudah berdasar UMK 2027.
- Baja tulangan mengikuti daftar harga besi beton per diameter (harga_besi.py) dengan aturan eskalasi yang sama.
  Harga kelas HSPK (BjTP/BjTS < 12 mm dan > 12 mm) = median harga per diameter kelas itu; sumber daya per
  diameter (BESI_DIAMETER) dipakai pekerjaan pembesian per diameter (seed_data.py).
- Koreksi hanya berlaku bila harga di workbook masih sama dengan harga lama yang ditinjau, baik di daftar harga
  dasar (HSD) maupun di komponen analisa (AHSP), supaya harga satuan pekerjaan ikut terkoreksi.
"""

from database.harga_besi import DIAMETER, harga_kelas, harga_pasar, label, nama_bahan
from database.koreksi_harga_hspk import KOREKSI_HARGA

# Satuan pekerjaan: nok/bubung genteng 3.1.1.5-3.1.1.8 tertulis "m2" padahal uraian analisanya "1 m'"
# (nok diukur per meter panjang, sama dengan nok metal / aspal 3.1.3.13-3.1.3.14).
KOREKSI_SATUAN = {k: "m'" for k in ("3.1.1.5", "3.1.1.6", "3.1.1.7", "3.1.1.8")}

# Satuan komponen: analisa aspal AC-BC / AC-WC (7.3.1, 7.3.2) menulis Semen Portland (PC) dalam "lembar" padahal
# harganya Rp2.125 per kg (sama dengan Semen Portland (PC) per kg di analisa lain), sehingga di daftar harga dasar
# muncul semen kedua bersatuan lembar. Koefisien dan harga tidak berubah.
KOREKSI_SATUAN_KOMPONEN = {("7.3.1", "Semen Portland (PC)"): "kg", ("7.3.2", "Semen Portland (PC)"): "kg"}

# ---------------------------------------------------------------- eskalasi harga koreksi
ESKALASI = 0.10           # harga rekomendasi + 10%: antisipasi inflasi / perubahan harga sampai pelaksanaan
ESKALASI_PENCILAN = 0.15  # + 15% bila harga HSPK asal >= AMBANG_PENCILAN x harga pasar
AMBANG_PENCILAN = 2.2
ESKALASI_UPAH = 0.0       # upah: rekomendasi sudah memakai dasar UMK 2027 (kenaikan UMK sudah termasuk)

SUMBER_KOREKSI = "HSPK 2027 dikoreksi (tinjauan kewajaran)"
SUMBER_BESI = "Daftar harga besi beton Des 2026"

# Baja tulangan HSPK -> harga daftar besi: (nama, satuan, harga lama) -> (jenis P/U, "kecil" / "besar" / diameter)
KOREKSI_BESI = {
    ("Baja Tulangan Polos (BjTP) diameter < 12 mm", "kg", 16066.875): ("P", "kecil"),
    ("Baja Tulangan Polos (BjTP) diameter >12 mm", "kg", 18040.0): ("P", "besar"),
    ("Baja Tulangan Sirip (BjTS) diameter < 12 mm", "kg", 23513.5135): ("U", "kecil"),
    ("Baja Tulangan Sirip (BjTS) diameter >12 mm", "kg", 36724.905): ("U", "besar"),
    ("BjTP", "kg", 16066.875): ("P", "kecil"),
    ("BjTS", "kg", 16348.75): ("U", "kecil"),
    ("Tulangan", "kg", 35000.0): ("P", "kecil"),  # sumur resapan 6.2.4.1: diameter tidak disebut, dianggap BjTP < 12
    ("Tie Bar Dia. 16 mm (BjTS)", "kg", 39800.0): ("U", 16),
    ("Dowel Dia. 25 mm (BjTS)", "kg", 59166.6667): ("U", 25),
}
# Bahan baja di analisa pembesian yang digantikan harga per diameter (dasar rasio eskalasi per diameter)
KELAS_ANALISA = {"P": "Baja Tulangan Polos (BjTP) diameter < 12 mm", "U": "Baja Tulangan Sirip (BjTS) diameter >12 mm"}

# Diisi terapkan_koreksi():
# {(tipe, nama, satuan) dinormalkan: (harga lama, harga baru, keterangan)} harga dasar yang dikoreksi
DIKOREKSI = {}
# {kode analisa: [(nama komponen, harga lama, harga baru)]} komponen analisa yang harganya dikoreksi
ANALISA_DIKOREKSI = {}
# {kode analisa: komponen asli} untuk membandingkan dengan harga F dokumen
AHSP_ASLI = {}
# {(jenis, diameter): {"nama", "harga", "pasar", "eskalasi", "keterangan"}} sumber daya baja per diameter
BESI_DIAMETER = {}


def norm(teks: str) -> str:
    return " ".join(str(teks).split()).lower()


def faktor_eskalasi(tipe: str, harga_lama: float, harga_pasar: float) -> float:
    """1 + eskalasi untuk harga koreksi: upah tanpa eskalasi; bahan/alat +15% bila harga HSPK asal >= 2,2x harga
    pasar, selain itu +10%."""
    if tipe == "upah":
        return 1 + ESKALASI_UPAH
    if harga_pasar > 0 and harga_lama >= AMBANG_PENCILAN * harga_pasar:
        return 1 + ESKALASI_PENCILAN
    return 1 + ESKALASI


def _bulat(x: float, f: float = 0.0) -> float:
    """Harga dieskalasi dibulatkan ke rupiah penuh; harga tanpa eskalasi (upah) dipakai apa adanya."""
    return round(x, 2) if f == 1 or x < 100 else float(round(x))


def _persen(f: float) -> str:
    return f"+{(f - 1) * 100:.0f}%"


def _indeks() -> dict:
    """{(nama, satuan): [(harga lama, (harga pasar, satuan baru, eskalasi khusus, keterangan))]} dinormalkan."""
    out = {}
    for (nama, sat, lama), isi in KOREKSI_HARGA.items():
        out.setdefault((norm(nama), norm(sat)), []).append((lama, isi))
    for (nama, sat, lama), (jenis, kelas) in KOREKSI_BESI.items():
        if isinstance(kelas, int):
            pasar, cara = harga_pasar(jenis, kelas)
            ket = f"{label(jenis, kelas)} {cara}"
        else:
            pasar = harga_kelas(jenis, kelas == "kecil")
            baja, kelas_d = ("BjTS" if jenis == "U" else "BjTP"), ("< 12" if kelas == "kecil" else "> 12")
            ket = f"median harga per diameter {baja} {kelas_d} mm"
        out.setdefault((norm(nama), norm(sat)), []).append((lama, (pasar, None, None, f"daftar harga besi: {ket}")))
    return out


def _koreksi(indeks: dict, tipe: str, nama: str, sat: str, harga: float):
    """(harga baru, satuan baru, keterangan) bila (nama, satuan, harga) termasuk koreksi, selain itu None."""
    for lama, (pasar, sat_baru, esk, ket) in indeks.get((norm(nama), norm(sat)), ()):
        if abs(harga - lama) < 0.01:
            f = 1 + esk if esk is not None else faktor_eskalasi(tipe, harga, pasar)
            teks = f"{ket}; harga pasar Rp{pasar:,.0f} {_persen(f)}".replace(",", ".")
            return _bulat(pasar * f, f), sat_baru or sat, teks
    return None


def _besi_diameter(hsd: list) -> None:
    """Sumber daya baja per diameter. Rasio eskalasi dibandingkan dengan harga HSPK asal bahan baja yang digantikan
    di analisa pembesian (BjTP < 12 mm untuk Ø6–Ø10, BjTS > 12 mm untuk D12 ke atas)."""
    asal = {}
    for tipe, nama, sat, h in hsd:
        for jenis, kelas in KELAS_ANALISA.items():
            if norm(nama) == norm(kelas) and norm(sat) == "kg":
                asal.setdefault(jenis, h)
    BESI_DIAMETER.clear()
    for jenis, daftar in DIAMETER.items():
        for d in daftar:
            pasar, cara = harga_pasar(jenis, d)
            if pasar is None:
                continue
            f = faktor_eskalasi("bahan", asal.get(jenis, pasar), pasar)
            BESI_DIAMETER[(jenis, d)] = {
                "nama": nama_bahan(jenis, d), "harga": _bulat(pasar * f, f), "pasar": pasar, "eskalasi": f - 1,
                "keterangan": f"daftar harga besi: {cara}; harga pasar Rp{pasar:,.0f} {_persen(f)}".replace(",", "."),
            }


def terapkan_koreksi(satuan: dict, ahsp: dict, hsd: list | None = None) -> None:
    """Ubah SATUAN, AHSP, dan HSD modul data HSPK di tempat (sekali, saat modul dimuat)."""
    satuan.update(KOREKSI_SATUAN)
    for (kode, nama), sat in KOREKSI_SATUAN_KOMPONEN.items():
        if kode in ahsp:
            sheet, uraian, f, komp = ahsp[kode]
            ahsp[kode] = (sheet, uraian, f, [(t, n, sat if n == nama else s, k, h) for t, n, s, k, h in komp])
    if hsd is None:
        return
    _besi_diameter(hsd)
    indeks = _indeks()
    DIKOREKSI.clear()
    ANALISA_DIKOREKSI.clear()
    AHSP_ASLI.clear()
    for i, (tipe, nama, sat, h) in enumerate(hsd):
        k = _koreksi(indeks, tipe, nama, sat, h)
        if k:
            hsd[i] = (tipe, nama, k[1], k[0])
            DIKOREKSI.setdefault((tipe, norm(nama), norm(k[1])), (h, k[0], k[2]))
    for kode, (sheet, uraian, f, komp) in ahsp.items():
        baru, ganti = [], []
        for t, n, s, koef, h in komp:
            k = _koreksi(indeks, t, n, s, h)
            if k:
                baru.append((t, n, k[1], koef, k[0]))
                ganti.append((n, h, k[0]))
                DIKOREKSI.setdefault((t, norm(n), norm(k[1])), (h, k[0], k[2]))
            else:
                baru.append((t, n, s, koef, h))
        if ganti:
            AHSP_ASLI[kode] = komp
            ANALISA_DIKOREKSI[kode] = ganti
            ahsp[kode] = (sheet, uraian, f, baru)
