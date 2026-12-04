"""Perbaikan temuan tinjauan mendalam (dokumen "Masukan Mendalam CostStruct"): hitung ganda rabat (B1), luas dinding
bruto (B4), ruang eksternal IFC2x3 (B5), lantai dasar dan sumber luas yang transparan (B2, B3), hitung ulang penuh
setelah Ubah Dimensi (B6), keamanan berkas dan ekspor (G1, G2), serta penyempurnaan aturan QTO dan rekap biaya."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def el(**kw):
    """Elemen hasil ekstraksi minimal (kunci sama dengan keluaran ifc_reader)."""
    dasar = dict(global_id=kw.get("nama", "x"), ifc_type="IfcSlab", predefined_type=None, lantai="Lantai 1",
                 elevasi_lantai=0.0, panjang=None, lebar=None, tinggi=None, tebal=None, luas=None, volume=None,
                 keliling=None, kemiringan=None, luas_bukaan=None, eksternal=None, info_lain=None, besi_model=None,
                 info_kolom=None, info_balok=None, info_fondasi=None, kolom_grup=None, sumber_volume="qto")
    dasar.update(kw)
    return dasar


def _total(elemen, parameter=None, awalan=()):
    from rules import proses_semua
    from rules.parameter import PARAMETER_DEFAULT

    _, keluaran, _ = proses_semua(elemen, parameter or PARAMETER_DEFAULT)
    total = {}
    for _, hasil in keluaran:
        for h in hasil:
            if not awalan or h.kode.startswith(awalan):
                total[h.kode] = total.get(h.kode, 0.0) + h.volume
    return total


def _dinding(nama="Dinding A", panjang=10.0, elevasi=0.0, **kw):
    return el(nama=nama, kelas="WALL", ifc_type="IfcWall", panjang=panjang, tinggi=3.0, tebal=0.15,
              luas=panjang * 3.0, volume=panjang * 0.45, elevasi_lantai=elevasi, **kw)


# ---------------------------------------------------------------- B1: rabat di bawah pelat struktur
@pytest.mark.parametrize("tebal_rabat", [0.05, 0.08, 0.10])
def test_rabat_di_bawah_pelat_struktur_tidak_menggandakan_bidang_lantai(tebal_rabat):
    elemen = [
        el(nama="Pelat Lantai Dasar t12", kelas="SLAB", predefined_type="FLOOR", tebal=0.12, luas=100.0, volume=12.0,
           keliling=40.0),
        el(nama=f"Rabat Beton t{tebal_rabat * 100:g}", kelas="SLAB", predefined_type="FLOOR", tebal=tebal_rabat,
           luas=100.0, volume=100.0 * tebal_rabat, keliling=40.0),
        _dinding(),
    ]
    t = _total(elemen)
    assert t["KRM.LANTAI"] == pytest.approx(100.0)
    assert t["PLF.GYPSUM"] == pytest.approx(100.0)
    assert t["PSP.BERSIH"] == pytest.approx(100.0)
    assert t["TNH.PASIR.LANTAI"] == pytest.approx(5.0)
    assert t["BTN.PELAT"] == pytest.approx(12.0)  # rabat tidak dihitung sebagai beton pelat struktur
    assert t["LTK.LANTAI"] == pytest.approx(100.0 * tebal_rabat)


def test_rabat_satu_satunya_alas_lantai_tetap_menjadi_bidang_lantai():
    elemen = [
        el(nama="Rabat Beton t8", kelas="SLAB", predefined_type="FLOOR", tebal=0.08, luas=80.0, volume=6.4,
           keliling=36.0),
        _dinding(),
    ]
    t = _total(elemen)
    assert t["KRM.LANTAI"] == pytest.approx(80.0)
    assert t["PSP.BERSIH"] == pytest.approx(80.0)
    assert "BTN.PELAT" not in t


def test_rabat_di_samping_pelat_struktur_tetap_bidang_lantai():
    """Regresi B1 (model Tipe 120): satu rabat bertulang carport (pelat struktur) tidak boleh membuat rabat ruang dalam
    di sebelahnya dianggap lapisan kerja. Letak dibaca dari denah (kotak dunia) saat ekstraksi."""
    from ifc_reader import _rabat_di_bawah_pelat

    elemen = [
        el(nama="Rabat Beton Bertulang Wiremesh Carport t=7cm", global_id="carport", kelas="SLAB", tebal=0.07,
           luas=40.0, volume=2.8, keliling=26.0),
        el(nama="Rabat Beton Lantai Kerja t=7cm - Ruang Tamu", global_id="tamu", kelas="SLAB", tebal=0.07, luas=60.0,
           volume=4.2, keliling=32.0),
        el(nama="Pelat Lantai Dasar t12", global_id="pelat", kelas="SLAB", tebal=0.12, luas=30.0, volume=3.6,
           keliling=22.0),
        el(nama="Rabat Beton t5 bawah pelat", global_id="bawah", kelas="SLAB", tebal=0.05, luas=30.0, volume=1.5,
           keliling=22.0),
        _dinding(),
    ]
    kotak = {
        "carport": (0, 0, -0.07, 8, 5, 0.0),     # di samping ruang tamu
        "tamu": (8, 0, -0.07, 18, 6, 0.0),
        "pelat": (20, 0, -0.12, 26, 5, 0.0),
        "bawah": (20, 0, -0.17, 26, 5, -0.12),   # tepat di bawah pelat
    }
    _rabat_di_bawah_pelat(elemen, kotak)
    assert [e.get("di_bawah_pelat") for e in elemen[:4]] == [None, False, None, True]
    t = _total(elemen)
    assert t["PSP.BERSIH"] == pytest.approx(40.0 + 60.0 + 30.0)  # carport + ruang tamu + pelat; rabat bawah pelat tidak
    assert t["LTK.LANTAI"] == pytest.approx(60.0 * 0.07 + 30.0 * 0.05)


def test_pelat_lantai_atas_bukan_penutup_rabat_lantai_bawah():
    """Pelat lantai 2 adalah langit-langit ruang di bawahnya: rabat lantai 1 tetap bidang lantai walau denahnya
    bertumpuk (juga bila geometri pelat tanpa penempatan sehingga kotaknya terbaca di elevasi 0)."""
    from ifc_reader import _rabat_di_bawah_pelat

    elemen = [
        el(nama="Rabat Beton t7 - Ruang Tamu", global_id="rabat", kelas="SLAB", tebal=0.07, luas=30.0, volume=2.1),
        el(nama="Pelat Lantai 2 t12", global_id="pelat2", kelas="SLAB", lantai="Lantai 2", elevasi_lantai=3.5,
           tebal=0.12, luas=20.0, volume=2.4),
    ]
    _rabat_di_bawah_pelat(elemen, {"rabat": (0, 0, 0, 15, 2, 0.07), "pelat2": (0, 0, 0, 10, 2, 0.12)})
    assert elemen[0]["di_bawah_pelat"] is False


def test_pelat_cakar_ayam_tidak_menjumlahkan_rabat_di_bawah_pelat():
    from rules.parameter import PARAMETER_DEFAULT, FONDASI_CAKAR
    from dataclasses import replace

    p = replace(PARAMETER_DEFAULT, fondasi_kolom_jenis=FONDASI_CAKAR)
    kolom = [el(nama=f"K{i}", kelas="COLUMN", ifc_type="IfcColumn", lebar=0.3, tebal=0.3, tinggi=3.5, volume=0.315,
                panjang=0.3) for i in range(4)]
    elemen = [
        el(nama="Pelat Lantai t12", kelas="SLAB", predefined_type="FLOOR", tebal=0.12, luas=100.0, volume=12.0,
           keliling=40.0),
        el(nama="Rabat Beton t10", kelas="SLAB", predefined_type="FLOOR", tebal=0.10, luas=100.0, volume=10.0,
           keliling=40.0),
        *kolom,
    ]
    from rules import siapkan_konteks

    siapkan_konteks(elemen, p)
    luas = sum(e.get("luas_cakar") or 0 for e in elemen if e["kelas"] == "SLAB")
    assert luas == pytest.approx(100.0)


# ---------------------------------------------------------------- B4: luas dinding bruto dikurangi bukaan
def _ifc_dinding_bruto(tmp_path):
    import numpy as np
    import ifcopenshell.api as api

    f = api.run("project.create_file", version="IFC4")
    proj = api.run("root.create_entity", f, ifc_class="IfcProject", name="Uji")
    api.run("unit.assign_unit", f, length={"is_metric": True, "raw": "METERS"},
            area={"is_metric": True, "raw": "METERS"}, volume={"is_metric": True, "raw": "METERS"})
    model = api.run("context.add_context", f, context_type="Model")
    body = api.run("context.add_context", f, context_type="Model", context_identifier="Body",
                   target_view="MODEL_VIEW", parent=model)
    site = api.run("root.create_entity", f, ifc_class="IfcSite")
    ged = api.run("root.create_entity", f, ifc_class="IfcBuilding")
    lt = api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Lantai 1")
    lt.Elevation = 0.0
    api.run("aggregate.assign_object", f, products=[site], relating_object=proj)
    api.run("aggregate.assign_object", f, products=[ged], relating_object=site)
    api.run("aggregate.assign_object", f, products=[lt], relating_object=ged)
    w = api.run("root.create_entity", f, ifc_class="IfcWall", name="Dinding Uji")
    api.run("geometry.assign_representation", f, product=w, representation=api.run(
        "geometry.add_wall_representation", f, context=body, length=5, height=3, thickness=0.15))
    api.run("geometry.edit_object_placement", f, product=w, matrix=np.eye(4))
    q = api.run("pset.add_qto", f, product=w, name="Qto_WallBaseQuantities")
    api.run("pset.edit_qto", f, qto=q, properties={"Length": 5.0, "Height": 3.0, "Width": 0.15,
                                                    "GrossSideArea": 15.0, "GrossVolume": 2.25})
    op = api.run("root.create_entity", f, ifc_class="IfcOpeningElement", name="Bukaan")
    api.run("geometry.assign_representation", f, product=op, representation=api.run(
        "geometry.add_wall_representation", f, context=body, length=0.9, height=2.1, thickness=0.3))
    m = np.eye(4)
    m[0, 3], m[1, 3] = 1.0, -0.075
    api.run("geometry.edit_object_placement", f, product=op, matrix=m)
    api.run("feature.add_feature", f, feature=op, element=w)
    d = api.run("root.create_entity", f, ifc_class="IfcDoor", name="Pintu P1")
    d.OverallWidth, d.OverallHeight = 0.9, 2.1
    api.run("feature.add_filling", f, opening=op, element=d)
    api.run("spatial.assign_container", f, products=[w, d], relating_structure=lt)
    path = tmp_path / "bruto.ifc"
    f.write(str(path))
    return path


def test_luas_dinding_bruto_dikurangi_bukaan_dan_rumusnya_jujur(tmp_path):
    from ifc_reader import buka_dan_validasi, ekstrak_elemen
    from rules import proses_semua
    from rules.parameter import PARAMETER_DEFAULT

    info = buka_dan_validasi(str(_ifc_dinding_bruto(tmp_path)))
    elemen, _ = ekstrak_elemen(info.model)
    dinding = next(e for e in elemen if e["kelas"] == "WALL")
    assert dinding["luas_bukaan"] == pytest.approx(1.89)
    assert dinding["luas"] == pytest.approx(15.0 - 1.89)
    assert dinding["sumber_dimensi"]["luas"] == "qto_bruto-bukaan"
    _, keluaran, _ = proses_semua(elemen, PARAMETER_DEFAULT)
    hasil = {h.kode: h for _, hs in keluaran for h in hs}
    assert hasil["DND.BATA"].volume == pytest.approx(13.11)
    assert "A_bruto − A_bukaan = 15,000 − 1,89" in hasil["DND.BATA"].rumus
    assert hasil["PLS.DINDING"].volume == pytest.approx(26.22)


def test_rumus_dinding_qto_bersih_tidak_mengaku_mengurangkan_bukaan():
    from rules.definitions import _luas_dinding
    from rules.parameter import PARAMETER_DEFAULT

    e = _dinding(luas_bukaan=1.89, sumber_dimensi={"luas": "qto"})
    _, rumus = _luas_dinding(e, PARAMETER_DEFAULT)
    assert "sudah terpotong pada luas model" in rumus
    e["sumber_dimensi"] = {"luas": "manual"}
    assert "Ubah Dimensi" in _luas_dinding(e, PARAMETER_DEFAULT)[1]


# ---------------------------------------------------------------- B5: ruang eksternal IFC2x3
@pytest.mark.parametrize("skema,kunci,nilai,dihitung", [
    ("IFC2X3", "InteriorOrExteriorSpace", "EXTERNAL", False),
    ("IFC2X3", "InteriorOrExteriorSpace", "INTERNAL", True),
    ("IFC4", "PredefinedType", "EXTERNAL", False),
    ("IFC4", "PredefinedType", "SPACE", True),
])
def test_ruang_eksternal_tidak_dihitung(skema, kunci, nilai, dihitung):
    import ifcopenshell

    from klasifikasi import klasifikasi

    f = ifcopenshell.file(schema=skema)
    ruang = f.create_entity("IfcSpace", GlobalId=ifcopenshell.guid.new(), Name="Teras", **{kunci: nilai})
    assert (klasifikasi(ruang, "IfcSpace") is not None) is dihitung


# ---------------------------------------------------------------- B2: lantai dasar
def _model_sloof(elev_sloof, nama_sloof="SLOOF"):
    return [
        el(nama="Pedestal", kelas="COLUMN", ifc_type="IfcColumn", lantai=nama_sloof, elevasi_lantai=elev_sloof,
           lebar=0.3, tebal=0.3, tinggi=0.6, volume=0.054),
        _dinding(nama="Dinding Luar", lantai="LANTAI 1", eksternal=True),
        el(nama="Pelat Lantai", kelas="SLAB", lantai="LANTAI 1", tebal=0.12, luas=60.0, volume=7.2),
    ]


@pytest.mark.parametrize("elev,nama", [(-0.60, "SLOOF"), (-0.40, "SLOOF"), (-0.40, "Level -1")])
def test_level_sloof_dekat_muka_tanah_bukan_lantai_dasar(elev, nama):
    from rules import siapkan_konteks

    elemen = _model_sloof(elev, nama)
    k = siapkan_konteks(elemen)
    assert k.elevasi_lantai_dasar == 0.0
    assert k.nama_lantai_dasar == "LANTAI 1"
    assert k.jumlah_lantai == 1
    t = _total(elemen)
    for kode in ("FDN.BATUKALI", "BTN.SLOOF", "PSP.BERSIH", "PSP.BOWPLANK"):
        assert kode in t
    assert any("Lantai dasar: 'LANTAI 1'" in a for a in k.asumsi)


def test_kandidat_lantai_dasar_ganda_diperingatkan():
    from rules import siapkan_konteks

    elemen = _model_sloof(-0.40) + [el(nama="Pelat Sloof", kelas="SLAB", lantai="SLOOF", elevasi_lantai=-0.40,
                                       tebal=0.12, luas=10.0, volume=1.2)]
    k = siapkan_konteks(elemen)
    assert any("di sekitar muka tanah" in w for w in k.peringatan)


def test_lantai_dasar_dapat_ditetapkan_pengguna():
    from dataclasses import replace

    from rules import siapkan_konteks
    from rules.parameter import PARAMETER_DEFAULT

    elemen = _model_sloof(-0.40) + [_dinding(nama="Dinding Lt2", elevasi=3.5, lantai="LANTAI 2")]
    k = siapkan_konteks(elemen, replace(PARAMETER_DEFAULT, elevasi_lantai_dasar=3.5))
    assert k.elevasi_lantai_dasar == 3.5
    assert any("ditetapkan pengguna" in a for a in k.asumsi)
    assert [e["nama"] for e in elemen if e["di_lantai_dasar"]] == ["Dinding Lt2"]


def test_model_tanpa_lantai_diperingatkan():
    from rules import siapkan_konteks

    k = siapkan_konteks([_dinding(elevasi=None, lantai=None)])
    assert k.elevasi_lantai_dasar is None
    assert any("tidak memiliki lantai" in w for w in k.peringatan)


def test_parameter_lantai_dasar_tervalidasi():
    from database.parameter_repository import ParameterTidakValid, teks_nilai, validasi_parameter

    assert validasi_parameter({"elevasi_lantai_dasar": -999.0}) == {"elevasi_lantai_dasar": -999.0}
    assert validasi_parameter({"elevasi_lantai_dasar": -0.4}) == {"elevasi_lantai_dasar": -0.4}
    with pytest.raises(ParameterTidakValid):
        validasi_parameter({"elevasi_lantai_dasar": -500.0})
    assert teks_nilai("elevasi_lantai_dasar", -999.0) == "otomatis"


# ---------------------------------------------------------------- B3: sumber luas lantai per level + peringatan
def _ruang(nama, luas, elevasi=0.0, lantai="LANTAI 1"):
    return el(nama=nama, kelas="SPACE", ifc_type="IfcSpace", luas=luas, keliling=4 * luas ** 0.5,
              elevasi_lantai=elevasi, lantai=lantai)


def test_level_tanpa_penutup_lantai_memakai_luas_ruang():
    from rules import siapkan_konteks

    elemen = [
        _dinding(),
        el(nama="Keramik Lt1", kelas="FLOOR", ifc_type="IfcCovering", predefined_type="FLOORING", luas=60.0),
        _ruang("R1", 60.0),
        _ruang("R2", 50.0, elevasi=3.5, lantai="LANTAI 2"),
    ]
    k = siapkan_konteks(elemen)
    assert k.sumber_lantai == "covering"
    assert k.sumber_lantai_level == {3.5: "ruang"}
    t = _total(elemen)
    assert t["KRM.LANTAI"] == pytest.approx(110.0)  # 60 penutup Lt1 + 50 ruang Lt2 (sebelumnya 60)
    assert any("LANTAI 2" in w and "luas ruang" in w for w in k.peringatan)


def test_penutup_lantai_parsial_diperingatkan():
    from rules import siapkan_konteks

    elemen = [_dinding(), _ruang("R1", 30.0), _ruang("R2", 30.0), _ruang("R3", 30.0),
              el(nama="Keramik KM", kelas="FLOOR", ifc_type="IfcCovering", predefined_type="FLOORING", luas=4.0)]
    k = siapkan_konteks(elemen)
    assert any("hanya 4,00 m²" in w and "90,00 m²" in w for w in k.peringatan)


def test_pekerjaan_tanah_model_menggantikan_turunan_diperingatkan():
    from rules import siapkan_konteks

    elemen = [_dinding(), el(nama="Urugan pasir bawah fondasi", kelas="EARTHWORK", ifc_type="IfcBuildingElementProxy",
                             volume=0.2)]
    k = siapkan_konteks(elemen)
    assert any(w.startswith("TNH.PASIR.FONDASI dimodelkan langsung") for w in k.peringatan)


def test_ruang_atap_bukan_sumber_keramik_dan_plafon():
    elemen = [_dinding(), _ruang("Kamar", 20.0), _ruang("R301 - Roof", 145.0, elevasi=6.0, lantai="Roof")]
    t = _total(elemen)
    assert t["KRM.LANTAI"] == pytest.approx(20.0)
    assert t["PLF.GYPSUM"] == pytest.approx(20.0)


# ---------------------------------------------------------------- B6: Ubah Dimensi = hitung ulang penuh
def _total_db(pid):
    from database.estimasi_repository import _connect

    c = _connect()
    try:
        return {r[0]: round(r[1], 6) for r in c.execute(
            "SELECT p.kode_ahsp, SUM(he.volume_pekerjaan) FROM hasil_estimasi he JOIN pekerjaan p "
            "ON p.id = he.pekerjaan_id WHERE he.proyek_id = ? GROUP BY p.kode_ahsp", (pid,))}
    finally:
        c.close()


def test_ubah_dimensi_menyelaraskan_elemen_lain_dan_mempertahankan_edit_manual(db_sementara):
    from conftest import DUPLEX
    from database.estimasi_repository import _connect, update_volume_estimasi
    from database.proyek_repository import create_proyek
    from estimasi_service import hitung_ulang_dari_elemen, hitung_ulang_elemen, jalankan_estimasi

    pid = create_proyek("Uji B6", str(DUPLEX))
    jalankan_estimasi(pid)
    c = _connect()
    try:
        rows = c.execute(
            "SELECT he.id, he.pekerjaan_id, he.elemen_id, ep.panjang FROM hasil_estimasi he "
            "JOIN elemen_proyek ep ON ep.id = he.elemen_id JOIN pekerjaan p ON p.id = he.pekerjaan_id "
            "WHERE he.proyek_id = ? AND p.kode_ahsp = 'PSP.BOWPLANK' ORDER BY ep.panjang DESC", (pid,)).fetchall()
    finally:
        c.close()
    diubah, lain = rows[0], rows[1]
    update_volume_estimasi(lain["id"], lain["pekerjaan_id"], 12.345)  # edit manual pada dinding lain

    r = hitung_ulang_elemen(diubah["elemen_id"], {"panjang": diubah["panjang"] * 2})
    assert lain["elemen_id"] in r["elemen_lain"]
    c = _connect()
    try:
        v = c.execute("SELECT volume_pekerjaan, diedit_manual FROM hasil_estimasi WHERE elemen_id = ? AND "
                      "pekerjaan_id = ?", (lain["elemen_id"], lain["pekerjaan_id"])).fetchone()
    finally:
        c.close()
    assert (v["volume_pekerjaan"], v["diedit_manual"]) == (pytest.approx(12.345), 1)

    lokal = _total_db(pid)
    hitung_ulang_dari_elemen(pid)  # hitung ulang penuh (volume manual diganti)
    penuh = _total_db(pid)
    beda = {k for k in penuh if k != "PSP.BOWPLANK" and abs(penuh[k] - lokal.get(k, 0)) > 1e-6}
    assert not beda


# ---------------------------------------------------------------- B7: undo aman & satu instans
@pytest.fixture
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def test_riwayat_dikosongkan_saat_harga_diterapkan_dari_luar(db_sementara, qapp):
    from conftest import AC20
    from database.estimasi_repository import update_volume_estimasi
    from database.proyek_repository import create_proyek
    from database.riwayat_repository import potret_proyek
    from estimasi_service import jalankan_estimasi
    from gui.estimasi_page import EstimasiPage

    pid = create_proyek("AC20", str(AC20))
    jalankan_estimasi(pid)
    hal = EstimasiPage(pid, "AC20")
    try:
        r = next(x for x in hal._data if x.get("elemen_id"))
        sebelum = potret_proyek(pid)
        update_volume_estimasi(r["hasil_id"], r["pekerjaan_id"], (r["volume_pekerjaan"] or 1) + 1)
        hal._catat("Ubah volume", sebelum)
        assert hal.riwayat.count() == 1
        hal.kosongkan_riwayat("harga satuan baru diterapkan ke estimasi")
        assert hal.riwayat.count() == 0 and not hal.riwayat.canUndo()
    finally:
        hal.deleteLater()


def test_kunci_satu_instans(tmp_path, qapp):
    from gui.splash_screen import kunci_satu_instans

    pertama = kunci_satu_instans(tmp_path)
    assert pertama is not None
    assert kunci_satu_instans(tmp_path) is None  # instans kedua ditolak
    pertama.unlock()
    kedua = kunci_satu_instans(tmp_path)
    assert kedua is not None
    kedua.unlock()


# ---------------------------------------------------------------- G1: impor berkas .coststruct yang dimanipulasi


def _data_berkas(**ubah):
    from database.berkas_proyek import FORMAT

    data = {
        "format": FORMAT, "versi": 1, "proyek": {"nama_proyek": "Uji Berkas", "tahun_anggaran": "2027"},
        "elemen": [], "tipe_penulangan": [], "biaya_tidak_langsung": [],
        "hasil": [{"id": 1, "kode_pekerjaan": "ZZ.BARU", "elemen_id": None, "volume_pekerjaan": 2.0,
                   "subtotal_biaya": 2000.0}],
        "harga": {"ZZ.BARU": {"nama_pekerjaan": "Pekerjaan baru", "kategori": "Lain", "satuan": "m2", "komponen": [
            {"tipe": "bahan", "nama_komponen": "Bahan uji", "satuan": "m2", "koefisien": 1.0, "harga_satuan": 1000.0},
        ]}},
    }
    data.update(ubah)
    return data


def test_kolom_komponen_dari_berkas_disaring(db_sementara):
    """Nama kolom komponen dari file tidak boleh masuk teks SQL (dulu dipakai apa adanya)."""
    import sqlite3

    from database.berkas_proyek import impor_data

    data = _data_berkas()
    data["harga"]["ZZ.BARU"]["komponen"][0]["harga_satuan) VALUES (1,'bahan','x','m',1,1); --"] = 1
    pid = impor_data(data)
    conn = sqlite3.connect(db_sementara)
    try:
        assert conn.execute("SELECT tahun_anggaran FROM proyek WHERE id = ?", (pid,)).fetchone()[0] == 2027
        komp = conn.execute(
            "SELECT k.nama_komponen, k.harga_satuan FROM komponen_harga k JOIN pekerjaan p ON p.id = k.pekerjaan_id "
            "WHERE p.kode_ahsp = 'ZZ.BARU'"
        ).fetchall()
        assert komp == [("Bahan uji", 1000.0)]
    finally:
        conn.close()


@pytest.mark.parametrize("rusak, pesan", [
    ({"versi": "satu"}, "versi"),
    ({"versi": None}, "versi"),
    ({"hasil": [{"kode_pekerjaan": "ZZ.BARU", "volume_pekerjaan": "banyak", "subtotal_biaya": 1}]}, "angka"),
    ({"hasil": [{"kode_pekerjaan": "ZZ.BARU", "volume_pekerjaan": float("nan"), "subtotal_biaya": 1}]}, "angka"),
    ({"hasil": [{"kode_pekerjaan": "ZZ.BARU", "volume_pekerjaan": [1], "subtotal_biaya": 1}]}, "nilai tunggal"),
    ({"hasil": [{"kode_pekerjaan": "ZZ.BARU", "subtotal_biaya": 1}]}, "rusak"),  # NOT NULL volume
    ({"elemen": [{"id": 1, "global_id": "a", "ifc_type": "IfcWall", "nama": {"x": 1}}]}, "nilai tunggal"),
    ({"elemen": ["bukan baris"]}, "rusak"),
    ({"proyek": "bukan dict"}, "rusak"),
])
def test_berkas_rusak_ditolak_dengan_pesan_jelas(db_sementara, rusak, pesan):
    import sqlite3

    from database.berkas_proyek import BerkasTidakValid, impor_data

    conn = sqlite3.connect(db_sementara)
    sebelum = conn.execute("SELECT COUNT(*) FROM proyek").fetchone()[0]
    conn.close()
    with pytest.raises(BerkasTidakValid, match=pesan):
        impor_data(_data_berkas(**rusak))
    conn = sqlite3.connect(db_sementara)
    try:  # transaksi dibatalkan: tidak ada proyek setengah jadi
        assert conn.execute("SELECT COUNT(*) FROM proyek").fetchone()[0] == sebelum
    finally:
        conn.close()


def test_isi_arsip_terlalu_besar_ditolak(db_sementara, tmp_path, monkeypatch):
    import json
    import zipfile

    import database.berkas_proyek as bp

    berkas = tmp_path / "besar.coststruct"
    with zipfile.ZipFile(berkas, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("proyek.json", json.dumps(_data_berkas()) + " " * 5000)
        z.writestr("model.ifc", "ISO-10303-21;" + " " * 5000)
    monkeypatch.setattr(bp, "MAKS_JSON", 1000)
    with pytest.raises(bp.BerkasTidakValid, match="terlalu besar"):
        bp.baca_berkas(berkas)
    monkeypatch.setattr(bp, "MAKS_JSON", 10 ** 6)
    monkeypatch.setattr(bp, "MAKS_IFC", 1000)
    with pytest.raises(bp.BerkasTidakValid, match="IFC .* terlalu besar"):
        bp.baca_berkas(berkas)
    monkeypatch.setattr(bp, "MAKS_IFC", 10 ** 6)
    assert bp.baca_berkas(berkas)["_ada_ifc"] is True


def test_json_bersarang_dalam_ditolak(tmp_path):
    import zipfile

    from database.berkas_proyek import BerkasTidakValid, baca_berkas

    berkas = tmp_path / "dalam.coststruct"
    with zipfile.ZipFile(berkas, "w") as z:
        z.writestr("proyek.json", "[" * 200000 + "]" * 200000)
    with pytest.raises(BerkasTidakValid):
        baca_berkas(berkas)


# ---------------------------------------------------------------- G2: injeksi rumus lewat teks IFC / isian pengguna


def test_teks_berawalan_sama_dengan_tidak_menjadi_rumus():
    from export_service import teks_aman

    data = {"a": "=HYPERLINK(\"http://x\")", "b": ["=1+1", ("=A1", 3)], "c": 4, "d": "biasa"}
    hasil = teks_aman(data)
    assert hasil == {"a": " =HYPERLINK(\"http://x\")", "b": [" =1+1", (" =A1", 3)], "c": 4, "d": "biasa"}


def test_rumus_asing_dijadikan_teks_rumus_sendiri_tetap():
    from openpyxl import Workbook

    from export_service import amankan_rumus

    wb = Workbook()
    ws = wb.active
    ws["A1"] = "=SUM(B1:B3)"
    ws["A2"] = '=IF(N(D2)=0,"-",F2/D2)'
    ws["A3"] = '=HYPERLINK("http://contoh.invalid","klik")'
    ws["A4"] = "=cmd|' /C calc'!A0"
    ws["A5"] = "=WEBSERVICE(\"http://contoh.invalid\")"
    ws["A6"] = "=SUM('[1]Lembar'!A1)"
    assert amankan_rumus(wb) == 4
    assert ws["A1"].data_type == "f" and ws["A2"].data_type == "f"
    for sel in ("A3", "A4", "A5", "A6"):
        assert ws[sel].data_type == "s" and ws[sel].value.startswith(" =")


def test_export_excel_nama_elemen_berbahaya_tetap_teks(db_sementara, tmp_path):
    import sqlite3

    from openpyxl import load_workbook

    from conftest import AC20
    from database.proyek_repository import create_proyek
    from estimasi_service import jalankan_estimasi
    from export_service import OpsiExport, ambil_data_export, export_excel

    pid = create_proyek("=HYPERLINK(\"http://contoh.invalid\",\"Proyek\")", str(AC20))
    jalankan_estimasi(pid)
    conn = sqlite3.connect(db_sementara)
    conn.execute("UPDATE elemen_proyek SET nama = ? WHERE proyek_id = ? AND kelas = 'WALL'",
                 ('=HYPERLINK("http://contoh.invalid","Dinding")', pid))
    conn.commit()
    conn.close()
    out = tmp_path / "rab.xlsx"
    export_excel(out, ambil_data_export(pid), {"nama_proyek": "=HYPERLINK(\"http://contoh.invalid\")"}, OpsiExport())
    wb = load_workbook(out)
    rumus = [c.value for ws in wb for b in ws.iter_rows() for c in b if c.data_type == "f"]
    assert rumus, "rumus SUM/IF buatan CostStruct tetap ada"
    assert not any("HYPERLINK" in str(r).upper() for r in rumus)


# ---------------------------------------------------------------- D2 / D4: koreksi HSPK terpisah, versi skema, cadangan


def test_koreksi_hspk_terpisah_dari_data_impor():
    from pathlib import Path

    from database.hspk_bandung_2027 import AHSP, SATUAN
    from database.koreksi_hspk import KOREKSI_SATUAN

    assert all(SATUAN[k] == "m'" for k in KOREKSI_SATUAN)
    assert {c[2] for c in AHSP["7.3.1"][3] if c[1] == "Semen Portland (PC)"} == {"kg"}
    generator = (Path(__file__).resolve().parents[1] / "tools" / "impor_hspk.py").read_text(encoding="utf-8")
    assert "terapkan_koreksi(SATUAN, AHSP, HSD)" in generator  # modul hasil impor ulang tetap memuat koreksi


def test_versi_skema_dan_indeks(db_sementara):
    import sqlite3

    from database.init_db import SKEMA_VERSI

    conn = sqlite3.connect(db_sementara)
    try:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == SKEMA_VERSI
        indeks = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
        assert {"idx_hasil_proyek", "idx_hasil_elemen", "idx_elemen_proyek", "idx_komponen_pekerjaan"} <= indeks
    finally:
        conn.close()


def test_database_versi_lebih_baru_tidak_dibuka(db_sementara):
    import sqlite3

    from database.init_db import SKEMA_VERSI, DatabaseLebihBaru, init_db

    conn = sqlite3.connect(db_sementara)
    conn.execute(f"PRAGMA user_version = {SKEMA_VERSI + 1}")
    conn.commit()
    conn.close()
    with pytest.raises(DatabaseLebihBaru, match="lebih baru"):
        init_db()


def test_database_lama_dicadangkan_sebelum_migrasi(tmp_path, monkeypatch):
    import sqlite3

    import database.estimasi_repository as er
    import database.init_db as idb
    import lokasi

    path = tmp_path / "lama.db"
    conn = sqlite3.connect(path)  # database versi lama: tabel proyek tanpa kolom baru, user_version 0
    conn.execute("CREATE TABLE proyek (id INTEGER PRIMARY KEY AUTOINCREMENT, nama_proyek TEXT NOT NULL, "
                 "path_file_ifc TEXT, tanggal_dibuat TEXT, tanggal_diubah TEXT)")
    conn.execute("INSERT INTO proyek (nama_proyek) VALUES ('Proyek lama')")
    conn.commit()
    conn.close()
    monkeypatch.setattr(er, "DB_PATH", path)
    monkeypatch.setattr(idb, "DB_PATH", path)
    monkeypatch.setattr(lokasi, "folder_cadangan", lambda: tmp_path / "cadangan")
    idb.init_db()
    salinan = list((tmp_path / "cadangan").glob("coststruct-sebelum-migrasi-v0-*.db"))
    assert len(salinan) == 1
    c = sqlite3.connect(salinan[0])
    try:  # salinan berisi skema LAMA (sebelum kolom baru ditambahkan) dan datanya utuh
        kolom = {r[1] for r in c.execute("PRAGMA table_info(proyek)")}
        assert "lokasi" not in kolom
        assert c.execute("SELECT nama_proyek FROM proyek").fetchone()[0] == "Proyek lama"
    finally:
        c.close()
    idb.init_db()  # sudah versi terbaru: tidak dicadangkan lagi
    assert len(list((tmp_path / "cadangan").glob("coststruct-sebelum-migrasi-*.db"))) == 1


# ---------------------------------------------------------------- Q4 / Q7: cat plafon, bahan dari nama model


def test_cat_plafon_mengikuti_luas_plafon_dan_bisa_dimatikan():
    from dataclasses import replace

    from rules.parameter import PARAMETER_DEFAULT

    ruang = [_ruang("R1", 20.0), _ruang("R2", 15.5)]
    total = _total(ruang)
    assert total["CAT.PLAFON"] == pytest.approx(total["PLF.GYPSUM"]) == pytest.approx(35.5)
    assert "CAT.PLAFON" not in _total(ruang, replace(PARAMETER_DEFAULT, cat_plafon=0))


@pytest.mark.parametrize("nama, tebal, harap", [
    ("Dinding Bata ½ Batu", 0.15, {"DND.BATA": "merah"}),
    ("Dinding bata merah 1 batu", 0.25, {"DND.BATA": "merah1"}),
    ("Hebel 7.5", 0.075, {"DND.BATA": "ringan7"}),
    ("Wand Leichtbeton", 0.30, {"DND.BATA": "ringan20"}),
    ("Partisi Batako", 0.10, {"DND.BATA": "batako"}),
    ("Party Wall - CMU", 0.20, {"DND.BATA": "hb10"}),
    ("Exterior - Brick on Block", 0.30, {"DND.BATA": "merah"}),
    ("Bata ringan / batako", 0.10, {}),  # dua jenis disebut: ragu, tidak dipetakan
    ("Basic Wall: Generic 200", 0.20, {}),
])
def test_bahan_dinding_dari_nama_model(nama, tebal, harap):
    from material_model import tebak

    assert tebak({**_dinding(nama=nama), "tebal": tebal}) == harap


def test_bahan_dari_model_tidak_menimpa_pilihan_pengguna():
    import json

    from material_model import dari_model, ringkasan, terapkan

    pengguna = _dinding(nama="Bata ½ Batu", material=json.dumps({"DND.BATA": "ringan10"}))
    otomatis = _dinding(nama="Dinding Bata ½ Batu")
    km = _ruang("KM/WC", 3.0)
    carport = el(nama="Carport", kelas="FLOOR", ifc_type="IfcCovering", luas=18.0)
    terapkan([pengguna, otomatis, km, carport])
    assert json.loads(pengguna["material"]) == {"DND.BATA": "ringan10"} and not dari_model(pengguna["material"])
    assert json.loads(otomatis["material"]) == {"DND.BATA": "merah", "_sumber": "model"}
    assert json.loads(km["material"])["KRM.LANTAI"] == "k30u"
    assert json.loads(carport["material"])["KRM.LANTAI"] == "k40u"
    teks = ringkasan([pengguna, otomatis, km, carport])
    assert any(t.startswith("1 dinding: bahan dari nama/material model → Bata merah ½ batu") for t in teks)
    terapkan([pengguna, otomatis], aktif=False)  # dimatikan di Parameter Aturan: hanya pilihan otomatis dihapus
    assert otomatis["material"] is None and json.loads(pengguna["material"]) == {"DND.BATA": "ringan10"}


def test_bahan_dari_model_dipakai_saat_harga_disimpan(db_sementara):
    """Duplex: dinding 'CMU' memakai conblock; 'Brick on Block' (material IFC bata + blok beton) ragu, tetap bawaan."""
    import sqlite3

    from conftest import DUPLEX
    from database.proyek_repository import create_proyek
    from estimasi_service import jalankan_estimasi

    pid = create_proyek("Duplex", str(DUPLEX))
    hasil = jalankan_estimasi(pid)
    assert any("dinding: bahan dari nama/material model" in a for a in hasil["asumsi"])
    conn = sqlite3.connect(db_sementara)
    try:
        nama = {r[0] for r in conn.execute(
            "SELECT DISTINCT p.nama_pekerjaan FROM hasil_estimasi h JOIN pekerjaan p ON p.id = h.pekerjaan_id "
            "JOIN elemen_proyek e ON e.id = h.elemen_id WHERE h.proyek_id = ? AND e.nama LIKE ? "
            "AND p.kategori = 'Dinding'", (pid, "%CMU%"))}
        assert any("Conblock" in n for n in nama), nama
        ragu = {r[0] for r in conn.execute(
            "SELECT DISTINCT p.nama_pekerjaan FROM hasil_estimasi h JOIN pekerjaan p ON p.id = h.pekerjaan_id "
            "JOIN elemen_proyek e ON e.id = h.elemen_id WHERE h.proyek_id = ? AND e.nama LIKE ? "
            "AND p.kode_ahsp LIKE 'DND.BATA%'", (pid, "%Brick on Block%"))}
        assert ragu == {"Pasangan Dinding Bata Ringan 60x20x10 cm"}
    finally:
        conn.close()


def test_ganti_bahan_seluruh_proyek_mengalahkan_bahan_dari_model(db_sementara):
    """Bahan dari nama model hanya tebakan: bila pengguna mengganti bahan dinding untuk seluruh proyek, dinding CMU
    ikut pilihan baru, dan tetap begitu setelah dihitung ulang dari IFC maupun dari elemen tersimpan."""
    import json
    import sqlite3

    from conftest import DUPLEX
    from database.material_repository import TANPA_MODEL, slot_tanpa_model, ubah_pilihan
    from database.proyek_repository import create_proyek
    from estimasi_service import hitung_ulang_dari_elemen, jalankan_estimasi

    pid = create_proyek("Duplex", str(DUPLEX))
    jalankan_estimasi(pid)
    conn = sqlite3.connect(db_sementara)

    def bata_cmu():
        return {r[0] for r in conn.execute(
            "SELECT DISTINCT p.kode_ahsp FROM hasil_estimasi h JOIN pekerjaan p ON p.id = h.pekerjaan_id "
            "JOIN elemen_proyek e ON e.id = h.elemen_id WHERE h.proyek_id = ? AND e.nama LIKE ? "
            "AND p.kode_ahsp LIKE 'DND.BATA%'", (pid, "%CMU%"))}

    try:
        assert bata_cmu() == {"DND.BATA~hb10"}
        hasil = ubah_pilihan(pid, {"DND.BATA": "merah"})
        assert hasil["berubah"] == ["DND.BATA"]
        assert bata_cmu() == {"DND.BATA~merah"}
        assert slot_tanpa_model(pid) == {"DND.BATA"}
        tersimpan = json.loads(conn.execute("SELECT material FROM proyek WHERE id = ?", (pid,)).fetchone()[0])
        assert tersimpan["DND.BATA"] == "merah" and tersimpan[TANPA_MODEL] == ["DND.BATA"]
        sisa = [r[0] for r in conn.execute("SELECT material FROM elemen_proyek WHERE proyek_id = ? AND material "
                                           "LIKE '%DND.BATA%'", (pid,))]
        assert sisa == []  # tebakan dinding dilepas; tebakan keramik ruang basah (slot lain) tetap
        hitung_ulang_dari_elemen(pid)
        assert bata_cmu() == {"DND.BATA~merah"}
        jalankan_estimasi(pid)
        assert bata_cmu() == {"DND.BATA~merah"}
        ubah_pilihan(pid, {"BSK.KAYU": "sengon"})  # slot lain diubah: daftar slot tanpa tebakan tetap
        assert slot_tanpa_model(pid) == {"DND.BATA"}
    finally:
        conn.close()


def test_pilih_bawaan_untuk_dinding_bertebakan_tetap_mengganti(db_sementara):
    """Kebutuhan Bahan tanpa saringan: baris 'Conblock' (tebakan model) diganti ke bata ringan 10 cm, yang kebetulan
    sama dengan pilihan proyek. Dinding CMU tetap harus berganti, dan perubahan masuk riwayat (berubah tidak kosong).
    'Kembalikan semua ke bawaan' (pilihan kosong) menghidupkan lagi tebakan model pada hitung ulang."""
    import sqlite3

    from conftest import DUPLEX
    from database.material_repository import simpan_pilihan, slot_tanpa_model, ubah_pilihan
    from database.proyek_repository import create_proyek
    from estimasi_service import jalankan_estimasi

    pid = create_proyek("Duplex", str(DUPLEX))
    jalankan_estimasi(pid)
    conn = sqlite3.connect(db_sementara)

    def bata_cmu():
        return {r[0] for r in conn.execute(
            "SELECT DISTINCT p.kode_ahsp FROM hasil_estimasi h JOIN pekerjaan p ON p.id = h.pekerjaan_id "
            "JOIN elemen_proyek e ON e.id = h.elemen_id WHERE h.proyek_id = ? AND e.nama LIKE ? "
            "AND p.kode_ahsp LIKE 'DND.BATA%'", (pid, "%CMU%"))}

    try:
        assert bata_cmu() == {"DND.BATA~hb10"}
        hasil = ubah_pilihan(pid, {"DND.BATA": "ringan10"})
        assert hasil["berubah"] == ["DND.BATA"] and hasil["baris"] > 0
        assert bata_cmu() == {"DND.BATA"}
        jalankan_estimasi(pid)
        assert bata_cmu() == {"DND.BATA"}
        simpan_pilihan(pid, {})
        assert slot_tanpa_model(pid) == set()
        jalankan_estimasi(pid)
        assert bata_cmu() == {"DND.BATA~hb10"}
    finally:
        conn.close()
