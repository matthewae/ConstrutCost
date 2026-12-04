"""Data harga default: HSPK Kota Bandung 2027 (update setelah rapat 27 Agustus)."""

import pytest

from database.hspk_bandung_2027 import HSD
from database.koreksi_hspk import AHSP_ASLI, ANALISA_DIKOREKSI
from database.seed_data import ANALISA, BESI_PEKERJAAN, PEMETAAN, SELISIH_DOKUMEN, _ganti_baja


def test_data_hspk_lengkap():
    tipe = {t for t, *_ in HSD}
    assert tipe == {"bahan", "upah", "alat"}
    assert len(HSD) > 3000
    assert ("upah", "Pekerja", "OH", 206513.24) in HSD


@pytest.mark.parametrize("kode", sorted(PEMETAAN))
def test_analisa_hspk_sama_dengan_harga_dokumen(kode):
    """sum(koefisien x harga dasar asli) x 1,10 harus sama dengan harga F di dokumen HSPK (impor data benar),
    kecuali selisih dokumen yang sudah dicatat (SELISIH_DOKUMEN: aplikasi memakai hitungan koefisien)."""
    _nama, _kategori, _satuan, kode_hspk = PEMETAAN[kode]
    _sheet, _uraian, harga_f, komponen = ANALISA[kode_hspk]
    komponen = AHSP_ASLI.get(kode_hspk, komponen)  # sebelum koreksi tinjauan kewajaran harga
    hitungan = sum(k[3] * k[4] for k in komponen) * 1.10
    if kode_hspk in SELISIH_DOKUMEN:
        assert hitungan != pytest.approx(harga_f, abs=1.0)  # catatan masih berlaku
        return
    assert hitungan == pytest.approx(harga_f, abs=1.0)


def test_harga_satuan_aplikasi_sama_dengan_hspk(db_sementara):
    """Setelah seed (harga dasar digabung per nama), harga satuan setiap pekerjaan = hitungan analisa HSPK: harga F
    dokumen, atau hitungan koefisien x harga dasar terkoreksi bila analisa memuat harga yang dikoreksi (dicatat)."""
    from database.harga_repository import daftar_pekerjaan
    from database.seed_data import seed_pekerjaan

    from bahan_bekisting import KAYU_BAWAAN, KODE_BEKISTING, TRIPLEK_BAWAAN, ganti_komponen

    seed_pekerjaan()
    beda = []
    for p in daftar_pekerjaan():
        kode_hspk = PEMETAAN[p["kode_ahsp"]][3]
        f = ANALISA[kode_hspk][2]
        komponen = ANALISA[kode_hspk][3]
        dikoreksi = kode_hspk in ANALISA_DIKOREKSI
        assert ("Harga dasar dikoreksi" in (p["catatan"] or "")) == (
            dikoreksi and any(not g[0].lower().startswith("baja tulangan") or p["kode_ahsp"] not in BESI_PEKERJAAN
                              for g in ANALISA_DIKOREKSI[kode_hspk])), p["kode_ahsp"]
        if dikoreksi or kode_hspk in SELISIH_DOKUMEN:
            f = sum(k[3] * k[4] for k in komponen) * 1.10  # harga = hitungan koefisien x harga dasar terkoreksi
        if p["kode_ahsp"] in BESI_PEKERJAAN:  # pembesian per diameter: baja kelas diganti baja diameter itu
            f = sum(k[3] * k[4] for k in _ganti_baja(komponen, *BESI_PEKERJAAN[p["kode_ahsp"]])) * 1.10
        if p["kode_ahsp"] in KODE_BEKISTING:
            # bekisting: kayu & triplek termurah dan paku sesuai tebal bekisting (bahan_bekisting.py); koefisien HSPK
            komponen, ganti = ganti_komponen(komponen, KAYU_BAWAAN, TRIPLEK_BAWAAN)
            f = sum(k[3] * k[4] for k in komponen) * 1.10
            assert ("Bahan bekisting disesuaikan" in (p["catatan"] or "")) == bool(ganti)
        if abs(p["harga_satuan"] - f) > 1.0:
            beda.append((p["kode_ahsp"], round(p["harga_satuan"]), round(f)))
    assert beda == []


def test_seed_membersihkan_data_placeholder_lama(db_sementara):
    import sqlite3

    from database.seed_data import seed_pekerjaan

    conn = sqlite3.connect(db_sementara)
    conn.execute("INSERT INTO sumber_daya (tipe, nama, satuan, harga, harga_bawaan, sumber) "
                 "VALUES ('bahan', 'Semen PC [PLACEHOLDER]', 'kg', 1500, 1500, 'Placeholder')")
    conn.execute("INSERT INTO sumber_daya (tipe, nama, satuan, harga, harga_bawaan, sumber, diubah_manual) "
                 "VALUES ('bahan', 'Cat lama diubah pengguna', 'kg', 9000, 8000, 'Placeholder', 1)")
    conn.commit()
    seed_pekerjaan()
    nama = {r[0] for r in conn.execute("SELECT nama FROM sumber_daya")}
    assert "Semen PC [PLACEHOLDER]" not in nama
    assert "Cat lama diubah pengguna" in nama  # edit pengguna dipertahankan
