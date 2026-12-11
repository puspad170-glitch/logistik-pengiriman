"""Lapisan akses data (repository) berbasis SQLite.

Class lain tidak perlu tahu SQL: mereka hanya memakai method Repository.
"""
import sqlite3
from datetime import datetime

from .exceptions import DataTidakDitemukanError, DatabaseError, ValidasiError
from .models import (CatatanStatus, Kurir, Paket, PaketRapuh, Pengiriman)

SKEMA = """
CREATE TABLE IF NOT EXISTS kurir (
    id_kurir TEXT PRIMARY KEY,
    nama     TEXT NOT NULL,
    jenis    TEXT NOT NULL CHECK (jenis IN ('Motor', 'Mobil'))
);
CREATE TABLE IF NOT EXISTS paket (
    no_resi             TEXT PRIMARY KEY,
    penerima            TEXT NOT NULL,
    berat_kg            REAL NOT NULL CHECK (berat_kg > 0),
    jenis               TEXT NOT NULL CHECK (jenis IN ('Biasa', 'Rapuh')),
    catatan_penanganan  TEXT
);
CREATE TABLE IF NOT EXISTS riwayat_status (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    no_resi  TEXT NOT NULL REFERENCES paket(no_resi) ON DELETE CASCADE,
    status   TEXT NOT NULL,
    waktu    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pengiriman (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    id_kurir  TEXT NOT NULL REFERENCES kurir(id_kurir),
    asal      TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS titik_antar (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    id_pengiriman INTEGER NOT NULL REFERENCES pengiriman(id) ON DELETE CASCADE,
    alamat        TEXT NOT NULL,
    no_resi       TEXT NOT NULL UNIQUE REFERENCES paket(no_resi)
);
"""


class Repository:
    def __init__(self, path="logistik.db"):
        try:
            self._db = sqlite3.connect(path)
            self._db.row_factory = sqlite3.Row
            self._db.execute("PRAGMA foreign_keys = ON")
            self._db.executescript(SKEMA)
            self._db.commit()
            Paket.sinkron_hitung(self._resi_terakhir())
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal menghubungkan ke basis data: {e}") from e

    def tutup(self):
        self._db.close()

    def _resi_terakhir(self):
        baris = self._db.execute("SELECT MAX(no_resi) AS m FROM paket").fetchone()
        return int(baris["m"][3:]) if baris["m"] else 0

    # ---------------- Kurir ----------------
    def simpan_kurir(self, kurir):
        try:
            with self._db:
                self._db.execute(
                    "INSERT INTO kurir VALUES (?, ?, ?)",
                    (kurir.id_kurir, kurir.nama, kurir.jenis_kendaraan()))
        except sqlite3.IntegrityError as e:
            raise DatabaseError(f"ID kurir {kurir.id_kurir} sudah dipakai") from e

    def perbarui_kurir(self, kurir):
        self.ambil_kurir(kurir.id_kurir)
        try:
            with self._db:
                self._db.execute(
                    "UPDATE kurir SET nama = ?, jenis = ? WHERE id_kurir = ?",
                    (kurir.nama, kurir.jenis_kendaraan(), kurir.id_kurir))
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal memperbarui kurir: {e}") from e

    def ambil_kurir(self, id_kurir):
        b = self._db.execute("SELECT * FROM kurir WHERE id_kurir = ?",
                             (id_kurir,)).fetchone()
        if b is None:
            raise DataTidakDitemukanError(f"Kurir {id_kurir} tidak ditemukan")
        return Kurir.buat(b["jenis"], b["id_kurir"], b["nama"])

    def daftar_kurir(self):
        return [Kurir.buat(b["jenis"], b["id_kurir"], b["nama"])
                for b in self._db.execute("SELECT * FROM kurir ORDER BY id_kurir")]

    def hapus_kurir(self, id_kurir):
        self.ambil_kurir(id_kurir)
        try:
            with self._db:
                self._db.execute("DELETE FROM kurir WHERE id_kurir = ?", (id_kurir,))
        except sqlite3.IntegrityError as e:
            raise DatabaseError("Kurir masih tercatat di pengiriman, tidak bisa dihapus") from e

    # ---------------- Paket ----------------
    def simpan_paket(self, paket):
        catatan = getattr(paket, "catatan_penanganan", None)
        with self._db:
            self._db.execute(
                "INSERT INTO paket VALUES (?, ?, ?, ?, ?)",
                (paket.no_resi, paket.penerima, paket.berat_kg,
                 paket.jenis_paket(), catatan))
        self.simpan_riwayat(paket)

    def simpan_riwayat(self, paket):
        """Tulis catatan status yang belum ada di database."""
        sudah = self._db.execute(
            "SELECT COUNT(*) AS n FROM riwayat_status WHERE no_resi = ?",
            (paket.no_resi,)).fetchone()["n"]
        with self._db:
            for c in paket.riwayat[sudah:]:
                self._db.execute(
                    "INSERT INTO riwayat_status (no_resi, status, waktu) "
                    "VALUES (?, ?, ?)",
                    (paket.no_resi, c.status, c.waktu.isoformat()))

    def _bentuk_paket(self, b):
        berat = b["berat_kg"]
        berat = int(berat) if float(berat).is_integer() else berat
        riwayat = [CatatanStatus(r["status"], datetime.fromisoformat(r["waktu"]))
                   for r in self._db.execute(
                       "SELECT * FROM riwayat_status WHERE no_resi = ? ORDER BY id",
                       (b["no_resi"],))]
        if b["jenis"] == "Rapuh":
            return PaketRapuh(b["penerima"], berat, b["catatan_penanganan"],
                              no_resi=b["no_resi"], riwayat=riwayat)
        return Paket(b["penerima"], berat, no_resi=b["no_resi"],
                     riwayat=riwayat)

    def ambil_paket(self, no_resi):
        b = self._db.execute("SELECT * FROM paket WHERE no_resi = ?",
                             (no_resi.upper(),)).fetchone()
        if b is None:
            raise DataTidakDitemukanError(f"Paket {no_resi} tidak ditemukan")
        return self._bentuk_paket(b)

    def perbarui_paket(self, paket):
        self.ambil_paket(paket.no_resi)
        catatan = getattr(paket, "catatan_penanganan", None)
        try:
            with self._db:
                self._db.execute(
                    "UPDATE paket SET penerima = ?, berat_kg = ?, "
                    "catatan_penanganan = ? WHERE no_resi = ?",
                    (paket.penerima, paket.berat_kg, catatan, paket.no_resi))
        except sqlite3.Error as e:
            raise DatabaseError(f"Gagal memperbarui paket: {e}") from e

    def daftar_paket(self):
        return [self._bentuk_paket(b)
                for b in self._db.execute("SELECT * FROM paket ORDER BY no_resi")]

    def paket_sudah_dirute(self, no_resi):
        return self._db.execute("SELECT 1 FROM titik_antar WHERE no_resi = ?",
                                (no_resi,)).fetchone() is not None

    def hapus_paket(self, no_resi):
        paket = self.ambil_paket(no_resi)
        if self.paket_sudah_dirute(paket.no_resi):
            raise ValidasiError("Paket sudah masuk rute pengiriman, tidak bisa dihapus")
        with self._db:
            self._db.execute("DELETE FROM paket WHERE no_resi = ?", (paket.no_resi,))

    # ---------------- Pengiriman ----------------
    def simpan_pengiriman(self, pengiriman):
        with self._db:
            kursor = self._db.execute(
                "INSERT INTO pengiriman (id_kurir, asal) VALUES (?, ?)",
                (pengiriman.kurir.id_kurir, pengiriman.rute.asal))
        return kursor.lastrowid

    def simpan_titik(self, id_pengiriman, alamat, no_resi):
        with self._db:
            self._db.execute(
                "INSERT INTO titik_antar (id_pengiriman, alamat, no_resi) "
                "VALUES (?, ?, ?)", (id_pengiriman, alamat, no_resi))

    def ambil_pengiriman(self, id_pengiriman):
        b = self._db.execute("SELECT * FROM pengiriman WHERE id = ?",
                             (id_pengiriman,)).fetchone()
        if b is None:
            raise DataTidakDitemukanError(f"Pengiriman #{id_pengiriman} tidak ditemukan")
        p = Pengiriman(self.ambil_kurir(b["id_kurir"]), b["asal"], b["id"])
        for t in self._db.execute(
                "SELECT * FROM titik_antar WHERE id_pengiriman = ? ORDER BY id",
                (b["id"],)):
            p.pulihkan_titik(t["alamat"], self.ambil_paket(t["no_resi"]))
        return p

    def daftar_pengiriman(self):
        return [self.ambil_pengiriman(b["id"]) for b in
                self._db.execute("SELECT id FROM pengiriman ORDER BY id")]

    def hapus_pengiriman(self, id_pengiriman):
        p = self.ambil_pengiriman(id_pengiriman)
        if p.status != Pengiriman.STATUS_DISUSUN:
            raise ValidasiError("Hanya pengiriman berstatus Disusun yang bisa dihapus")
        with self._db:
            self._db.execute("DELETE FROM pengiriman WHERE id = ?", (id_pengiriman,))
