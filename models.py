from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Ruangan(db.Model):
    __tablename__ = "ruangan"

    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    lokasi = db.Column(db.String(150))
    kapasitas = db.Column(db.Integer, nullable=False)
    fasilitas = db.Column(db.String(255))
    status_aktif = db.Column(db.Boolean, default=True, nullable=False)

    bookings = db.relationship("Booking", backref="ruangan", lazy=True)

    def __repr__(self):
        return f"<Ruangan {self.nama}>"


class Booking(db.Model):
    __tablename__ = "booking"

    id = db.Column(db.Integer, primary_key=True)
    ruangan_id = db.Column(db.Integer, db.ForeignKey("ruangan.id"), nullable=False)
    nama_peminjam = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120))
    keperluan = db.Column(db.String(255))
    tanggal = db.Column(db.Date, nullable=False)
    jam_mulai = db.Column(db.Time, nullable=False)
    jam_selesai = db.Column(db.Time, nullable=False)
    # status: "aktif" atau "dibatalkan"
    status = db.Column(db.String(20), default="aktif", nullable=False)
    dibuat_pada = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Booking {self.nama_peminjam} - {self.tanggal}>"
