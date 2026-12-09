"""Class domain kurir: Kurir (abstrak), KurirMotor, dan KurirMobil."""

from abc import ABC, abstractmethod

from exceptions import DataKurirTidakValidError


class Kurir(ABC):
    def __init__(self, id_kurir, nama, kapasitas_maks):
        self._id_kurir = id_kurir
        self.nama = nama                       # lewat setter
        self.kapasitas_maks = kapasitas_maks   # lewat setter

    @property
    def nama(self):
        return self._nama

    @nama.setter
    def nama(self, nilai):
        if not isinstance(nilai, str) or nilai.strip() == "":
            raise DataKurirTidakValidError("Nama", nilai)
        self._nama = nilai

    @property
    def kapasitas_maks(self):
        return self._kapasitas_maks

    @kapasitas_maks.setter
    def kapasitas_maks(self, nilai):
        if not isinstance(nilai, (int, float)) or isinstance(nilai, bool) or nilai <= 0:
            raise DataKurirTidakValidError("Kapasitas", nilai)
        self._kapasitas_maks = nilai

    @abstractmethod
    def jenis_kendaraan(self):
        pass

    def __str__(self):
        return f"Kurir {self._nama} ({self.jenis_kendaraan()}, maks {self._kapasitas_maks} kg)"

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