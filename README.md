# Plateforme de prise de rendez-vous (Flask)

Projet académique de développement web backend : afficher des créneaux,
réserver, annuler, et envoyer un e-mail de confirmation pour chaque
réservation et chaque annulation.

## Fonctionnalités

| Module | Ce que fait l'application | Exigences |
| --- | --- | --- |
| Créneaux | Créneaux des 14 prochains jours, filtre par date, créneaux réservés grisés | EF01–EF04 |
| Réservation | Formulaire validé côté serveur, contrôle anti-double réservation, référence RDV-AAAAMMJJ-XXXX, e-mail de confirmation | EF05–EF10 |
| Annulation | Lien sécurisé reçu par e-mail ou recherche référence + e-mail, créneau libéré, e-mail d'annulation | EF11–EF15 |
| Administration | Connexion, tableau de bord, création de créneaux en série, désactivation, suppression, liste filtrée des rendez-vous, annulation, renvoi d'e-mail | EF16–EF20 |
| Sécurité | CSRF, mots de passe hachés, jeton d'annulation aléatoire, limite de 5 connexions par minute, pages d'erreur 400/404/500 | S01–S10 |

## Installation

Python 3.11 ou plus récent.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp env.example .env                # puis remplir SECRET_KEY et SMTP
flask db upgrade                   # crée instance/rdv.db
flask seed                         # 9h-12h et 14h-17h, lundi-vendredi, 14 jours
flask create-admin                 # demande e-mail et mot de passe
flask run
```

Ouvrir http://127.0.0.1:5000. L'espace administrateur est à `/admin`
(lien en bas de chaque page).

Commandes utiles :

- `flask seed --reset` : vide les créneaux et rendez-vous, puis recrée les données de démo.
- `flask db migrate -m "message"` puis `flask db upgrade` : après une modification de `models.py`.
- `pytest -q` : lance les 41 tests.

## Configurer les e-mails

Sans configuration SMTP, les réservations et annulations fonctionnent quand
même : la page indique que l'e-mail n'a pas pu partir, et l'admin peut le
renvoyer plus tard (règle RG12).

- **Développement** : créer une boîte de test gratuite sur [Mailtrap](https://mailtrap.io)
  et copier ses identifiants SMTP dans `.env`. Aucun e-mail réel n'est envoyé ;
  ils apparaissent dans la boîte Mailtrap.
- **Démonstration** : `MAIL_SERVER=smtp.gmail.com`, `MAIL_PORT=587`, `MAIL_USE_TLS=1`,
  et un **mot de passe d'application** Google dans `MAIL_PASSWORD` (le mot de passe
  normal du compte est refusé). Il faut activer la validation en deux étapes sur le
  compte Google pour créer ce mot de passe.

## Structure

```text
rdv-flask/
├── app/
│   ├── __init__.py          # create_app(), blueprints, filtres, pages d'erreur
│   ├── config.py            # Config, DevConfig, TestConfig + règles (délais, fuseau)
│   ├── extensions.py        # db, migrate, mail, csrf, login_manager
│   ├── models.py            # Slot, Appointment, Admin + index anti-double réservation
│   ├── forms.py             # BookingForm, LookupForm, LoginForm, SlotSeriesForm
│   ├── utils.py             # now_local(), dates en français
│   ├── commands.py          # flask create-admin, flask seed
│   ├── services/
│   │   ├── slots.py         # free_slots(), upcoming_slots(), create_series()
│   │   ├── booking.py       # book_slot(), cancel_appointment() : règles RG01-RG12
│   │   └── emails.py        # send_confirmation(), send_cancellation()
│   ├── public/routes.py     # accueil
│   ├── booking/routes.py    # créneaux, réservation, confirmation, annulation
│   ├── admin/routes.py      # espace administrateur
│   ├── templates/           # pages + emails/ (HTML et texte)
│   └── static/css/
├── migrations/
├── tests/                   # 41 tests pytest (T01-T19 du cahier des charges et plus)
├── env.example
├── requirements.txt
└── run.py
```

## Routes

| Méthode | URL | Rôle |
| --- | --- | --- |
| GET | `/` | Accueil |
| GET | `/creneaux?date=AAAA-MM-JJ` | Créneaux disponibles |
| GET, POST | `/reserver/<slot_id>` | Formulaire et enregistrement |
| GET | `/confirmation/<reference>` | Récapitulatif (seulement pour le navigateur qui a réservé) |
| GET, POST | `/mes-rendez-vous` | Recherche par référence + e-mail |
| GET, POST | `/rendez-vous/annuler/<token>` | Annulation (POST seulement) |
| GET, POST | `/admin/login` | Connexion |
| POST | `/admin/logout` | Déconnexion |
| GET | `/admin` | Tableau de bord |
| GET, POST | `/admin/creneaux` | Liste et création de créneaux |
| POST | `/admin/creneaux/<id>/toggle` | Activer ou désactiver |
| POST | `/admin/creneaux/<id>/supprimer` | Supprimer (si aucun rendez-vous) |
| GET | `/admin/rendez-vous?statut=&date=` | Liste filtrée |
| POST | `/admin/rendez-vous/<id>/annuler` | Annulation par l'admin |
| POST | `/admin/rendez-vous/<id>/renvoyer-email` | Renvoi d'un e-mail en échec |

## Choix techniques à expliquer en soutenance

**Pas de colonne « disponible » sur le créneau.** Un créneau est libre s'il est
actif et n'a aucun rendez-vous confirmé. Stocker un booléen en plus créerait
deux informations qui peuvent se contredire.

**Index unique partiel contre la double réservation (RG01).**

```sql
CREATE UNIQUE INDEX uq_slot_confirmed ON appointment (slot_id)
WHERE status = 'confirmed';
```

Un simple `UNIQUE(slot_id)` empêcherait de réserver à nouveau un créneau après
une annulation. L'index partiel n'impose l'unicité qu'aux rendez-vous
confirmés. Si deux personnes valident le même créneau au même moment, la base
refuse la seconde insertion (`IntegrityError`), le code fait un rollback et
affiche « Ce créneau vient d'être réservé ».

**Couche services.** Les règles de gestion vivent dans `app/services/`, pas dans
les routes ni les templates. Les routes lisent la requête, appellent un service
et affichent le résultat. Les règles se testent donc sans navigateur.

**E-mail après le commit, jamais avant.** Le client ne reçoit une confirmation
que pour un rendez-vous réellement enregistré. Un échec SMTP ne fait pas perdre
la réservation : le statut e-mail passe à `failed` et l'admin peut renvoyer.
L'envoi est limité à 10 secondes (`MAIL_TIMEOUT`) pour ne pas bloquer la page.

**Annulation par jeton.** Le lien de l'e-mail contient un jeton aléatoire de
32 octets ; il est impossible à deviner. L'annulation se fait toujours en POST
avec un jeton CSRF : ouvrir le lien n'annule rien.

**Un seul fuseau horaire.** Les dates sont stockées en heure locale du service
(`TIMEZONE`, par défaut `Africa/Casablanca`) et comparées avec `now_local()`.

## Tests

```bash
pytest -q
```

41 tests, sur une base SQLite en mémoire, sans envoi réel d'e-mail. Ils
couvrent les 19 scénarios T01–T19 du cahier des charges, plus la limite de
3 rendez-vous par e-mail, la recherche par référence, la limite de connexions,
le renvoi d'e-mail et la confidentialité de la page de confirmation.

## Limites connues

- La limite de tentatives de connexion est gardée en mémoire : elle se remet à
  zéro au redémarrage et ne vaut que pour un seul processus.
- Pas de rappel automatique avant le rendez-vous, ni de modification : le
  client annule puis réserve à nouveau (hors périmètre de la V1).
