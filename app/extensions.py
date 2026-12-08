"""Extensions Flask, créées ici et initialisées dans create_app().

Les séparer évite les imports circulaires entre modèles, routes et services.
"""
from flask_login import LoginManager
from flask_mail import Mail
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
mail = Mail()
csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = "admin.login"  # route ajoutée à l'étape admin
login_manager.login_message = "Veuillez vous connecter."
