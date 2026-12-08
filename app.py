import os
from datetime import date, datetime
from urllib.parse import quote_plus

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for

from models import Booking, Ruangan, db

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))


def _get_database_uri():
    """Bangun URI koneksi PostgreSQL dari DATABASE_URL, POSTGRES_URL, atau variabel DB_*."""
    database_url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if database_url:
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql+psycopg2://", 1)
        elif database_url.startswith("postgresql://"):
            database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return database_url

    db_user = os.environ.get("DB_USER", "postgres")
    db_password = quote_plus(os.environ.get("DB_PASSWORD", ""))
    db_host = os.environ.get("DB_HOST", "localhost")
    db_port = os.environ.get("DB_PORT", "5432")
    db_name = os.environ.get("DB_NAME", "ruang_rapat")
    return f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"


def _is_database_configured():
    """True jika konfigurasi database tersedia (selalu True di lokal, cek env var di Vercel)."""
    if os.environ.get("VERCEL"):
        return bool(
            os.environ.get("DATABASE_URL")
            or os.environ.get("POSTGRES_URL")
            or os.environ.get("DB_HOST")
        )
    return True


def create_app():
    app = Flask(__name__, static_folder="public", static_url_path="")
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32).hex()
    app.config["SQLALCHEMY_DATABASE_URI"] = _get_database_uri()
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    db.init_app(app)

    db_initialized = False

    @app.before_request
    def _ensure_db_ready():
        nonlocal db_initialized
        if request.endpoint in ("static", "health"):
            return None
        if not _is_database_configured():
            return (
                "<h3>Database PostgreSQL belum dikonfigurasi di Vercel</h3>"
                "<p>Silakan hubungkan database PostgreSQL (misalnya <strong>Neon Postgres</strong> "
                "melalui Vercel Marketplace) atau tambahkan environment variable "
                "<code>DATABASE_URL</code> di pengaturan proyek Vercel, lalu redeploy.</p>",
                503,
            )
        if not db_initialized:
            db.create_all()
            _seed_ruangan_jika_kosong()
            db_initialized = True
        return None

    @app.route("/health")
    def health():
        return {"status": "ok", "database_configured": _is_database_configured()}

    _register_routes(app)
    return app


def _seed_ruangan_jika_kosong():
    """Isi data ruangan contoh kalau tabel ruangan masih kosong."""
    if Ruangan.query.count() == 0:
        contoh_ruangan = [
            Ruangan(nama="Ruang Melati", lokasi="Gedung A, Lantai 1", kapasitas=12, fasilitas="AC, Whiteboard, Proyektor, Video Conference"),
            Ruangan(nama="Ruang Anggrek", lokasi="Gedung A, Lantai 2", kapasitas=12, fasilitas="AC, Whiteboard, Proyektor, Video Conference"),
            Ruangan(nama="Ruang Kenanga", lokasi="Gedung B, Lantai 1", kapasitas=12, fasilitas="AC, Whiteboard, Proyektor, Video Conference"),
        ]
        db.session.bulk_save_objects(contoh_ruangan)
        db.session.commit()


def cek_bentrok(ruangan_id, tanggal, jam_mulai, jam_selesai, exclude_booking_id=None):
    """True jika jadwal baru bentrok dengan booking AKTIF lain di ruangan yang sama.

    Dua rentang waktu [a_mulai, a_selesai) dan [b_mulai, b_selesai) overlap jika:
        a_mulai < b_selesai DAN a_selesai > b_mulai
    """
    query = Booking.query.filter(
        Booking.ruangan_id == ruangan_id,
        Booking.tanggal == tanggal,
        Booking.status == "aktif",
        Booking.jam_mulai < jam_selesai,
        Booking.jam_selesai > jam_mulai,
    )
    if exclude_booking_id is not None:
        query = query.filter(Booking.id != exclude_booking_id)
    return query.first() is not None


def _register_routes(app):
    @app.route("/")
    def index():
        ruangan_list = Ruangan.query.filter_by(status_aktif=True).all()
        hari_ini = date.today()
        booking_hari_ini = (
            Booking.query.filter(
                Booking.tanggal == hari_ini, Booking.status == "aktif"
            )
            .order_by(Booking.jam_mulai)
            .all()
        )
        return render_template(
            "index.html",
            ruangan_list=ruangan_list,
            booking_hari_ini=booking_hari_ini,
            hari_ini=hari_ini,
        )

    @app.route("/ruangan/baru", methods=["GET", "POST"])
    def ruangan_baru():
        if request.method == "POST":
            form = request.form
            nama = form["nama"].strip()
            lokasi = form.get("lokasi", "").strip()
            kapasitas = int(form["kapasitas"])
            fasilitas = form.get("fasilitas", "").strip()

            if not nama:
                flash("Nama ruangan tidak boleh kosong.", "danger")
                return render_template("ruangan_form.html", form=form, ruangan=None)

            ruangan = Ruangan(
                nama=nama,
                lokasi=lokasi,
                kapasitas=kapasitas,
                fasilitas=fasilitas,
            )
            db.session.add(ruangan)
            db.session.commit()
            flash(f'Ruangan "{nama}" berhasil ditambahkan.', "success")
            return redirect(url_for("index"))

        return render_template("ruangan_form.html", form={}, ruangan=None)

    @app.route("/ruangan/<int:ruangan_id>/edit", methods=["GET", "POST"])
    def edit_ruangan(ruangan_id):
        ruangan = Ruangan.query.get_or_404(ruangan_id)

        if request.method == "POST":
            form = request.form
            nama = form["nama"].strip()
            lokasi = form.get("lokasi", "").strip()
            kapasitas = int(form["kapasitas"])
            fasilitas = form.get("fasilitas", "").strip()

            if not nama:
                flash("Nama ruangan tidak boleh kosong.", "danger")
                return render_template(
                    "ruangan_form.html", form=form, ruangan=ruangan
                )

            ruangan.nama = nama
            ruangan.lokasi = lokasi
            ruangan.kapasitas = kapasitas
            ruangan.fasilitas = fasilitas
            db.session.commit()
            flash(f'Ruangan "{nama}" berhasil diperbarui.', "success")
            return redirect(url_for("index"))

        # Pre-fill form dengan data ruangan saat ini
        form = {
            "nama": ruangan.nama,
            "lokasi": ruangan.lokasi or "",
            "kapasitas": str(ruangan.kapasitas),
            "fasilitas": ruangan.fasilitas or "",
        }
        return render_template("ruangan_form.html", form=form, ruangan=ruangan)

    @app.route("/ruangan/<int:ruangan_id>/hapus", methods=["POST"])
    def hapus_ruangan(ruangan_id):
        ruangan = Ruangan.query.get_or_404(ruangan_id)
        # Cek apakah ada booking aktif di ruangan ini
        booking_aktif = Booking.query.filter_by(
            ruangan_id=ruangan_id, status="aktif"
        ).first()
        if booking_aktif:
            flash(
                f'Ruangan "{ruangan.nama}" tidak bisa dihapus karena masih memiliki booking aktif.',
                "danger",
            )
            return redirect(url_for("index"))

        # Hapus semua booking terkait, lalu hapus ruangan
        Booking.query.filter_by(ruangan_id=ruangan_id).delete()
        db.session.delete(ruangan)
        db.session.commit()
        flash(f'Ruangan "{ruangan.nama}" berhasil dihapus.', "success")
        return redirect(url_for("index"))

    @app.route("/ruangan/<int:ruangan_id>")
    def detail_ruangan(ruangan_id):
        ruangan = Ruangan.query.get_or_404(ruangan_id)
        bookings = (
            Booking.query.filter_by(ruangan_id=ruangan_id, status="aktif")
            .order_by(Booking.tanggal, Booking.jam_mulai)
            .all()
        )
        return render_template("ruangan_detail.html", ruangan=ruangan, bookings=bookings)

    @app.route("/booking/baru", methods=["GET", "POST"])
    def booking_baru():
        ruangan_list = Ruangan.query.filter_by(status_aktif=True).all()

        if request.method == "POST":
            form = request.form
            ruangan_id = int(form["ruangan_id"])
            nama_peminjam = form["nama_peminjam"].strip()
            email = form.get("email", "").strip()
            keperluan = form.get("keperluan", "").strip()

            tanggal = datetime.strptime(form["tanggal"], "%Y-%m-%d").date()
            jam_mulai = datetime.strptime(form["jam_mulai"], "%H:%M").time()
            jam_selesai = datetime.strptime(form["jam_selesai"], "%H:%M").time()

            if jam_selesai <= jam_mulai:
                flash("Jam selesai harus lebih besar dari jam mulai.", "danger")
                return render_template(
                    "booking_form.html", ruangan_list=ruangan_list, form=form, booking=None
                )

            if cek_bentrok(ruangan_id, tanggal, jam_mulai, jam_selesai):
                flash(
                    "Jadwal bentrok dengan booking lain di ruangan ini. "
                    "Silakan pilih jam atau ruangan lain.",
                    "danger",
                )
                return render_template(
                    "booking_form.html", ruangan_list=ruangan_list, form=form, booking=None
                )

            booking = Booking(
                ruangan_id=ruangan_id,
                nama_peminjam=nama_peminjam,
                email=email,
                keperluan=keperluan,
                tanggal=tanggal,
                jam_mulai=jam_mulai,
                jam_selesai=jam_selesai,
            )
            db.session.add(booking)
            db.session.commit()
            flash("Booking berhasil dibuat.", "success")
            return redirect(url_for("index"))

        return render_template("booking_form.html", ruangan_list=ruangan_list, form={}, booking=None)

    @app.route("/booking/<int:booking_id>/batal", methods=["POST"])
    def batalkan_booking(booking_id):
        booking = Booking.query.get_or_404(booking_id)
        booking.status = "dibatalkan"
        db.session.commit()
        flash("Booking dibatalkan.", "success")
        return redirect(request.referrer or url_for("index"))

    @app.route("/booking/<int:booking_id>/edit", methods=["GET", "POST"])
    def edit_booking(booking_id):
        booking = Booking.query.get_or_404(booking_id)
        ruangan_list = Ruangan.query.filter_by(status_aktif=True).all()

        if request.method == "POST":
            form = request.form
            ruangan_id = int(form["ruangan_id"])
            nama_peminjam = form["nama_peminjam"].strip()
            email = form.get("email", "").strip()
            keperluan = form.get("keperluan", "").strip()

            tanggal = datetime.strptime(form["tanggal"], "%Y-%m-%d").date()
            jam_mulai = datetime.strptime(form["jam_mulai"], "%H:%M").time()
            jam_selesai = datetime.strptime(form["jam_selesai"], "%H:%M").time()

            if jam_selesai <= jam_mulai:
                flash("Jam selesai harus lebih besar dari jam mulai.", "danger")
                return render_template(
                    "booking_form.html",
                    ruangan_list=ruangan_list,
                    form=form,
                    booking=booking,
                )

            if cek_bentrok(
                ruangan_id, tanggal, jam_mulai, jam_selesai,
                exclude_booking_id=booking.id,
            ):
                flash(
                    "Jadwal bentrok dengan booking lain di ruangan ini. "
                    "Silakan pilih jam atau ruangan lain.",
                    "danger",
                )
                return render_template(
                    "booking_form.html",
                    ruangan_list=ruangan_list,
                    form=form,
                    booking=booking,
                )

            booking.ruangan_id = ruangan_id
            booking.nama_peminjam = nama_peminjam
            booking.email = email
            booking.keperluan = keperluan
            booking.tanggal = tanggal
            booking.jam_mulai = jam_mulai
            booking.jam_selesai = jam_selesai
            db.session.commit()
            flash("Booking berhasil diperbarui.", "success")
            return redirect(url_for("index"))

        # Pre-fill form dengan data booking saat ini
        form = {
            "ruangan_id": str(booking.ruangan_id),
            "nama_peminjam": booking.nama_peminjam,
            "email": booking.email or "",
            "keperluan": booking.keperluan or "",
            "tanggal": booking.tanggal.strftime("%Y-%m-%d"),
            "jam_mulai": booking.jam_mulai.strftime("%H:%M"),
            "jam_selesai": booking.jam_selesai.strftime("%H:%M"),
        }
        return render_template(
            "booking_form.html",
            ruangan_list=ruangan_list,
            form=form,
            booking=booking,
        )


app = create_app()

if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    app.run(debug=debug_mode)
