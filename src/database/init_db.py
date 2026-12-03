import sqlite3
import sys
from datetime import date
from pathlib import Path

if __package__ in (None, ""):  # dijalankan langsung: python src/database/init_db.py
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database.estimasi_repository import DB_PATH

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

# D4: versi skema disimpan di PRAGMA user_version. Naikkan setiap kali schema.sql / KOLOM_TAMBAHAN berubah.
# Database lama (user_version lebih kecil) dicadangkan dulu sebelum dimigrasi; database dari versi aplikasi yang
# lebih baru tidak dibuka agar tidak dirusak oleh skema lama.
SKEMA_VERSI = 3  # 3: proyek.ppn_status, biaya_tidak_langsung.kelompok (rekap Permen PUPR 8/2023)


class DatabaseLebihBaru(ValueError):
    """Database dibuat oleh versi CostStruct yang lebih baru. Pesannya siap ditampilkan ke pengguna."""

# Kolom yang ditambahkan setelah versi awal skema. Database lama dilengkapi lewat
# ALTER TABLE supaya data proyek yang sudah ada tidak hilang.
KOLOM_TAMBAHAN = {
    "proyek": {"lokasi": "TEXT", "pemilik": "TEXT", "tahun_anggaran": "INTEGER", "parameter": "TEXT", "material": "TEXT",
               "ppn_status": "INTEGER"},
    "biaya_tidak_langsung": {"kelompok": "TEXT"},
    "elemen_proyek": {
        "kelas": "TEXT",
        "lebar": "REAL",
        "tinggi": "REAL",
        "tebal": "REAL",
        "keliling": "REAL",
        "kemiringan": "REAL",
        "luas_bukaan": "REAL",
        "elevasi_lantai": "REAL",
        "sumber_dimensi": "TEXT",
        "dimensi_manual": "INTEGER DEFAULT 0",
        "tipe_id": "INTEGER",
        "eksternal": "INTEGER",
        "material": "TEXT",
        "besi_model": "TEXT",
        "kolom_grup": "TEXT",
        "info_kolom": "TEXT",
        "info_balok": "TEXT",
        "info_fondasi": "TEXT",
        "di_luar_bangunan": "INTEGER",
        "di_bawah_pelat": "INTEGER",
        "info_lain": "TEXT",
        "dimensi_asli": "TEXT",
    },
    "hasil_estimasi": {"rumus": "TEXT", "uraian": "TEXT", "diameter": "REAL", "harga_manual": "REAL", "catatan": "TEXT",
                       "lantai": "TEXT", "item_tambahan": "INTEGER DEFAULT 0"},
    "komponen_harga": {"sumber_daya_id": "INTEGER REFERENCES sumber_daya(id)"},
}


def versi_skema(conn) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def pastikan_skema(conn) -> None:
    """Idempotent: buat tabel yang belum ada lalu tambahkan kolom yang belum ada."""
    versi = versi_skema(conn)
    if versi > SKEMA_VERSI:
        raise DatabaseLebihBaru(
            f"Database CostStruct dibuat oleh versi aplikasi yang lebih baru (skema {versi}, aplikasi ini {SKEMA_VERSI}). "
            "Perbarui CostStruct ke versi terbaru agar data tidak rusak."
        )
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    for tabel, kolom in KOLOM_TAMBAHAN.items():
        ada = {r[1] for r in conn.execute(f"PRAGMA table_info({tabel})")}
        for nama, tipe in kolom.items():
            if nama not in ada:
                conn.execute(f"ALTER TABLE {tabel} ADD COLUMN {nama} {tipe}")
    if versi != SKEMA_VERSI:
        conn.execute(f"PRAGMA user_version = {int(SKEMA_VERSI)}")
    conn.commit()


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        if DB_PATH.stat().st_size and versi_skema(conn) < SKEMA_VERSI:
            cadangkan_sebelum_migrasi(conn)
        pastikan_skema(conn)
    finally:
        conn.close()


def cadangkan_sebelum_migrasi(conn, folder: Path | None = None) -> Path | None:
    """D4: salinan database sebelum skema/data master diperbarui oleh versi aplikasi baru (tidak dipangkas)."""
    from lokasi import folder_cadangan

    try:
        folder = Path(folder or folder_cadangan())
        folder.mkdir(parents=True, exist_ok=True)
        tujuan = folder / f"coststruct-sebelum-migrasi-v{versi_skema(conn)}-{date.today():%Y%m%d}.db"
        if tujuan.is_file():
            return None
        salinan = sqlite3.connect(tujuan)
        try:
            conn.backup(salinan)
        finally:
            salinan.close()
        return tujuan
    except (OSError, sqlite3.Error):  # cadangan gagal tidak boleh menghentikan aplikasi; cadangan harian tetap ada
        return None


def periksa_integritas() -> None:
    """KNF-9: pemeriksaan cepat keutuhan database saat aplikasi dibuka. Bila rusak, DatabaseError
    ("malformed") diteruskan ke pesan galat yang menyarankan pemulihan dari folder cadangan."""
    if not DB_PATH.is_file():
        return
    conn = sqlite3.connect(DB_PATH, timeout=10)
    try:
        hasil = conn.execute("PRAGMA quick_check").fetchone()[0]
    finally:
        conn.close()
    if hasil != "ok":
        raise sqlite3.DatabaseError(f"database disk image is malformed ({hasil})")


def cadangkan_database(simpan: int = 7, folder: Path | None = None) -> Path | None:
    """Salinan cadangan harian database (KF-14 / KNF-8) di folder `cadangan`, disimpan `simpan` hari
    terakhir. Memakai API backup SQLite agar salinan konsisten. Return path cadangan bila dibuat."""
    from lokasi import folder_cadangan

    if not DB_PATH.is_file():
        return None
    folder = Path(folder or folder_cadangan())
    folder.mkdir(parents=True, exist_ok=True)
    tujuan = folder / f"coststruct-{date.today():%Y%m%d}.db"
    if tujuan.is_file():
        return None
    sumber, salinan = sqlite3.connect(DB_PATH, timeout=10), sqlite3.connect(tujuan)
    try:
        sumber.backup(salinan)
    finally:
        salinan.close()
        sumber.close()
    for lama in sorted(folder.glob("coststruct-[0-9]*.db"))[:-simpan]:  # cadangan sebelum-migrasi tidak dipangkas
        lama.unlink(missing_ok=True)
    return tujuan


def siapkan_database():
    """Skema + data master pekerjaan & harga. Dipanggil saat aplikasi dibuka, setelah cadangan harian dibuat."""
    from database.seed_data import seed_pekerjaan

    init_db()
    seed_pekerjaan()


if __name__ == "__main__":
    init_db()
    print(f"Database siap di: {DB_PATH}")
