# Sistem Peminjaman Ruang Rapat (Roomify)

Roomify merupakan aplikasi web sederhana berbasis Flask dan **PostgreSQL** untuk mengelola peminjaman (booking) ruang rapat.

## Fitur

### 🏢 Manajemen Ruangan (CRUD)
- **Tambah Ruangan**: Tambahkan ruang rapat baru beserta nama, lokasi (gedung & lantai), kapasitas, dan fasilitas.
- **Daftar & Detail Ruangan**: Menampilkan informasi lengkap ruangan, kapasitas, fasilitas, serta jadwal pemakaian.
- **Edit Ruangan**: Perbarui informasi ruangan kapan saja.
- **Hapus Ruangan**: Hapus ruangan dengan proteksi (ruangan yang memiliki booking aktif tidak dapat dihapus).

### 📅 Manajemen Booking (CRUD)
- **Booking Baru**: Formulir pemesanan ruangan dengan input nama peminjam, email, keperluan, tanggal, dan rentang jam.
- **Edit Booking**: Ubah jadwal atau detail booking yang sudah ada dengan validasi bentrok yang tetap aktif.
- **Pembatalan Booking**: Batalkan booking aktif dengan cepat.
- **Validasi Otomatis Jadwal Bentrok**: Booking tidak bisa disimpan jika jamnya tumpang tindih dengan booking aktif lain di ruangan dan tanggal yang sama.
- **Jadwal Terintegrasi**: Tampilan jadwal hari ini di halaman beranda dan jadwal lengkap per ruangan.

### 🎨 Tampilan & Navigasi
- **Sticky Header**: Navbar tetap terkunci di posisi atas saat halaman di-scroll untuk kemudahan navigasi.
- **Desain Responsif**: Dibangun dengan Bootstrap 5 yang bersih dan mudah digunakan.

## Struktur Proyek

```
ruang-rapat/
├── app.py                  # Entry point Flask, konfigurasi PostgreSQL, & route
├── models.py               # Model database SQLAlchemy (Ruangan, Booking)
├── requirements.txt        # Dependensi Python (Flask, SQLAlchemy, psycopg2, dotenv)
├── .python-version         # Versi Python untuk deployment Vercel (3.12)
├── .env.example            # Contoh konfigurasi environment PostgreSQL
├── .gitignore              # Aturan file sensitif & sementara yang diabaikan Git
├── templates/
│   ├── base.html           # Layout dasar & navbar sticky
│   ├── index.html          # Beranda: daftar ruangan & jadwal hari ini
│   ├── booking_form.html   # Form tambah & edit booking
│   ├── ruangan_form.html   # Form tambah & edit ruangan
│   └── ruangan_detail.html # Detail ruangan & riwayat jadwal
└── public/
    └── style.css           # Kustomisasi gaya CSS (disajikan via CDN di Vercel)
```

## Skema Database (PostgreSQL)

### Tabel `ruangan`
| Kolom          | Tipe          | Keterangan                           |
|----------------|---------------|--------------------------------------|
| `id`           | SERIAL / INT  | Primary key                          |
| `nama`         | VARCHAR(100)  | Nama ruangan                         |
| `lokasi`       | VARCHAR(150)  | Keterangan gedung & lantai           |
| `kapasitas`    | INTEGER       | Kapasitas maksimal (jumlah orang)    |
| `fasilitas`    | VARCHAR(255)  | Contoh: "AC, Whiteboard, Proyektor"  |
| `status_aktif` | BOOLEAN       | Status keaktifan ruangan             |

### Tabel `booking`
| Kolom           | Tipe          | Keterangan                           |
|-----------------|---------------|--------------------------------------|
| `id`            | SERIAL / INT  | Primary key                          |
| `ruangan_id`    | INTEGER       | Foreign key ke `ruangan.id`          |
| `nama_peminjam` | VARCHAR(100)  | Nama peminjam                        |
| `email`         | VARCHAR(120)  | Email peminjam (opsional)            |
| `keperluan`     | VARCHAR(255)  | Keperluan peminjaman (opsional)      |
| `tanggal`       | DATE          | Tanggal booking                      |
| `jam_mulai`     | TIME          | Jam mulai                            |
| `jam_selesai`   | TIME          | Jam selesai                          |
| `status`        | VARCHAR(20)   | `"aktif"` atau `"dibatalkan"`        |
| `dibuat_pada`   | TIMESTAMP     | Waktu pencatatan                     |

*Relasi: Satu `ruangan` memiliki banyak `booking` (one-to-many).*

## Logika Cek Bentrok (Overlap Check)

Dua rentang waktu `[a_mulai, a_selesai)` dan `[b_mulai, b_selesai)`
dianggap tumpang tindih jika:

```
a_mulai < b_selesai  DAN  a_selesai > b_mulai
```

Implementasi terdapat pada fungsi `cek_bentrok()` di `app.py`. Fungsi ini memeriksa jadwal terhadap booking berstatus `"aktif"` pada ruangan dan tanggal yang sama. Saat melakukan edit booking, ID booking tersebut dikecualikan dari pengecekan agar tidak terjadi konflik dengan data diri sendiri.

## Prasyarat

- **Python 3.10+**
- **PostgreSQL** yang sudah terpasang dan berjalan

## Cara Menjalankan

1. **Siapkan database di PostgreSQL**:
   Buat database baru bernama `ruang_rapat` melalui `psql` atau pgAdmin:
   ```sql
   CREATE DATABASE ruang_rapat;
   ```

2. **Buat dan aktifkan virtual environment** (disarankan):
   ```bash
   python -m venv venv
   # Windows (PowerShell/CMD):
   .\venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

3. **Install dependency**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Konfigurasi koneksi PostgreSQL**:
   Salin file `.env.example` menjadi `.env`, lalu sesuaikan kredensial PostgreSQL Anda:
   ```bash
   # Windows (PowerShell):
   Copy-Item .env.example .env

   # Linux/macOS:
   cp .env.example .env
   ```

   Isi file `.env` dapat menggunakan `DATABASE_URL` atau variabel terpisah:
   ```env
   SECRET_KEY=dev-secret-key
   DATABASE_URL=postgresql://postgres:password_anda@localhost:5432/ruang_rapat
   ```
   *(Atau set `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, dan `DB_NAME` jika tidak memakai `DATABASE_URL`.)*

   Anda juga dapat mengatur environment variable secara langsung tanpa file `.env`:
   ```bash
   # Windows PowerShell:
   $env:DATABASE_URL="postgresql://postgres:password_anda@localhost:5432/ruang_rapat"

   # Linux/macOS:
   export DATABASE_URL="postgresql://postgres:password_anda@localhost:5432/ruang_rapat"
   ```

5. **Jalankan aplikasi**:
   ```bash
   python app.py
   ```
   > Saat pertama kali dijalankan, aplikasi akan otomatis membuat tabel (`ruangan` dan `booking`) di PostgreSQL serta mengisi 3 data ruangan awal jika tabel masih kosong.

6. Buka `http://127.0.0.1:5000` pada browser Anda.

## Deploy ke Vercel

Aplikasi ini sudah dikonfigurasi agar siap dijalankan di **Vercel** (Python 3.12 + Fluid Compute):

1. Hubungkan repositori GitHub ini ke proyek Vercel.
2. Tambahkan database PostgreSQL cloud — disarankan **Neon Postgres** melalui **Vercel Marketplace** (`Storage` → `Create Database` → `Neon`), yang otomatis menambahkan environment variable `DATABASE_URL` / `POSTGRES_URL`.
3. Tambahkan environment variable `SECRET_KEY` (string acak) di **Project Settings → Environment Variables**.
4. Setiap *push* ke branch `main` akan otomatis memicu deployment baru di Vercel.


