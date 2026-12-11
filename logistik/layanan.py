"""Lapisan layanan: menggabungkan model OOP dengan penyimpanan database."""
from .exceptions import ValidasiError
from .models import Kurir, Paket, PaketRapuh, Pengiriman


class LayananLogistik:
    def __init__(self, repo):
        self._repo = repo

    # --- kurir ---
    def tambah_kurir(self, jenis, id_kurir, nama):
        kurir = Kurir.buat(jenis, id_kurir, nama)
        self._repo.simpan_kurir(kurir)
        return kurir

    def daftar_kurir(self):
        return self._repo.daftar_kurir()

    def detail_kurir(self, id_kurir):
        return self._repo.ambil_kurir(id_kurir)

    def ubah_kurir(self, id_kurir, nama_baru=None, jenis_baru=None):
        kurir_lama = self._repo.ambil_kurir(id_kurir)
        nama = nama_baru if nama_baru is not None else kurir_lama.nama
        jenis = jenis_baru if jenis_baru is not None else kurir_lama.jenis_kendaraan()
        kurir_baru = Kurir.buat(jenis, kurir_lama.id_kurir, nama)
        self._repo.perbarui_kurir(kurir_baru)
        return kurir_baru

    def hapus_kurir(self, id_kurir):
        self._repo.hapus_kurir(id_kurir)

    # --- paket ---
    def daftarkan_paket(self, jenis, penerima, berat, satuan="kg", catatan=None):
        kelas = PaketRapuh if jenis == "Rapuh" else Paket
        if satuan == "g":
            paket = kelas.dari_gram(penerima, berat)
        else:
            paket = kelas(penerima, berat)
        if jenis == "Rapuh" and catatan:
            paket.catatan_penanganan = catatan
        self._repo.simpan_paket(paket)
        return paket

    def daftar_paket(self):
        return self._repo.daftar_paket()

    def detail_paket(self, no_resi):
        return self._repo.ambil_paket(no_resi)

    def ubah_paket(self, no_resi, penerima_baru=None, berat_baru=None,
                   satuan="kg", catatan_baru=None):
        paket = self._repo.ambil_paket(no_resi)
        if paket.status != Paket.ALUR_STATUS[0]:
            raise ValidasiError(
                "Paket yang sudah berangkat atau terkirim tidak dapat diubah")
        if self._repo.paket_sudah_dirute(paket.no_resi):
            raise ValidasiError(
                "Paket sudah masuk rute pengiriman, keluarkan/hapus pengiriman dulu")
        if penerima_baru is not None:
            paket.penerima = penerima_baru
        if berat_baru is not None:
            paket.berat_kg = berat_baru / 1000 if satuan == "g" else berat_baru
        if isinstance(paket, PaketRapuh) and catatan_baru is not None:
            paket.catatan_penanganan = catatan_baru
        self._repo.perbarui_paket(paket)
        return paket

    def hapus_paket(self, no_resi):
        self._repo.hapus_paket(no_resi)

    # --- pengiriman ---
    def buat_pengiriman(self, id_kurir):
        pengiriman = Pengiriman(self._repo.ambil_kurir(id_kurir))
        id_baru = self._repo.simpan_pengiriman(pengiriman)
        return self._repo.ambil_pengiriman(id_baru)

    def tambah_paket_ke_pengiriman(self, id_pengiriman, no_resi, alamat):
        pengiriman = self._repo.ambil_pengiriman(id_pengiriman)
        paket = self._repo.ambil_paket(no_resi)
        if self._repo.paket_sudah_dirute(paket.no_resi):
            raise ValidasiError(f"Paket {paket.no_resi} sudah ada di pengiriman lain")
        pengiriman.tambah_paket(alamat, paket)   # validasi aturan bisnis
        self._repo.simpan_titik(id_pengiriman, alamat.strip(), paket.no_resi)
        return self._repo.ambil_pengiriman(id_pengiriman)

    def berangkatkan(self, id_pengiriman):
        pengiriman = self._repo.ambil_pengiriman(id_pengiriman)
        pengiriman.berangkat()
        for titik in pengiriman.rute.titik:
            self._repo.simpan_riwayat(titik.paket)
        return pengiriman

    def antarkan(self, id_pengiriman):
        pengiriman = self._repo.ambil_pengiriman(id_pengiriman)
        pengiriman.antar_semua()
        for titik in pengiriman.rute.titik:
            self._repo.simpan_riwayat(titik.paket)
        return pengiriman

    def daftar_pengiriman(self):
        return self._repo.daftar_pengiriman()

    def detail_pengiriman(self, id_pengiriman):
        return self._repo.ambil_pengiriman(id_pengiriman)

    def hapus_pengiriman(self, id_pengiriman):
        self._repo.hapus_pengiriman(id_pengiriman)

    # --- data contoh ---
    def isi_data_contoh(self):
        if self._repo.daftar_kurir():
            raise ValidasiError("Data contoh hanya bisa diisi saat database masih kosong")
        self.tambah_kurir("Motor", "K01", "Andi")
        self.tambah_kurir("Mobil", "K02", "Budi")
        self.daftarkan_paket("Biasa", "Sari", 5)
        self.daftarkan_paket("Rapuh", "Dewa", 8, catatan="Barang pecah belah")
        self.daftarkan_paket("Biasa", "Made", 150000, satuan="g")
        pengiriman = self.buat_pengiriman("K01")
        self.tambah_paket_ke_pengiriman(pengiriman.id, "PKT001", "Jl. Sudirman 1")
        self.tambah_paket_ke_pengiriman(pengiriman.id, "PKT002", "Jl. Gatot Subroto 7")
