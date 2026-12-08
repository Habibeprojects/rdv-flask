"""Document Word : textes de chaque membre + banque de questions (depuis soutenance.json)."""
import json
import sys
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

SRC, OUT = sys.argv[1], sys.argv[2]
D = json.load(open(SRC, encoding="utf-8"))
QUI = {"M1": "Membre 1", "M2": "Membre 2", "M3": "Membre 3", "M4": "Membre 4", "Tous": "Tous"}
PINE = RGBColor(0x1F, 0x5C, 0x4F)
MUTED = RGBColor(0x5B, 0x6B, 0x67)

doc = Document()
for sec in doc.sections:
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2)
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for name in ("Heading 1", "Heading 2", "Heading 3", "Title"):
    s = doc.styles[name]
    s.font.name = "Calibri"
    s.font.color.rgb = PINE


def shade(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_)
    tcPr.append(shd)


def note(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic = True
    r.font.color.rgb = MUTED
    return p


doc.add_heading("Soutenance RDV Flask : textes et questions", level=0)
note("Tout ce que chacun dit, diapositive par diapositive, puis les questions que la prof peut poser, avec la réponse et qui répond. "
     "Remplacez « Membre 1 » à « Membre 4 » par vos prénoms. Les numéros de diapositive sont ceux du fichier Soutenance_RDV_Flask.pptx.")

doc.add_heading("Qui fait quoi", level=1)
t = doc.add_table(rows=1, cols=3)
t.style = "Table Grid"
t.alignment = WD_TABLE_ALIGNMENT.CENTER
for c, h in zip(t.rows[0].cells, ("Membre", "Partie", "Durée visée")):
    c.text = ""
    r = c.paragraphs[0].add_run(h)
    r.bold = True
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    shade(c, "1F5C4F")
for m in D["membres"]:
    row = t.add_row().cells
    row[0].text, row[1].text, row[2].text = m["nom"], m["partie"], m["duree"]
note("Durées proposées, à ajuster quand la prof aura donné la durée totale de la soutenance.")

doc.add_heading("Préparation", level=1)
for x in D["preparation"]:
    doc.add_paragraph(x, style="List Bullet")

# Textes par membre
order = ["M1", "M2", "M3", "M4"]
for mid in order:
    m = next(x for x in D["membres"] if x["id"] == mid)
    doc.add_page_break()
    doc.add_heading(f"{m['nom']} : {m['partie']}", level=1)
    slides = [s for s in D["slides"] if s["qui"] == mid]
    words = sum(len(s["texte"].split()) for s in slides)
    note(f"{len(slides)} diapositives, environ {words} mots, soit {round(words / 130)} à {round(words / 110)} minutes à voix haute.")
    for s in slides:
        doc.add_heading(f"Diapositive {s['n']} : {s['titre']}", level=3)
        doc.add_paragraph(s["texte"])
    if mid == "M4":
        pass
    demo = [d for d in D["demo"] if d["qui"] == mid]
    if demo:
        doc.add_heading("Pendant la démo (diapositive 19)", level=3)
        for d in demo:
            p = doc.add_paragraph(style="List Bullet")
            p.add_run("Action : ").bold = True
            p.add_run(d["action"])
            p2 = doc.add_paragraph()
            p2.paragraph_format.left_indent = Cm(0.63)
            p2.add_run("À dire : ").bold = True
            p2.add_run(d["dire"])

# Démo commune
doc.add_page_break()
doc.add_heading("La démo, dans l'ordre", level=1)
s19 = next(s for s in D["slides"] if s["n"] == 19)
doc.add_paragraph(s19["texte"])
for i, d in enumerate(D["demo"], 1):
    p = doc.add_paragraph(style="List Number")
    p.add_run(f"{QUI[d['qui']]} : ").bold = True
    p.add_run(d["action"])
    p2 = doc.add_paragraph()
    p2.paragraph_format.left_indent = Cm(0.63)
    r = p2.add_run("« " + d["dire"] + " »")
    r.italic = True

# Questions
doc.add_page_break()
doc.add_heading("Les questions à préparer", level=1)
note(f"{len(D['questions'])} questions. « Tous » : la personne la plus à l'aise répond. "
     "Les réponses marquées « à adapter » doivent être réécrites avec votre vraie expérience.")
theme = None
for i, q in enumerate(D["questions"], 1):
    if q["theme"] != theme:
        theme = q["theme"]
        doc.add_heading(theme, level=2)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"{i}. {q['q']}")
    r.bold = True
    r2 = p.add_run(f"   ({QUI[q['qui']]})")
    r2.font.color.rgb = PINE
    doc.add_paragraph(q["r"])

# Fiche de révision par membre
doc.add_page_break()
doc.add_heading("Fiche de révision : mes questions", level=1)
for mid in order + ["Tous"]:
    qs = [(i, q) for i, q in enumerate(D["questions"], 1) if q["qui"] == mid]
    doc.add_heading(QUI[mid], level=2)
    for i, q in qs:
        doc.add_paragraph(f"{i}. {q['q']}", style="List Bullet")

doc.save(OUT)
print("ok", OUT)
