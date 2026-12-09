import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from logistik.database import Repository
from logistik.exceptions import (DatabaseError, DataTidakDitemukanError,
                                 KapasitasTerlampauiError, LogistikError,
                                 ValidasiError)
from logistik.layanan import LayananLogistik
from logistik.models import (Kurir, KurirMobil, KurirMotor, MixinAsuransi, Paket,
                             PaketRapuh, Pengiriman)


class TestModel(unittest.TestCase):
    def setUp(self):
        Paket._hitung = 0

    def test_validasi_berat(self):
        with self.assertRaises(ValueError):
            Paket("Rudi", -2)
        p = Paket("Sari", 5)
        with self.assertRaises(ValueError):
            p.berat_kg = 0
        self.assertEqual(p.berat_kg, 5)
        self.assertEqual(Paket.total_dibuat(), 1)   # yang gagal tidak terhitung

    def test_biaya_dan_asuransi_polimorfik(self):
        self.assertEqual(Paket("A", 5).biaya_kirim(), 10000)
        r = PaketRapuh("B", 8)
        self.assertEqual(r.biaya_kirim(), 21000)
        self.assertEqual(r.nilai_asuransi(), 800000)
        self.assertEqual(PaketRapuh.mro()[1], MixinAsuransi)

    def test_status_berurutan(self):
        p = Paket("A", 1)
        with self.assertRaises(ValueError):
            p.perbarui_status("Terkirim")
        p.perbarui_status("Dalam Perjalanan")
        p.perbarui_status("Terkirim")
        self.assertEqual(len(p.riwayat), 3)
        with self.assertRaises(ValueError):
            p.perbarui_status("Diterima")

    def test_kurir(self):
        with self.assertRaises(TypeError):
            Kurir("K", "x", 10)
        self.assertEqual(KurirMotor("K01", "Andi"), KurirMobil("K01", "Lain"))
        self.assertNotEqual(KurirMotor("K01", "Andi"), KurirMotor("K02", "Andi"))
        self.assertEqual(KurirMotor("K1", "A").kapasitas_maks, 20)
        self.assertEqual(KurirMobil("K2", "B").kapasitas_maks, 200)

    def test_kapasitas_pengiriman(self):
        s = Pengiriman(KurirMotor("K01", "Andi"))
        s.tambah_paket("Jl. A", Paket("A", 12))
        with self.assertRaises(KapasitasTerlampauiError):
            s.tambah_paket("Jl. B", Paket("B", 9))
        with self.assertRaises(ValidasiError):
            Pengiriman(KurirMotor("K02", "B")).berangkat()   # rute kosong
        self.assertEqual(s.total_berat(), 12)
        self.assertTrue(issubclass(KapasitasTerlampauiError, LogistikError))
        self.assertTrue(issubclass(ValidasiError, LogistikError))


class TestAplikasi(unittest.TestCase):
    def setUp(self):
        Paket._hitung = 0
        self.repo = Repository(":memory:")
        self.l = LayananLogistik(self.repo)

    def tearDown(self):
        self.repo.tutup()

    def test_alur_lengkap_tersimpan(self):
        self.l.isi_data_contoh()
        peng = self.l.detail_pengiriman(1)
        self.assertEqual(peng.status, "Disusun")
        self.assertEqual(peng.total_berat(), 13)
        self.l.berangkatkan(1)
        self.assertEqual(self.l.detail_paket("PKT001").status, "Dalam Perjalanan")
        self.l.antarkan(1)
        akhir = self.l.detail_pengiriman(1)
        self.assertEqual(akhir.status, "Terkirim")
        self.assertEqual(akhir.total_biaya(), 31000)
        self.assertEqual(akhir.total_asuransi(), 800000)
        self.assertEqual(len(self.l.detail_paket("PKT002").riwayat), 3)

    def test_gram_dan_kapasitas_ditolak(self):
        self.l.tambah_kurir("Motor", "K01", "Andi")
        self.l.daftarkan_paket("Biasa", "Made", 150000, satuan="g")
        self.assertEqual(self.l.detail_paket("PKT001").berat_kg, 150)
        peng = self.l.buat_pengiriman("K01")
        with self.assertRaises(ValueError):
            self.l.tambah_paket_ke_pengiriman(peng.id, "PKT001", "Jl. Kuta 3")

    def test_paket_tidak_boleh_dobel_rute(self):
        self.l.tambah_kurir("Mobil", "K02", "Budi")
        self.l.daftarkan_paket("Biasa", "A", 3)
        p1 = self.l.buat_pengiriman("K02")
        p2 = self.l.buat_pengiriman("K02")
        self.l.tambah_paket_ke_pengiriman(p1.id, "PKT001", "Jl. 1")
        with self.assertRaises(ValueError):
            self.l.tambah_paket_ke_pengiriman(p2.id, "PKT001", "Jl. 2")
        with self.assertRaises(ValidasiError):
            self.l.hapus_paket("PKT001")
        with self.assertRaises(DatabaseError):
            self.l.hapus_kurir("K02")

    def test_resi_berlanjut_setelah_restart(self):
        self.l.daftarkan_paket("Biasa", "A", 1)
        self.l.daftarkan_paket("Rapuh", "B", 1, catatan="Kaca")
        Paket._hitung = 0                      # simulasi program dijalankan ulang
        Paket.sinkron_hitung(self.repo._resi_terakhir())
        self.assertEqual(self.l.daftarkan_paket("Biasa", "C", 1).no_resi, "PKT003")
        self.assertIsInstance(self.l.detail_paket("PKT002"), PaketRapuh)
        self.assertEqual(self.l.detail_paket("PKT002").catatan_penanganan, "Kaca")

    def test_kurir_duplikat(self):
        self.l.tambah_kurir("Motor", "K01", "Andi")
        with self.assertRaises(DatabaseError):
            self.l.tambah_kurir("Mobil", "K01", "Budi")
        with self.assertRaises(DataTidakDitemukanError):
            self.l.detail_kurir("K99")

    def test_ubah_kurir_dan_paket(self):
        self.l.tambah_kurir("Motor", "K01", "Andi")
        k_baru = self.l.ubah_kurir("K01", nama_baru="Andi Wijaya", jenis_baru="Mobil")
        self.assertEqual(k_baru.nama, "Andi Wijaya")
        self.assertEqual(k_baru.jenis_kendaraan(), "Mobil")
        self.assertEqual(self.l.detail_kurir("K01").kapasitas_maks, 200)

        self.l.daftarkan_paket("Rapuh", "Sari", 2, catatan="Kaca")
        p_baru = self.l.ubah_paket("PKT001", penerima_baru="Sari Dewi",
                                   berat_baru=3500, satuan="g",
                                   catatan_baru="Ekstra hati-hati")
        self.assertEqual(p_baru.penerima, "Sari Dewi")
        self.assertEqual(p_baru.berat_kg, 3.5)
        self.assertEqual(p_baru.catatan_penanganan, "Ekstra hati-hati")

        peng = self.l.buat_pengiriman("K01")
        self.l.tambah_paket_ke_pengiriman(peng.id, "PKT001", "Jl. Merdeka 1")
        with self.assertRaises(ValidasiError):
            self.l.ubah_paket("PKT001", penerima_baru="Gagal")


if __name__ == "__main__":
    unittest.main()
