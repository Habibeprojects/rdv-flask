"""Service e-mail : confirmation de réservation et d'annulation (EF10, EF15).

Les e-mails partent APRÈS l'enregistrement en base (RG10, RG11). Un échec
d'envoi n'annule jamais l'opération : il est journalisé et le statut e-mail
passe à « failed », pour que l'admin puisse renvoyer l'e-mail (RG12).
"""
import socket

from flask import current_app, render_template, url_for
from flask_mail import Message

from ..extensions import db, mail
from ..models import EMAIL_FAILED, EMAIL_SENT, Appointment


def _send(appt: Appointment, subject: str, template: str, **context) -> bool:
    context = {"appt": appt, "slot": appt.slot, "service_name": current_app.config["SERVICE_NAME"], **context}
    msg = Message(
        subject=subject,
        recipients=[appt.email],
        body=render_template(f"emails/{template}.txt", **context),
        html=render_template(f"emails/{template}.html", **context),
    )
    # Flask-Mail n'a pas d'option de délai : sans limite, un serveur SMTP muet
    # bloquerait la page. On limite donc l'attente le temps de l'envoi.
    previous_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(current_app.config["MAIL_TIMEOUT"])
    try:
        mail.send(msg)
        return True
    except Exception:  # SMTP indisponible, identifiants faux, délai dépassé, etc.
        current_app.logger.exception("Échec de l'envoi de l'e-mail %s pour %s", template, appt.reference)
        return False
    finally:
        socket.setdefaulttimeout(previous_timeout)


def send_confirmation(appt: Appointment) -> bool:
    ok = _send(
        appt,
        f"Confirmation de votre rendez-vous – {appt.reference}",
        "confirmation",
        cancel_url=url_for("booking.cancel", token=appt.cancel_token, _external=True),
        cancel_hours=current_app.config["CANCEL_MIN_NOTICE_HOURS"],
    )
    appt.confirm_email_status = EMAIL_SENT if ok else EMAIL_FAILED
    db.session.commit()
    return ok


def send_cancellation(appt: Appointment) -> bool:
    ok = _send(
        appt,
        f"Annulation de votre rendez-vous – {appt.reference}",
        "annulation",
        booking_url=url_for("booking.slots", _external=True),
    )
    appt.cancel_email_status = EMAIL_SENT if ok else EMAIL_FAILED
    db.session.commit()
    return ok
