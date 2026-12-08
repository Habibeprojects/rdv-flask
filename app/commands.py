"""Commandes en ligne : `flask create-admin` et `flask seed`."""
from datetime import time, timedelta

import click
from email_validator import EmailNotValidError, validate_email
from flask import Flask

from .extensions import db
from .models import Admin, Appointment, Slot
from .services.slots import SlotError, create_series
from .utils import now_local

# Plages des données de démonstration : matin et après-midi, du lundi au vendredi
DEMO_RANGES = [(time(9, 0), time(12, 0)), (time(14, 0), time(17, 0))]


def register_commands(app: Flask) -> None:
    @app.cli.command("create-admin")
    @click.option("--email", prompt="E-mail de l'administrateur")
    @click.password_option(prompt="Mot de passe (8 caractères minimum)")
    def create_admin(email: str, password: str):
        """Crée un compte administrateur (aucune page d'inscription publique)."""
        try:
            email = validate_email(email, check_deliverability=False).normalized.lower()
        except EmailNotValidError as exc:
            raise click.ClickException(f"E-mail invalide : {exc}")
        if len(password) < 8:
            raise click.ClickException("Le mot de passe doit faire au moins 8 caractères.")
        if db.session.scalar(db.select(Admin).filter_by(email=email)):
            raise click.ClickException(f"Un administrateur {email} existe déjà.")

        admin = Admin(email=email)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrateur {email} créé.")

    @app.cli.command("seed")
    @click.option("--days", default=14, show_default=True, help="Nombre de jours à remplir.")
    @click.option("--minutes", default=30, show_default=True, help="Durée d'un créneau.")
    @click.option("--reset", is_flag=True, help="Supprime d'abord tous les créneaux et rendez-vous.")
    def seed(days: int, minutes: int, reset: bool):
        """Crée des créneaux de démonstration (9h-12h et 14h-17h, lundi-vendredi)."""
        if reset:
            db.session.query(Appointment).delete()
            db.session.query(Slot).delete()
            db.session.commit()
            click.echo("Créneaux et rendez-vous supprimés.")

        today = now_local().date()
        created = skipped = 0
        for offset in range(days):
            day = today + timedelta(days=offset)
            if day.weekday() >= 5:  # samedi, dimanche
                continue
            for start, end in DEMO_RANGES:
                try:
                    created += len(create_series(day, start, end, minutes))
                except SlotError:
                    db.session.rollback()
                    skipped += 1  # plage déjà remplie : on ne crée pas de doublon
        click.echo(f"{created} créneaux créés, {skipped} plages déjà présentes ignorées.")
