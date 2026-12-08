"""Fabrique de l'application (application factory)."""
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFError

from .config import BASE_DIR, DevConfig
from .extensions import csrf, db, login_manager, mail, migrate
from .utils import JOURS, MOIS_COURT, date_court, date_fr, heure

load_dotenv(BASE_DIR / ".env")


def create_app(config_class=DevConfig) -> Flask:
    app = Flask(__name__, instance_path=str(BASE_DIR / "instance"))
    app.config.from_object(config_class)
    Path(app.instance_path).mkdir(exist_ok=True)

    # Extensions
    db.init_app(app)
    # render_as_batch : nécessaire pour modifier des tables SQLite en migration
    migrate.init_app(app, db, render_as_batch=True)
    mail.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    from . import models  # noqa: F401  (enregistre les modèles pour Alembic)

    # Blueprints
    from .admin.routes import bp as admin_bp
    from .booking.routes import bp as booking_bp
    from .public.routes import bp as public_bp
    app.register_blueprint(public_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(admin_bp)

    # Commandes en ligne : flask create-admin, flask seed
    from .commands import register_commands
    register_commands(app)

    # Filtres Jinja pour afficher les dates en français
    app.add_template_filter(date_fr)
    app.add_template_filter(date_court)
    app.add_template_filter(heure)

    @app.context_processor
    def inject_globals():
        return {
            "service_name": app.config["SERVICE_NAME"],
            "jours": JOURS,
            "mois_court": MOIS_COURT,
        }

    register_error_handlers(app)
    return app


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_template(
            "errors/error.html", code=400, title="Formulaire expiré",
            message="La page a expiré. Rechargez-la puis réessayez.",
        ), 400

    @app.errorhandler(404)
    def not_found(error):
        return render_template(
            "errors/error.html", code=404, title="Page introuvable",
            message="Cette page n'existe pas ou le lien n'est plus valide.",
        ), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template(
            "errors/error.html", code=500, title="Erreur du serveur",
            message="Un problème est survenu. Réessayez dans quelques instants.",
        ), 500
