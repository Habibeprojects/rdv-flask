"""Formulaires Flask-WTF : validation côté serveur et jeton CSRF (S03)."""
from flask_wtf import FlaskForm
from wtforms import DateField, EmailField, IntegerField, PasswordField, StringField, TextAreaField, TimeField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, Regexp

# RG04 : 8 à 20 caractères, chiffres, espaces et +
PHONE_PATTERN = r"^\+?[0-9 ]{8,20}$"


class BookingForm(FlaskForm):
    full_name = StringField(
        "Nom complet",
        validators=[DataRequired("Le nom est obligatoire."), Length(2, 100, "Entre 2 et 100 caractères.")],
    )
    email = EmailField(
        "Adresse e-mail",
        validators=[DataRequired("L'e-mail est obligatoire."), Email("Adresse e-mail invalide."), Length(max=120)],
    )
    phone = StringField(
        "Téléphone",
        validators=[
            DataRequired("Le téléphone est obligatoire."),
            Regexp(PHONE_PATTERN, message="8 à 20 caractères : chiffres, espaces et +."),
        ],
    )
    reason = TextAreaField(
        "Motif (facultatif)",
        validators=[Optional(), Length(max=255, message="255 caractères au maximum.")],
    )


class LookupForm(FlaskForm):
    reference = StringField(
        "Référence",
        validators=[DataRequired("La référence est obligatoire."), Length(max=20)],
    )
    email = EmailField(
        "Adresse e-mail utilisée",
        validators=[DataRequired("L'e-mail est obligatoire."), Email("Adresse e-mail invalide.")],
    )


class LoginForm(FlaskForm):
    email = EmailField("E-mail", validators=[DataRequired(), Email()])
    password = PasswordField("Mot de passe", validators=[DataRequired()])


class SlotSeriesForm(FlaskForm):
    day = DateField("Date", validators=[DataRequired("La date est obligatoire.")])
    start = TimeField("Début", validators=[DataRequired("L'heure de début est obligatoire.")])
    end = TimeField("Fin", validators=[DataRequired("L'heure de fin est obligatoire.")])
    minutes = IntegerField(
        "Durée d'un créneau (min)",
        default=30,
        validators=[DataRequired(), NumberRange(5, 240, "Entre 5 et 240 minutes.")],
    )


class ActionForm(FlaskForm):
    """Formulaire vide : sert seulement à porter le jeton CSRF des boutons POST."""
