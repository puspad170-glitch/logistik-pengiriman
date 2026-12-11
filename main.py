
"""Titik masuk aplikasi: python main.py [file_database]"""
import sys

from logistik.database import Repository
from logistik.layanan import LayananLogistik
from logistik.tui import AplikasiTUI



def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "logistik.db"
    repo = Repository(path)
    try:
        AplikasiTUI(LayananLogistik(repo)).jalankan()
    except (KeyboardInterrupt, EOFError):
        print("\nKeluar.")
    finally:
        repo.tutup()


if __name__ == "__main__":
    main()
