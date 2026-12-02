# Banc d'essai des embouts (d'après le protocole manuscrit). Unités : mm. Usage : python3 banc.py
#   Protocoles 1 et 2 : plaque-rail + chariot/tour + bride pivotante (angle de l'aspirateur)
#                       + bac avec plinthe + plaques de rainure à sable interchangeables.
#   Protocole 3      : "embout de mesure" en ligne (canne -> mesure -> embout testé) avec moteur FA-130 + hélice.
# Sorties : banc_*.stl (pièces à imprimer), assemblage_protocole12.glb / _protocole3.glb, apercu_banc.png
# Visserie : boulons M4 x 25 + écrous (pivot et verrou d'angle), 1 vis M4 de pression sur la bride.
import numpy as np, trimesh
from trimesh.transformations import rotation_matrix as R, translation_matrix as T
from embouts import shell, tube, ri, EP, temoin

M4 = 2.1                       # rayon de perçage M4
H_PIVOT = 140.0                # hauteur du pivot au-dessus de la table
ANGLES = (15, 30, 45, 60, 75)  # angles de l'aspirateur sous l'horizontale, en degrés
R_VERROU = 30.0                # rayon des trous de verrouillage autour du pivot
D_CANNE = 32.0                 # Ø extérieur de la canne de l'aspirateur
PLINTHES = {                   # nom: (largeur, longueur) de la rainure en mm, d'après le protocole (cm -> mm)
    "fine": (5.0, 80.0), "coin": (18.2, 30.0), "moyenne": (13.0, 80.0), "large": (40.0, 80.0)}
P_RAINURE = 10.0               # profondeur des rainures

def box(x0, x1, y0, y1, z0, z1):
    return trimesh.creation.box(bounds=[[x0, y0, z0], [x1, y1, z1]])

def trou_x(y, z, r=M4, l=200.0):
    c = trimesh.creation.cylinder(radius=r, height=l, sections=32)
    c.apply_transform(R(np.pi / 2, [0, 1, 0])); c.apply_translation([0, y, z])
    return c

def hull(pts):
    return trimesh.convex.convex_hull(np.array(pts, float))

def check(name, m):
    assert m.is_watertight and m.volume > 0, name
    return m

# ---------------------------------------------------------------- protocoles 1 et 2
def plaque_rail(L=200.0):
    """Plaque 200 x 60 x 5 avec rail central 10 x 6 le long de X (déplacement gauche-droite du protocole 2)."""
    return box(-L / 2, L / 2, -30, 30, 0, 5).union(box(-L / 2, L / 2, -5, 5, 5, 11))

def chariot_tour():
    """Chariot qui chevauche le rail + tour verticale portant le pivot et les trous d'angle."""
    zc = 17.0  # dessus du chariot
    base = box(-25, 25, -45, 15, 5, zc).difference(box(-30, 30, -5.4, 5.4, 4, 11.6))  # gorge 10,8 x 6,6 sur le rail
    tour = box(-5, 5, -42, 14, zc - 1, H_PIVOT + 12)
    goussets = [hull([[s * 5, -42, zc - 1], [s * 5, 14, zc - 1], [s * 25, -42, zc - 1], [s * 25, 14, zc - 1],
                      [s * 5, -42, zc + 50], [s * 5, 14, zc + 50]]) for s in (-1, 1)]
    m = trimesh.boolean.union([base, tour, *goussets])
    trous = [trou_x(0, H_PIVOT)] + [trou_x(-R_VERROU * np.cos(np.radians(a)), H_PIVOT + R_VERROU * np.sin(np.radians(a)))
                                    for a in ANGLES]
    return m.difference(trimesh.boolean.union(trous))

X_BRIDE = 11.5 + 20 - 1  # axe de la canne décalé à côté de la tour (x)

def bride():
    """Patte pivotante + collier pour la canne. Repère : pivot à l'origine, canne selon +Y.
    Le trou de verrou à (y=-30) tombe sur le trou de la tour qui correspond à l'angle choisi."""
    patte = box(5.5, 11.5, -38, 18, -10, 10)
    r_in = D_CANNE / 2 + 0.25
    collier = tube(r_in + 4, 30, -15); collier.apply_transform(R(-np.pi / 2, [1, 0, 0]))  # axe selon Y
    collier.apply_translation([X_BRIDE, 0, 0])
    alesage = tube(r_in, 40, -20); alesage.apply_transform(R(-np.pi / 2, [1, 0, 0])); alesage.apply_translation([X_BRIDE, 0, 0])
    vis = tube(1.7, 20, 0); vis.apply_translation([X_BRIDE, 0, r_in - 2])  # vis M4 auto-taraudeuse de blocage
    m = patte.union(collier)
    return m.difference(trimesh.boolean.union([alesage, vis, trou_x(0, 0), trou_x(-R_VERROU, 0)]))

def bac():
    """Bac 120 x 80 : fond, rebords à fleur du sol de test, plinthe verticale (paroi arrière, 70 de haut)."""
    m = box(-60, 60, 0, 80, 0, 4)
    rebords = [box(-60, -57, 0, 74, 0, 24), box(57, 60, 0, 74, 0, 24), box(-60, 60, 0, 3, 0, 24)]
    plinthe = box(-60, 60, 74, 80, 0, 70)
    return trimesh.boolean.union([m, *rebords, plinthe])

INSERT = (113.4, 70.4, 20.0)  # plaque de rainure (x, y, z), se pose dans le bac
Y_INSERT = 3.3                 # position de la plaque dans le bac

def plaque_rainure(w, L):
    """Sol de test avec une rainure w x L x 10 le long de la plinthe (3 mm de la paroi) : remplir de sable à ras."""
    lx, ly, lz = INSERT
    y1 = ly - 3; y0 = y1 - w
    return box(-lx / 2, lx / 2, 0, ly, 0, lz).difference(box(-L / 2, L / 2, y0, y1, lz - P_RAINURE, lz + 1))

# ---------------------------------------------------------------- protocole 3 : embout de mesure
R_CH = 23.0  # rayon intérieur de la chambre de l'hélice

def mesure_corps():
    """Emmanchement femelle sur la canne -> chambre Ø46 qui reçoit le support moteur et l'hélice."""
    m = shell([[ri, 0], [ri, 40], [R_CH, 55], [R_CH, 125]])
    fil = trimesh.creation.cylinder(radius=2.0, height=20, sections=24)  # sortie des fils du moteur
    fil.apply_transform(R(np.pi / 2, [0, 1, 0])); fil.apply_translation([R_CH + 2, 0, 70])
    return m.difference(fil)

def mesure_sortie():
    """Manchon qui coiffe la chambre -> embout mâle Ø32 sur lequel on emmanche l'embout testé."""
    r_col = R_CH + EP + 0.3
    r_male = D_CANNE / 2 - EP  # paroi intérieure du mâle : Ø ext = 32
    return shell([[r_col, 0], [r_col, 20], [r_male, 45], [r_male, 85]])

def support_moteur():
    """Bague glissée dans la chambre (butée sur le cône) + 3 bras + logement du FA-130 (Ø20,1, méplats 15,1)."""
    r_ext = R_CH - 0.2
    bague = tube(r_ext, 10).difference(tube(r_ext - 2, 12, -1))
    logement = tube(12.5, 26).difference(tube(10.25, 28, -1).intersection(box(-7.7, 7.7, -15, 15, -1, 27)))
    bras = [box(11, r_ext - 1, -1.25, 1.25, 0, 10) for _ in range(3)]
    for k, b in enumerate(bras): b.apply_transform(R(2 * np.pi * k / 3 + np.pi / 2, [0, 0, 1]))
    return trimesh.boolean.union([bague, logement, *bras])

def helice(n=3, r=20.0, pas=30.0):
    """Hélice 3 pales Ø40 à emmancher en force sur l'axe Ø2 du moteur."""
    moyeu = tube(4, 6)
    pales = []
    for k in range(n):
        p = box(3.5, r, -0.6, 0.6, -5, 5)
        p.apply_transform(R(np.radians(pas), [1, 0, 0])); p.apply_translation([0, 0, 3])
        p.apply_transform(R(2 * np.pi * k / n, [0, 0, 1]))
        pales.append(p.intersection(tube(r, 6)))
    return trimesh.boolean.union([moyeu, *pales]).difference(tube(0.95, 10, -2))

def moteur_fantome():
    """FA-130RA (non imprimé, pour l'assemblage uniquement)."""
    corps = tube(10.05, 25).intersection(box(-7.55, 7.55, -11, 11, -1, 26))
    return corps.union(tube(1.0, 9.4, 25))

# ---------------------------------------------------------------- assemblages
def pose(m, M):
    m = m.copy(); m.apply_transform(M); return m

def assemblage12(angle=45, plinthe="moyenne"):
    th = np.radians(angle)
    rot = R(-th, [1, 0, 0])                                 # canne inclinée vers le bas, pointe vers +Y
    piv = T([0, 0, H_PIVOT])
    s_pointe = (H_PIVOT - 39) / np.sin(th)                  # axe de la pointe à 39 mm : le bord de l'embout frôle le sol
    s_canne = s_pointe - 32                                 # bout de canne (embout témoin : 72 de haut, 40 emmanchés)
    axe = lambda s: piv @ rot @ T([X_BRIDE, s, 0]) @ R(-np.pi / 2, [1, 0, 0])  # repère local z = axe de la canne
    canne = pose(tube(D_CANNE / 2, 250, -250 + s_canne), axe(0))
    embout = pose(temoin(), axe(s_canne - 40))
    w, L = PLINTHES[plinthe]
    Mbac = T([X_BRIDE, embout.bounds[1][1] + 1 - 74, 0])   # bac avancé jusqu'à ce que la plinthe touche presque l'embout
    return {"plaque_rail": plaque_rail(), "chariot_tour": chariot_tour(), "bride": pose(bride(), piv @ rot),
            "bac": pose(bac(), Mbac), f"plaque_{plinthe}": pose(plaque_rainure(w, L), Mbac @ T([0, Y_INSERT, 4])),
            "canne (non imprimée)": canne, "embout témoin": embout}

def assemblage3():
    z_sortie = 125 - 20.6                     # le manchon bute sur le cône quand il coiffe la chambre
    return {"canne (non imprimée)": tube(D_CANNE / 2, 150, -110),
            "mesure_corps": mesure_corps(), "support_moteur": pose(support_moteur(), T([0, 0, 55])),
            "moteur (non imprimé)": pose(moteur_fantome(), T([0, 0, 55.5])),
            "helice": pose(helice(), T([0, 0, 55.5 + 25 + 2])),
            "mesure_sortie": pose(mesure_sortie(), T([0, 0, z_sortie])),
            "embout témoin": pose(temoin(), T([0, 0, z_sortie + 45]))}

def apercu(scenes, fichier):  # scenes : [(titre, pièces, (élévation, azimut)), ...]
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(18, 7))
    for i, (titre, parts, vue) in enumerate(scenes):
        ax = fig.add_subplot(1, len(scenes), i + 1, projection="3d")
        cols = plt.cm.tab10.colors
        for k, (n, m) in enumerate(parts.items()):
            ax.add_collection3d(Poly3DCollection(m.triangles, facecolor=cols[k % 10], edgecolor="none", alpha=.9))
            ax.plot([], [], color=cols[k % 10], lw=6, label=n)
        b = np.vstack([m.bounds for m in parts.values()]); c = b.mean(0); s = (b.max(0) - b.min(0)).max() / 2
        ax.set_xlim(c[0] - s, c[0] + s); ax.set_ylim(c[1] - s, c[1] + s); ax.set_zlim(c[2] - s, c[2] + s)
        ax.view_init(*vue); ax.set_title(titre); ax.legend(loc="upper left", fontsize=7)
    plt.tight_layout(); plt.savefig(fichier, dpi=110)

if __name__ == "__main__":
    pieces = {"banc_plaque_rail": plaque_rail(), "banc_chariot_tour": chariot_tour(), "banc_bride": bride(),
              "banc_bac": bac(), "banc_mesure_corps": mesure_corps(), "banc_mesure_sortie": mesure_sortie(),
              "banc_support_moteur": support_moteur(), "banc_helice": helice()}
    pieces |= {f"banc_plaque_{n}": plaque_rainure(*wl) for n, wl in PLINTHES.items()}
    for n, m in pieces.items():
        check(n, m).export(f"{n}.stl")
        e = m.bounds[1] - m.bounds[0]
        print(f"{n:22s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:6.1f} mm")
    a12, a3 = assemblage12(), assemblage3()
    for nom, a in (("assemblage_protocole12.glb", a12), ("assemblage_protocole3.glb", a3)):
        trimesh.Scene(dict(a)).export(nom)
    # contrôles d'assemblage : la pointe ne traverse pas le sol, les pièces du protocole 3 ne s'interpénètrent pas
    noms = list(a12)
    for i, a in enumerate(noms):
        for b in noms[i + 1:]:
            assert a12[a].intersection(a12[b]).volume < 1, f"collision {a} / {b}"
    for n in ("helice", "moteur (non imprimé)"):
        assert a3[n].intersection(a3["mesure_corps"]).volume < 1, f"{n} touche la chambre"
    assert a3["helice"].intersection(a3["support_moteur"]).volume < 1, "hélice dans le support"
    apercu([("Protocoles 1 et 2 (angle 45°)", a12, (25, -125)), ("Protocoles 1 et 2, vue de côté", a12, (0, 0)),
            ("Protocole 3 : embout de mesure", a3, (15, -30))], "apercu_banc.png")
    print("ok")
