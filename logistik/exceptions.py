"""Custom exception untuk aplikasi Logistik Pengiriman Paket."""


class LogistikError(Exception):
    """Base exception untuk seluruh kesalahan di aplikasi logistik."""


class ValidasiError(LogistikError, ValueError):
    """Kesalahan validasi data atau pelanggaran aturan bisnis."""


class KapasitasTerlampauiError(LogistikError, ValueError):
    """Total berat paket melebihi kapasitas maksimal kurir."""


class DataTidakDitemukanError(LogistikError, ValueError):
    """Data kurir, paket, atau pengiriman tidak ditemukan di basis data."""


class DatabaseError(LogistikError):
    """Kesalahan operasi atau integritas basis data SQLite."""
