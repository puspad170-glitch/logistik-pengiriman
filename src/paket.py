"""Class domain paket: CatatanStatus, Paket, MixinAsuransi, dan PaketRapuh."""

from datetime import datetime

from exceptions import (
    BeratTidakValidError,
    CatatanPenangananTidakValidError,
    TransisiStatusError,
)


class CatatanStatus:
    """Satu catatan status paket (dibuat di dalam Paket -> KOMPOSISI)."""

    def __init__(self, status):
        self.status = status
        self.waktu = datetime.now()


class Paket:
    _hitung = 0                       # class attribute: jumlah paket dibuat
    ALUR_STATUS = ["Diterima", "Dalam Perjalanan", "Terkirim"]

    def __init__(self, penerima, berat_kg):
        self.berat_kg = berat_kg      # lewat setter (validasi dulu)
        Paket._hitung += 1
        self._no_resi = f"PKT{Paket._hitung:03d}"
        self._penerima = penerima
        self._riwayat = [CatatanStatus("Diterima")]   # komposisi

    @property
    def no_resi(self):
        return self._no_resi

    @property
    def berat_kg(self):
        return self._berat_kg

    @berat_kg.setter
    def berat_kg(self, nilai):
        if not Paket.berat_valid(nilai):
            raise BeratTidakValidError(nilai)
        self._berat_kg = nilai

    @property
    def status(self):
        return self._riwayat[-1].status

    @staticmethod
    def berat_valid(nilai):
        return isinstance(nilai, (int, float)) and not isinstance(nilai, bool) and nilai > 0

    @classmethod
    def dari_gram(cls, penerima, gram):
        if not isinstance(gram, (int, float)) or isinstance(gram, bool):
            raise BeratTidakValidError(gram)
        return cls(penerima, gram / 1000)

    @classmethod
    def total_dibuat(cls):
        return Paket._hitung

    def perbarui_status(self, status_baru):
        try:                          # gaya EAFP: langsung coba cari posisi status
            posisi_baru = Paket.ALUR_STATUS.index(status_baru)
        except ValueError as e:
            raise TransisiStatusError(self.status, status_baru) from e
        if posisi_baru != Paket.ALUR_STATUS.index(self.status) + 1:
            raise TransisiStatusError(self.status, status_baru)
        self._riwayat.append(CatatanStatus(status_baru))

    def biaya_kirim(self):
        return int(self._berat_kg * 2000)

    def __str__(self):
        return f"{self._no_resi} ({self._berat_kg} kg) -> {self._penerima} [{self.status}]"

    def __repr__(self):
        return f"Paket(no_resi={self._no_resi!r})"


class MixinAsuransi:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def nilai_asuransi(self):
        return self.berat_kg * 100000


class PaketRapuh(MixinAsuransi, Paket):
    def __init__(self, penerima, berat_kg, catatan_penanganan="Hati-hati"):
        super().__init__(penerima, berat_kg)
        self.catatan_penanganan = catatan_penanganan   # lewat setter

    @property
    def catatan_penanganan(self):
        return self._catatan_penanganan

    @catatan_penanganan.setter
    def catatan_penanganan(self, nilai):
        if not isinstance(nilai, str) or nilai.strip() == "":
            raise CatatanPenangananTidakValidError(nilai)
        self._catatan_penanganan = nilai

    def biaya_kirim(self):            # override
        return super().biaya_kirim() + 5000