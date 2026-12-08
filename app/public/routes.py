"""Pages publiques (accueil)."""
from flask import Blueprint, render_template

from ..services.slots import free_slots

bp = Blueprint("public", __name__)


@bp.get("/")
def index():
    # L'accueil montre le nombre de créneaux libres et les 6 prochains,
    # pour que le client puisse réserver dès la première page.
    slots = free_slots()
    return render_template("public/index.html", free_count=len(slots), next_slots=slots[:6])
