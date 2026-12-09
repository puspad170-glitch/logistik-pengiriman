"""Class domain pengiriman: TitikAntar, Rute, dan Pengiriman."""

from exceptions import KapasitasTerlampauiError


class TitikAntar:
    """Titik antar. Paket dari luar -> AGREGASI."""

    def __init__(self, alamat, paket):
        self._alamat = alamat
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

    def tambah_titik(self, alamat, paket):
        self._titik.append(TitikAntar(alamat, paket))   # komposisi

    def total_berat(self):
        return sum(t.paket.berat_kg for t in self._titik)

    @property
    def titik(self):
        return list(self._titik)


class Pengiriman:
    def __init__(self, kurir, asal="Gudang Utama"):
        self._kurir = kurir           # asosiasi ke Kurir
        self._rute = Rute(asal)       # komposisi

    def tambah_paket(self, alamat, paket):
        total = self._rute.total_berat() + paket.berat_kg
        if total > self._kurir.kapasitas_maks:
            raise KapasitasTerlampauiError(self._kurir.kapasitas_maks, total)
        self._rute.tambah_titik(alamat, paket)

    def berangkat(self):
        for titik in self._rute.titik:
            titik.paket.perbarui_status("Dalam Perjalanan")

    def antar_semua(self):
        for titik in self._rute.titik:
            titik.paket.perbarui_status("Terkirim")

    def total_berat(self):
        return self._rute.total_berat()

    def __str__(self):
        return f"Pengiriman oleh {self._kurir} dengan {len(self._rute.titik)} titik"