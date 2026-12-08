"""Configuration de l'application.

Les valeurs secrètes (SECRET_KEY, identifiants SMTP) viennent des variables
d'environnement, chargées depuis le fichier .env (jamais commité).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


class Config:
    # Sécurité
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-.env")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Base de données (SQLite dans le dossier instance/)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'rdv.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # E-mails (Flask-Mail)
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "sandbox.smtp.mailtrap.io")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USE_TLS = _bool("MAIL_USE_TLS", True)
    MAIL_USE_SSL = _bool("MAIL_USE_SSL", False)
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.environ.get(
        "MAIL_DEFAULT_SENDER", "Prise de RDV <no-reply@example.com>"
    )
    MAIL_SUPPRESS_SEND = _bool("MAIL_SUPPRESS_SEND", False)
    MAIL_TIMEOUT = int(os.environ.get("MAIL_TIMEOUT", 10))  # secondes

    # Règles de gestion (cahier des charges)
    SERVICE_NAME = os.environ.get("SERVICE_NAME", "Cabinet Exemple")
    TIMEZONE = os.environ.get("TIMEZONE", "Africa/Casablanca")
    DAYS_AHEAD = 14                  # EF01 : créneaux affichés sur 14 jours
    BOOKING_MIN_NOTICE_HOURS = 1     # RG03 : réserver au moins 1 h avant
    CANCEL_MIN_NOTICE_HOURS = 2      # RG06 : annuler au moins 2 h avant
    MAX_ACTIVE_PER_EMAIL = 3         # RG05 : 3 rendez-vous à venir par e-mail


class DevConfig(Config):
    DEBUG = True


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test"
    SERVER_NAME = "localhost"  # pour construire les liens des e-mails hors requête
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    MAIL_SUPPRESS_SEND = True
