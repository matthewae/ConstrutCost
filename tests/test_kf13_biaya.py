"""KF-13 Ringkasan biaya: biaya langsung, biaya pendukung (konstruksi / pemilik), PPN, pembulatan, terbilang."""

import pytest

from terbilang import terbilang


def test_terbilang():
    assert terbilang(0) == "Nol"
    assert terbilang(11) == "Sebelas"
    assert terbilang(115) == "Seratus lima belas"
    assert terbilang(1_000) == "Seribu"
    assert terbilang(21_500) == "Dua puluh satu ribu lima ratus"
    assert terbilang(1_000_000) == "Satu juta"
    # rekap RAP SMK N 6 Bandung
    assert terbilang(4_383_998_000) == (
        "Empat miliar tiga ratus delapan puluh tiga juta sembilan ratus sembilan puluh delapan ribu"
    )


def test_hitung_ringkasan():
    """Permen PUPR 8/2023: SMKK & mobilisasi masuk nilai konstruksi (dasar PPN); biaya pemilik ditambahkan sesudah PPN."""
    from database.biaya_repository import hitung_ringkasan

    r = hitung_ringkasan(100_000_000, [
        {"uraian": "Perencanaan", "jenis": "persen", "nilai": 4.0},
        {"uraian": "PBG", "jenis": "nilai", "nilai": 2_500_000},
        {"uraian": "Biaya Penerapan SMKK", "jenis": "persen", "nilai": 1.0},
        {"uraian": "Mobilisasi & demobilisasi", "jenis": "nilai", "nilai": 3_000_000},
    ])
    assert [i["jumlah"] for i in r["item_tidak_langsung"]] == [4_000_000, 2_500_000, 1_000_000, 3_000_000]
    assert [i["kelompok"] for i in r["item_tidak_langsung"]] == ["pemilik", "pemilik", "konstruksi", "konstruksi"]
    assert r["pendukung_konstruksi"] == 4_000_000 and r["pendukung_pemilik"] == 6_500_000
    assert r["harga_konstruksi"] == r["jumlah"] == 104_000_000
    assert r["ppn"] == pytest.approx(104_000_000 * 0.11)  # PMK 131/2024: 12% × 11/12
    assert r["total_konstruksi"] == pytest.approx(115_440_000)
    assert r["total"] == pytest.approx(121_940_000)
    assert r["dibulatkan"] == 121_940_000
    assert r["tidak_langsung"] == 10_500_000 and r["ada_smkk"] and r["ada_mobilisasi"]
    assert r["buk"] == pytest.approx(100_000_000 * 0.10 / 1.10)
    assert r["terbilang"].endswith("rupiah")
    assert hitung_ringkasan(1_234_567.89, [])["dibulatkan"] == 1_370_000  # 1.370.370,36 -> ke bawah


def test_crud_dan_validasi(db_sementara):
    from database.biaya_repository import (
        BiayaTidakValid,
        daftar_biaya,
        hapus_biaya,
        ringkasan_biaya,
        tambah_biaya,
        ubah_biaya,
    )
    from database.proyek_repository import create_proyek, delete_proyek, get_proyek

    pid = create_proyek("Uji")
    bid = tambah_biaya(pid, "  Biaya   pengawasan ", "persen", 2.5)
    tambah_biaya(pid, "PBG", "nilai", 1_500_000)
    assert [b["uraian"] for b in daftar_biaya(pid)] == ["Biaya pengawasan", "PBG"]
    ubah_biaya(bid, "Biaya pengawasan", "persen", 3)
    assert daftar_biaya(pid)[0]["nilai"] == 3

    for args, pesan in (
        (("", "persen", 1), "kosong"),
        (("X", "persen", 0), "lebih besar dari nol"),
        (("X", "persen", 150), "100%"),
        (("X", "rupiah", 5), "Jenis"),
        (("X", "nilai", "abc"), "angka"),
    ):
        with pytest.raises(BiayaTidakValid, match=pesan):
            tambah_biaya(pid, *args)

    # proyek tanpa hasil estimasi: biaya langsung 0, persen = 0
    r = ringkasan_biaya(pid)
    assert r["langsung"] == 0 and r["tidak_langsung"] == 1_500_000
    assert get_proyek(pid)["total_rab"] == 0  # belum dihitung

    hapus_biaya(bid)
    assert len(daftar_biaya(pid)) == 1
    delete_proyek(pid)
    assert daftar_biaya(pid) == []


def test_total_proyek_termasuk_biaya_pendukung(db_sementara):
    from conftest import AC20
    from database.biaya_repository import ringkasan_biaya, tambah_biaya
    from database.estimasi_repository import get_total_rab
    from database.proyek_repository import create_proyek, get_proyek
    from estimasi_service import jalankan_estimasi

    pid = create_proyek("AC20", str(AC20))
    jalankan_estimasi(pid)
    langsung = get_total_rab(pid)
    tambah_biaya(pid, "Perencanaan", "persen", 5)
    r = ringkasan_biaya(pid)
    assert r["tidak_langsung"] == pytest.approx(langsung * 0.05)
    # Daftar Proyek menampilkan total yang dibulatkan ke bawah per Rp1.000, sama dengan kartu TOTAL RAB
    assert get_proyek(pid)["total_rab"] == r["dibulatkan"]
    # perencanaan = biaya pendukung pemilik: di luar kontrak konstruksi, tidak dikenai PPN konstruksi
    harap = langsung * 1.11 + langsung * 0.05
    assert r["dibulatkan"] == pytest.approx(harap, abs=1000)
    assert r["dibulatkan"] % 1000 == 0 and r["dibulatkan"] <= harap + 1e-6
    tambah_biaya(pid, "Biaya Penerapan SMKK", "persen", 1)  # pendukung konstruksi: ikut dasar PPN
    harap = langsung * 1.01 * 1.11 + langsung * 0.05
    assert ringkasan_biaya(pid)["dibulatkan"] == pytest.approx(harap, abs=1000)


def test_status_ppn_bukan_pkp_dan_membangun_sendiri():
    from database.biaya_repository import STATUS_PPN, hitung_ringkasan

    biaya = [{"uraian": "SMKK", "jenis": "nilai", "nilai": 1_000_000}]
    pkp, non, kms = (hitung_ringkasan(100_000_000, biaya, s) for s in (1, 0, 2))
    assert pkp["ppn"] == pytest.approx(101_000_000 * 0.11) and pkp["label_ppn"] == "PPN 11%"
    assert non["ppn"] == 0 and non["dibulatkan"] == 101_000_000
    assert kms["ppn"] == pytest.approx(101_000_000 * 0.12 * 0.20)  # PPN KMS 12% × 20% = 2,4%
    assert hitung_ringkasan(100, [], 99)["status_ppn"] == 1  # status tak dikenal -> bawaan PKP
    assert set(STATUS_PPN) == {0, 1, 2}


def test_kelompok_ditebak_untuk_data_lama_dan_dapat_dipilih(db_sementara):
    """Baris biaya dari versi lama (kolom kelompok kosong) dikelompokkan dari uraian; pengguna dapat memilih sendiri."""
    import sqlite3

    from database.biaya_repository import (
        BiayaTidakValid, belum_termasuk, daftar_biaya, kelompok_item, ringkasan_biaya, tambah_biaya, ubah_biaya,
    )
    from database.proyek_repository import create_proyek

    pid = create_proyek("Uji")
    assert not ringkasan_biaya(pid)["ada_smkk"]
    assert any("SMKK" in t for t in belum_termasuk(ringkasan_biaya(pid)))
    conn = sqlite3.connect(db_sementara)
    conn.executemany("INSERT INTO biaya_tidak_langsung (proyek_id, uraian, jenis, nilai, urutan) VALUES (?,?,?,?,?)",
                     [(pid, "Biaya K3 / keselamatan", "nilai", 2_000_000, 1),
                      (pid, "Biaya pengawasan konstruksi", "nilai", 5_000_000, 2)])
    conn.commit()
    conn.close()
    lama = daftar_biaya(pid)
    assert [b["kelompok"] for b in lama] == [None, None]
    assert [kelompok_item(b) for b in lama] == ["konstruksi", "pemilik"]
    r = ringkasan_biaya(pid)
    assert r["ada_smkk"] and r["pendukung_konstruksi"] == 2_000_000 and r["pendukung_pemilik"] == 5_000_000
    bid = tambah_biaya(pid, "Asuransi CAR", "nilai", 1_000_000, "pemilik")  # pilihan pengguna mengalahkan tebakan
    assert daftar_biaya(pid)[-1]["kelompok"] == "pemilik"
    ubah_biaya(bid, "Asuransi CAR", "nilai", 1_000_000, "konstruksi")
    assert daftar_biaya(pid)[-1]["kelompok"] == "konstruksi"
    with pytest.raises(BiayaTidakValid, match="Kelompok"):
        tambah_biaya(pid, "X", "nilai", 1, "lain")


def test_status_ppn_tersimpan_ikut_berkas_dan_urungkan(db_sementara, tmp_path):
    from database.berkas_proyek import buka_berkas, simpan_berkas
    from database.biaya_repository import muat_status_ppn, ringkasan_biaya, simpan_status_ppn
    from database.proyek_repository import create_proyek
    from database.riwayat_repository import potret_proyek, pulihkan_proyek

    pid = create_proyek("Uji")
    assert muat_status_ppn(pid) == 1
    sebelum = potret_proyek(pid)
    assert simpan_status_ppn(pid, 0) and not simpan_status_ppn(pid, 0)
    assert ringkasan_biaya(pid)["label_ppn"] == "PPN 0% (bukan PKP)"
    baru = buka_berkas(simpan_berkas(pid, tmp_path / "uji"))
    assert muat_status_ppn(baru) == 0
    pulihkan_proyek(pid, sebelum)
    assert muat_status_ppn(pid) == 1
