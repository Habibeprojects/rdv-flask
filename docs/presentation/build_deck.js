// Diaporama de soutenance du projet RDV Flask (4 présentateurs).
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa6");
const path = require("path");

// Dossier du skill pptx (apply_theme.js) : à fournir avec la variable PPTX_SKILL_DIR.
const SKILL = process.env.PPTX_SKILL_DIR;
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));

const OUT = process.argv[2];
const CAP = process.argv[3]; // dossier des captures
const DESSINS = path.join(CAP, "..", "dessins");
const SOUT = require(path.join(CAP, "..", "soutenance.json"));
const QUI = { M1: "Membre 1", M2: "Membre 2", M3: "Membre 3", M4: "Membre 4", Tous: "Tous" };
function notesFor(num) {
  const sl = SOUT.slides.find((x) => x.n === num);
  return `[${QUI[sl.qui] || sl.qui}] ${sl.texte}`;
}

const HEX = {
  ink: "1E2B2A", white: "FFFFFF", pine: "1F5C4F", paper: "F3F6F4",
  mint: "DCEDE6", brick: "A8372F", amber: "B07A12", sky: "2F6E8A", muted: "5B6B67",
  line: "C9D6D1", pineDark: "164338",
};

const THEME = {
  name: "RDV Flask",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: HEX.ink, lt1: HEX.white, dk2: HEX.pine, lt2: HEX.paper,
    accent1: HEX.pine, accent2: HEX.mint, accent3: HEX.brick, accent4: HEX.amber,
    accent5: HEX.sky, accent6: HEX.muted, hlink: HEX.pine, folHlink: HEX.muted,
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "Soutenance RDV Flask";
pres.author = "Équipe RDV Flask";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333;

// ---------- icônes ----------
async function icon(name, hex, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + hex, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITRE",
  background: { color: C.accent1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.7, w: 6.2, h: 2.2, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 4.15, w: 6.0, h: 1.6, fontSize: 18, color: C.accent2, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION",
  background: { color: C.accent1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 2.4, w: 7.4, h: 1.5, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 4.1, w: 7.2, h: 1.2, fontSize: 18, color: C.accent2, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENU",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 12.1, h: 0.85, fontSize: 34, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Projet RDV Flask", options: { x: 0.6, y: 7.0, w: 4, h: 0.3, fontSize: 10, color: C.accent6, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
});

let n = 0;
const id = (p) => `${p}-${++n}`;

// ---------- motif : le ticket de rendez-vous ----------
// Un ticket = carte arrondie, ligne pointillée de détachement, deux encoches.
function ticket(slide, { x, y, w, h, tear, fill, line, bg, top, bottom, topColor, bottomColor, topSize = 28, bottomSize = 14 }) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: line, width: 1.25 }, objectName: id("ticket") });
  const ty = y + tear;
  slide.addShape(pres.shapes.LINE, { x: x + 0.18, y: ty, w: w - 0.36, h: 0, line: { color: line, width: 1.25, dashType: "dash" }, objectName: id("dechirure") });
  const d = 0.26;
  slide.addShape(pres.shapes.OVAL, { x: x - d / 2, y: ty - d / 2, w: d, h: d, fill: { color: bg }, line: { color: line, width: 1.25 }, objectName: id("encoche") });
  slide.addShape(pres.shapes.OVAL, { x: x + w - d / 2, y: ty - d / 2, w: d, h: d, fill: { color: bg }, line: { color: line, width: 1.25 }, objectName: id("encoche") });
  // masque la moitié extérieure des encoches
  slide.addShape(pres.shapes.RECTANGLE, { x: x - d / 2 - 0.02, y: ty - d / 2 - 0.02, w: d / 2 + 0.005, h: d + 0.04, fill: { color: bg }, line: { color: bg, width: 0 }, objectName: id("masque") });
  slide.addShape(pres.shapes.RECTANGLE, { x: x + w - 0.005 + 0.0, y: ty - d / 2 - 0.02, w: d / 2 + 0.03, h: d + 0.04, fill: { color: bg }, line: { color: bg, width: 0 }, objectName: id("masque") });
  if (top) slide.addText(top, { x: x + 0.25, y: y + 0.08, w: w - 0.5, h: tear - 0.14, fontSize: topSize, bold: true, color: topColor, valign: "middle", margin: 0, isTextBox: true, objectName: id("ticket-haut") });
  if (bottom) slide.addText(bottom, { x: x + 0.25, y: ty + 0.1, w: w - 0.5, h: h - tear - 0.18, fontSize: bottomSize, color: bottomColor, valign: "top", margin: 0, isTextBox: true, objectName: id("ticket-bas") });
}

function iconCircle(slide, data, x, y, d, fill) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: id("cercle") });
  const p = d * 0.25;
  slide.addImage({ data, x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, objectName: id("icone") });
}

function shot(slide, file, x, y, w) {
  const h = w * 474 / 800;
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.06, y: y - 0.06, w: w + 0.12, h: h + 0.12, rectRadius: 0.08, fill: { color: C.background1 }, line: { color: HEX.line, width: 1 }, shadow: { type: "outer", color: "1E2B2A", opacity: 0.12, blur: 8, offset: 2, angle: 90 }, objectName: id("cadre") });
  slide.addImage({ path: path.join(CAP, file), x, y, w, h, altText: "Capture d'écran du site : " + file.replace(".jpg", ""), objectName: id("capture") });
  return h;
}

const DIMS = { "l2-1-layers.png": [2640, 1614], "l3-1-decision.png": [2640, 1806], "l4-1-doors.png": [2640, 1140] };
function drawing(slide, file, x, y, w, alt) {
  const [pw, ph] = DIMS[file];
  const h = w * ph / pw;
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.08, y: y - 0.08, w: w + 0.16, h: h + 0.16, rectRadius: 0.1, fill: { color: C.background1 }, line: { color: HEX.line, width: 1 }, objectName: id("cadre-dessin") });
  slide.addImage({ path: path.join(DESSINS, file), x, y, w, h, altText: alt, objectName: id("dessin") });
  return h;
}

function sectionTicket(slide, num, label) {
  ticket(slide, { x: 9.0, y: 1.9, w: 3.3, h: 3.7, tear: 2.5, fill: HEX.pineDark, line: "4F8A7B", bg: HEX.pine, top: [{ text: num, options: { fontSize: 110, bold: true, color: C.background1 } }], bottom: label, topColor: C.background1, bottomColor: C.accent2, bottomSize: 16 });
}

function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENU", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}

(async () => {
  const I = {
    cal: await icon("FaCalendarDays", HEX.white),
    check: await icon("FaCalendarCheck", HEX.white),
    mail: await icon("FaEnvelope", HEX.white),
    ok: await icon("FaCheck", HEX.white),
    no: await icon("FaXmark", HEX.white),
    warn: await icon("FaTriangleExclamation", HEX.white),
    user: await icon("FaUser", HEX.white),
    term: await icon("FaTerminal", HEX.white),
  };

  // ===== 1. Titre =====
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITRE", sectionTitle: "Introduction" });
  s.addText("Prise de rendez-vous en ligne avec Flask", { placeholder: "title" });
  s.addText("Projet backend web, équipe de 4\nMembre 1, Membre 2, Membre 3, Membre 4", { placeholder: "body" });
  shot(s, "accueil.jpg", 7.25, 2.0, 5.4);
  s.addNotes(notesFor(1));

  // ===== 2. Le besoin =====
  s = content("Ce que le site devait faire", "Introduction");
  const needs = [
    [I.cal, "Afficher les créneaux", "Les horaires libres des 14 prochains jours, jour par jour."],
    [I.check, "Réserver et annuler", "Un formulaire pour réserver. Un lien ou une référence pour annuler."],
    [I.mail, "Un e-mail à chaque fois", "Une confirmation à la réservation, un message à l'annulation."],
  ];
  needs.forEach(([ic, t, d], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.6, w: 3.8, h: 2.7, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: HEX.line, width: 1 }, objectName: id("carte") });
    iconCircle(s, ic, x + 0.3, 1.9, 0.75, C.accent1);
    s.addText(t, { x: x + 0.3, y: 2.8, w: 3.2, h: 0.5, fontSize: 20, bold: true, color: C.text1, margin: 0, isTextBox: true });
    s.addText(d, { x: x + 0.3, y: 3.3, w: 3.2, h: 0.9, fontSize: 15, color: C.accent6, margin: 0, valign: "top", isTextBox: true });
  });
  [["41", "tests automatiques qui passent"], ["15", "routes Flask, 3 blueprints"], ["3", "tables en base SQLite"]].forEach(([v, l], i) => {
    const x = 0.6 + i * 4.1;
    s.addText(v, { x, y: 4.75, w: 3.8, h: 1.1, fontSize: 60, bold: true, color: C.accent1, margin: 0, isTextBox: true });
    s.addText(l, { x, y: 5.85, w: 3.8, h: 0.4, fontSize: 15, color: C.text1, margin: 0, isTextBox: true });
  });
  s.addText("Chiffres relevés sur le projet le 8 décembre 2026 (pytest, flask routes, models.py).", { x: 0.6, y: 6.4, w: 12, h: 0.3, fontSize: 11, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes(notesFor(2));

  // ===== 3. Plan =====
  s = content("Quatre parties, quatre voix", "Introduction");
  const parts = [
    ["Membre 1", "Architecture Flask et base de données"],
    ["Membre 2", "Afficher les créneaux et réserver"],
    ["Membre 3", "Annuler et envoyer les e-mails"],
    ["Membre 4", "Admin, sécurité et tests"],
  ];
  parts.forEach(([m, t], i) => {
    ticket(s, { x: 0.6 + i * 3.1, y: 1.7, w: 2.8, h: 2.9, tear: 1.3, fill: i % 2 ? C.background1 : C.accent2, line: HEX.pine, bg: HEX.white, top: m, bottom: [{ text: t, options: { breakLine: true, bold: true, fontSize: 17, color: C.text1 } }, { text: "3 à 4 min", options: { fontSize: 14, color: C.accent6 } }], topColor: C.accent1, bottomColor: C.text1, topSize: 26 });
  });
  s.addText("Temps proposés, à ajuster à la durée donnée par la prof. Ensuite : la démo ensemble, puis les questions.", { x: 0.6, y: 5.0, w: 12, h: 0.5, fontSize: 15, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes(notesFor(3));

  // ===== M1 =====
  pres.addSection({ title: "Membre 1 : architecture" });
  s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Membre 1 : architecture" });
  s.addText("Membre 1 : l'architecture Flask", { placeholder: "title" });
  s.addText("Les couches du code, create_app() et la base de données", { placeholder: "body" });
  sectionTicket(s, "1", "Architecture");
  s.addNotes(notesFor(4));

  s = content("Le code est rangé en couches", "Membre 1 : architecture");
  drawing(s, "l2-1-layers.png", 0.68, 1.65, 6.6, "Dessin des quatre couches : templates Jinja, routes, services, modèles SQLite");
  s.addText([
    { text: "Une route reçoit la requête et appelle un service.", options: { bullet: true, breakLine: true } },
    { text: "Le service applique les règles et écrit en base.", options: { bullet: true, breakLine: true } },
    { text: "Les routes ne contiennent aucune règle métier : on peut tester les règles sans navigateur.", options: { bullet: true, breakLine: true } },
    { text: "create_app() assemble tout : configuration, extensions (SQLAlchemy, Mail, CSRF, Login), blueprints.", options: { bullet: true } },
  ], { x: 7.75, y: 1.7, w: 4.95, h: 4.6, fontSize: 17, color: C.text1, paraSpaceAfter: 12, valign: "top", margin: 0, isTextBox: true });
  s.addNotes(notesFor(5));

  s = content("Trois tables suffisent", "Membre 1 : architecture");
  const tables = [
    ["Slot (créneau)", ["début, fin, actif ou non", "la fin doit suivre le début", "libre = aucun rendez-vous confirmé"]],
    ["Appointment (rendez-vous)", ["nom, e-mail, téléphone, motif", "référence et jeton d'annulation uniques", "statut : confirmé ou annulé"]],
    ["Admin", ["e-mail unique", "mot de passe haché, jamais en clair"]],
  ];
  tables.forEach(([t, b], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.6, w: 3.8, h: 2.9, rectRadius: 0.12, fill: { color: i === 1 ? C.accent2 : C.background2 }, line: { color: HEX.line, width: 1 }, objectName: id("table") });
    s.addText(t, { x: x + 0.3, y: 1.8, w: 3.2, h: 0.55, fontSize: 19, bold: true, color: C.accent1, margin: 0, isTextBox: true });
    s.addText(b.map((x2, k) => ({ text: x2, options: { bullet: true, breakLine: k < b.length - 1 } })), { x: x + 0.3, y: 2.45, w: 3.3, h: 2.6, fontSize: 15, color: C.text1, paraSpaceAfter: 8, valign: "top", margin: 0, isTextBox: true });
  });
  s.addText("Pas de colonne « libre » : la disponibilité est calculée. Un créneau est libre s'il n'a aucun rendez-vous confirmé.", { x: 0.6, y: 4.85, w: 12.1, h: 0.7, fontSize: 16, italic: true, color: C.text1, margin: 0, isTextBox: true });
  s.addNotes(notesFor(6));

  // ===== M2 =====
  pres.addSection({ title: "Membre 2 : réservation" });
  s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Membre 2 : réservation" });
  s.addText("Membre 2 : afficher et réserver", { placeholder: "title" });
  s.addText("Les règles de disponibilité, la réservation, le double clic", { placeholder: "body" });
  sectionTicket(s, "2", "Réservation");
  s.addNotes(notesFor(7));

  s = content("Un créneau libre respecte quatre règles", "Membre 2 : réservation");
  shot(s, "creneaux.jpg", 0.66, 1.66, 7.2);
  const rules = ["Il est actif", "Il commence dans 1 h ou plus", "Il tombe dans les 14 prochains jours", "Il n'a aucun rendez-vous confirmé"];
  rules.forEach((r, i) => {
    const y = 1.75 + i * 1.0;
    iconCircle(s, I.ok, 8.4, y, 0.55, C.accent1);
    s.addText(r, { x: 9.1, y, w: 3.7, h: 0.55, fontSize: 17, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
  });
  s.addText("Un horaire barré est déjà réservé.", { x: 0.6, y: 6.25, w: 7.3, h: 0.4, fontSize: 13, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes(notesFor(8));

  s = content("Au clic, on revérifie tout", "Membre 2 : réservation");
  drawing(s, "l3-1-decision.png", 0.68, 1.55, 7.2, "Dessin de check_bookable() : actif, une heure ou plus, déjà pris, puis formulaire");
  s.addText([
    { text: "La page a pu être affichée il y a dix minutes.", options: { bold: true, breakLine: true } },
    { text: "On ne fait jamais confiance à ce qui vient du navigateur.", options: { breakLine: true } },
  ], { x: 8.4, y: 1.7, w: 4.3, h: 1.6, fontSize: 17, color: C.text1, valign: "top", paraSpaceAfter: 8, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.4, y: 3.6, w: 4.3, h: 1.9, rectRadius: 0.1, fill: { color: C.accent2 }, line: { color: C.accent2, width: 0 }, objectName: id("encart") });
  s.addText([{ text: "check_bookable()", options: { bold: true, fontFace: "Courier New", breakLine: true } }, { text: "Une réponse fausse : message clair, rien n'est enregistré." }], { x: 8.65, y: 3.6, w: 3.85, h: 1.9, fontSize: 16, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
  s.addNotes(notesFor(9));

  s = content("La réservation en cinq étapes", "Membre 2 : réservation");
  const steps = [["1", "Vérifier", "règles + 3 rendez-vous max par e-mail"], ["2", "Enregistrer", "commit en base"], ["3", "Index unique", "bloque le doublon"], ["4", "E-mail", "envoyé après le commit"], ["5", "Confirmation", "référence affichée"]];
  steps.forEach(([k, t, d], i) => {
    const x = 0.6 + i * 2.5;
    ticket(s, { x, y: 1.8, w: 2.15, h: 2.3, tear: 1.05, fill: k === "4" ? C.accent2 : C.background2, line: HEX.pine, bg: HEX.white, top: k, bottom: [{ text: t, options: { bold: true, fontSize: 17, color: C.text1, breakLine: true } }, { text: d, options: { fontSize: 13, color: C.accent6 } }], topColor: C.accent1, bottomColor: C.text1, topSize: 34 });
    if (i < 4) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.18, y: 2.18, w: 0.28, h: 0.3, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: id("fleche") });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.6, w: 12.1, h: 1.3, rectRadius: 0.1, fill: { color: C.accent2 }, line: { color: C.accent2, width: 0 }, objectName: id("encart") });
  s.addText([{ text: "L'e-mail part après l'enregistrement. ", options: { bold: true } }, { text: "Une panne d'e-mail n'annule jamais une réservation. Après le formulaire, le site redirige vers la confirmation (Post/Redirect/Get) : recharger la page ne réserve pas deux fois." }], { x: 0.9, y: 4.6, w: 11.5, h: 1.3, fontSize: 16, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
  s.addNotes(notesFor(10));

  s = content("Deux clients, le même créneau, la même seconde", "Membre 2 : réservation");
  const lanes = [["Client A", "Vérification OK", "Enregistré", C.accent1, I.ok], ["Client B", "Vérification OK", "Refusé par la base", C.accent3, I.no]];
  lanes.forEach(([who, v, r, col, ic], i) => {
    const y = 1.7 + i * 1.35;
    const boxes = [[who, C.background2], [v, C.background2], [r, col]];
    boxes.forEach(([t, f], j) => {
      const x = 0.6 + j * 2.75;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 2.35, h: 0.95, rectRadius: 0.1, fill: { color: f }, line: { color: j === 2 ? f : HEX.line, width: 1 }, objectName: id("etape") });
      s.addText(t, { x: x + 0.15, y, w: j === 2 ? 1.6 : 2.05, h: 0.95, fontSize: 16, bold: j !== 1, color: j === 2 ? C.background1 : C.text1, valign: "middle", margin: 0, isTextBox: true });
      if (j < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.4, y: y + 0.33, w: 0.3, h: 0.3, fill: { color: C.accent6 }, line: { color: C.accent6, width: 0 }, objectName: id("fleche") });
    });
    iconCircle(s, ic, 0.6 + 2 * 2.75 + 1.75, y + 0.2, 0.55, col === C.accent1 ? C.accent1 : C.accent3);
  });
  s.addText("Le client B voit : « Ce créneau vient d'être réservé. Merci d'en choisir un autre. »", { x: 0.6, y: 4.5, w: 8.0, h: 0.6, fontSize: 15, italic: true, color: C.text1, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.0, y: 1.7, w: 3.7, h: 2.3, rectRadius: 0.1, fill: { color: C.text1 }, line: { color: C.text1, width: 0 }, objectName: id("code") });
  s.addText([{ text: "Index unique partiel", options: { bold: true, color: C.accent2, fontSize: 15, breakLine: true } }, { text: " ", options: { breakLine: true, fontSize: 8 } }, { text: "uq_slot_confirmed\nsur appointment(slot_id)\nWHERE status = 'confirmed'", options: { fontFace: "Courier New", fontSize: 14, color: C.background1 } }], { x: 9.25, y: 1.85, w: 3.25, h: 2.0, valign: "top", margin: 0, isTextBox: true });
  s.addText("Un seul rendez-vous confirmé par créneau, garanti par la base. Prouvé par le test T05.", { x: 0.6, y: 5.4, w: 12.1, h: 0.6, fontSize: 17, bold: true, color: C.accent1, margin: 0, isTextBox: true });
  s.addNotes(notesFor(11));

  // ===== M3 =====
  pres.addSection({ title: "Membre 3 : annulation et e-mails" });
  s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Membre 3 : annulation et e-mails" });
  s.addText("Membre 3 : annuler et prévenir", { placeholder: "title" });
  s.addText("Les deux chemins d'annulation et le suivi des e-mails", { placeholder: "body" });
  sectionTicket(s, "3", "Annulation");
  s.addNotes(notesFor(12));

  s = content("Deux chemins, une seule fonction", "Membre 3 : annulation et e-mails");
  drawing(s, "l4-1-doors.png", 0.68, 1.55, 7.9, "Dessin des deux chemins d'annulation : lien secret ou référence plus e-mail, puis bouton POST, puis créneau libre");
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.95, y: 1.6, w: 3.75, h: 3.3, rectRadius: 0.12, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: id("resultat") });
  s.addText([{ text: "cancel_appointment()", options: { bold: true, fontSize: 18, breakLine: true } }, { text: "statut annulé, créneau libéré, e-mail d'annulation envoyé", options: { fontSize: 15 } }], { x: 9.2, y: 1.6, w: 3.3, h: 3.3, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.25, w: 12.1, h: 1.4, rectRadius: 0.1, fill: { color: "F8E3E0" }, line: { color: "E8BAB4", width: 1 }, objectName: id("alerte") });
  iconCircle(s, I.warn, 0.9, 5.6, 0.7, C.accent3);
  s.addText([{ text: "Ouvrir le lien n'annule jamais. ", options: { bold: true } }, { text: "La page s'affiche (GET), seul le bouton annule (POST), car les messageries ouvrent parfois les liens toutes seules. Le client peut annuler jusqu'à 2 h avant le rendez-vous (test T12)." }], { x: 1.85, y: 5.25, w: 10.6, h: 1.4, fontSize: 16, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
  s.addNotes(notesFor(13));

  s = content("Chaque e-mail est suivi", "Membre 3 : annulation et e-mails");
  const st = [["pending", "juste avant l'envoi", "le rendez-vous est déjà enregistré", C.background2, C.text1], ["sent", "le serveur SMTP a accepté", "le client voit « e-mail envoyé »", C.accent2, C.accent1], ["failed", "erreur ou délai de 10 s dépassé", "réservation gardée ; l'admin peut renvoyer", "F8E3E0", C.accent3]];
  st.forEach(([k, q, w, f, kc], i) => {
    const y = 1.65 + i * 1.45;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 5.6, h: 1.2, rectRadius: 0.1, fill: { color: f }, line: { color: HEX.line, width: 1 }, objectName: id("statut") });
    s.addText(k, { x: 0.85, y, w: 1.4, h: 1.2, fontSize: 18, bold: true, fontFace: "Courier New", color: kc, valign: "middle", margin: 0, isTextBox: true });
    s.addText([{ text: q, options: { bold: true, breakLine: true } }, { text: w }], { x: 2.3, y, w: 3.75, h: 1.2, fontSize: 14, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
  });
  shot(s, "confirmation.jpg", 6.75, 1.71, 5.9);
  s.addText("Démo sans serveur SMTP : la réservation reste valide et l'échec est affiché au client.", { x: 6.7, y: 5.4, w: 6.0, h: 0.6, fontSize: 13, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes(notesFor(14));

  // ===== M4 =====
  pres.addSection({ title: "Membre 4 : admin, sécurité, tests" });
  s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Membre 4 : admin, sécurité, tests" });
  s.addText("Membre 4 : admin et tests", { placeholder: "title" });
  s.addText("Ce que gère l'administrateur et comment on le prouve", { placeholder: "body" });
  sectionTicket(s, "4", "Admin et tests");
  s.addNotes(notesFor(15));

  s = content("L'espace administrateur", "Membre 4 : admin, sécurité, tests");
  shot(s, "admin-rendez-vous.jpg", 0.66, 1.66, 7.2);
  const adm = [["Tableau de bord", "total, confirmés, annulés, e-mails en échec"], ["Créneaux", "création en série, chevauchement refusé"], ["Rendez-vous", "filtrer, annuler, renvoyer un e-mail"]];
  adm.forEach(([t, d], i) => {
    const y = 1.7 + i * 1.4;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.4, y, w: 4.3, h: 1.15, rectRadius: 0.1, fill: { color: C.background2 }, line: { color: HEX.line, width: 1 }, objectName: id("fonction") });
    s.addText([{ text: t, options: { bold: true, fontSize: 17, color: C.accent1, breakLine: true } }, { text: d, options: { fontSize: 14, color: C.text1 } }], { x: 8.65, y, w: 3.9, h: 1.15, valign: "middle", margin: 0, isTextBox: true });
  });
  s.addText("Un créneau déjà réservé ne peut être ni supprimé ni désactivé.", { x: 0.6, y: 6.25, w: 12, h: 0.4, fontSize: 13, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes(notesFor(16));

  s = content("Chaque protection a son test", "Membre 4 : admin, sécurité, tests");
  const hdr = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.accent1 } } });
  const rows = [
    [hdr("Ce qu'on protège"), hdr("Protection"), hdr("Preuve")],
    ["Pages admin", "Connexion obligatoire", "T15 : redirige vers le login"],
    ["Formulaires", "Jeton CSRF sur chaque formulaire", "T19 : erreur 400 sans jeton"],
    ["Mot de passe admin", "5 essais par minute, message générique", "Test rate limit : erreur 429"],
    ["Un créneau", "Index unique partiel en base", "T05 : second rendez-vous refusé"],
    ["Créneau réservé", "Suppression et désactivation bloquées", "T17 : refusé"],
  ];
  s.addTable(rows, { x: 0.6, y: 1.65, w: 12.1, colW: [3.2, 4.7, 4.2], fontSize: 16, color: C.text1, border: { type: "solid", pt: 1, color: HEX.line }, fill: { color: C.background1 }, rowH: 0.62, valign: "middle", margin: [0, 0.15, 0, 0.15] });
  s.addText("Mots de passe hachés, liens d'annulation impossibles à deviner, cookies HttpOnly.", { x: 0.6, y: 5.75, w: 12, h: 0.5, fontSize: 15, italic: true, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes(notesFor(17));

  s = content("41 tests automatiques", "Membre 4 : admin, sécurité, tests");
  s.addText("41", { x: 0.6, y: 1.6, w: 4.0, h: 1.6, fontSize: 96, bold: true, color: C.accent1, margin: 0, isTextBox: true });
  s.addText("tests passent avec pytest, relevé du 8 décembre 2026", { x: 0.6, y: 3.2, w: 4.2, h: 0.8, fontSize: 17, color: C.text1, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.4, w: 4.4, h: 0.8, rectRadius: 0.08, fill: { color: C.text1 }, line: { color: C.text1, width: 0 }, objectName: id("commande") });
  s.addText(".venv/bin/python -m pytest -q", { x: 0.8, y: 4.4, w: 4.1, h: 0.8, fontSize: 15, fontFace: "Courier New", color: C.background1, valign: "middle", margin: 0, isTextBox: true });
  s.addText("À lancer devant la prof, depuis le dossier rdv-flask.", { x: 0.6, y: 5.35, w: 4.4, h: 0.5, fontSize: 13, color: C.accent6, margin: 0, isTextBox: true });
  s.addChart(pres.charts.BAR, [{ name: "Tests", labels: ["test_booking.py", "test_admin.py", "test_setup.py", "test_cancel.py"], values: [14, 10, 9, 8] }], {
    x: 5.6, y: 1.5, w: 7.1, h: 4.9, barDir: "bar", showTitle: true, title: "Tests par fichier", titleFontSize: 16, titleColor: HEX.ink, titleFontFace: "+mn-lt",
    chartColors: [HEX.pine], showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 14, dataLabelColor: HEX.ink, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.ink, catAxisLabelFontSize: 14, catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 60,
  });
  s.addNotes(notesFor(18));

  // ===== Démo et fin =====
  pres.addSection({ title: "Démo et conclusion" });
  s = content("La démo, dans l'ordre du parcours", "Démo et conclusion");
  const demo = [["Accueil", "Membre 1"], ["Réserver", "Membre 2"], ["Annuler", "Membre 3"], ["Admin", "Membre 4"], ["Tests", "Membre 4"]];
  demo.forEach(([t, m], i) => {
    const x = 0.6 + i * 2.5;
    ticket(s, { x, y: 1.8, w: 2.15, h: 2.2, tear: 1.2, fill: i % 2 ? C.background1 : C.accent2, line: HEX.pine, bg: HEX.white, top: t, bottom: m, topColor: C.text1, bottomColor: C.accent1, topSize: 22, bottomSize: 16 });
    if (i < 4) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.18, y: 2.3, w: 0.28, h: 0.3, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: id("fleche") });
  });
  s.addText("Avant de passer", { x: 0.6, y: 4.45, w: 12, h: 0.45, fontSize: 20, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addText([
    { text: "La veille : recréer les données de démo (flask seed --reset) et créer le compte admin (flask create-admin).", options: { bullet: true, breakLine: true } },
    { text: "Le jour J : lancer les tests, ouvrir deux onglets (site client et admin déjà connecté).", options: { bullet: true } },
  ], { x: 0.6, y: 4.95, w: 12.1, h: 1.4, fontSize: 16, color: C.text1, paraSpaceAfter: 8, valign: "top", margin: 0, isTextBox: true });
  s.addNotes(notesFor(19) + "\n\nDéroulé de la démo :\n" + SOUT.demo.map((d, k) => `${k + 1}. [${QUI[d.qui]}] ${d.action}\nÀ dire : ${d.dire}`).join("\n\n"));

  s = pres.addSlide({ masterName: "TITRE", sectionTitle: "Démo et conclusion" });
  s.addText("Limites et questions", { placeholder: "title" });
  s.addText("Merci. Des questions ?", { placeholder: "body" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.4, y: 2.0, w: 5.3, h: 3.1, rectRadius: 0.12, fill: { color: HEX.pineDark }, line: { color: "4F8A7B", width: 1 }, objectName: id("limites") });
  s.addText([
    { text: "Ce que le projet ne fait pas encore", options: { bold: true, fontSize: 18, color: C.background1, breakLine: true } },
    { text: " ", options: { fontSize: 8, breakLine: true } },
    { text: "Un seul fuseau horaire (Africa/Casablanca)", options: { bullet: true, breakLine: true } },
    { text: "Pas de compte client", options: { bullet: true, breakLine: true } },
    { text: "Limite de connexion gardée en mémoire", options: { bullet: true, breakLine: true } },
    { text: "Envoi réel d'e-mails non testé avec un vrai serveur SMTP", options: { bullet: true } },
  ], { x: 7.7, y: 2.2, w: 4.8, h: 2.8, fontSize: 16, color: C.accent2, paraSpaceAfter: 8, valign: "top", margin: 0, isTextBox: true });
  s.addNotes(notesFor(20));

  // ===== Annexe : questions préparées =====
  pres.addSection({ title: "Annexe : questions" });
  s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Annexe : questions" });
  s.addText("Annexe : les questions préparées", { placeholder: "title" });
  s.addText(`${SOUT.questions.length} questions possibles, qui répond, et la réponse dans les notes`, { placeholder: "body" });
  sectionTicket(s, "?", "Questions");
  s.addNotes("Diapositives de secours : à ne pas présenter. Si la prof pose une de ces questions, la personne indiquée répond. Les réponses complètes sont dans les notes de chaque diapositive et dans le document Scripts et questions.");
  const PER = 12;
  const pages = Math.ceil(SOUT.questions.length / PER);
  for (let pg = 0; pg < pages; pg++) {
    const qs = SOUT.questions.slice(pg * PER, (pg + 1) * PER);
    s = content(`Questions préparées (${pg + 1}/${pages})`, "Annexe : questions");
    const head = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.accent1 } } });
    const rowsQ = [[head("N°"), head("Question"), head("Thème"), head("Qui répond")]].concat(qs.map((q, k) => [String(pg * PER + k + 1), q.q, q.theme, QUI[q.qui]]));
    s.addTable(rowsQ, { x: 0.6, y: 1.45, w: 12.1, colW: [0.6, 7.6, 2.3, 1.6], fontSize: 13, color: C.text1, border: { type: "solid", pt: 0.75, color: HEX.line }, fill: { color: C.background1 }, rowH: 0.4, valign: "middle", margin: [0, 0.1, 0, 0.1] });
    s.addNotes(qs.map((q, k) => `${pg * PER + k + 1}. ${q.q} (${QUI[q.qui]})\n${q.r}`).join("\n\n"));
  }

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("ok", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
