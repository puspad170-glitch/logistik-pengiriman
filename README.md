# Logistik Pengiriman Paket — Aplikasi TUI Berorientasi Objek

Proyek Ujian Akhir Semester (UAS) mata kuliah Pemrograman Berorientasi Objek menggunakan Python dan SQLite (Studi Kasus No. 9: Logistik Pengiriman Paket).

---

## (a) Deskripsi Aplikasi dan Studi Kasus

**Logistik Pengiriman Paket** adalah aplikasi berbasis antarmuka teks (*Text-based User Interface* / TUI) yang dirancang untuk membantu petugas gudang mengelola data kurir, pendaftaran paket, penyusunan rute pengiriman, serta pemantauan status pengantaran secara persisten di basis data SQLite.

### Aturan Bisnis Studi Kasus
1. **Manajemen Paket:**
  - Setiap paket yang didaftarkan memiliki nomor resi otomatis (`PKT001`, `PKT002`, dst.) yang tersinkronisasi dengan data terakhir di basis data, dengan status awal **Diterima**.
  - Tersedia dua jenis paket: **Paket Biasa** (biaya dasar Rp2.000/kg) dan **Paket Rapuh** (biaya dasar + biaya penanganan tambahan Rp5.000, dilengkapi catatan penanganan khusus serta nilai asuransi Rp100.000/kg).
  - Input berat mendukung satuan kilogram (`kg`) maupun gram (`g`, otomatis dikonversi melalui `@classmethod dari_gram()`).
2. **Manajemen Kurir & Batas Kapasitas:**
  - Kurir dibagi menjadi dua jenis kendaraan: **Kurir Motor** (kapasitas maksimal 20 kg) dan **Kurir Mobil** (kapasitas maksimal 200 kg).
3. **Rute dan Pengiriman:**
  - Satu pengiriman dilayani oleh satu kurir dari **Gudang Utama** dan memiliki satu rute yang berisi satu atau beberapa titik antar (1 titik antar = 1 paket).
  - Sistem menolak penambahan paket apabila total berat melebihi kapasitas maksimal kendaraan kurir (`KapasitasTerlampauiError`).
  - Satu paket hanya dapat ditempatkan pada satu rute pengiriman aktif (`UNIQUE` pada basis data dan validasi di layer domain/service).
4. **Alur Status dan Riwayat Pelacakan:**
  - Status pengiriman berubah secara berurutan satu langkah: `Diterima` → `Dalam Perjalanan` (saat diberangkatkan) → `Terkirim` (saat diantar).
  - Setiap perubahan status dicatat beserta waktu kejadian (`datetime`) pada riwayat status paket.

---

## (b) Daftar Class, Tanggung Jawab, dan Hubungan Antar-Class

Aplikasi menerapkan pemisahan *layer* (**`tui` → `layanan` → `models` + `database`**) agar aturan bisnis pada model terpisah dari akses basis data maupun antarmuka pengguna.

### 1. Daftar Class dan Tanggung Jawab

| Modul | Nama Class | Peran / Layer | Tanggung Jawab |
|-------|------------|---------------|----------------|
| `logistik/models.py` | `CatatanStatus` | Model (Domain) | Menyimpan satu catatan perubahan status paket beserta waktu kejadian (`datetime`). |
| `logistik/models.py` | `Paket` | Model (Domain) | Entitas utama paket; mengelola nomor resi, validasi penerima & berat via `@property`, tarif dasar, dan riwayat status. |
| `logistik/models.py` | `MixinAsuransi` | Model (Mixin) | Menyediakan perhitungan nilai asuransi (`nilai_asuransi()`) untuk paket yang dicakup asuransi. |
| `logistik/models.py` | `PaketRapuh` | Model (Domain) | Subclass dari `MixinAsuransi` dan `Paket`; menambahkan `catatan_penanganan` serta melakukan *override* pada `jenis_paket()` dan `biaya_kirim()`. |
| `logistik/models.py` | `Kurir` *(ABC)* | Model (Abstract) | *Abstract Base Class* kurir; mendefinisikan `@abstractmethod jenis_kendaraan()`, validasi kapasitas, dan *factory method* `buat()`. |
| `logistik/models.py` | `KurirMotor` | Model (Domain) | Subclass konkret `Kurir` untuk kendaraan motor dengan kapasitas maksimal 20 kg. |
| `logistik/models.py` | `KurirMobil` | Model (Domain) | Subclass konkret `Kurir` untuk kendaraan mobil dengan kapasitas maksimal 200 kg. |
| `logistik/models.py` | `TitikAntar` | Model (Domain) | Mengaitkan alamat tujuan pengantaran dengan satu objek `Paket`. |
| `logistik/models.py` | `Rute` | Model (Domain) | Mengelola daftar `TitikAntar` dari titik asal dan menghitung total berat muatan rute. |
| `logistik/models.py` | `Pengiriman` | Model (Domain) | Mengoordinasikan `Kurir` dan `Rute`, memvalidasi batas kapasitas kurir, mengatur keberangkatan/pengantaran, dan menghitung total biaya/asuransi. |
| `logistik/exceptions.py` | `LogistikError` | Exception | Base *custom exception* untuk seluruh kesalahan bisnis dan teknis aplikasi. |
| `logistik/exceptions.py` | `ValidasiError`, `KapasitasTerlampauiError`, `DataTidakDitemukanError`, `DatabaseError` | Exception | *Custom exception* spesifik untuk validasi input/aturan bisnis, kelebihan muatan kurir, data tidak ditemukan, dan kesalahan SQLite. |
| `logistik/database.py` | `Repository` | Repository | Lapisan akses data SQLite; mengelola pembuatan skema tabel, pemetaan baris ke objek OOP, dan CRUD lengkap dengan *parameterized query*. |
| `logistik/layanan.py` | `LayananLogistik` | Service | Lapisan layanan yang menghubungkan `AplikasiTUI` dengan `models` dan `Repository`. |
| `logistik/tui.py` | `Tampilan` | Presentation (UI) | Mengatur render keluaran (tabel, panel, layout dashboard `rich` atau teks standar) dan input pengguna. |
| `logistik/tui.py` | `AplikasiTUI` | Presentation (UI) | Menjalankan perulangan menu utama & sub-menu CRUD serta menangani eksepsi lewat `_aman()` agar program tidak *crash*. |

### 2. Penerapan 4 Pilar OOP
- **Encapsulation:** Atribut internal menggunakan awalan `_` (`_no_resi`, `_penerima`, `_berat_kg`, `_nama`, `_kapasitas_maks`, `_riwayat`, `_titik`) dan diakses melalui `@property` beserta *setter* yang memvalidasi data sebelum disimpan.
- **Inheritance:** `KurirMotor` dan `KurirMobil` mewarisi `Kurir` (`super().__init__()`), sedangkan `PaketRapuh` menerapkan *multiple inheritance* dari `MixinAsuransi` dan `Paket`.
- **Polymorphism (Method Overriding):** `PaketRapuh` menimpa (*override*) `biaya_kirim()` dan `jenis_paket()`; `KurirMotor` dan `KurirMobil` mengimplementasikan `jenis_kendaraan()` secara berbeda, sehingga `Pengiriman.total_biaya()` dapat memanggil `t.paket.biaya_kirim()` secara polimorfik.
- **Abstraction:** `Kurir` merupakan *Abstract Base Class* (`ABC`) dengan `@abstractmethod jenis_kendaraan()` sehingga tidak dapat diinstansiasi langsung; detail SQL disembunyikan di `Repository` dan alur proses di `LayananLogistik`.

### 3. Hubungan Antar-Class
- **Composition (`*--`):** `Paket` memiliki `CatatanStatus`, serta `Pengiriman` memiliki `Rute` yang memiliki `TitikAntar` (bagian dibuat oleh induknya dan ikut terhapus bersama induknya, didukung `ON DELETE CASCADE` di basis data).
- **Aggregation (`o--`):** `TitikAntar` mereferensikan `Paket` yang objeknya dibuat secara independen di luar titik antar.
- **Association (`-->`):** `Pengiriman` berasosiasi dengan `Kurir` yang dapat melayani banyak pengiriman.

```mermaid
classDiagram
    class CatatanStatus {
        +status: str
        +waktu: datetime
    }
    class Paket {
        -_hitung$: int
        +ALUR_STATUS$: list
        -_no_resi: str
        -_penerima: str
        -_berat_kg: float
        -_riwayat: list
        +no_resi
        +penerima
        +berat_kg
        +status
        +berat_valid(nilai)$ bool
        +dari_gram(penerima, gram)$ Paket
        +perbarui_status(status_baru)
        +jenis_paket() str
        +biaya_kirim() int
    }
    class MixinAsuransi {
        +nilai_asuransi() float
    }
    class PaketRapuh {
        -_catatan_penanganan: str
        +catatan_penanganan
        +jenis_paket() str
        +biaya_kirim() int
    }
    class Kurir {
        <<abstract>>
        -_id_kurir: str
        -_nama: str
        -_kapasitas_maks: float
        +buat(jenis, id_kurir, nama)$ Kurir
        +jenis_kendaraan()* str
    }
    class KurirMotor {
        +jenis_kendaraan() str
    }
    class KurirMobil {
        +jenis_kendaraan() str
    }
    class TitikAntar {
        -_alamat: str
        -_paket: Paket
    }
    class Rute {
        -_asal: str
        -_titik: list
        +tambah_titik(alamat, paket)
        +total_berat() float
    }
    class Pengiriman {
        -_id: int
        -_kurir: Kurir
        -_rute: Rute
        +status
        +tambah_paket(alamat, paket)
        +berangkat()
        +antar_semua()
        +total_berat() float
        +total_biaya() int
        +total_asuransi() float
    }

    Paket "1" *-- "1..*" CatatanStatus : komposisi
    Pengiriman "1" *-- "1" Rute : komposisi
    Rute "1" *-- "0..*" TitikAntar : komposisi
    TitikAntar "0..*" o-- "1" Paket : agregasi
    Pengiriman "0..*" --> "1" Kurir : asosiasi
    PaketRapuh --|> Paket
    PaketRapuh --|> MixinAsuransi
    KurirMotor --|> Kurir
    KurirMobil --|> Kurir
```

---

## (c) Struktur Basis Data (SQLite)

Basis data menggunakan **SQLite** dengan `PRAGMA foreign_keys = ON` yang terdiri atas **5 tabel relasional**. Seluruh operasi CRUD (`INSERT`, `SELECT`, `UPDATE`, `DELETE`) pada `logistik/database.py` menggunakan **parameterized query (`?`)** untuk mencegah *SQL Injection*.

### Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    kurir ||--o{ pengiriman : "ditugaskan pada"
    pengiriman ||--o{ titik_antar : "memiliki"
    paket ||--o| titik_antar : "dimuat pada"
    paket ||--|{ riwayat_status : "memiliki"

    kurir {
        TEXT id_kurir PK
        TEXT nama
        TEXT jenis
    }
    paket {
        TEXT no_resi PK
        TEXT penerima
        REAL berat_kg
        TEXT jenis
        TEXT catatan_penanganan
    }
    riwayat_status {
        INTEGER id PK
        TEXT no_resi FK
        TEXT status
        TEXT waktu
    }
    pengiriman {
        INTEGER id PK
        TEXT id_kurir FK
        TEXT asal
    }
    titik_antar {
        INTEGER id PK
        INTEGER id_pengiriman FK
        TEXT alamat
        TEXT no_resi FK "UNIQUE"
    }
```

### Detail Skema Tabel

| Nama Tabel | Kolom & Tipe Data | Keterangan & Constraint |
|------------|-------------------|-------------------------|
| **`kurir`** | `id_kurir` (`TEXT`, PK)<br>`nama` (`TEXT`, NOT NULL)<br>`jenis` (`TEXT`, NOT NULL) | Menyimpan data kurir; `CHECK (jenis IN ('Motor', 'Mobil'))`. |
| **`paket`** | `no_resi` (`TEXT`, PK)<br>`penerima` (`TEXT`, NOT NULL)<br>`berat_kg` (`REAL`, NOT NULL)<br>`jenis` (`TEXT`, NOT NULL)<br>`catatan_penanganan` (`TEXT`, NULL) | Menyimpan data paket biasa maupun rapuh; `CHECK (berat_kg > 0)` dan `CHECK (jenis IN ('Biasa', 'Rapuh'))`. |
| **`riwayat_status`** | `id` (`INTEGER`, PK AUTOINCREMENT)<br>`no_resi` (`TEXT`, FK → `paket`)<br>`status` (`TEXT`, NOT NULL)<br>`waktu` (`TEXT`, NOT NULL) | Menyimpan catatan riwayat status paket beserta waktu (`ON DELETE CASCADE`). |
| **`pengiriman`** | `id` (`INTEGER`, PK AUTOINCREMENT)<br>`id_kurir` (`TEXT`, FK → `kurir`)<br>`asal` (`TEXT`, NOT NULL) | Menyimpan data pengiriman dan kurir penanggung jawab. |
| **`titik_antar`** | `id` (`INTEGER`, PK AUTOINCREMENT)<br>`id_pengiriman` (`INTEGER`, FK → `pengiriman`)<br>`alamat` (`TEXT`, NOT NULL)<br>`no_resi` (`TEXT`, UNIQUE, FK → `paket`) | Menyimpan daftar titik antar dalam rute; `UNIQUE` pada `no_resi` mencegah satu paket masuk ke dua rute (`ON DELETE CASCADE`). |

---

## (d) Daftar Fitur dan Tangkapan Layar

### Daftar Fitur Utama
1. **Menu Utama Berulang & Dashboard Ringkasan:** Loop menu utama (`while True`) dengan opsi keluar (`0`) serta ringkasan pengiriman, kurir, dan paket.
2. **Kelola Kurir (CRUD):** Melihat daftar kurir, menambah kurir (`Motor`/`Mobil`), mengubah data kurir, dan menghapus kurir.
3. **Kelola Paket (CRUD):** Mendaftarkan paket `Biasa` atau `Rapuh` (input `kg` atau `g`), melihat daftar & biaya kirim, melihat detail beserta riwayat status & asuransi, mengubah paket berstatus `Diterima`, dan menghapus paket yang belum masuk rute.
4. **Kelola Pengiriman:** Membuat pengiriman, menambahkan paket ke titik antar rute (dengan pengecekan kapasitas kurir), memberangkatkan (`Dalam Perjalanan`), menandai terkirim (`Terkirim`), melihat detail total berat/biaya/asuransi, dan menghapus pengiriman berstatus `Disusun`.
5. **Isi Data Contoh:** Mengisi data awal secara otomatis saat basis data kosong.

### Tangkapan Layar Aplikasi

#### 1. Menu Utama / Dashboard TUI

Tampilan awal aplikasi berisi dashboard ringkasan dan pilihan menu utama.

![Menu Utama](screenshots/kelola_paket/menu_utama.png)

---

#### 2. Kelola Kurir

**Daftar Kurir**

![Daftar Kurir](screenshots/kelola_kurir/daftar_kurir.png)

**Tambah Kurir**

![Tambah Kurir](screenshots/kelola_kurir/tambah_kurir.png)

![Hasil Tambah Kurir](screenshots/kelola_kurir/tambah_kurir%20(2).png)

**Ubah Kurir**

![Ubah Kurir](screenshots/kelola_kurir/ubah_kurir.png)

![Hasil Ubah Kurir](screenshots/kelola_kurir/ubah_kurir%20(2).png)

**Hapus Kurir**

![Hapus Kurir](screenshots/kelola_kurir/hapus_kurir.png)

---

#### 3. Kelola Paket

**Daftar Paket**

![Daftar Paket](screenshots/kelola_paket/daftar_paket.png)

**Daftarkan Paket Baru**

![Daftarkan Paket Baru](screenshots/kelola_paket/daftarkan_paket_baru.png)

![Hasil Daftarkan Paket Baru](screenshots/kelola_paket/hasil_daftarkan_paket_baru.png)

**Detail dan Riwayat Status Paket**

![Detail dan Riwayat Status Paket](screenshots/kelola_paket/detail_dan_riwayat_status_paket.png)

**Ubah Paket**

![Ubah Paket](screenshots/kelola_paket/ubah_paket.png)

**Hapus Paket**

![Hapus Paket](screenshots/kelola_paket/hapus_paket.png)

![Hasil Hapus Paket](screenshots/kelola_paket/hasil_hapus_paket.png)

---

#### 4. Kelola Data Pengiriman

**Daftar Pengiriman**

![Daftar Pengiriman](screenshots/kelola_data_pengiriman/daftar_pengiriman.png)

**Buat Pengiriman**

![Buat Pengiriman](screenshots/kelola_data_pengiriman/buat_pengiriman.png)

**Tambah Paket ke Rute**

![Tambah Paket ke Rute](screenshots/kelola_data_pengiriman/tambah_paket_ke_rute.png)

**Berangkatkan Pengiriman**

![Berangkatkan](screenshots/kelola_data_pengiriman/berangkatkan.png)

**Tandai Terkirim**

![Tandai Terkirim](screenshots/kelola_data_pengiriman/tandai_terkirim.png)

**Hapus Pengiriman**

![Hapus Pengiriman](screenshots/kelola_data_pengiriman/hapus_pengiriman.png)

---

## (e) Pembagian Tugas Anggota Kelompok

| Anggota | Nama | NIM | Branch GitHub | File yang Di-commit | Fokus Penjelasan Saat Wawancara |
|---------|------|-----|---------------|--------------------|---------------------------------|
| **Anggota 1** | *(Ni Kadek Puspa Tirani Dewi)* | *(2501020081)* | `feature/models-exception` | `logistik/exceptions.py`<br>`logistik/models.py`<br>`logistik/__init__.py`<br>`tests/__init__.py`<br>`tests/test_logistik.py` | Pilar OOP (`ABC`, *inheritance*, *mixin*, *encapsulation* `@property`, *polymorphism*), *custom exception*, dan *unit test*. |
| **Anggota 2** | *(Tiara Kartini)* | *(2501020070)* | `feature/database-layanan` | `logistik/database.py`<br>`logistik/layanan.py`<br>`requirements.txt` | Skema SQLite, pemisahan layer `Repository` & `LayananLogistik`, *parameterized query* (`?`), dan CRUD lengkap (`INSERT`, `SELECT`, `UPDATE`, `DELETE`). |
| **Anggota 3** | *(Gusti Ayu Komang Tari Wardani)* | *(2501020061)* | `feature/tui-readme` | `logistik/tui.py`<br>`main.py`<br>`.gitignore`<br>`screenshots/`<br>`README.md` | Menu TUI (`while True` + keluar), penanganan eksepsi di `_aman()` agar tidak *crash*, *screenshot*, dan laporan `README.md`. |

---

## (f) Cara Instalasi dan Menjalankan Aplikasi

### Prasyarat
- **Python 3.8+** (`sqlite3` sudah tersedia bawaan pada Python).
- Library opsional **`rich`** untuk tampilan tabel/panel/dashboard (jika tidak terpasang, aplikasi otomatis memakai tampilan teks standar).

### Langkah Instalasi

1. **Clone repository kelompok:**
   ```bash
   git clone <link-repository-github-kelompok>
   cd <nama-folder-repository>
   ```

2. **(Opsional) Buat dan aktifkan virtual environment:**
   ```bash
   python -m venv venv

   # Windows:
   venv\Scripts\activate

   # Linux / macOS:
   source venv/bin/activate
   ```

3. **Pasang dependensi:**
   ```bash
   pip install -r requirements.txt
   ```

### Cara Menjalankan Aplikasi

- **Menjalankan aplikasi (database default `logistik.db`):**
  ```bash
  python main.py
  ```

- **Menjalankan aplikasi dengan nama file database tertentu:**
  ```bash
  python main.py data_uji.db
  ```

- **Menjalankan pengujian unit:**
  ```bash
  python -m unittest discover -s tests -v
  ```