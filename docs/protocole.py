# Génère protocole_experimental.docx (Word) à partir de la feuille manuscrite, puis le PDF via LibreOffice.
# Usage : python3 docs/protocole.py   (pip install python-docx ; LibreOffice pour le PDF)
import os, subprocess
from docx import Document
from docx.shared import Cm, Pt

ICI = os.path.dirname(os.path.abspath(__file__))
d = Document()
d.styles["Normal"].font.name = "Arial"; d.styles["Normal"].font.size = Pt(11)

def puces(lignes):
    for l in lignes: d.add_paragraph(l, style="List Bullet")

def encadre(titre, texte):
    p = d.add_paragraph(); p.add_run(titre).bold = True; p.add_run(" " + texte)

d.add_heading("Protocole expérimental", 0)
d.add_paragraph("Banc d'essai")

d.add_heading("Plinthes de test (sable)", 1)
t = d.add_table(rows=1, cols=2); t.style = "Table Grid"
t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Plinthe", "Dimensions (en cm)"
for n, dim in (("Plinthe fine", "0,5 × 8"), ("Plinthe [mot illisible]", "1,82 × 3"),
               ("Plinthe moyenne", "1,3 × 8"), ("Plinthe large", "4 × 8")):
    c = t.add_row().cells; c[0].text, c[1].text = n, dim

d.add_heading("Mesurande", 1)
d.add_paragraph("Vitesse d'aspiration et/ou quantité aspirée et/ou débit.")

d.add_heading("Paramètres", 1)
encadre("Paramètres fixes :", "quantité de poussière, longueur de sortie de l'aspi, dimension de la plinthe, "
        "angle de l'aspi, électricité statique, température.")
encadre("Paramètres variables :", "proto, adaptateur, angle de l'embout.")
encadre("Mesurandes :", "vitesse d'aspiration, temps à aspirer (+ débit ?).")

d.add_heading("Protocole 1", 1)
puces(["Mettre le sable jusqu'au débordement.", "Allumer l'aspi.", "Chronométrer.",
       "Comparer le temps pour aspirer tous les grains de sable."])
d.add_heading("Protocole 2", 1)
puces(["Faire se déplacer l'aspi de gauche à droite.", "Faire se déplacer l'aspi à une vitesse constante de x s.",
       "Peser le sable restant après le passage."])
d.add_heading("Protocole 3", 1)
puces(["Mettre l'embout de mesure.", "Faire tourner l'aspi 1 minute.", "Prendre la moyenne de la vitesse."])

d.add_heading("Schémas", 1)
for img, titre, desc in (
        ("crop_cote.png", "Vue de côté du banc",
         "L'aspirateur est tenu par un support (poteau avec pivot en haut). La canne descend en biais vers la "
         "plinthe, avec l'adaptateur au bout, incliné à 45°. Le sable est sur le dessus de la plinthe."),
        ("crop_p1.png", "Pour protocole 1 (vue de dessus)",
         "La plinthe est en haut du banc. L'aspirateur est fixe, en face de la plinthe."),
        ("crop_p2.png", "Pour protocole 2 (vue de dessus)",
         "La plinthe est en haut du banc. L'aspirateur est sur un rail en bas et se déplace de gauche à droite."),
        ("crop_helice.png", "Adaptateur hélice",
         "Embout de mesure avec une hélice à l'intérieur, utilisé pour le protocole 3.")):
    d.add_heading(titre, 2)
    d.add_picture(os.path.join(ICI, "schemas", img), width=Cm(10))
    d.add_paragraph(desc)

docx = os.path.join(ICI, "protocole_experimental.docx")
d.save(docx)
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", ICI, docx],
               check=True, capture_output=True)
print("ok")
