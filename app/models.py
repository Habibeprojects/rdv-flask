"""Modèles de données : Slot, Appointment, Admin.

La disponibilité d'un créneau n'est pas stockée : elle se déduit de ses
rendez-vous. Un créneau est libre s'il est actif et n'a aucun rendez-vous
au statut « confirmed » (RG08).
"""
import secrets
import string
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

STATUS_CONFIRMED = "confirmed"
STATUS_CANCELLED = "cancelled"

EMAIL_PENDING = "pending"
EMAIL_SENT = "sent"
EMAIL_FAILED = "failed"

# Sans 0/O ni 1/I pour éviter les confusions à la lecture d'une référence
_REF_ALPHABET = "".join(c for c in string.ascii_uppercase + string.digits if c not in "01IO")


class Slot(db.Model):
    __tablename__ = "slot"

    id = db.Column(db.Integer, primary_key=True)
    start_at = db.Column(db.DateTime, nullable=False, index=True)
    end_at = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    appointments = db.relationship("Appointment", back_populates="slot", lazy="select")

    __table_args__ = (
        db.CheckConstraint("end_at > start_at", name="ck_slot_end_after_start"),
    )

    @property
    def confirmed_appointment(self):
        return next((a for a in self.appointments if a.status == STATUS_CONFIRMED), None)

    @property
    def is_booked(self) -> bool:
        return self.confirmed_appointment is not None

    def __repr__(self):
        return f"<Slot {self.start_at:%Y-%m-%d %H:%M}-{self.end_at:%H:%M}>"


class Appointment(db.Model):
    __tablename__ = "appointment"

    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("slot.id"), nullable=False)
    reference = db.Column(db.String(20), nullable=False, unique=True)
    cancel_token = db.Column(db.String(64), nullable=False, unique=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.String(255))
    status = db.Column(db.String(10), nullable=False, default=STATUS_CONFIRMED)
    cancelled_by = db.Column(db.String(10))  # "client" ou "admin"
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    cancelled_at = db.Column(db.DateTime)
    confirm_email_status = db.Column(db.String(10), nullable=False, default=EMAIL_PENDING)
    cancel_email_status = db.Column(db.String(10))

    slot = db.relationship("Slot", back_populates="appointments")

    __table_args__ = (
        # RG01 : au plus UN rendez-vous confirmé par créneau.
        # Index unique PARTIEL : les rendez-vous annulés ne comptent pas,
        # donc un créneau libéré peut être réservé à nouveau.
        db.Index(
            "uq_slot_confirmed",
            "slot_id",
            unique=True,
            sqlite_where=db.text("status = 'confirmed'"),
            postgresql_where=db.text("status = 'confirmed'"),
        ),
        db.CheckConstraint(
            "status IN ('confirmed', 'cancelled')", name="ck_appointment_status"
        ),
    )

    @staticmethod
    def new_reference(day: datetime) -> str:
        """Référence lisible, ex. RDV-20261215-4F7K."""
        suffix = "".join(secrets.choice(_REF_ALPHABET) for _ in range(4))
        return f"RDV-{day:%Y%m%d}-{suffix}"

    @staticmethod
    def new_cancel_token() -> str:
        """Jeton d'annulation aléatoire de 32 octets (S02)."""
        return secrets.token_urlsafe(32)

    def __repr__(self):
        return f"<Appointment {self.reference} {self.status}>"


class Admin(UserMixin, db.Model):
    __tablename__ = "admin"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<Admin {self.email}>"


@login_manager.user_loader
def load_admin(admin_id: str):
    return db.session.get(Admin, int(admin_id))
