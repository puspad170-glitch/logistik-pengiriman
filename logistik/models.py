"""Model domain (OOP) untuk aplikasi Logistik Pengiriman Paket.

Seluruh aturan bisnis ada di sini dan tidak bergantung pada database maupun
tampilan. 10 class sesuai Kasus 9: CatatanStatus, Paket, MixinAsuransi,
PaketRapuh, Kurir, KurirMotor, KurirMobil, TitikAntar, Rute, Pengiriman.
"""
from abc import ABC, abstractmethod
from datetime import datetime

from .exceptions import KapasitasTerlampauiError, ValidasiError


class CatatanStatus:
    """Satu catatan status paket (dibuat di dalam Paket -> KOMPOSISI)."""

    def __init__(self, status, waktu=None):
        self.status = status
        self.waktu = waktu or datetime.now()

    def __str__(self):
        return f"{self.waktu:%Y-%m-%d %H:%M:%S}  {self.status}"


class Paket:
    _hitung = 0  # atribut class: jumlah paket dibuat / nomor resi terakhir
    ALUR_STATUS = ["Diterima", "Dalam Perjalanan", "Terkirim"]
    TARIF_PER_KG = 2000

    def __init__(self, penerima, berat_kg, no_resi=None, riwayat=None):
        self.berat_kg = berat_kg          # lewat setter (validasi dulu)
        self.penerima = penerima          # lewat setter
        if no_resi is None:
            Paket._hitung += 1
            no_resi = f"PKT{Paket._hitung:03d}"
        self._no_resi = no_resi
        # komposisi: riwayat dibuat dan dimiliki oleh paket
        self._riwayat = list(riwayat) if riwayat else [CatatanStatus("Diterima")]

    # --- property (enkapsulasi) ---
    @property
    def no_resi(self):
        return self._no_resi

    @property
    def penerima(self):
        return self._penerima

    @penerima.setter
    def penerima(self, nilai):
        if not isinstance(nilai, str) or nilai.strip() == "":
            raise ValidasiError("Nama penerima tidak boleh kosong")
        self._penerima = nilai.strip()

    @property
    def berat_kg(self):
        return self._berat_kg

    @berat_kg.setter
    def berat_kg(self, nilai):
        if not Paket.berat_valid(nilai):
            raise ValidasiError("Berat paket harus lebih dari 0")
        self._berat_kg = nilai

    @property
    def status(self):
        return self._riwayat[-1].status

    @property
    def riwayat(self):
        return list(self._riwayat)

    # --- static / class method ---
    @staticmethod
    def berat_valid(nilai):
        return (isinstance(nilai, (int, float)) and not isinstance(nilai, bool)
                and nilai > 0)

    @classmethod
    def dari_gram(cls, penerima, gram):
        return cls(penerima, gram / 1000)

    @classmethod
    def total_dibuat(cls):
        return Paket._hitung

    @classmethod
    def sinkron_hitung(cls, terakhir):
        """Samakan penghitung resi dengan data yang sudah ada di database."""
        Paket._hitung = max(Paket._hitung, terakhir)

    # --- perilaku ---
    def perbarui_status(self, status_baru):
        posisi = Paket.ALUR_STATUS.index(self.status)
        if (status_baru not in Paket.ALUR_STATUS
                or Paket.ALUR_STATUS.index(status_baru) != posisi + 1):
            raise ValidasiError(
                f"Status tidak boleh dari {self.status} ke {status_baru}")
        self._riwayat.append(CatatanStatus(status_baru))

    def jenis_paket(self):
        return "Biasa"

    def biaya_kirim(self):
        return int(self._berat_kg * Paket.TARIF_PER_KG)

    def __str__(self):
        return (f"{self._no_resi} ({self._berat_kg} kg) -> "
                f"{self._penerima} [{self.status}]")

    def __repr__(self):
        return f"Paket(no_resi={self._no_resi!r})"


class MixinAsuransi:
    """Perilaku tambahan yang dicampurkan ke paket (mixin)."""
    NILAI_PER_KG = 100000

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def nilai_asuransi(self):
        return self.berat_kg * MixinAsuransi.NILAI_PER_KG


class PaketRapuh(MixinAsuransi, Paket):
    BIAYA_TAMBAHAN = 5000

    def __init__(self, penerima, berat_kg, catatan_penanganan="Hati-hati",
                 no_resi=None, riwayat=None):
        super().__init__(penerima, berat_kg, no_resi=no_resi, riwayat=riwayat)
        self.catatan_penanganan = catatan_penanganan  # lewat setter

    @property
    def catatan_penanganan(self):
        return self._catatan_penanganan

    @catatan_penanganan.setter
    def catatan_penanganan(self, nilai):
        if not isinstance(nilai, str) or nilai.strip() == "":
            raise ValidasiError("Catatan penanganan tidak boleh kosong")
        self._catatan_penanganan = nilai.strip()

    def jenis_paket(self):  # override
        return "Rapuh"

    def biaya_kirim(self):  # override
        return super().biaya_kirim() + PaketRapuh.BIAYA_TAMBAHAN


class Kurir(ABC):
    """Class abstrak kurir."""

    def __init__(self, id_kurir, nama, kapasitas_maks):
        if not isinstance(id_kurir, str) or id_kurir.strip() == "":
            raise ValidasiError("ID kurir tidak boleh kosong")
        self._id_kurir = id_kurir.strip()
        self.nama = nama                        # lewat setter
        self.kapasitas_maks = kapasitas_maks    # lewat setter

    @staticmethod
    def buat(jenis, id_kurir, nama):
        """Pabrik objek kurir dari nama jenis kendaraan."""
        daftar = {"Motor": KurirMotor, "Mobil": KurirMobil}
        if jenis not in daftar:
            raise ValidasiError(f"Jenis kurir tidak dikenal: {jenis}")
        return daftar[jenis](id_kurir, nama)

    @property
    def id_kurir(self):
        return self._id_kurir

    @property
    def nama(self):
        return self._nama

    @nama.setter
    def nama(self, nilai):
        if not isinstance(nilai, str) or nilai.strip() == "":
            raise ValidasiError("Nama kurir tidak boleh kosong")
        self._nama = nilai.strip()

    @property
    def kapasitas_maks(self):
        return self._kapasitas_maks

    @kapasitas_maks.setter
    def kapasitas_maks(self, nilai):
        if not isinstance(nilai, (int, float)) or nilai <= 0:
            raise ValidasiError("Kapasitas kurir harus lebih dari 0")
        self._kapasitas_maks = nilai

    @abstractmethod
    def jenis_kendaraan(self):
        pass

    def __str__(self):
        return (f"Kurir {self._nama} ({self.jenis_kendaraan()}, "
                f"maks {self._kapasitas_maks} kg)")

    def __eq__(self, lain):
        return isinstance(lain, Kurir) and self._id_kurir == lain._id_kurir

    def __hash__(self):
        return hash(self._id_kurir)


class KurirMotor(Kurir):
    def __init__(self, id_kurir, nama):
        super().__init__(id_kurir, nama, 20)

    def jenis_kendaraan(self):
        return "Motor"


class KurirMobil(Kurir):
    def __init__(self, id_kurir, nama):
        super().__init__(id_kurir, nama, 200)

    def jenis_kendaraan(self):
        return "Mobil"


class TitikAntar:
    """Titik antar. Paket dari luar -> AGREGASI."""

    def __init__(self, alamat, paket):
        if not isinstance(alamat, str) or alamat.strip() == "":
            raise ValidasiError("Alamat tidak boleh kosong")
        self._alamat = alamat.strip()
        self._paket = paket

    @property
    def alamat(self):
        return self._alamat

    @property
    def paket(self):
        return self._paket


class Rute:
    def __init__(self, asal):
        self._asal = asal
        self._titik = []

    @property
    def asal(self):
        return self._asal

    def tambah_titik(self, alamat, paket):
        self._titik.append(TitikAntar(alamat, paket))  # komposisi

    def total_berat(self):
        return sum(t.paket.berat_kg for t in self._titik)

    @property
    def titik(self):
        return list(self._titik)


class Pengiriman:
    STATUS_DISUSUN = "Disusun"

    def __init__(self, kurir, asal="Gudang Utama", id_pengiriman=None):
        self._id = id_pengiriman
        self._kurir = kurir               # asosiasi ke Kurir
        self._rute = Rute(asal)           # komposisi

    @property
    def id(self):
        return self._id

    @property
    def kurir(self):
        return self._kurir

    @property
    def rute(self):
        return self._rute

    @property
    def status(self):
        """Status pengiriman = status bersama seluruh paketnya."""
        titik = self._rute.titik
        if not titik or titik[0].paket.status == Paket.ALUR_STATUS[0]:
            return Pengiriman.STATUS_DISUSUN
        return titik[0].paket.status

    def tambah_paket(self, alamat, paket):
        if self.status != Pengiriman.STATUS_DISUSUN:
            raise ValidasiError("Pengiriman sudah berangkat, paket tidak bisa ditambah")
        if paket.status != Paket.ALUR_STATUS[0]:
            raise ValidasiError(f"Paket {paket.no_resi} berstatus {paket.status}, "
                                "hanya paket 'Diterima' yang bisa dikirim")
        if any(t.paket.no_resi == paket.no_resi for t in self._rute.titik):
            raise ValidasiError(f"Paket {paket.no_resi} sudah ada di rute ini")
        total = self._rute.total_berat() + paket.berat_kg
        if total > self._kurir.kapasitas_maks:
            raise KapasitasTerlampauiError(
                f"Melebihi kapasitas {self._kurir.kapasitas_maks} kg "
                f"(jadi {total} kg)")
        self._rute.tambah_titik(alamat, paket)

    def pulihkan_titik(self, alamat, paket):
        """Memuat titik dari database tanpa validasi ulang."""
        self._rute.tambah_titik(alamat, paket)

    def berangkat(self):
        if not self._rute.titik:
            raise ValidasiError("Pengiriman belum memiliki paket")
        if self.status != Pengiriman.STATUS_DISUSUN:
            raise ValidasiError(f"Pengiriman sudah berstatus {self.status}")
        for titik in self._rute.titik:
            titik.paket.perbarui_status("Dalam Perjalanan")

    def antar_semua(self):
        if self.status != "Dalam Perjalanan":
            raise ValidasiError("Pengiriman belum berangkat atau sudah selesai")
        for titik in self._rute.titik:
            titik.paket.perbarui_status("Terkirim")

    def total_berat(self):
        return self._rute.total_berat()

    def total_biaya(self):
        return sum(t.paket.biaya_kirim() for t in self._rute.titik)  # polimorfisme

    def total_asuransi(self):
        return sum(t.paket.nilai_asuransi() for t in self._rute.titik
                   if isinstance(t.paket, MixinAsuransi))

    def __str__(self):
        return (f"Pengiriman oleh {self._kurir} "
                f"dengan {len(self._rute.titik)} titik")
