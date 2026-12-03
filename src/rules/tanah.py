"""
Pekerjaan tanah (KF-4): galian, urugan pasir, lantai kerja, dan urugan tanah kembali.

Volume diturunkan dari fondasi yang sudah dihitung rule engine (batu kali, footplate, sumuran,
sloof) dan dari lantai dasar, mengikuti cara hitung RAB konsultan:

    Fondasi batu kali  : galian  = (B_bawah + 2 rk_m + m D) × D × L,   D = H + t_pasir
                         pasir   = B_bawah × t_pasir × L
                         urugan kembali = galian − V_batu_kali − V_pasir
    Footplate          : galian  = D/6 × (A_dasar + 4 A_tengah + A_atas)  (prismoida; tegak: A_dasar × D)
                         A_dasar = (P + 2 rk)(B + 2 rk), sisi atas melebar 2 m D, D = kedalaman dasar + t_lantai_kerja
                         lantai kerja = P × B × t_lantai_kerja
                         urugan kembali = galian − V_footplate − V_lantai_kerja
    Sumuran + poer     : galian  = π d²/4 × H_sumuran + (P + 2 rk)(L + 2 rk) × T_poer
                         urugan kembali = galian poer − V_poer
    Sloof              : pasir   = b × t_pasir × L
    Lantai dasar       : pasir   = A × t_pasir;  rabat beton = A × t_lantai_kerja bila lantai dasar
                         bukan pelat beton

rk = ruang kerja galian tiap sisi (footplate/poer), rk_m = ruang kerja fondasi menerus, m = kemiringan talud
(horizontal per 1 m kedalaman, 0 = tegak). Semua angka asumsi ada di rules/parameter.py.
Pedestal turunan dikurangkan dari urugan kembali footplate turunan (fondasi_kolom.py); pedestal yang dimodelkan
sebagai kolom terpisah tidak dikurangkan (selisih kecil, sisi aman).
Item galian dipilih menurut kedalaman (HSPK 1.2.1.1.1 / 1.2.1.1.4 / 1.2.1.1.6).
"""

import math

from .item import ItemHasil


def _n(x: float, d: int = 3) -> str:
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def kode_galian(kedalaman: float) -> str:
    if kedalaman <= 1.0 + 1e-9:
        return "TNH.GALIAN.1"
    if kedalaman <= 2.0 + 1e-9:
        return "TNH.GALIAN.2"
    return "TNH.GALIAN.3"


def _urug_kembali(galian: float, terisi: float, rincian: str) -> ItemHasil | None:
    sisa = galian - terisi
    if sisa <= 1e-9:
        return None
    return ItemHasil(
        "TNH.URUG.KEMBALI", sisa,
        f"V = V_galian − V_terisi = {_n(galian)} − ({rincian}) = {_n(sisa)} m³",
    )


def _m(p) -> float:
    return max(getattr(p, "kemiringan_galian", 0.0) or 0.0, 0.0)


def _galian_kotak(a: float, b: float, dalam: float, m: float) -> tuple:
    """(volume, uraian) lubang galian persegi a × b di dasar sedalam `dalam`, sisi miring m : 1 (prismoida)."""
    if m <= 1e-9:
        return a * b * dalam, f"{_n(a, 2)} × {_n(b, 2)} × {_n(dalam, 2)}"
    w = m * dalam
    a1, am, a2 = a * b, (a + w) * (b + w), (a + 2 * w) * (b + 2 * w)
    return (dalam / 6 * (a1 + 4 * am + a2),
            f"D/6 × (A_dasar + 4 A_tengah + A_atas) = {_n(dalam, 2)}/6 × ({_n(a1)} + 4 × {_n(am)} + {_n(a2)}), "
            f"talud {_n(m, 2)} : 1")


def fondasi_menerus(B: float, H: float, L: float, V_fondasi: float, p) -> list:
    """Galian, urugan pasir, dan urugan kembali fondasi batu kali (menerus)."""
    rk = getattr(p, "ruang_kerja_galian_menerus", p.ruang_kerja_galian)
    tp, m = p.tebal_pasir_fondasi, _m(p)
    lebar = B + 2 * rk
    dalam = H + tp
    galian = (lebar + m * dalam) * dalam * L  # penampang trapesium: lebar rata-rata = dasar + m D
    pasir = B * tp * L
    talud = f" + {_n(m, 2)} × D" if m > 1e-9 else ""
    out = [
        ItemHasil(kode_galian(dalam), galian,
                  f"V = (B_bawah + 2 × rk{' + m × D' if talud else ''}) × D × L, D = H + t_pasir = "
                  f"({_n(B, 2)} + 2 × {_n(rk, 2)}{talud}) × ({_n(H, 2)} + {_n(tp, 2)}) × {_n(L)} = {_n(galian)} m³"),
        ItemHasil("TNH.PASIR.FONDASI", pasir,
                  f"V = B_bawah × t_pasir × L = {_n(B, 2)} × {_n(tp, 2)} × {_n(L)} = {_n(pasir)} m³"),
    ]
    urug = _urug_kembali(galian, V_fondasi + pasir, f"batu kali {_n(V_fondasi)} + pasir {_n(pasir)}")
    return out + ([urug] if urug else [])


def footplate(P: float | None, B: float | None, t: float, V_fondasi: float, p, v_lk_model: float | None = None) -> list:
    """Galian, lantai kerja, dan urugan kembali fondasi telapak. Bila lantai kerja dimodelkan di bawah fondasi
    (`v_lk_model`), urugan kembali dikurangi volume lantai kerja model (item lantai kerja turunan digantikan model)."""
    rk, lk = p.ruang_kerja_galian, p.tebal_lantai_kerja
    if P and B:
        alas = P * B
        a, b = P + 2 * rk, B + 2 * rk
        uraian_luas = f"(P + 2 rk) × (B + 2 rk) = ({_n(P, 2)} + {_n(2 * rk, 2)}) × ({_n(B, 2)} + {_n(2 * rk, 2)})"
    else:  # bentuk tidak reguler: luas alas dari volume / tebal
        alas = V_fondasi / t
        sisi = math.sqrt(alas)
        a = b = sisi + 2 * rk
        uraian_luas = f"(√A + 2 rk)² = ({_n(sisi, 2)} + {_n(2 * rk, 2)})²"
    dalam = max(p.kedalaman_fondasi_telapak, t) + lk
    galian, uraian_v = _galian_kotak(a, b, dalam, _m(p))
    v_lk = alas * lk
    out = [
        ItemHasil(kode_galian(dalam), galian,
                  f"A_dasar = {uraian_luas} = {_n(a * b)} m²; V = {uraian_v} = {_n(galian)} m³ "
                  f"(D = kedalaman dasar fondasi + lantai kerja, rk = {_n(rk, 2)} m)"),
        ItemHasil("LTK.FONDASI", v_lk, f"V = A_alas × t = {_n(alas)} × {_n(lk, 2)} = {_n(v_lk)} m³"),
    ]
    if v_lk_model:
        urug = _urug_kembali(galian, V_fondasi + v_lk_model,
                             f"footplate {_n(V_fondasi)} + lantai kerja model {_n(v_lk_model)}")
    else:
        urug = _urug_kembali(galian, V_fondasi + v_lk, f"footplate {_n(V_fondasi)} + lantai kerja {_n(v_lk)}")
    return out + ([urug] if urug else [])


def sumuran(d: float, H: float, n: int, P: float, L: float, T: float, p) -> list:
    """Galian sumuran (+ lubang poer) dan urugan kembali sekitar poer, per titik kolom."""
    rk = p.ruang_kerja_galian
    v_tiang = n * math.pi * d**2 / 4 * H
    v_lubang_poer, uraian_poer = _galian_kotak(P + 2 * rk, L + 2 * rk, T, _m(p))
    galian = v_tiang + v_lubang_poer
    out = [ItemHasil(
        kode_galian(H + T), galian,
        f"V = n × π d²/4 × H + V_lubang poer = {n} × π × {_n(d, 2)}²/4 × {_n(H, 2)} + "
        f"[{uraian_poer}] = {_n(galian)} m³ (lubang poer (P + 2 rk)(L + 2 rk), rk = {_n(rk, 2)} m)",
    )]
    v_poer = P * L * T
    urug = _urug_kembali(v_lubang_poer, v_poer, f"poer {_n(v_poer)}")
    if urug:
        urug.rumus = urug.rumus.replace("V_galian", "V_galian poer")
        out.append(urug)
    return out


def sumuran_model(V: float, H: float, p) -> list:
    """Galian lubang sumuran yang dimodelkan: lubang terisi penuh beton sumuran (tanpa urugan kembali)."""
    dalam = p.kedalaman_fondasi_telapak + H
    return [ItemHasil(kode_galian(dalam), V,
                      f"V = volume lubang sumuran = volume sumuran = {_n(V)} m³ (dasar ±{_n(dalam, 2)} m dari muka "
                      f"tanah: kedalaman poer/fondasi {_n(p.kedalaman_fondasi_telapak, 2)} + H {_n(H, 2)})")]


def tiang(V: float, panjang: float) -> list:
    return [ItemHasil(kode_galian(panjang), V, f"V = volume tiang = {_n(V)} m³ (kedalaman {_n(panjang, 2)} m)")]


def pasir_sloof(b: float, L: float, p) -> list:
    v = b * p.tebal_pasir_sloof * L
    return [ItemHasil("TNH.PASIR.SLOOF", v,
                      f"V = b × t_pasir × L = {_n(b, 2)} × {_n(p.tebal_pasir_sloof, 2)} × {_n(L)} = {_n(v)} m³")]


def lantai_dasar(A: float, p, rabat: bool) -> list:
    v = A * p.tebal_pasir_lantai
    out = [ItemHasil("TNH.PASIR.LANTAI", v,
                     f"V = A × t_pasir = {_n(A)} × {_n(p.tebal_pasir_lantai, 2)} = {_n(v)} m³")]
    if rabat:
        r = A * p.tebal_lantai_kerja
        out.append(ItemHasil("LTK.LANTAI", r,
                             f"V = A × t_rabat = {_n(A)} × {_n(p.tebal_lantai_kerja, 2)} = {_n(r)} m³ "
                             "(lantai dasar tidak dimodelkan sebagai pelat beton)"))
    return out
