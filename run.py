"""Point d'entrée : `flask run` (FLASK_APP=run.py) ou `python run.py`."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()
