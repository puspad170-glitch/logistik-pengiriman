import re
import sys

from .exceptions import LogistikError, ValidasiError
from .models import MixinAsuransi, PaketRapuh

try:  # tampilan indah bila library rich terpasang (pip install rich)
    from rich import box
    from rich.console import Console
    from rich.layout import Layout
    from rich.markup import escape
    from rich.panel import Panel
    from rich.table import Table
    ADA_RICH = True
except ImportError:  # cadangan: teks biasa
    ADA_RICH = False


def rupiah(angka):
    return "Rp" + f"{angka:,.0f}".replace(",", ".")


class Tampilan:
    """Kumpulan alat cetak dan input (tidak tahu apa-apa soal logistik).

    Memakai Rich (Panel, Table, Layout) jika tersedia; jika tidak, teks biasa.
    """

    WARNA = {"merah": "31", "hijau": "32", "kuning": "33", "biru": "36", "tebal": "1"}
    ANGKA = re.compile(r"^(Rp)?[\d.,]+$")

    def __init__(self, pakai_rich=True):
        self._rich = ADA_RICH and pakai_rich
        self._konsol = Console() if self._rich else None
        self._warna = sys.stdout.isatty()

    def warna(self, teks, nama):
        return f"\033[{self.WARNA[nama]}m{teks}\033[0m" if self._warna else teks

    # ---------- keluaran ----------
    def judul(self, teks):
        if self._rich:
            self._konsol.print(Panel(escape(teks), border_style="cyan",
                                     style="bold", expand=False))
            return
        garis = "=" * (len(teks) + 4)
        print(f"\n{self.warna(garis, 'biru')}\n{self.warna('  ' + teks, 'tebal')}\n"
              f"{self.warna(garis, 'biru')}")

    def info(self, teks):
        if self._rich:
            self._konsol.print(f"[bold green]\\[OK][/] {escape(teks)}")
        else:
            print(self.warna("[OK] " + teks, "hijau"))

    def galat(self, teks):
        if self._rich:
            self._konsol.print(f"[bold red]\\[!][/] {escape(teks)}")
        else:
            print(self.warna("[!] " + teks, "merah"))

    def kartu(self, judul, teks):
        """Kotak berjudul berisi beberapa baris teks."""
        if self._rich:
            self._konsol.print(Panel(escape(teks), title=escape(judul),
                                     title_align="left", expand=False))
        else:
            print(f"\n--- {judul} ---\n{teks}")

    def _tabel_rich(self, kepala, baris):
        tabel = Table(box=box.HEAVY_HEAD)
        for i, k in enumerate(kepala):
            kanan = all(self.ANGKA.match(b[i]) for b in baris) if baris else False
            tabel.add_column(k, justify="right" if kanan else "left")
        for b in baris:
            tabel.add_row(*(escape(sel) for sel in b))
        return tabel

    def tabel(self, kepala, baris):
        if not baris:
            if self._rich:
                self._konsol.print("[yellow](belum ada data)[/]")
            else:
                print(self.warna("(belum ada data)", "kuning"))
            return
        baris = [[str(sel) for sel in b] for b in baris]
        if self._rich:
            self._konsol.print(self._tabel_rich(kepala, baris))
            return
        lebar = [max(len(kepala[i]), *(len(b[i]) for b in baris))
                 for i in range(len(kepala))]
        pemisah = "+" + "+".join("-" * (w + 2) for w in lebar) + "+"

        def cetak(sel):
            print("| " + " | ".join(s.ljust(w) for s, w in zip(sel, lebar)) + " |")

        print(pemisah)
        cetak(kepala)
        print(pemisah)
        for b in baris:
            cetak(b)
        print(pemisah)

    # ---------- menu ----------
    def menu(self, judul, pilihan):
        if self._rich:
            isi = "\n".join(f"[bold cyan]{k}[/] {escape(l)}" for k, l in pilihan)
            self._konsol.print(Panel(isi, title=escape(judul), title_align="left",
                                     expand=False))
        else:
            self.judul(judul)
            for kode, label in pilihan:
                print(f"  [{kode}] {label}")
        return input("Pilih menu: ").strip()

    def dasbor(self, judul, pilihan, judul_isi, kepala, baris, kaki):
        """Menu utama bergaya dashboard (Layout: header, menu, isi, footer)."""
        if not self._rich:
            return self.menu(judul, pilihan)
        baris = [[str(sel) for sel in b] for b in baris]
        tata = Layout()
        tata.split_column(Layout(name="atas", size=3), Layout(name="tengah"),
                          Layout(name="bawah", size=3))
        tata["tengah"].split_row(Layout(name="menu", size=28), Layout(name="isi"))
        tata["atas"].update(Panel(f"[bold]{escape(judul)}[/]"))
        tata["menu"].update(Panel(
            "\n".join(f"[bold cyan]{k}[/] {escape(l)}" for k, l in pilihan),
            title="Menu"))
        isi = (self._tabel_rich(kepala, baris) if baris
               else "[yellow](belum ada data)[/]")
        tata["isi"].update(Panel(isi, title=escape(judul_isi)))
        tata["bawah"].update(Panel(escape(kaki)))
        Console(height=max(16, 10 + len(baris))).print(tata)
        return input("Pilih menu: ").strip()

    # ---------- input ----------
    def tanya(self, label, bawaan=None):
        akhiran = f" [{bawaan}]" if bawaan else ""
        jawab = input(f"{label}{akhiran}: ").strip()
        return jawab or (bawaan or "")

    def tanya_ya(self, label):
        return input(f"{label} (y/n): ").strip().lower() == "y"

    def jeda(self):
        input("\nTekan Enter untuk lanjut...")


class AplikasiTUI:
    def __init__(self, layanan, tampilan=None):
        self._l = layanan
        self._t = tampilan or Tampilan()

    # ---------- util ----------
    def _aman(self, fungsi, *args):
        """Jalankan aksi; kesalahan aturan bisnis ditampilkan, bukan crash."""
        try:
            return fungsi(*args)
        except (LogistikError, ValueError) as e:
            self._t.galat(str(e))
        return None

    def _parse_berat(self, teks):
        mentah = teks.replace(",", ".")
        satuan = "kg"
        if mentah.lower().endswith("g") and not mentah.lower().endswith("kg"):
            satuan, mentah = "g", mentah[:-1]
        elif mentah.lower().endswith("kg"):
            mentah = mentah[:-2]
        try:
            angka = float(mentah.strip())
            return (int(angka) if angka.is_integer() else angka), satuan
        except ValueError:
            raise ValidasiError("Berat harus berupa angka (contoh: 5, 2.5, atau 150g)")

    def _tanya_angka(self, label):
        return self._parse_berat(self._t.tanya(label))

    # ---------- menu utama ----------
    def jalankan(self):
        pilihan = [("1", "Kelola kurir"), ("2", "Kelola paket"),
                   ("3", "Kelola pengiriman"), ("4", "Isi data contoh"),
                   ("0", "Keluar")]
        while True:
            kode = self._ringkasan_dasbor(pilihan)
            if kode == "0":
                print("Sampai jumpa.")
                return
            aksi = {"1": self._menu_kurir, "2": self._menu_paket,
                    "3": self._menu_pengiriman, "4": self._data_contoh}.get(kode)
            if aksi:
                aksi()
            else:
                self._t.galat("Menu tidak dikenal")

    def _ringkasan_dasbor(self, pilihan):
        pengiriman = self._l.daftar_pengiriman()
        kaki = (f"{len(self._l.daftar_kurir())} kurir  |  "
                f"{len(self._l.daftar_paket())} paket  |  "
                f"{len(pengiriman)} pengiriman")
        baris = [[p.id, p.kurir.nama, len(p.rute.titik), p.total_berat(), p.status]
                 for p in pengiriman]
        return self._t.dasbor(
            "Logistik Pengiriman Paket", pilihan, "Daftar Pengiriman",
            ["ID", "Kurir", "Titik", "Berat (kg)", "Status"], baris, kaki)

    def _data_contoh(self):
        try:
            self._l.isi_data_contoh()
        except (LogistikError, ValueError) as e:
            self._t.galat(str(e))
            return
        self._t.info("Data contoh terisi: 2 kurir, 3 paket, 1 pengiriman")

    # ---------- kurir ----------
    def _menu_kurir(self):
        pilihan = [("1", "Daftar kurir"), ("2", "Tambah kurir"),
                   ("3", "Ubah kurir"), ("4", "Hapus kurir"), ("0", "Kembali")]
        while True:
            kode = self._t.menu("KELOLA KURIR", pilihan)
            if kode == "0":
                return
            if kode == "1":
                self._tampil_kurir()
            elif kode == "2":
                jenis = {"1": "Motor", "2": "Mobil"}.get(
                    self._t.tanya("Jenis kendaraan (1=Motor 20 kg, 2=Mobil 200 kg)"))
                if jenis is None:
                    self._t.galat("Jenis tidak valid")
                    continue
                id_kurir = self._t.tanya("ID kurir (contoh K03)")
                nama = self._t.tanya("Nama kurir")
                k = self._aman(self._l.tambah_kurir, jenis, id_kurir, nama)
                if k:
                    self._t.info(f"Tersimpan: {k}")
            elif kode == "3":
                self._ubah_kurir()
            elif kode == "4":
                self._tampil_kurir()
                self._aman(self._l.hapus_kurir, self._t.tanya("ID kurir"))
            else:
                self._t.galat("Menu tidak dikenal")

    def _ubah_kurir(self):
        self._tampil_kurir()
        kurir = self._aman(self._l.detail_kurir, self._t.tanya("ID kurir yang diubah"))
        if not kurir:
            return
        nama_baru = self._t.tanya("Nama baru", kurir.nama)
        pilihan_j = self._t.tanya(
            "Jenis baru (1=Motor, 2=Mobil, Enter=tetap)")
        jenis_baru = None
        if pilihan_j:
            jenis_baru = {"1": "Motor", "2": "Mobil"}.get(pilihan_j)
            if jenis_baru is None:
                self._t.galat("Jenis tidak valid")
                return
        hasil = self._aman(self._l.ubah_kurir, kurir.id_kurir, nama_baru, jenis_baru)
        if hasil:
            self._t.info(f"Diperbarui: {hasil}")

    def _tampil_kurir(self):
        self._t.tabel(["ID", "Nama", "Kendaraan", "Kapasitas (kg)"],
                      [[k.id_kurir, k.nama, k.jenis_kendaraan(), k.kapasitas_maks]
                       for k in self._l.daftar_kurir()])

    # ---------- paket ----------
    def _menu_paket(self):
        pilihan = [("1", "Daftar paket"), ("2", "Daftarkan paket baru"),
                   ("3", "Detail & riwayat status paket"), ("4", "Ubah paket"),
                   ("5", "Hapus paket"), ("0", "Kembali")]
        while True:
            kode = self._t.menu("KELOLA PAKET", pilihan)
            if kode == "0":
                return
            if kode == "1":
                self._tampil_paket()
            elif kode == "2":
                self._paket_baru()
            elif kode == "3":
                paket = self._aman(self._l.detail_paket, self._t.tanya("No. resi"))
                if paket:
                    self._detail_paket(paket)
            elif kode == "4":
                self._ubah_paket()
            elif kode == "5":
                self._tampil_paket()
                self._aman(self._l.hapus_paket, self._t.tanya("No. resi"))
            else:
                self._t.galat("Menu tidak dikenal")

    def _ubah_paket(self):
        self._tampil_paket()
        paket = self._aman(self._l.detail_paket, self._t.tanya("No. resi yang diubah"))
        if not paket:
            return
        penerima_baru = self._t.tanya("Nama penerima baru", paket.penerima)
        mentah_berat = self._t.tanya("Berat baru (Enter=tetap)", str(paket.berat_kg))
        berat_baru, satuan = paket.berat_kg, "kg"
        if mentah_berat != str(paket.berat_kg):
            try:
                berat_baru, satuan = self._parse_berat(mentah_berat)
            except ValidasiError as e:
                self._t.galat(str(e))
                return
        catatan_baru = None
        if isinstance(paket, PaketRapuh):
            catatan_baru = self._t.tanya("Catatan penanganan baru",
                                         paket.catatan_penanganan)
        hasil = self._aman(self._l.ubah_paket, paket.no_resi, penerima_baru,
                           berat_baru, satuan, catatan_baru)
        if hasil:
            self._t.info(f"Diperbarui: {hasil}")

    def _tampil_paket(self):
        self._t.tabel(["Resi", "Jenis", "Penerima", "Berat (kg)", "Biaya kirim", "Status"],
                      [[p.no_resi, p.jenis_paket(), p.penerima, p.berat_kg,
                        rupiah(p.biaya_kirim()), p.status]
                       for p in self._l.daftar_paket()])

    def _paket_baru(self):
        jenis = {"1": "Biasa", "2": "Rapuh"}.get(
            self._t.tanya("Jenis paket (1=Biasa, 2=Rapuh)"))
        if jenis is None:
            self._t.galat("Jenis tidak valid")
            return
        penerima = self._t.tanya("Nama penerima")
        try:
            berat, satuan = self._tanya_angka("Berat (kg, atau tulis 150g untuk gram)")
        except ValueError as e:
            self._t.galat(str(e))
            return
        catatan = self._t.tanya("Catatan penanganan", "Hati-hati") if jenis == "Rapuh" else None
        paket = self._aman(self._l.daftarkan_paket, jenis, penerima, berat, satuan, catatan)
        if paket:
            self._t.info(f"Terdaftar: {paket}")

    def _detail_paket(self, paket):
        baris = [f"Jenis       : {paket.jenis_paket()}",
                 f"Penerima    : {paket.penerima}",
                 f"Berat       : {paket.berat_kg} kg",
                 f"Biaya kirim : {rupiah(paket.biaya_kirim())}"]
        if isinstance(paket, MixinAsuransi):   # perilaku mixin hanya untuk paket rapuh
            baris.append(f"Asuransi    : {rupiah(paket.nilai_asuransi())}")
            baris.append(f"Penanganan  : {paket.catatan_penanganan}")
        baris.append("Riwayat status:")
        baris += [f"  - {c}" for c in paket.riwayat]
        self._t.kartu(f"PAKET {paket.no_resi}", "\n".join(baris))

    # ---------- pengiriman ----------
    def _menu_pengiriman(self):
        pilihan = [("1", "Daftar pengiriman"), ("2", "Buat pengiriman"),
                   ("3", "Tambah paket ke rute"), ("4", "Berangkatkan"),
                   ("5", "Tandai terkirim"), ("6", "Detail pengiriman"),
                   ("7", "Hapus pengiriman"), ("0", "Kembali")]
        while True:
            kode = self._t.menu("KELOLA PENGIRIMAN", pilihan)
            if kode == "0":
                return
            if kode == "1":
                self._tampil_pengiriman()
            elif kode == "2":
                self._tampil_kurir()
                p = self._aman(self._l.buat_pengiriman, self._t.tanya("ID kurir"))
                if p:
                    self._t.info(f"Pengiriman #{p.id} dibuat. {p}")
            elif kode in "34567":
                self._aksi_pengiriman(kode)
            else:
                self._t.galat("Menu tidak dikenal")

    def _id_pengiriman(self):
        mentah = self._t.tanya("ID pengiriman")
        if not mentah.isdigit():
            raise ValidasiError("ID pengiriman harus berupa angka")
        return int(mentah)

    def _aksi_pengiriman(self, kode):
        try:
            id_p = self._id_pengiriman()
            if kode == "3":
                self._tampil_paket()
                resi = self._t.tanya("No. resi paket")
                alamat = self._t.tanya("Alamat titik antar")
                p = self._l.tambah_paket_ke_pengiriman(id_p, resi, alamat)
                self._t.info(f"Ditambahkan. Total berat sekarang {p.total_berat()} kg "
                             f"dari {p.kurir.kapasitas_maks} kg")
            elif kode == "4":
                self._l.berangkatkan(id_p)
                self._t.info("Pengiriman berangkat. Semua paket berstatus Dalam Perjalanan")
            elif kode == "5":
                self._l.antarkan(id_p)
                self._t.info("Semua paket sudah Terkirim")
            elif kode == "6":
                self._detail_pengiriman(self._l.detail_pengiriman(id_p))
            elif kode == "7":
                if self._t.tanya_ya("Yakin hapus pengiriman ini"):
                    self._l.hapus_pengiriman(id_p)
                    self._t.info("Pengiriman dihapus")
        except (LogistikError, ValueError) as e:
            self._t.galat(str(e))

    def _tampil_pengiriman(self):
        self._t.tabel(["ID", "Kurir", "Titik", "Berat (kg)", "Status"],
                      [[p.id, p.kurir.nama, len(p.rute.titik), p.total_berat(), p.status]
                       for p in self._l.daftar_pengiriman()])

    def _detail_pengiriman(self, p):
        self._t.kartu(f"PENGIRIMAN #{p.id}",
                      f"{p}\nAsal   : {p.rute.asal}\nStatus : {p.status}")
        self._t.tabel(["No", "Alamat", "Resi", "Jenis", "Berat (kg)", "Biaya"],
                      [[i, t.alamat, t.paket.no_resi, t.paket.jenis_paket(),
                        t.paket.berat_kg, rupiah(t.paket.biaya_kirim())]
                       for i, t in enumerate(p.rute.titik, 1)])
        self._t.kartu("Ringkasan",
                      f"Total berat    : {p.total_berat()} kg "
                      f"(maks {p.kurir.kapasitas_maks} kg)\n"
                      f"Total biaya    : {rupiah(p.total_biaya())}\n"
                      f"Total asuransi : {rupiah(p.total_asuransi())}")
