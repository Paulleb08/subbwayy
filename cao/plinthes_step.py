# Export STEP (vrais solides, éditables dans Fusion/SolidWorks/FreeCAD) des plaques de plinthe à queue d'aronde
# et du socle qui les reçoit. Cotes reprises de banc.py pour rester identiques aux STL.
# Usage : python3 plinthes_step.py   (pip install cadquery)
import cadquery as cq
from banc import (LX, PLINTHES, Y_PLINTHE, L_PLAQUE, Z_SOL, P_RAINURE, JEU, queue_aronde,
                  plaque_rainure, socle)

def bloc(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

def queue(jeu=0.0, x0=-LX / 2, l=LX):
    a, b, c, d = queue_aronde(jeu)  # haut-gauche, haut-droit, bas-gauche, bas-droit (y, z)
    return cq.Workplane("YZ", origin=(x0, 0, 0)).polyline([a, b, d, c]).close().extrude(l)

def plaque_step(w, L):
    y1 = Y_PLINTHE - JEU - 2
    corps = bloc(-LX / 2, LX / 2, Y_PLINTHE - L_PLAQUE, Y_PLINTHE - JEU, 15, Z_SOL).union(queue(JEU))
    return corps.cut(bloc(-L / 2, L / 2, y1 - w, y1, Z_SOL - P_RAINURE, Z_SOL + 1))

def socle_step():
    m = bloc(-LX / 2, LX / 2, -45, Y_PLINTHE + 6, 0, 5)
    for b in (bloc(-LX / 2, LX / 2, -5, 5, 5, 11), bloc(-LX / 2, LX / 2, Y_PLINTHE - L_PLAQUE, Y_PLINTHE, 5, 15),
              bloc(-LX / 2, LX / 2, Y_PLINTHE, Y_PLINTHE + 6, 0, Z_SOL + 60)):
        m = m.union(b)
    return m.cut(queue(0, -LX, 2 * LX))

def verifie(nom, solide, ref):
    v = solide.val().Volume()
    assert solide.val().isValid() and abs(v - ref.volume) < 0.01 * ref.volume, f"{nom}: {v:.0f} vs {ref.volume:.0f} mm3"
    return v

if __name__ == "__main__":
    for n, (w, L) in PLINTHES.items():
        s = plaque_step(w, L)
        v = verifie(n, s, plaque_rainure(w, L))
        cq.exporters.export(s, f"banc_plaque_{n}.step")
        print(f"banc_plaque_{n}.step  rainure {w} x {L} x {P_RAINURE} mm  volume {v / 1000:.1f} cm3")
    s = socle_step()
    verifie("socle", s, socle())
    cq.exporters.export(s, "banc_socle.step")
    print("banc_socle.step ok")
