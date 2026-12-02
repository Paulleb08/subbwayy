# Banc d'essai des embouts (d'après le protocole manuscrit). Unités : mm. Usage : python3 banc.py
#   banc_socle         : plaque + plinthe fixe + glissière en queue d'aronde + rail du chariot
#   banc_plaque_*      : sols de test à rainure (sable), glissés par le côté dans la queue d'aronde
#   banc_chariot_tour  : chariot qui coulisse sur le rail -> l'embout parcourt toute la plinthe
#   banc_bride         : collier de canne Ø32 pivotant ; 1 trou de pivot + 1 trou de verrou par angle
# Visserie : 2 boulons M4 x 25 + écrous (pivot + verrou d'angle), 1 vis M4 de blocage de la canne.
import numpy as np, trimesh
from trimesh.transformations import rotation_matrix as R, translation_matrix as T
from embouts import tube, temoin

LX = 200.0                     # longueur du banc = longueur de plinthe testable
M4 = 2.1                       # rayon de perçage M4
D_CANNE = 32.0                 # Ø extérieur de la canne
R_EMBOUT = 18.55               # rayon extérieur de l'embout (témoin), pour le dégagement au sol
ANGLES = (30, 45, 60)          # angles de l'aspirateur sous l'horizontale
D_POINTE = 80.0                # distance horizontale pivot -> bouche de l'embout (à 30°, l'embout dégage le collier)
R_VERROU = 30.0                # rayon du trou de verrou autour du pivot
Z_SOL = 30.0                   # dessus des plaques de test
Y_PLINTHE = D_POINTE + R_EMBOUT + 1.5  # face avant de la plinthe : à 60°, l'embout vient la frôler
L_PLAQUE = 50.0                # profondeur (y) des plaques de test
PLINTHES = {                   # nom: (largeur, longueur) de la rainure en mm, d'après le protocole (cm -> mm)
    "fine": (5.0, 80.0), "coin": (18.2, 30.0), "moyenne": (13.0, 80.0), "large": (40.0, 80.0)}
P_RAINURE = 10.0               # profondeur des rainures
JEU = 0.3                      # jeu de glissement

def box(x0, x1, y0, y1, z0, z1):
    return trimesh.creation.box(bounds=[[x0, y0, z0], [x1, y1, z1]])

def trou_x(y, z, r=M4, l=400.0):
    c = trimesh.creation.cylinder(radius=r, height=l, sections=32)
    c.apply_transform(R(np.pi / 2, [0, 1, 0])); c.apply_translation([0, y, z])
    return c

def prisme_x(profil, x0=-LX, x1=LX):
    """Prisme le long de X à partir d'un profil convexe [(y, z), ...]."""
    return trimesh.convex.convex_hull(np.array([[x, y, z] for x in (x0, x1) for y, z in profil], float))

def check(name, m):
    assert m.is_watertight and m.volume > 0, name
    return m

def hauteur_pivot(a):
    """Pivot placé pour que la bouche de l'embout frôle le sol de test à D_POINTE du pivot."""
    th = np.radians(a)
    z_axe = Z_SOL + R_EMBOUT * np.cos(th) + 1.0
    return z_axe + D_POINTE * np.tan(th)

def trous_angle(a):
    th = np.radians(a); h = hauteur_pivot(a)
    return (0.0, h), (-R_VERROU * np.cos(th), h + R_VERROU * np.sin(th))

# ---------------------------------------------------------------- socle
Y_QA = Y_PLINTHE - L_PLAQUE / 2          # axe de la queue d'aronde
def queue_aronde(jeu=0.0):
    """Profil (y, z) de la queue d'aronde : 16 de large en haut, 24 en bas, 8 de haut."""
    return [(Y_QA - 8 + jeu, 15), (Y_QA + 8 - jeu, 15), (Y_QA - 12 + jeu, 7 + jeu), (Y_QA + 12 - jeu, 7 + jeu)]

def socle():
    y0 = -45.0
    plaque = box(-LX / 2, LX / 2, y0, Y_PLINTHE + 6, 0, 5)
    rail = box(-LX / 2, LX / 2, -5, 5, 5, 11)
    lit = box(-LX / 2, LX / 2, Y_PLINTHE - L_PLAQUE, Y_PLINTHE, 5, 15)     # support des plaques de test
    plinthe = box(-LX / 2, LX / 2, Y_PLINTHE, Y_PLINTHE + 6, 0, Z_SOL + 60)
    m = trimesh.boolean.union([plaque, rail, lit, plinthe])
    return m.difference(prisme_x(queue_aronde()))

def plaque_rainure(w, L):
    """Sol de test 200 x 50 x 15, rainure w x L x 10 le long de la plinthe (lèvre de 2 mm côté plinthe)."""
    y1 = Y_PLINTHE - JEU - 2; y0 = y1 - w
    corps = box(-LX / 2, LX / 2, Y_PLINTHE - L_PLAQUE, Y_PLINTHE - JEU, 15, Z_SOL)
    m = corps.union(prisme_x(queue_aronde(JEU), -LX / 2, LX / 2))
    return m.difference(box(-L / 2, L / 2, y0, y1, Z_SOL - P_RAINURE, Z_SOL + 1))

# ---------------------------------------------------------------- chariot + bride
def chariot_tour():
    """Chariot qui chevauche le rail + tour avec un couple de trous (pivot, verrou) par angle."""
    zc = 17.0
    base = box(-25, 25, -45, 15, 5.2, zc).difference(box(-30, 30, -5.4, 5.4, 4, 11.6))  # gorge sur le rail
    z_haut = max(p[1] for a in ANGLES for p in trous_angle(a)) + 12
    tour = box(-5, 5, -42, 14, zc - 1, z_haut)
    goussets = [trimesh.convex.convex_hull(np.array(
        [[s * 5, -42, zc - 1], [s * 5, 14, zc - 1], [s * 25, -42, zc - 1], [s * 25, 14, zc - 1],
         [s * 5, -42, zc + 50], [s * 5, 14, zc + 50]], float)) for s in (-1, 1)]
    m = trimesh.boolean.union([base, tour, *goussets])
    return m.difference(trimesh.boolean.union([trou_x(*p) for a in ANGLES for p in trous_angle(a)]))

X_BRIDE = 11.5 + 20 - 1  # axe de la canne décalé à côté de la tour (x)

def bride():
    """Patte pivotante + collier de canne. Repère : pivot à l'origine, canne selon +Y, verrou à y = -30."""
    patte = box(5.5, 11.5, -38, 18, -10, 10)
    r_in = D_CANNE / 2 + 0.25
    collier = tube(r_in + 4, 30, -15); collier.apply_transform(R(-np.pi / 2, [1, 0, 0])); collier.apply_translation([X_BRIDE, 0, 0])
    alesage = tube(r_in, 40, -20); alesage.apply_transform(R(-np.pi / 2, [1, 0, 0])); alesage.apply_translation([X_BRIDE, 0, 0])
    vis = tube(1.7, 20, 0); vis.apply_translation([X_BRIDE, 0, r_in - 2])
    m = patte.union(collier)
    return m.difference(trimesh.boolean.union([alesage, vis, trou_x(0, 0), trou_x(-R_VERROU, 0)]))

# ---------------------------------------------------------------- assemblage
def pose(m, M):
    m = m.copy(); m.apply_transform(M); return m

def assemblage(angle=45, plinthe="moyenne", x_chariot=0.0):
    th = np.radians(angle)
    piv = T([x_chariot, 0, hauteur_pivot(angle)]) @ R(-th, [1, 0, 0])   # canne inclinée, pointe vers +Y
    s_pointe = D_POINTE / np.cos(th)                                      # bouche de l'embout
    axe = lambda s: piv @ T([X_BRIDE, s, 0]) @ R(-np.pi / 2, [1, 0, 0])   # repère local z = axe de la canne
    return {"socle": socle(), f"plaque_{plinthe}": plaque_rainure(*PLINTHES[plinthe]),
            "chariot_tour": pose(chariot_tour(), T([x_chariot, 0, 0])), "bride": pose(bride(), piv),
            "canne (non imprimée)": pose(tube(D_CANNE / 2, 250, s_pointe - 32 - 250), axe(0)),
            "embout témoin (non fourni ici)": pose(temoin(), axe(s_pointe - 72))}

def apercu(scenes, fichier):  # scenes : [(titre, pièces, (élévation, azimut)), ...]
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(6 * len(scenes), 7))
    cols = plt.cm.tab10.colors
    for i, (titre, parts, vue) in enumerate(scenes):
        ax = fig.add_subplot(1, len(scenes), i + 1, projection="3d")
        for k, (n, m) in enumerate(parts.items()):
            ax.add_collection3d(Poly3DCollection(m.triangles, facecolor=cols[k % 10], edgecolor="none", alpha=.9))
            ax.plot([], [], color=cols[k % 10], lw=6, label=n)
        b = np.vstack([m.bounds for m in parts.values()]); c = b.mean(0); s = (b.max(0) - b.min(0)).max() / 2
        ax.set_xlim(c[0] - s, c[0] + s); ax.set_ylim(c[1] - s, c[1] + s); ax.set_zlim(c[2] - s, c[2] + s)
        ax.view_init(*vue); ax.set_title(titre); ax.legend(loc="upper left", fontsize=7)
    plt.tight_layout(); plt.savefig(fichier, dpi=110)

if __name__ == "__main__":
    pieces = {"banc_socle": socle(), "banc_chariot_tour": chariot_tour(), "banc_bride": bride()}
    pieces |= {f"banc_plaque_{n}": plaque_rainure(*wl) for n, wl in PLINTHES.items()}
    for n, m in pieces.items():
        check(n, m).export(f"{n}.stl")
        e = m.bounds[1] - m.bounds[0]
        print(f"{n:20s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:6.1f} mm")
    # trous de la tour assez espacés
    pts = np.array([p for a in ANGLES for p in trous_angle(a)])
    assert min(np.linalg.norm(p - q) for i, p in enumerate(pts) for q in pts[i + 1:]) > 3 * M4 + 3, "trous trop proches"
    # pour chaque angle et aux deux bouts de course : aucune collision, et l'embout atteint la rainure
    course = LX / 2 - 25
    for a in ANGLES:
        for x in (-course, course):
            asm = assemblage(a, x_chariot=x)
            noms = list(asm)
            for i, p in enumerate(noms):
                for q in noms[i + 1:]:
                    assert asm[p].intersection(asm[q]).volume < 1, f"collision {p} / {q} à {a}° x={x}"
            e = asm["embout témoin (non fourni ici)"].bounds
            print(f"{a}° x={x:+.0f} : bouche à {e[0][2] - Z_SOL:.1f} mm du sol, {Y_PLINTHE - e[1][1]:.1f} mm de la plinthe")
    a = assemblage()
    trimesh.Scene(dict(a)).export("assemblage_banc.glb")
    apercu([("Banc à 45°", a, (25, -125)), ("Vue de côté 30°", assemblage(30), (0, 0)),
            ("Vue de côté 60°", assemblage(60), (0, 0))], "apercu_banc.png")
    print("ok")
