"""Ajoute au mini-cours les leçons « Les questions » et « Le texte de chacun », depuis soutenance.json."""
import json
import sys

COURSE, SOUT = sys.argv[1], sys.argv[2]
c = json.load(open(COURSE, encoding="utf-8"))
d = json.load(open(SOUT, encoding="utf-8"))
QUI = {"M1": "Membre 1", "M2": "Membre 2", "M3": "Membre 3", "M4": "Membre 4", "Tous": "Tous"}

# retire d'anciennes versions de ces leçons (relance sans doublon)
c["lessons"] = [l for l in c["lessons"] if l["nav"] not in ("Les questions", "Vos textes")]

groups = [
    ("M1", "Questions pour Membre 1 : architecture et base", "database"),
    ("M2", "Questions pour Membre 2 : réservation", "calendar"),
    ("M3", "Questions pour Membre 3 : annulation et e-mails", "send"),
    ("M4", "Questions pour Membre 4 : admin, sécurité, tests", "lock"),
    ("Tous", "Questions pour tout le groupe", "person"),
]
blocks = [
    {"type": "diagram", "diagram": {
        "recipe": "fan", "title": "Qui répond à quoi",
        "desc": "Chaque question va à la personne qui a présenté la partie concernée ; les questions générales vont au groupe.",
        "source": {"title": "Question", "text": "de la prof", "icon": "bulb"},
        "items": [
            {"title": "Membre 1", "text": "architecture, base", "icon": "database"},
            {"title": "Membre 2", "text": "réservation", "icon": "calendar"},
            {"title": "Membre 3", "text": "annulation, e-mails", "icon": "send"},
            {"title": "Membre 4", "text": "admin, tests", "icon": "lock"},
            {"title": "Tous", "text": "projet, limites", "icon": "person"},
        ],
        "result": {"title": "Réponse courte", "text": "puis une preuve"},
    }},
    {"type": "moves", "heading": "Répondre en quatre temps", "heading_icon": "check", "items": [
        "Écoutez la question jusqu'au bout, et laissez répondre la personne de la partie concernée.",
        "Répondez en une ou deux phrases.",
        "Donnez une preuve : un nom de test (T05, T12, T19…), un fichier ou une démo.",
        "Si vous ne savez pas, dites-le, puis expliquez comment vous le vérifieriez.",
    ]},
]
for qui, heading, icon in groups:
    rows = [[q["q"], q["r"]] for q in d["questions"] if q["qui"] == qui]
    blocks.append({"type": "table", "heading": heading, "heading_icon": icon, "head": ["Question", "Réponse"], "rows": rows})
blocks.append({"type": "note", "title": "Deux réponses à adapter", "color": "yellow", "icon": "warning",
               "text": "« Comment vous êtes-vous organisés ? » et « Quelle a été la plus grande difficulté ? » doivent être réécrites avec votre vraie expérience. Les réponses ne doivent jamais inventer un fait."})

q_lesson = {
    "nav": "Les questions", "title": "Les questions de la prof", "icon": "bulb", "color": "yellow",
    "minutes": 6,
    "lead": f"{len(d['questions'])} questions possibles, chacune avec sa réponse et la personne qui répond. Chaque membre relit au moins les siennes et celles du groupe.",
    "blocks": blocks,
}

words = {}
for s in d["slides"]:
    if s["qui"] in ("M1", "M2", "M3", "M4"):
        words[s["qui"]] = words.get(s["qui"], 0) + len(s["texte"].split())
colors = {"M1": "blue", "M2": "green", "M3": "yellow", "M4": "violet"}
mx = max(words.values())
t_lesson = {
    "nav": "Vos textes", "title": "Le texte de chacun", "icon": "person", "color": "green", "minutes": 3,
    "lead": "Chaque membre a un texte écrit, diapositive par diapositive. Il est dans les notes du PowerPoint et dans le document Word « Scripts et questions ». Ici, les phrases à connaître par cœur.",
    "blocks": [
        {"type": "diagram", "diagram": {
            "recipe": "bars", "title": "Longueur de chaque texte",
            "desc": "Nombre de mots à dire par membre ; à 120 mots par minute environ, comptez 3 à 4 minutes chacun.",
            "rows": [{"label": QUI[k], "value": v, "max": mx, "color": colors[k], "text": f"{v} mots"} for k, v in words.items()],
            "footnote": "Comptage des textes de soutenance.json, 8 déc. 2026 ; Membre 1 inclut l'introduction",
        }},
        {"type": "table", "heading": "Les phrases à savoir par cœur", "heading_icon": "flag",
         "head": ["Membre", "Première phrase", "Phrase clé", "Dernière phrase"],
         "rows": [
             ["Membre 1", "Bonjour madame. Nous sommes […]. Nous allons vous présenter notre projet de backend web.",
              "Les routes ne contiennent aucune règle métier.",
              "Je laisse la parole à Membre 2, qui va vous montrer comment on affiche et on réserve un créneau."],
             ["Membre 2", "Merci. Je vais vous présenter l'affichage des créneaux et la réservation.",
              "La vraie protection est dans la base : un index unique partiel.",
              "Je passe la parole à Membre 3 pour l'annulation."],
             ["Membre 3", "Merci. Je vais vous présenter l'annulation et les e-mails.",
              "Ouvrir le lien n'annule jamais ; seul le bouton, en POST, annule.",
              "Je laisse la parole à Membre 4 pour l'administration et la sécurité."],
             ["Membre 4", "Merci. Je vais vous présenter l'espace administrateur, la sécurité et les tests.",
              "Nous avons associé chaque protection à un test automatique.",
              "Merci pour votre attention, nous sommes prêts à répondre à vos questions."],
         ]},
        {"type": "checklist", "heading": "Répéter son texte", "heading_icon": "check", "items": [
            {"when": "Avant", "bold": "Remplacez « Membre 1 » à « Membre 4 »", "text": "par vos prénoms, dans le PowerPoint et le Word."},
            {"when": "Avant", "bold": "Lisez votre texte à voix haute", "text": "avec un chronomètre, deux fois."},
            {"when": "Avant", "bold": "Répétez les passages de relais", "text": "à quatre : chaque dernière phrase appelle le membre suivant."},
            {"when": "Le jour J", "bold": "Ouvrez le mode présentateur", "text": "pour voir votre texte dans les notes sous chaque diapositive."},
        ]},
    ],
}
c["lessons"].extend([q_lesson, t_lesson])
c["start"]["moves"][0]["text"] = "Membre 1 : leçon 2. Membre 2 : leçon 3. Membre 3 : leçon 4. Membre 4 : leçon 5. Puis chacun relit ses questions (leçon 7) et ses phrases clés (leçon 8)."
json.dump(c, open(COURSE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("lessons:", len(c["lessons"]))
