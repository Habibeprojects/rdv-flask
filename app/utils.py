"""Petites fonctions partagées : heure locale et dates en français."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import current_app

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def now_local() -> datetime:
    """Heure actuelle dans le fuseau du service, sans tzinfo.

    Toutes les dates sont stockées en heure locale « naïve » : un seul fuseau
    est utilisé (voir TIMEZONE), ce qui simplifie les comparaisons.
    """
    tz = ZoneInfo(current_app.config["TIMEZONE"])
    return datetime.now(tz).replace(tzinfo=None, microsecond=0)


def date_fr(value: date | datetime) -> str:
    """lundi 15 décembre 2026"""
    return f"{JOURS[value.weekday()]} {value.day} {MOIS[value.month - 1]} {value.year}"


MOIS_COURT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def date_court(value: date | datetime) -> str:
    """lun. 15 déc."""
    return f"{JOURS[value.weekday()][:3]}. {value.day} {MOIS_COURT[value.month - 1]}"


def heure(value: datetime) -> str:
    """09:30"""
    return value.strftime("%H:%M")
