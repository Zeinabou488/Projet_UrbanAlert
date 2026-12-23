# ==========================================
# ILLUSTRATIONS DE DÉMONSTRATION (lot 9)
# Une scène dessinée par type de problème, en deux états : « avant » (le
# problème) et « après » (réparé). Un décor par service (rue goudronnée,
# quartier en terre, coupe du sol avec la conduite, poteaux électriques,
# nature), puis le motif du type (nid-de-poule, fuite, lampadaire éteint…).
# Dessin à double taille puis réduit, pour des bords lisses. La mention
# « Illustration » rappelle que ce ne sont pas de vraies photos.
# ==========================================

import math
import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageFilter, ImageFont

L, H = 1280, 960            # dessin (réduit ensuite à 640 × 480)
SOL = 470                   # pied des maisons
ROUTE_HAUT, ROUTE_BAS = 510, 800

# --- Couleurs (celles du site, puis celles du décor) ---
ENCRE = (15, 42, 61)
SIGNAL = (255, 194, 26)
LATERITE = (210, 64, 30)
MANGROVE = (18, 128, 92)
LAGUNE = (37, 99, 201)
BLANC = (255, 255, 255)

CIEL_JOUR = ((150, 205, 235), (232, 244, 248))
CIEL_NUIT = ((12, 30, 48), (42, 72, 96))
CIEL_FUMEE = ((150, 150, 145), (205, 200, 190))
ASPHALTE = (78, 86, 94)
ASPHALTE_NEUF = (48, 54, 60)
TERRE = (190, 128, 74)
TERRE_FONCEE = (146, 92, 50)
TROTTOIR = (206, 200, 188)
BORDURE = (165, 160, 148)
BETON = (186, 184, 176)
BETON_FONCE = (140, 138, 130)
EAU = (70, 150, 210)
EAU_SALE = (104, 112, 66)
BOUE = (118, 82, 48)
HERBE = (118, 172, 84)
HERBE_SECHE = (190, 170, 100)
FEUILLAGE = (46, 122, 70)
TRONC = (112, 74, 42)
TOLE = (150, 158, 166)
ROUILLE = (158, 96, 56)
MER = (40, 120, 170)
SABLE = (232, 210, 160)
FEU = ((255, 214, 60), (250, 140, 30), (220, 60, 20))
MURS = [(236, 204, 150), (228, 172, 142), (242, 226, 192), (192, 212, 226), (204, 222, 190), (236, 194, 190), (226, 214, 236)]


class Toile:
    """Une image en cours de dessin, avec son hasard (variantes stables par type)."""

    def __init__(self, graine):
        self.img = Image.new('RGB', (L, H), BLANC)
        self.d = ImageDraw.Draw(self.img, 'RGBA')
        self.h = random.Random(graine)

    def composer(self, calque):
        self.img.paste(calque, (0, 0), calque)
        self.d = ImageDraw.Draw(self.img, 'RGBA')


def melange(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def alpha(couleur, a):
    return (*couleur[:3], a)


# ==========================================
# DÉCORS
# ==========================================

def ciel(t, mode='jour', bas=SOL):
    haut_c, bas_c = {'jour': CIEL_JOUR, 'nuit': CIEL_NUIT, 'fumee': CIEL_FUMEE}[mode]
    for y in range(0, bas, 4):
        t.d.rectangle([0, y, L, y + 4], fill=melange(haut_c, bas_c, y / bas))
    if mode == 'nuit':
        for _ in range(60):
            x, y = t.h.randrange(L), t.h.randrange(bas - 120)
            r = t.h.choice((1, 1, 2))
            t.d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 230, t.h.randrange(120, 255)))
        t.d.ellipse([1040, 70, 1110, 140], fill=(250, 246, 220))
        t.d.ellipse([1062, 60, 1132, 130], fill=melange(*CIEL_NUIT, 0.15))
    elif mode == 'jour':
        soleil(t, 1080, 120)
        for x, y, s in ((220, 110, 1.0), (620, 70, 0.7), (880, 170, 0.8)):
            nuage(t, x + t.h.randrange(-40, 40), y, s)


def soleil(t, x, y, r=54):
    t.d.ellipse([x - r - 18, y - r - 18, x + r + 18, y + r + 18], fill=(255, 236, 160, 90))
    t.d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 216, 90))


def nuage(t, x, y, s=1.0, couleur=(255, 255, 255, 230)):
    for dx, dy, r in ((0, 0, 46), (52, -22, 58), (110, 0, 44), (56, 14, 50)):
        r *= s
        cx, cy = x + dx * s, y + dy * s
        t.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=couleur)


def lueur(t, x, y, r, couleur, force=170):
    calque = Image.new('RGBA', (L, H), (0, 0, 0, 0))
    ImageDraw.Draw(calque).ellipse([x - r, y - r, x + r, y + r], fill=alpha(couleur, force))
    t.composer(calque.filter(ImageFilter.GaussianBlur(r / 2.5)))


def fumee(t, x, y, n=7, couleur=(70, 70, 70), etendue=1.0):
    calque = Image.new('RGBA', (L, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)
    for i in range(n):
        r = (40 + i * 16) * etendue
        cx = x + (i * 38 + t.h.randrange(-12, 12)) * etendue
        cy = y - i * 70 * etendue
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=alpha(couleur, max(60, 190 - i * 18)))
    t.composer(calque.filter(ImageFilter.GaussianBlur(14)))


def flammes(t, x, base, largeur=160, hauteur=200):
    for i, couleur in enumerate(reversed(FEU)):
        k = 1 - i * 0.28
        pointes = []
        n = 5
        for j in range(n + 1):
            px = x - largeur * k / 2 + largeur * k * j / n
            pointes.append((px, base))
            if j < n:
                hx = px + largeur * k / n / 2
                pointes.append((hx, base - hauteur * k * t.h.uniform(0.55, 1.0)))
        t.d.polygon([(x - largeur * k / 2, base)] + pointes + [(x + largeur * k / 2, base)], fill=couleur)


def maisons(t, style='beton', fenetres='jour', base=SOL, de=-20, a=L + 20, hauteurs=(150, 250)):
    """Une rangée de maisons ; fenetres : jour, eteintes, allumees, faibles."""
    x = de
    while x < a:
        largeur = t.h.randrange(170, 270)
        haut = t.h.randrange(*hauteurs)
        mur = t.h.choice(MURS)
        t.d.rectangle([x, base - haut, x + largeur, base], fill=mur)
        t.d.rectangle([x, base - 26, x + largeur, base], fill=melange(mur, (90, 80, 70), 0.25))
        if style == 'tole' or t.h.random() < 0.35:
            toit = TOLE if t.h.random() < 0.7 else ROUILLE
            t.d.polygon([(x - 16, base - haut), (x + largeur + 16, base - haut), (x + largeur - 6, base - haut - 46), (x + 6, base - haut - 46)], fill=toit)
            for rx in range(x - 6, x + largeur + 10, 14):
                t.d.line([(rx, base - haut - 2), (rx + 4, base - haut - 44)], fill=melange(toit, (60, 60, 60), 0.3), width=2)
        else:
            t.d.rectangle([x - 6, base - haut - 14, x + largeur + 6, base - haut], fill=melange(mur, BLANC, 0.35))
        # Fenêtres et porte
        n = max(1, (largeur - 50) // 80)
        for i in range(n):
            fx = x + 30 + i * ((largeur - 60) // n)
            fy = base - haut + 40
            if fy + 50 > base - 60:
                continue
            couleur = {
                'jour': (70, 100, 130), 'eteintes': (30, 38, 46),
                'allumees': (255, 214, 110), 'faibles': (170, 110, 50),
            }[fenetres]
            t.d.rectangle([fx, fy, fx + 46, fy + 50], fill=BLANC)
            t.d.rectangle([fx + 4, fy + 4, fx + 42, fy + 46], fill=couleur)
            t.d.line([(fx + 23, fy + 4), (fx + 23, fy + 46)], fill=BLANC, width=3)
            if fenetres == 'allumees':
                lueur(t, fx + 23, fy + 25, 50, (255, 210, 110), 90)
        if largeur > 190:
            px = x + largeur - 64
            t.d.rectangle([px, base - 92, px + 40, base - 4], fill=melange(mur, ENCRE, 0.55))
        x += largeur + t.h.randrange(6, 30)


def arbre(t, x, base, taille=1.0, sec=False):
    t.d.rectangle([x - 10 * taille, base - 120 * taille, x + 10 * taille, base], fill=TRONC)
    couleur = HERBE_SECHE if sec else FEUILLAGE
    for dx, dy, r in ((0, -170, 70), (-50, -130, 52), (52, -132, 54), (0, -110, 50)):
        t.d.ellipse([x + (dx - r) * taille, base + (dy - r) * taille, x + (dx + r) * taille, base + (dy + r) * taille],
                    fill=melange(couleur, (0, 0, 0), t.h.uniform(0, 0.12)))


def trottoir(t, haut, bas, couleur=TROTTOIR, casse=False):
    t.d.rectangle([0, haut, L, bas], fill=couleur)
    t.d.rectangle([0, bas - 10, L, bas], fill=BORDURE)
    for x in range(0, L, 120):
        t.d.line([(x, haut), (x, bas - 10)], fill=melange(couleur, (0, 0, 0), 0.12), width=2)
    if casse:
        for x in (180, 520, 900):
            t.d.polygon([(x, haut + 6), (x + 110, haut + 4), (x + 130, bas - 14), (x - 10, bas - 12)], fill=TERRE_FONCEE)
            t.d.line([(x - 40, haut + 10), (x + 20, bas - 20), (x + 60, haut + 20)], fill=(90, 80, 70), width=3)


def route(t, sorte='asphalte', haut=ROUTE_HAUT, bas=ROUTE_BAS, lignes=True):
    if sorte == 'terre':
        t.d.rectangle([0, haut, L, bas], fill=TERRE)
        for _ in range(26):
            y = t.h.randrange(haut + 10, bas - 10)
            x = t.h.randrange(L)
            t.d.line([(x, y), (x + t.h.randrange(60, 200), y + t.h.randrange(-6, 6))], fill=alpha(TERRE_FONCEE, 120), width=3)
        return
    t.d.rectangle([0, haut, L, bas], fill=ASPHALTE)
    if lignes:
        milieu = (haut + bas) // 2
        for x in range(20, L, 160):
            t.d.rectangle([x, milieu - 6, x + 90, milieu + 6], fill=(236, 236, 226))


def sol(t, haut, couleur=TERRE):
    t.d.rectangle([0, haut, L, H], fill=couleur)


def decor_rue(t, mode='jour', style='beton', fenetres=None, sorte='asphalte', casse=False):
    ciel(t, mode)
    maisons(t, style, fenetres or ('eteintes' if mode == 'nuit' else 'jour'))
    trottoir(t, SOL, ROUTE_HAUT)
    route(t, sorte)
    trottoir(t, ROUTE_BAS, 860, casse=casse)
    sol(t, 860, TERRE if sorte == 'terre' else (176, 150, 112))
    if mode == 'nuit':
        t.d.rectangle([0, SOL, L, H], fill=(5, 15, 30, 110))


def decor_quartier(t, mode='jour'):
    """Quartier en terre, maisons à toit de tôle, caniveau devant."""
    ciel(t, mode)
    maisons(t, 'tole', 'eteintes' if mode == 'nuit' else 'jour')
    route(t, 'terre', SOL, 780)
    caniveau(t)
    sol(t, 870, TERRE_FONCEE)


def caniveau(t, haut=780, bas=870, etat='propre'):
    t.d.rectangle([0, haut, L, bas], fill=BETON)
    t.d.rectangle([0, haut + 18, L, bas - 14], fill=BETON_FONCE)
    if etat == 'propre':
        t.d.rectangle([0, bas - 40, L, bas - 14], fill=EAU)
    elif etat == 'sale':
        t.d.rectangle([0, bas - 46, L, bas - 14], fill=EAU_SALE)


def decor_coupe(t, mode='jour'):
    """Rue vue en coupe : la conduite d'eau passe sous la chaussée."""
    ciel(t, mode)
    maisons(t, 'beton', base=SOL)
    trottoir(t, SOL, 520)
    route(t, 'asphalte', 520, 600, lignes=False)
    t.d.rectangle([0, 600, L, H], fill=(150, 104, 64))
    for _ in range(90):
        x, y = t.h.randrange(L), t.h.randrange(610, H)
        r = t.h.randrange(3, 9)
        t.d.ellipse([x - r, y - r, x + r, y + r], fill=alpha((110, 76, 44), 150))
    t.d.line([(0, 600), (L, 600)], fill=(90, 60, 36), width=4)


def conduite(t, y=780, couleur=(52, 110, 190), de=0, a=L):
    t.d.rectangle([de, y - 34, a, y + 34], fill=couleur)
    t.d.rectangle([de, y - 34, a, y - 20], fill=melange(couleur, BLANC, 0.3))
    for x in range(de + 140, a, 300):
        t.d.rectangle([x, y - 40, x + 26, y + 40], fill=melange(couleur, (0, 0, 0), 0.25))


def decor_nature(t, mode='jour', mer=False):
    ciel(t, mode, 520)
    collines(t, 520)
    if mer:
        t.d.rectangle([0, 520, L, H], fill=MER)
        for y in range(560, H, 60):
            for x in range(t.h.randrange(0, 80), L, 160):
                t.d.arc([x, y, x + 80, y + 24], 200, 340, fill=(220, 240, 250), width=4)
    else:
        t.d.rectangle([0, 520, L, H], fill=HERBE)


def collines(t, base, couleur=(96, 150, 92)):
    t.d.polygon([(0, base), (0, base - 120), (260, base - 210), (520, base - 110), (760, base - 230), (1040, base - 120), (L, base - 170), (L, base)], fill=couleur)
    t.d.polygon([(0, base), (0, base - 60), (340, base - 120), (700, base - 50), (1000, base - 110), (L, base - 60), (L, base)], fill=melange(couleur, (30, 60, 30), 0.25))


# ==========================================
# OBJETS
# ==========================================

def poteau(t, x, base=SOL, haut=150, penche=0, beton=True):
    couleur = (150, 150, 146) if beton else TRONC
    sommet = (x + penche, haut)
    t.d.line([(x, base), sommet], fill=couleur, width=20)
    t.d.line([(sommet[0] - 70, haut + 30), (sommet[0] + 70, haut + 30)], fill=(90, 90, 90), width=10)
    for dx in (-60, 0, 60):
        t.d.rectangle([sommet[0] + dx - 6, haut + 14, sommet[0] + dx + 6, haut + 30], fill=(235, 235, 225))
    return sommet


def fils(t, points, couleur=(30, 30, 30), mou=40, largeur=4):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        trace = []
        for i in range(21):
            s = i / 20
            trace.append((x1 + (x2 - x1) * s, y1 + (y2 - y1) * s + mou * math.sin(math.pi * s)))
        t.d.line(trace, fill=couleur, width=largeur)


def lampadaire(t, x, base=SOL, allume=False, casse=False, nuit=False):
    t.d.line([(x, base), (x, 190)], fill=(110, 116, 122), width=14)
    t.d.line([(x, 196), (x + 90, 170)], fill=(110, 116, 122), width=10)
    if casse:
        t.d.line([(x + 90, 170), (x + 110, 210)], fill=(80, 80, 80), width=6)
        t.d.polygon([(x + 96, 206), (x + 132, 214), (x + 120, 232)], fill=(200, 220, 230))
        return
    t.d.rounded_rectangle([x + 66, 162, x + 136, 186], radius=8, fill=(70, 76, 82))
    if allume:
        if nuit:
            calque = Image.new('RGBA', (L, H), (0, 0, 0, 0))
            ImageDraw.Draw(calque).polygon([(x + 76, 186), (x + 126, 186), (x + 220, base + 90), (x - 20, base + 90)], fill=(255, 220, 120, 90))
            t.composer(calque.filter(ImageFilter.GaussianBlur(10)))
        lueur(t, x + 101, 188, 60, (255, 220, 120), 200)
        t.d.rounded_rectangle([x + 72, 182, x + 130, 194], radius=5, fill=(255, 240, 170))
    else:
        t.d.rounded_rectangle([x + 72, 182, x + 130, 194], radius=5, fill=(120, 130, 136))


def voiture(t, x, base, couleur=(214, 70, 60), epave=False, bus=False):
    longueur = 330 if bus else 250
    hauteur = 120 if bus else 70
    corps = melange(couleur, ROUILLE, 0.6) if epave else couleur
    t.d.rounded_rectangle([x, base - hauteur - 30, x + longueur, base - 30], radius=18, fill=corps)
    if bus:
        for wx in range(x + 20, x + longueur - 40, 62):
            t.d.rectangle([wx, base - hauteur - 16, wx + 48, base - hauteur + 26], fill=(40, 70, 96) if not epave else (60, 50, 40))
    else:
        t.d.polygon([(x + 50, base - hauteur - 30), (x + 80, base - hauteur - 76), (x + 180, base - hauteur - 76), (x + 214, base - hauteur - 30)], fill=corps)
        t.d.polygon([(x + 66, base - hauteur - 34), (x + 88, base - hauteur - 68), (x + 128, base - hauteur - 68), (x + 128, base - hauteur - 34)], fill=(40, 70, 96) if not epave else (60, 50, 40))
        t.d.polygon([(x + 138, base - hauteur - 34), (x + 138, base - hauteur - 68), (x + 174, base - hauteur - 68), (x + 198, base - hauteur - 34)], fill=(40, 70, 96) if not epave else (60, 50, 40))
    for rx in (x + 56, x + longueur - 56):
        if epave:
            t.d.rectangle([rx - 24, base - 40, rx + 24, base], fill=(110, 100, 90))
        else:
            t.d.ellipse([rx - 32, base - 62, rx + 32, base + 2], fill=(30, 30, 30))
            t.d.ellipse([rx - 14, base - 44, rx + 14, base - 16], fill=(170, 170, 170))
    if epave:
        for _ in range(14):
            rx, ry = t.h.randrange(x, x + longueur), t.h.randrange(base - hauteur - 30, base - 30)
            t.d.ellipse([rx - 10, ry - 6, rx + 10, ry + 6], fill=(120, 60, 30, 180))


def sacs(t, x, base, n=9, largeur=320, couleurs=((30, 30, 30), (60, 90, 60), (40, 60, 110), (200, 200, 190))):
    for i in range(n):
        cx = x + t.h.randrange(0, largeur)
        rang = i % 3
        cy = base - 30 - rang * 36 - t.h.randrange(0, 10)
        r = t.h.randrange(30, 46)
        t.d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=t.h.choice(couleurs))
        t.d.line([(cx - 4, cy - r * 0.8), (cx + 6, cy - r * 0.8 - 14)], fill=(20, 20, 20), width=3)
    for _ in range(n * 2):
        bx, by = x + t.h.randrange(-60, largeur + 60), base - t.h.randrange(0, 22)
        t.d.rectangle([bx, by - 10, bx + 18, by], fill=t.h.choice([(230, 230, 230), (90, 160, 210), (220, 90, 60), (240, 200, 60)]))


def mouches(t, x, y, n=14, etendue=120):
    for _ in range(n):
        mx, my = x + t.h.randrange(-etendue, etendue), y + t.h.randrange(-etendue // 2, etendue // 2)
        t.d.ellipse([mx - 4, my - 3, mx + 4, my + 3], fill=(20, 20, 20))
        t.d.ellipse([mx - 8, my - 8, mx - 1, my - 2], fill=(220, 230, 240, 180))
        t.d.ellipse([mx + 1, my - 8, mx + 8, my - 2], fill=(220, 230, 240, 180))


def flaque(t, x, y, rx, ry, couleur=EAU):
    t.d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=couleur)
    t.d.arc([x - rx * 0.6, y - ry * 0.5, x + rx * 0.2, y + ry * 0.2], 190, 300, fill=alpha(BLANC, 160), width=4)


def bidons(t, x, base, n=5, pleins=False):
    for i in range(n):
        bx = x + i * 66
        t.d.rounded_rectangle([bx, base - 80, bx + 54, base], radius=8, fill=SIGNAL)
        t.d.rectangle([bx + 16, base - 96, bx + 34, base - 80], fill=(230, 160, 20))
        if pleins:
            t.d.rectangle([bx + 6, base - 60, bx + 48, base - 6], fill=alpha(EAU, 140))


def robinet(t, x, y, debit=0):
    t.d.rectangle([x - 10, y - 60, x + 10, y + 10], fill=(150, 150, 150))
    t.d.rectangle([x - 10, y - 10, x + 60, y + 10], fill=(150, 150, 150))
    t.d.rectangle([x + 48, y + 10, x + 62, y + 26], fill=(130, 130, 130))
    t.d.rectangle([x - 22, y - 46, x + 22, y - 36], fill=LATERITE)
    if debit:
        t.d.rectangle([x + 50, y + 26, x + 50 + 4 * debit, y + 160], fill=alpha(EAU, 220))
    else:
        t.d.ellipse([x + 50, y + 34, x + 60, y + 46], fill=EAU)


def panneau(t, x, base, sorte='triangle', penche=0, efface=False, symbole='!'):
    sommet = (x + penche, base - 230)
    t.d.line([(x, base), sommet], fill=(150, 154, 158), width=10)
    cx, cy = sommet
    couleur = (220, 160, 150) if efface else (210, 40, 40)
    if sorte == 'triangle':
        t.d.polygon([(cx, cy - 70), (cx - 66, cy + 44), (cx + 66, cy + 44)], fill=couleur)
        t.d.polygon([(cx, cy - 44), (cx - 44, cy + 30), (cx + 44, cy + 30)], fill=(245, 245, 240))
    elif sorte == 'rond':
        t.d.ellipse([cx - 60, cy - 60, cx + 60, cy + 60], fill=couleur)
        t.d.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], fill=(245, 245, 240))
    elif sorte == 'carre':
        t.d.rounded_rectangle([cx - 70, cy - 60, cx + 70, cy + 60], radius=10, fill=LAGUNE if not efface else (150, 170, 200))
    encre = ENCRE if sorte != 'carre' else BLANC
    cy += 8 if sorte == 'triangle' else 0
    if symbole == 'pieton':
        t.d.ellipse([cx - 9, cy - 40, cx + 9, cy - 22], fill=encre)
        t.d.line([(cx, cy - 20), (cx, cy + 10)], fill=encre, width=8)
        t.d.line([(cx, cy + 8), (cx - 16, cy + 36)], fill=encre, width=7)
        t.d.line([(cx, cy + 8), (cx + 16, cy + 36)], fill=encre, width=7)
        t.d.line([(cx - 18, cy - 6), (cx + 18, cy - 10)], fill=encre, width=6)
    elif symbole == 'bosse':
        t.d.chord([cx - 30, cy - 4, cx + 30, cy + 30], 180, 360, fill=encre)
        t.d.line([(cx - 36, cy + 14), (cx + 36, cy + 14)], fill=encre, width=5)
    elif symbole == 'eclair':
        t.d.polygon([(cx + 6, cy - 34), (cx - 18, cy + 4), (cx - 2, cy + 4), (cx - 10, cy + 34), (cx + 18, cy - 6), (cx + 2, cy - 6)], fill=encre)
    else:
        texte(t, cx, cy, symbole, 54, encre)


def texte(t, x, y, chaine, taille, couleur):
    police = ImageFont.load_default(size=taille)
    t.d.text((x, y), chaine, fill=couleur, font=police, anchor='mm')


def barriere(t, x, base, largeur=260, tombee=False, rouillee=False):
    couleurs = ((190, 110, 80), (200, 190, 170)) if rouillee else (LATERITE, BLANC)
    if tombee:
        t.d.polygon([(x, base - 10), (x + largeur, base - 40), (x + largeur, base - 10), (x, base + 20)], fill=couleurs[0])
        return
    for px in (x + 20, x + largeur - 20):
        t.d.line([(px, base), (px, base - 110)], fill=(90, 90, 90), width=8)
    t.d.rectangle([x, base - 110, x + largeur, base - 76], fill=couleurs[1])
    for sx in range(x, x + largeur, 52):
        t.d.polygon([(sx, base - 110), (sx + 26, base - 110), (sx + 52, base - 76), (sx + 26, base - 76)], fill=couleurs[0])


def cone(t, x, base, rouille=False):
    couleur = (190, 120, 90) if rouille else (245, 110, 30)
    t.d.polygon([(x - 34, base), (x + 34, base), (x + 8, base - 96), (x - 8, base - 96)], fill=couleur)
    t.d.polygon([(x - 22, base - 40), (x + 22, base - 40), (x + 16, base - 60), (x - 16, base - 60)], fill=BLANC)
    t.d.rectangle([x - 44, base - 8, x + 44, base], fill=melange(couleur, (0, 0, 0), 0.3))


def gravats(t, x, base, largeur=280, couleur=(170, 120, 90)):
    for _ in range(24):
        bx = x + t.h.randrange(0, largeur)
        by = base - t.h.randrange(0, 70) * (1 - abs(bx - x - largeur / 2) / largeur)
        taille = t.h.randrange(18, 40)
        t.d.polygon([(bx, by), (bx + taille, by - 6), (bx + taille + 6, by + taille * 0.6), (bx + 4, by + taille * 0.7)],
                    fill=melange(couleur, (0, 0, 0), t.h.uniform(0, 0.3)))


def coche(t, x, y, r=46):
    """Pastille verte des travaux terminés."""
    t.d.ellipse([x - r - 6, y - r - 6, x + r + 6, y + r + 6], fill=BLANC)
    t.d.ellipse([x - r, y - r, x + r, y + r], fill=MANGROVE)
    t.d.line([(x - r * 0.45, y + r * 0.02), (x - r * 0.1, y + r * 0.36), (x + r * 0.5, y - r * 0.34)], fill=BLANC, width=int(r * 0.22), joint='curve')


def animal(t, x, base, sorte='vache', couleur=(190, 150, 110)):
    if sorte == 'chien':
        t.d.ellipse([x, base - 70, x + 110, base - 30], fill=couleur)
        t.d.ellipse([x + 90, base - 96, x + 136, base - 56], fill=couleur)
        t.d.polygon([(x + 116, base - 96), (x + 124, base - 118), (x + 132, base - 92)], fill=couleur)
        for px in (x + 14, x + 34, x + 76, x + 94):
            t.d.rectangle([px, base - 40, px + 10, base], fill=couleur)
        t.d.line([(x + 4, base - 60), (x - 26, base - 86)], fill=couleur, width=8)
        return
    taille = 1.0 if sorte == 'vache' else 0.62
    w, h = 200 * taille, 90 * taille
    t.d.ellipse([x, base - 60 * taille - h, x + w, base - 60 * taille], fill=couleur)
    t.d.ellipse([x + w - 20 * taille, base - 60 * taille - h - 30 * taille, x + w + 50 * taille, base - 60 * taille - h + 30 * taille], fill=couleur)
    for px in (x + 24 * taille, x + 54 * taille, x + w - 70 * taille, x + w - 40 * taille):
        t.d.rectangle([px, base - 64 * taille, px + 16 * taille, base], fill=melange(couleur, (0, 0, 0), 0.2))
    if sorte == 'vache':
        t.d.line([(x + w + 4, base - 60 - h - 26), (x + w - 14, base - 60 - h - 50)], fill=(240, 236, 220), width=8)
        t.d.line([(x + w + 40, base - 60 - h - 26), (x + w + 60, base - 60 - h - 50)], fill=(240, 236, 220), width=8)
        for _ in range(3):
            tx, ty = x + t.h.randrange(30, int(w) - 30), base - 60 - h + t.h.randrange(10, int(h) - 20)
            t.d.ellipse([tx - 20, ty - 14, tx + 20, ty + 14], fill=(250, 246, 236))


def batiment(t, x, base, largeur, hauteur, couleur=(236, 226, 206), fissures=False, vitres_cassees=False, croix=False, etages=2):
    t.d.rectangle([x, base - hauteur, x + largeur, base], fill=couleur)
    t.d.rectangle([x - 10, base - hauteur - 16, x + largeur + 10, base - hauteur], fill=melange(couleur, ENCRE, 0.2))
    for e in range(etages):
        for i in range(max(1, largeur // 110)):
            fx = x + 30 + i * 110
            fy = base - hauteur + 40 + e * (hauteur - 60) // etages
            if fx + 60 > x + largeur - 10 or fy + 60 > base - 20:
                continue
            t.d.rectangle([fx, fy, fx + 60, fy + 60], fill=(80, 110, 140))
            if vitres_cassees and t.h.random() < 0.6:
                t.d.polygon([(fx, fy), (fx + 60, fy + 20), (fx + 24, fy + 60), (fx, fy + 40)], fill=(30, 34, 38))
    if croix:
        cx, cy = x + largeur // 2, base - hauteur - 70
        t.d.rectangle([cx - 50, cy - 50, cx + 50, cy + 50], fill=BLANC)
        t.d.rectangle([cx - 14, cy - 40, cx + 14, cy + 40], fill=(214, 51, 132))
        t.d.rectangle([cx - 40, cy - 14, cx + 40, cy + 14], fill=(214, 51, 132))
    if fissures:
        for _ in range(4):
            fx, fy = x + t.h.randrange(20, largeur - 20), base - hauteur + t.h.randrange(20, hauteur - 40)
            pts = [(fx, fy)]
            for _ in range(5):
                fx += t.h.randrange(-24, 24)
                fy += t.h.randrange(14, 36)
                pts.append((fx, fy))
            t.d.line(pts, fill=(60, 50, 44), width=5)


def etal(t, x, base, couleur=(220, 90, 60), sale=False):
    t.d.rectangle([x, base - 90, x + 200, base - 70], fill=(150, 104, 64))
    for px in (x + 10, x + 180):
        t.d.rectangle([px, base - 70, px + 10, base], fill=(120, 84, 50))
    t.d.line([(x + 100, base - 90), (x + 100, base - 230)], fill=(90, 90, 90), width=6)
    t.d.pieslice([x - 20, base - 300, x + 220, base - 160], 180, 360, fill=couleur)
    for i in range(6):
        cx = x + 20 + i * 30
        t.d.ellipse([cx, base - 112, cx + 26, base - 90], fill=t.h.choice([(240, 160, 40), (90, 170, 60), (220, 60, 40), (250, 220, 120)]))
    if sale:
        sacs(t, x - 40, base + 30, n=4, largeur=240)
        flaque(t, x + 100, base + 50, 120, 18, EAU_SALE)
        mouches(t, x + 100, base - 120, 10, 80)


def ondes_sonores(t, x, y, n=4):
    for i in range(n):
        r = 50 + i * 40
        t.d.arc([x - r, y - r, x + r, y + r], -50, 50, fill=alpha(SIGNAL, 230 - i * 40), width=8)


def question(t, x=1040, base=SOL + 40):
    panneau(t, x, base, 'carre', symbole='?')


# ==========================================
# MOTIFS PAR TYPE : chaque fonction dessine l'état « avant » ou réparé
# ==========================================

def m_nid_de_poule(t, rep):
    decor_rue(t)
    if rep:
        t.d.rounded_rectangle([420, 640, 860, 760], radius=10, fill=ASPHALTE_NEUF)
        return
    for x, y, rx, ry in ((620, 700, 170, 44), (980, 750, 90, 24), (260, 720, 70, 20)):
        t.d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=(48, 44, 40))
        flaque(t, x, y + 4, rx * 0.7, ry * 0.55, (110, 140, 150))
        t.d.line([(x - rx - 30, y - 10), (x - rx, y), (x - rx - 50, y + 20)], fill=(40, 40, 40), width=4)


def m_route_terre(t, rep):
    ciel(t)
    maisons(t, 'tole')
    route(t, 'terre', SOL, 860)
    sol(t, 860, TERRE_FONCEE)
    if rep:
        for y in range(530, 850, 22):
            t.d.line([(0, y), (L, y)], fill=alpha(melange(TERRE, BLANC, 0.3), 120), width=3)
        return
    for x, y, rx, ry in ((300, 640, 190, 40), (820, 720, 240, 50), (1120, 590, 120, 26)):
        t.d.ellipse([x - rx - 20, y - ry - 10, x + rx + 20, y + ry + 10], fill=BOUE)
        flaque(t, x, y, rx, ry, (150, 120, 80))
    for x in (100, 560, 980):
        t.d.line([(x, SOL + 20), (x + 40, 600), (x - 20, 700), (x + 30, 850)], fill=TERRE_FONCEE, width=16)


def m_affaissement(t, rep):
    decor_rue(t)
    if rep:
        t.d.rectangle([300, ROUTE_HAUT, 960, ROUTE_BAS], fill=ASPHALTE_NEUF)
        for x in (340, 500, 660, 820):
            t.d.rectangle([x, 649, x + 90, 661], fill=(236, 236, 226))
        return
    t.d.polygon([(360, 560), (640, 530), (920, 580), (980, 720), (700, 790), (380, 760), (300, 660)], fill=(60, 44, 32))
    t.d.polygon([(420, 600), (640, 580), (860, 620), (880, 700), (680, 750), (440, 720)], fill=(36, 26, 20))
    for x, y in ((420, 600), (760, 610), (600, 720)):
        t.d.polygon([(x, y), (x + 70, y - 14), (x + 90, y + 30), (x + 10, y + 36)], fill=ASPHALTE)
    barriere(t, 1000, ROUTE_BAS - 10, 200)


def m_pont(t, rep):
    decor_nature(t)
    t.d.rectangle([0, 700, L, H], fill=EAU)
    for x in (300, 940):
        t.d.rectangle([x, 600, x + 60, 860], fill=BETON_FONCE)
    if rep:
        t.d.rectangle([0, 560, L, 610], fill=BETON)
        for x in range(0, L, 60):
            t.d.line([(x, 560), (x, 500)], fill=(240, 240, 236), width=8)
        t.d.line([(0, 500), (L, 500)], fill=(240, 240, 236), width=10)
        return
    t.d.rectangle([0, 560, 560, 610], fill=BETON)
    t.d.rectangle([720, 560, L, 610], fill=BETON)
    t.d.polygon([(560, 560), (600, 600), (580, 700), (540, 610)], fill=BETON_FONCE)
    t.d.polygon([(720, 560), (690, 640), (710, 690), (740, 610)], fill=BETON_FONCE)
    for x in range(0, 520, 60):
        t.d.line([(x, 560), (x + t.h.randrange(-10, 10), 500)], fill=(220, 210, 200), width=8)
    t.d.line([(0, 500), (500, 506)], fill=(220, 210, 200), width=10)


def m_trottoir(t, rep):
    decor_rue(t, casse=not rep)
    if rep:
        t.d.rectangle([0, ROUTE_BAS, L, 850], fill=melange(TROTTOIR, BLANC, 0.2))
        for x in range(0, L, 120):
            t.d.line([(x, ROUTE_BAS), (x, 850)], fill=BORDURE, width=3)


def m_feux(t, rep):
    decor_rue(t)
    x = 900
    t.d.line([(x, SOL + 20), (x, 160)], fill=(70, 76, 82), width=16)
    t.d.rounded_rectangle([x - 46, 150, x + 46, 380], radius=16, fill=(40, 44, 48))
    for i, couleur in enumerate(((230, 50, 40), (250, 190, 30), (40, 200, 90))):
        cy = 190 + i * 74
        allume = rep and i == 2
        t.d.ellipse([x - 28, cy - 28, x + 28, cy + 28], fill=couleur if allume else (70, 74, 78))
        if allume:
            lueur(t, x, cy, 60, couleur, 160)
    if not rep:
        voiture(t, 200, 700)
        voiture(t, 620, 760, (60, 110, 200))


def m_panneau(t, rep):
    decor_rue(t)
    if rep:
        panneau(t, 900, SOL + 30, 'triangle', symbole='!')
    else:
        panneau(t, 900, SOL + 30, 'triangle', penche=-90, efface=True, symbole='!')
        t.d.line([(600, SOL + 20), (600, 300)], fill=(150, 154, 158), width=10)


def m_passage_pieton(t, rep):
    decor_rue(t)
    t.d.rectangle([380, ROUTE_HAUT, 900, ROUTE_BAS], fill=ASPHALTE)
    for i, x in enumerate(range(400, 880, 80)):
        if rep:
            t.d.rectangle([x, ROUTE_HAUT + 10, x + 44, ROUTE_BAS - 10], fill=(244, 244, 236))
        else:
            for y in range(ROUTE_HAUT + 10, ROUTE_BAS - 10, 30):
                if t.h.random() < 0.35:
                    t.d.rectangle([x, y, x + 44, y + 24], fill=(200, 200, 190, 150))
    panneau(t, 330, SOL + 30, 'carre', efface=not rep, symbole='pieton')


def m_ralentisseur(t, rep):
    decor_rue(t)
    t.d.chord([400, 600, 880, 760], 180, 360, fill=(110, 116, 120) if not rep else (60, 64, 68))
    if rep:
        for x in range(430, 860, 60):
            t.d.polygon([(x, 680), (x + 30, 640), (x + 56, 640), (x + 26, 680)], fill=SIGNAL)
        panneau(t, 980, SOL + 30, 'triangle', symbole='bosse')
    else:
        voiture(t, 520, 640, (60, 120, 200))


def m_carrefour(t, rep):
    decor_rue(t)
    t.d.polygon([(560, ROUTE_HAUT), (720, ROUTE_HAUT), (680, 300), (600, 300)], fill=ASPHALTE)
    if rep:
        for x in range(440, 860, 70):
            t.d.rectangle([x, 560, x + 40, 760], fill=(244, 244, 236))
        panneau(t, 1000, SOL + 30, 'triangle', symbole='+')
        return
    for x0 in (300, 700):
        t.d.line([(x0, 700), (x0 + 260, 640)], fill=(28, 28, 28), width=10)
        t.d.line([(x0 + 20, 730), (x0 + 280, 668)], fill=(28, 28, 28), width=10)
    for _ in range(30):
        gx, gy = 640 + t.h.randrange(-120, 120), 700 + t.h.randrange(-30, 40)
        t.d.polygon([(gx, gy), (gx + 10, gy - 6), (gx + 6, gy + 6)], fill=(200, 230, 240))
    panneau(t, 1000, SOL + 30, 'triangle', penche=-30, efface=True)


def m_chantier_abandonne(t, rep):
    decor_rue(t)
    if rep:
        t.d.rectangle([200, ROUTE_HAUT, 1080, ROUTE_BAS], fill=ASPHALTE_NEUF)
        for x in range(220, 1080, 160):
            t.d.rectangle([x, 649, x + 90, 661], fill=(236, 236, 226))
        return
    t.d.rectangle([260, 600, 900, 720], fill=(110, 76, 46))
    gravats(t, 300, 620, 300)
    gravats(t, 700, 640, 200, (150, 140, 130))
    barriere(t, 120, 790, 240, tombee=True)
    for x in (960, 1060):
        cone(t, x, 790, rouille=True)
    t.d.polygon([(980, 600), (1100, 560), (1120, 600), (1000, 640)], fill=(80, 70, 60))


def m_epave(t, rep):
    decor_rue(t)
    if rep:
        return
    voiture(t, 520, 790, (200, 80, 60), epave=True)
    for _ in range(10):
        hx = 520 + t.h.randrange(0, 260)
        t.d.line([(hx, 790), (hx + t.h.randrange(-8, 8), 760)], fill=HERBE, width=4)


def m_autre_route(t, rep):
    decor_rue(t)
    if not rep:
        cone(t, 560, 760)
        cone(t, 700, 760)
        question(t)


def m_coupure_eau(t, rep):
    decor_rue(t)
    robinet(t, 640, 380, debit=3 if rep else 0)
    bidons(t, 160, 800, 5, pleins=rep)
    bidons(t, 820, 800, 4, pleins=rep)


def m_pression(t, rep):
    decor_rue(t, mode='jour' if rep else 'nuit', fenetres='eteintes' if not rep else None)
    robinet(t, 640, 380, debit=3 if rep else 1)
    bidons(t, 820, 800, 3, pleins=rep)


def m_fuite(t, rep):
    decor_coupe(t)
    conduite(t)
    if rep:
        t.d.rectangle([600, 738, 680, 822], fill=(220, 220, 214))
        for x in (612, 668):
            t.d.rectangle([x - 4, 730, x + 4, 830], fill=(120, 120, 120))
        return
    for i in range(16):
        a = math.radians(-160 + i * 9)
        x2, y2 = 640 + math.cos(a) * 160, 746 + math.sin(a) * 140
        t.d.line([(640, 746), (x2, y2)], fill=alpha(EAU, 200), width=6)
    t.d.ellipse([440, 690, 840, 900], fill=alpha(EAU, 90))
    flaque(t, 640, 560, 260, 28)


def m_conduite_eclatee(t, rep):
    decor_coupe(t)
    conduite(t)
    if rep:
        conduite(t, couleur=(70, 150, 230), de=520, a=760)
        t.d.rectangle([520, 520, 760, 600], fill=ASPHALTE_NEUF)
        return
    t.d.rectangle([0, 470, L, 600], fill=alpha(EAU, 170))
    for i in range(22):
        x = 640 + t.h.randrange(-60, 60)
        t.d.line([(640, 740), (x, 160 + t.h.randrange(0, 120))], fill=alpha((170, 215, 245), 220), width=10)
    for _ in range(40):
        x, y = 640 + t.h.randrange(-260, 260), t.h.randrange(140, 460)
        t.d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=alpha((170, 215, 245), 230))


def m_eau_trouble(t, rep):
    decor_rue(t)
    robinet(t, 500, 380, debit=3)
    if not rep:
        t.d.rectangle([550, 400, 562, 540], fill=(150, 110, 60))
    x, base = 760, 790
    t.d.polygon([(x, base - 260), (x + 160, base - 260), (x + 140, base), (x + 20, base)], fill=(230, 240, 245, 200))
    t.d.polygon([(x + 8, base - 190), (x + 152, base - 190), (x + 140, base - 4), (x + 20, base - 4)], fill=(150, 200, 230) if rep else (150, 110, 60))
    if not rep:
        mouches(t, x + 80, base - 300, 6, 60)


def m_borne(t, rep):
    decor_rue(t)
    x = 600
    t.d.rounded_rectangle([x - 40, 380, x + 40, 800], radius=20, fill=(60, 110, 180))
    t.d.rectangle([x + 30, 420, x + 110, 444], fill=(60, 110, 180))
    if rep:
        t.d.rectangle([x + 96, 444, x + 112, 760], fill=alpha(EAU, 220))
    else:
        t.d.line([(x - 40, 460), (x - 110, 560)], fill=(60, 110, 180), width=14)
    bidons(t, 760, 800, 5, pleins=rep)


def m_forage(t, rep):
    ciel(t)
    maisons(t, 'tole')
    route(t, 'terre', SOL, 860)
    sol(t, 860, TERRE_FONCEE)
    x = 600
    t.d.rectangle([x - 120, 760, x + 120, 820], fill=BETON)
    t.d.rectangle([x - 22, 420, x + 22, 770], fill=(70, 130, 90))
    t.d.rectangle([x + 22, 500, x + 110, 524], fill=(70, 130, 90))
    if rep:
        t.d.line([(x - 22, 440), (x - 200, 400)], fill=(70, 130, 90), width=14)
        t.d.rectangle([x + 98, 524, x + 112, 700], fill=alpha(EAU, 220))
        t.d.rounded_rectangle([x + 60, 700, x + 150, 770], radius=8, fill=SIGNAL)
    else:
        t.d.line([(x - 22, 440), (x - 160, 560)], fill=(120, 110, 100), width=14)
        t.d.line([(x - 160, 560), (x - 220, 740)], fill=(120, 110, 100), width=14)
        bidons(t, 820, 820, 4)


def m_branchement(t, rep):
    decor_coupe(t)
    conduite(t)
    if rep:
        t.d.rectangle([560, 740, 640, 820], fill=(220, 220, 214))
        return
    t.d.line([(600, 746), (600, 640), (980, 640), (980, 470)], fill=(40, 40, 40), width=14)
    for i in range(8):
        t.d.line([(600, 700), (600 + i * 16 - 60, 640)], fill=alpha(EAU, 160), width=4)
    t.d.ellipse([520, 660, 700, 760], fill=alpha(EAU, 90))


def m_compteur(t, rep):
    decor_rue(t)
    x, y = 560, 330
    t.d.rectangle([x, y, x + 180, y + 140], fill=(110, 120, 128))
    if rep:
        t.d.rectangle([x + 10, y + 10, x + 170, y + 130], fill=(80, 90, 96))
        t.d.ellipse([x + 50, y + 30, x + 130, y + 110], fill=BLANC)
        t.d.line([(x + 90, y + 70), (x + 112, y + 46)], fill=LATERITE, width=5)
    else:
        t.d.rectangle([x + 10, y + 10, x + 170, y + 130], fill=(30, 30, 30))
        t.d.polygon([(x + 180, y), (x + 260, y + 30), (x + 260, y + 170), (x + 180, y + 140)], fill=(130, 140, 148))
        t.d.line([(x + 40, y + 80), (x + 140, y + 80)], fill=(60, 110, 180), width=10)


def m_autre_eau(t, rep):
    decor_coupe(t)
    conduite(t)
    if not rep:
        question(t, 1040, 520)


def m_coupure_courant(t, rep):
    decor_rue(t, 'nuit', fenetres='allumees' if rep else 'eteintes')
    sommet = poteau(t, 320)
    fils(t, [(sommet[0] - 60, sommet[1] + 20), (1300, 170)], mou=30)
    if not rep:
        t.d.ellipse([760, 330, 790, 380], fill=(255, 200, 80))
        lueur(t, 775, 350, 40, (255, 200, 80), 140)


def m_baisse_tension(t, rep):
    decor_rue(t, 'nuit', fenetres='allumees' if rep else 'faibles')
    sommet = poteau(t, 320)
    fils(t, [(sommet[0] - 60, sommet[1] + 20), (1300, 170)], mou=30)
    lampadaire(t, 900, allume=True, nuit=True)


def m_fils_tombes(t, rep):
    decor_rue(t)
    a = poteau(t, 240)
    b = poteau(t, 1040)
    if rep:
        fils(t, [(a[0] - 60, a[1] + 20), (b[0] - 60, b[1] + 20)], mou=40)
        fils(t, [(a[0] + 60, a[1] + 20), (b[0] + 60, b[1] + 20)], mou=40)
        return
    fils(t, [(a[0] - 60, a[1] + 20), (b[0] - 60, b[1] + 20)], mou=40)
    t.d.line([(a[0] + 60, a[1] + 20), (500, 380), (620, 700), (820, 740)], fill=(30, 30, 30), width=6)
    for _ in range(14):
        a2 = t.h.uniform(0, 2 * math.pi)
        r = t.h.randrange(20, 50)
        t.d.line([(820, 740), (820 + math.cos(a2) * r, 740 + math.sin(a2) * r)], fill=SIGNAL, width=4)
    lueur(t, 820, 740, 50, SIGNAL, 160)
    panneau(t, 1100, ROUTE_HAUT, 'triangle', symbole='eclair')


def m_cables_bas(t, rep):
    decor_rue(t)
    a = poteau(t, 160)
    b = poteau(t, 1120)
    if rep:
        fils(t, [(a[0] - 60, a[1] + 20), (b[0] - 60, b[1] + 20)], mou=50)
        fils(t, [(a[0] + 60, a[1] + 20), (b[0] + 60, b[1] + 20)], mou=50)
    else:
        fils(t, [(a[0] - 60, a[1] + 20), (b[0] - 60, b[1] + 20)], mou=380)
        fils(t, [(a[0] + 60, a[1] + 20), (b[0] + 60, b[1] + 20)], mou=340)
    voiture(t, 460, 760, (240, 180, 40), bus=True)


def m_poteau_penche(t, rep):
    decor_rue(t)
    if rep:
        sommet = poteau(t, 640)
    else:
        sommet = poteau(t, 640, penche=220, beton=False)
        for i in range(5):
            y = 460 - i * 50
            t.d.line([(640 + (SOL - y) * 0.35, y), (650 + (SOL - y) * 0.35, y - 20)], fill=(60, 40, 20), width=4)
    fils(t, [(-40, 170), (sommet[0] - 60, sommet[1] + 20), (1320, 170)], mou=50)


def m_transformateur(t, rep):
    decor_rue(t, 'fumee' if not rep else 'jour')
    sommet = poteau(t, 640)
    t.d.rounded_rectangle([560, 250, 720, 400], radius=10, fill=(120, 130, 120))
    for y in range(266, 390, 22):
        t.d.line([(576, y), (704, y)], fill=(90, 100, 90), width=6)
    fils(t, [(-40, 180), (sommet[0] - 60, sommet[1] + 20), (1320, 180)], mou=40)
    if not rep:
        flammes(t, 640, 260, 160, 130)
        fumee(t, 600, 200, 6)


def m_coffret(t, rep):
    decor_rue(t)
    x, base = 560, ROUTE_HAUT - 4
    t.d.rectangle([x, base - 220, x + 160, base], fill=(150, 156, 150))
    t.d.polygon([(x + 50, base - 150), (x + 90, base - 150), (x + 70, base - 110), (x + 96, base - 110), (x + 56, base - 50), (x + 66, base - 96), (x + 44, base - 96)], fill=SIGNAL)
    if not rep:
        t.d.rectangle([x + 8, base - 212, x + 152, base - 8], fill=(40, 40, 40))
        t.d.polygon([(x + 160, base - 220), (x + 260, base - 190), (x + 260, base + 20), (x + 160, base)], fill=(160, 166, 160))
        for i, couleur in enumerate(((220, 50, 40), (30, 30, 30), (240, 200, 40), (40, 110, 210))):
            t.d.line([(x + 30 + i * 30, base - 200), (x + 20 + i * 34, base - 60), (x + 60 + i * 24, base - 20)], fill=couleur, width=6)


def m_toile_araignee(t, rep):
    decor_rue(t)
    sommet = poteau(t, 640)
    cibles = [(80, 300), (260, 260), (420, 320), (900, 280), (1060, 330), (1220, 260)]
    if rep:
        fils(t, [(sommet[0] - 60, sommet[1] + 20), (-40, 170)], mou=40)
        fils(t, [(sommet[0] + 60, sommet[1] + 20), (1320, 170)], mou=40)
        return
    for _ in range(4):
        for cx, cy in cibles:
            fils(t, [(sommet[0] + t.h.randrange(-60, 60), sommet[1] + 20), (cx + t.h.randrange(-30, 30), cy + t.h.randrange(-20, 30))],
                 couleur=t.h.choice([(30, 30, 30), (60, 60, 60), (120, 40, 30)]), mou=t.h.randrange(20, 120), largeur=3)


def m_lampadaire_eteint(t, rep):
    decor_rue(t, 'nuit')
    for x in (200, 760):
        lampadaire(t, x, allume=rep, nuit=True)


def m_lampadaire_jour(t, rep):
    decor_rue(t)
    for x in (200, 760):
        lampadaire(t, x, allume=not rep)


def m_lampadaire_casse(t, rep):
    decor_rue(t)
    lampadaire(t, 300)
    lampadaire(t, 760, casse=not rep)


def m_rue_sombre(t, rep):
    decor_rue(t, 'nuit')
    if rep:
        for x in (120, 560, 1000):
            lampadaire(t, x, allume=True, nuit=True)


def m_autre_elec(t, rep):
    decor_rue(t)
    sommet = poteau(t, 400)
    fils(t, [(-40, 170), (sommet[0] - 60, sommet[1] + 20), (1320, 170)], mou=50)
    if not rep:
        question(t)


def m_caniveau_bouche(t, rep):
    decor_quartier(t)
    caniveau(t, etat='propre' if rep else 'sale')
    if not rep:
        sacs(t, 160, 860, 8, 900, ((30, 30, 30), (60, 90, 60), (200, 200, 190), (90, 140, 200)))
        mouches(t, 640, 760, 12, 300)


def m_caniveau_ouvert(t, rep):
    decor_quartier(t)
    if rep:
        for x in range(0, L, 160):
            t.d.rectangle([x + 4, 772, x + 156, 800], fill=(176, 174, 166))
            t.d.rectangle([x + 60, 780, x + 100, 790], fill=(130, 128, 120))
    else:
        for x in (0, 160, 800, 960, 1120):
            t.d.rectangle([x + 4, 772, x + 156, 800], fill=(176, 174, 166))
        t.d.rectangle([330, 770, 790, 880], fill=(30, 30, 30))
        cone(t, 560, 770, rouille=True)


def m_caniveau_casse(t, rep):
    decor_quartier(t)
    if rep:
        t.d.rectangle([300, 780, 900, 870], fill=melange(BETON, BLANC, 0.2))
        t.d.rectangle([300, 798, 900, 856], fill=BETON_FONCE)
        t.d.rectangle([300, 830, 900, 856], fill=EAU)
        return
    t.d.polygon([(300, 780), (900, 780), (860, 880), (340, 880)], fill=TERRE_FONCEE)
    gravats(t, 340, 870, 520, BETON)
    flaque(t, 620, 850, 200, 20, EAU_SALE)


def m_canal_obstrue(t, rep):
    ciel(t)
    maisons(t, 'tole')
    sol(t, SOL, TERRE)
    t.d.polygon([(0, 600), (L, 600), (L, 860), (0, 860)], fill=BETON)
    t.d.rectangle([0, 630, L, 840], fill=EAU if rep else EAU_SALE)
    if not rep:
        sacs(t, 100, 830, 18, 1080)
        for x in range(60, L, 90):
            t.d.line([(x, 700), (x - 10, 600)], fill=(80, 150, 60), width=6)
    sol(t, 860, TERRE_FONCEE)


def m_egout_deborde(t, rep):
    decor_rue(t)
    t.d.ellipse([560, 660, 720, 700], fill=(70, 70, 70))
    if not rep:
        t.d.ellipse([360, 620, 960, 790], fill=alpha(EAU_SALE, 210))
        for _ in range(20):
            x = 640 + t.h.randrange(-30, 30)
            t.d.line([(640, 680), (x, 600 + t.h.randrange(0, 40))], fill=alpha(EAU_SALE, 230), width=8)
        mouches(t, 640, 580, 12, 160)


def m_plaque_manquante(t, rep):
    decor_rue(t)
    if rep:
        t.d.ellipse([540, 650, 740, 710], fill=(60, 64, 66))
        for i in range(5):
            t.d.line([(560 + i * 36, 660), (560 + i * 36, 700)], fill=(90, 94, 96), width=4)
        return
    t.d.ellipse([540, 650, 740, 710], fill=(14, 14, 14))
    t.d.line([(640, 680), (680, 420)], fill=TRONC, width=12)
    for dx, dy in ((-40, -40), (30, -50), (0, -90)):
        t.d.ellipse([680 + dx - 40, 420 + dy - 30, 680 + dx + 40, 420 + dy + 30], fill=FEUILLAGE)


def m_eaux_usees(t, rep):
    decor_quartier(t)
    if not rep:
        t.d.line([(380, SOL - 40), (380, SOL + 10)], fill=(120, 120, 120), width=18)
        t.d.polygon([(370, SOL + 10), (400, SOL + 10), (700, 780), (520, 790)], fill=EAU_SALE)
        flaque(t, 600, 740, 160, 30, EAU_SALE)
        mouches(t, 520, 660, 10, 120)


def m_fosse(t, rep):
    decor_quartier(t)
    t.d.rectangle([420, 600, 860, 700], fill=BETON)
    t.d.rectangle([600, 590, 680, 604], fill=BETON_FONCE)
    if not rep:
        t.d.ellipse([360, 640, 960, 760], fill=alpha((96, 84, 50), 230))
        mouches(t, 640, 560, 18, 200)
        for x in (560, 640, 720):
            t.d.arc([x - 20, 480, x + 20, 560], 200, 340, fill=(130, 140, 90), width=5)


def m_vidange(t, rep):
    decor_nature(t)
    arbre(t, 200, 640)
    arbre(t, 1100, 660, 0.8)
    if not rep:
        voiture(t, 380, 700, (240, 240, 236), bus=True)
        t.d.ellipse([360, 680, 900, 840], fill=alpha((96, 84, 50), 230))
        mouches(t, 640, 640, 14, 200)


def m_eau_stagnante(t, rep):
    decor_quartier(t)
    if rep:
        t.d.rectangle([300, 640, 980, 740], fill=melange(TERRE, BLANC, 0.15))
        return
    flaque(t, 640, 690, 340, 60, (90, 120, 100))
    for _ in range(16):
        mx, my = 640 + t.h.randrange(-300, 300), 560 + t.h.randrange(-60, 60)
        t.d.line([(mx - 10, my), (mx + 10, my)], fill=(30, 30, 30), width=3)
        t.d.line([(mx, my), (mx - 6, my + 14)], fill=(30, 30, 30), width=2)


def m_rue_inondee(t, rep):
    ciel(t, 'jour' if rep else 'fumee')
    maisons(t, 'tole')
    route(t, 'terre', SOL, 780)
    caniveau(t)
    sol(t, 870, TERRE_FONCEE)
    if rep:
        return
    t.d.rectangle([0, SOL - 70, L, H], fill=alpha((110, 130, 120), 210))
    for y in range(SOL - 40, H, 70):
        for x in range(t.h.randrange(0, 80), L, 180):
            t.d.arc([x, y, x + 90, y + 20], 200, 340, fill=(200, 220, 220), width=4)
    for _ in range(70):
        x, y = t.h.randrange(L), t.h.randrange(0, SOL)
        t.d.line([(x, y), (x - 8, y + 30)], fill=(200, 210, 220, 160), width=3)


def m_autre_assainissement(t, rep):
    decor_quartier(t)
    if not rep:
        question(t, 1040, SOL + 30)


def m_depot_sauvage(t, rep):
    ciel(t)
    maisons(t, 'tole', de=-20, a=500)
    sol(t, SOL, TERRE)
    route(t, 'terre', 760, 900)
    sol(t, 900, TERRE_FONCEE)
    if rep:
        t.d.rounded_rectangle([700, 560, 860, 740], radius=12, fill=MANGROVE)
        t.d.rectangle([690, 548, 870, 572], fill=melange(MANGROVE, (0, 0, 0), 0.3))
        arbre(t, 1060, 740)
        return
    sacs(t, 520, 740, 22, 560)
    gravats(t, 760, 700, 200, (120, 110, 100))
    mouches(t, 800, 560, 20, 220)


def m_ordures(t, rep):
    decor_quartier(t)
    if not rep:
        sacs(t, 420, 760, 16, 420)
        mouches(t, 640, 600, 14, 180)


def m_bac_plein(t, rep):
    decor_quartier(t)
    x = 480
    t.d.polygon([(x, 560), (x + 340, 560), (x + 310, 760), (x + 30, 760)], fill=(40, 120, 80))
    t.d.rectangle([x - 10, 548, x + 350, 572], fill=(30, 90, 60))
    if rep:
        return
    sacs(t, x - 40, 560, 12, 400)
    sacs(t, x - 160, 790, 10, 640)
    mouches(t, 640, 460, 14, 200)


def m_pas_de_collecte(t, rep):
    decor_quartier(t)
    if rep:
        t.d.polygon([(500, 560), (840, 560), (810, 760), (530, 760)], fill=(40, 120, 80))
        t.d.rectangle([490, 548, 850, 572], fill=(30, 90, 60))
        coche(t, 900, 520)
        return
    for x in (160, 560, 980):
        sacs(t, x, 770, 6, 200)
    question(t, 700, SOL + 40)


def m_brulage(t, rep):
    decor_quartier(t, 'jour')
    if rep:
        return
    sacs(t, 480, 760, 14, 320)
    flammes(t, 640, 720, 300, 220)
    fumee(t, 640, 520, 8, (60, 60, 60))


def m_decharge(t, rep):
    ciel(t)
    t.d.polygon([(-40, 720), (200, 380), (520, 300), (900, 420), (1320, 640), (1320, 720)], fill=(110, 100, 86))
    for _ in range(80):
        x, y = t.h.randrange(60, 1200), t.h.randrange(360, 700)
        t.d.rectangle([x, y, x + 18, y + 12], fill=t.h.choice([(230, 230, 230), (90, 160, 210), (220, 90, 60), (30, 30, 30)]))
    route(t, 'asphalte', 700, 900)
    sol(t, 900, TERRE_FONCEE)
    if rep:
        t.d.rectangle([0, 700, L, 720], fill=BETON)
        return
    sacs(t, 300, 820, 14, 700)


def m_plage(t, rep):
    ciel(t, bas=420)
    t.d.rectangle([0, 420, L, 620], fill=MER)
    for y in range(440, 620, 50):
        for x in range(t.h.randrange(0, 80), L, 170):
            t.d.arc([x, y, x + 80, y + 22], 200, 340, fill=(220, 240, 250), width=4)
    t.d.rectangle([0, 600, L, H], fill=SABLE)
    t.d.arc([-100, 560, L + 100, 660], 0, 180, fill=(250, 250, 245), width=8)
    if not rep:
        sacs(t, 100, 760, 10, 1000, ((240, 240, 240), (90, 160, 210), (30, 30, 30)))
        for _ in range(30):
            x, y = t.h.randrange(L), t.h.randrange(640, 940)
            t.d.rounded_rectangle([x, y, x + 50, y + 16], radius=8, fill=t.h.choice([(150, 200, 230), (90, 160, 90), (230, 230, 230)]))
    else:
        arbre(t, 1100, 700, 0.9)


def m_dechets_medicaux(t, rep):
    decor_quartier(t)
    if rep:
        t.d.rounded_rectangle([560, 600, 720, 760], radius=10, fill=SIGNAL)
        t.d.rectangle([620, 640, 660, 720], fill=LATERITE)
        t.d.rectangle([600, 660, 680, 700], fill=LATERITE)
        return
    for i in range(6):
        x, y = 400 + i * 90, 700 + t.h.randrange(-20, 30)
        t.d.rectangle([x, y, x + 70, y + 50], fill=BLANC)
        t.d.rectangle([x + 28, y + 8, x + 42, y + 42], fill=LATERITE)
        t.d.rectangle([x + 18, y + 18, x + 52, y + 32], fill=LATERITE)
    for _ in range(8):
        x, y = t.h.randrange(380, 940), t.h.randrange(640, 780)
        a = t.h.uniform(0, math.pi)
        t.d.line([(x, y), (x + math.cos(a) * 70, y + math.sin(a) * 20)], fill=(220, 230, 240), width=10)
        t.d.line([(x + math.cos(a) * 70, y + math.sin(a) * 20), (x + math.cos(a) * 100, y + math.sin(a) * 28)], fill=(130, 130, 130), width=3)


def m_gravats(t, rep):
    decor_rue(t)
    if not rep:
        gravats(t, 360, 760, 520)
        gravats(t, 460, 700, 300, (180, 176, 170))


def m_carcasse(t, rep):
    decor_quartier(t)
    if rep:
        return
    t.d.ellipse([500, 680, 780, 760], fill=(120, 100, 80))
    mouches(t, 640, 640, 30, 160)
    for x in (560, 640, 720):
        t.d.arc([x - 20, 520, x + 20, 620], 200, 340, fill=(140, 150, 100), width=5)


def m_marche(t, rep):
    ciel(t)
    maisons(t, 'tole')
    sol(t, SOL, TERRE)
    for x in (80, 380, 680, 980):
        etal(t, x, 760, t.h.choice([(220, 90, 60), (40, 120, 200), (240, 180, 40)]), sale=not rep)


def m_toilettes(t, rep):
    decor_quartier(t)
    for i in range(3):
        x = 380 + i * 180
        t.d.rectangle([x, 460, x + 160, 760], fill=(120, 170, 200) if rep else (150, 140, 120))
        t.d.rectangle([x + 30, 520, x + 130, 750], fill=(90, 130, 160) if rep else (100, 90, 70))
        if not rep:
            t.d.line([(x + 30, 600), (x + 130, 640)], fill=LATERITE, width=8)
    if not rep:
        mouches(t, 640, 420, 16, 220)
        flaque(t, 640, 800, 260, 24, EAU_SALE)


def m_autre_dechets(t, rep):
    decor_quartier(t)
    if not rep:
        sacs(t, 300, 760, 5, 200)
        question(t, 1040, SOL + 30)


def m_construction_illicite(t, rep):
    decor_rue(t)
    if rep:
        t.d.rectangle([380, SOL - 40, 900, SOL], fill=HERBE)
        arbre(t, 520, SOL - 10, 0.8)
        arbre(t, 760, SOL - 10, 0.9)
        return
    t.d.rectangle([400, 260, 880, SOL], fill=(180, 176, 168))
    for x in range(420, 880, 60):
        t.d.line([(x, 260), (x, 200)], fill=(120, 80, 60), width=5)
    for y in range(300, SOL, 60):
        t.d.line([(400, y), (880, y)], fill=(150, 146, 138), width=3)
    gravats(t, 860, ROUTE_HAUT + 30, 200, (180, 176, 168))


def m_construction_voie(t, rep):
    decor_rue(t)
    if rep:
        return
    t.d.rectangle([380, 300, 820, 760], fill=(210, 196, 170))
    t.d.rectangle([380, 280, 820, 300], fill=(160, 150, 130))
    t.d.rectangle([540, 600, 640, 760], fill=(90, 70, 50))
    cone(t, 900, 780)


def m_zone_risque(t, rep):
    decor_nature(t, mer=True)
    t.d.polygon([(0, 520), (640, 520), (720, 700), (660, H), (0, H)], fill=(150, 104, 64))
    if not rep:
        t.d.rectangle([420, 380, 620, 520], fill=MURS[0])
        t.d.polygon([(404, 380), (636, 380), (620, 330), (420, 330)], fill=TOLE)
        t.d.line([(600, 600), (640, 700), (610, 780)], fill=(80, 50, 30), width=6)
    else:
        arbre(t, 300, 520)
        arbre(t, 520, 520, 0.8)


def m_ruine(t, rep):
    decor_rue(t)
    if rep:
        batiment(t, 380, SOL, 520, 380, (230, 220, 200))
        return
    calque = Image.new('RGBA', (L, H), (0, 0, 0, 0))
    sous = Toile(t.h.random())
    sous.img, sous.d = calque, ImageDraw.Draw(calque, 'RGBA')
    batiment(sous, 380, SOL, 520, 380, (200, 190, 170), fissures=True, vitres_cassees=True)
    t.composer(calque.rotate(-4, center=(640, SOL)))
    gravats(t, 360, ROUTE_HAUT + 20, 300, (190, 180, 160))
    barriere(t, 920, ROUTE_HAUT + 20, 200)


def m_trottoir_occupe(t, rep):
    decor_rue(t)
    if rep:
        return
    for x in (80, 340, 600, 860):
        etal(t, x, ROUTE_HAUT + 10, t.h.choice([(220, 90, 60), (40, 120, 200), (240, 180, 40), (120, 70, 160)]))


def m_garage(t, rep):
    decor_rue(t)
    if rep:
        return
    voiture(t, 420, 720, (80, 110, 160))
    t.d.rectangle([450, 720, 500, 760], fill=(120, 110, 100))
    t.d.rectangle([600, 720, 650, 760], fill=(120, 110, 100))
    for x, y, r in ((520, 770, 90), (800, 740, 60)):
        t.d.ellipse([x - r, y - 18, x + r, y + 18], fill=(30, 30, 40, 200))
    for i in range(3):
        t.d.ellipse([820 + i * 60, 700, 870 + i * 60, 750], fill=(40, 40, 40))


def m_parking(t, rep):
    decor_rue(t)
    if rep:
        for x in range(120, 1200, 220):
            t.d.line([(x, ROUTE_HAUT + 10), (x + 40, ROUTE_HAUT + 120)], fill=BLANC, width=6)
        return
    voiture(t, 40, 700, (240, 200, 40), bus=True)
    voiture(t, 420, 760, (240, 240, 236))
    voiture(t, 700, 690, (240, 200, 40), bus=True)
    voiture(t, 1040, 760, (200, 60, 50))


def m_terrain_accapare(t, rep):
    ciel(t)
    maisons(t, 'beton', de=-20, a=300)
    sol(t, SOL, HERBE)
    arbre(t, 700, 700)
    arbre(t, 980, 720, 0.8)
    if not rep:
        t.d.rectangle([360, 520, L, 640], fill=(196, 180, 150))
        for x in range(360, L, 80):
            t.d.line([(x, 520), (x, 640)], fill=(170, 154, 124), width=3)
        t.d.rectangle([360, 640, L, H], fill=(196, 180, 150, 120))
    else:
        t.d.rounded_rectangle([420, 760, 620, 790], radius=6, fill=TRONC)


def m_espace_vert(t, rep):
    ciel(t)
    maisons(t, 'beton')
    sol(t, SOL, HERBE if rep else HERBE_SECHE)
    for x in (200, 640, 1080):
        arbre(t, x, 680, 0.9, sec=not rep)
    t.d.rectangle([460, 760, 820, 784], fill=TRONC)
    if rep:
        for x in (480, 800):
            t.d.rectangle([x, 784, x + 16, 830], fill=TRONC)
        for _ in range(20):
            x, y = t.h.randrange(100, 1200), t.h.randrange(820, 940)
            t.d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=t.h.choice([(240, 90, 90), (250, 210, 60), (250, 250, 250)]))
    else:
        t.d.line([(800, 784), (840, 840)], fill=TRONC, width=16)
        sacs(t, 300, 900, 6, 600)


def m_equipement(t, rep):
    decor_rue(t)
    batiment(t, 300, SOL, 680, 300, (240, 228, 180) if rep else (200, 190, 160), fissures=not rep, vitres_cassees=not rep)
    if rep:
        coche(t, 1060, 200)


def m_publicite(t, rep):
    decor_rue(t)
    if rep:
        t.d.rectangle([520, 260, 540, SOL + 20], fill=(120, 120, 120))
        t.d.rectangle([740, 260, 760, SOL + 20], fill=(120, 120, 120))
        t.d.rectangle([440, 120, 840, 280], fill=LAGUNE)
        t.d.rectangle([460, 140, 820, 260], fill=(230, 240, 250))
        return
    t.d.line([(520, SOL + 20), (600, 260)], fill=(120, 120, 120), width=20)
    t.d.line([(760, SOL + 20), (840, 280)], fill=(120, 120, 120), width=20)
    t.d.polygon([(480, 180), (900, 120), (940, 280), (520, 330)], fill=(220, 120, 60))
    t.d.polygon([(500, 196), (884, 140), (916, 266), (536, 312)], fill=(250, 230, 200))


def m_chantier_prive(t, rep):
    decor_rue(t)
    if rep:
        barriere(t, 380, ROUTE_HAUT + 30, 520)
        t.d.rectangle([980, 300, 1180, 420], fill=SIGNAL)
        return
    t.d.polygon([(400, 560), (880, 560), (840, 780), (440, 780)], fill=(60, 40, 26))
    gravats(t, 900, 640, 200, (150, 104, 64))


def m_autre_urbanisme(t, rep):
    decor_rue(t)
    if not rep:
        question(t)


def m_inondation(t, rep):
    ciel(t, 'jour' if rep else 'fumee')
    maisons(t, 'tole')
    sol(t, SOL, TERRE)
    if rep:
        route(t, 'terre', SOL, 800)
        return
    t.d.rectangle([0, SOL - 150, L, H], fill=alpha((120, 140, 120), 220))
    for y in range(SOL - 120, H, 70):
        for x in range(t.h.randrange(0, 80), L, 180):
            t.d.arc([x, y, x + 90, y + 20], 200, 340, fill=(210, 225, 220), width=4)


def m_eboulement(t, rep):
    ciel(t)
    t.d.polygon([(0, 640), (0, 140), (300, 100), (560, 260), (700, 640)], fill=(150, 110, 70))
    route(t, 'asphalte', 640, 860)
    sol(t, 860, TERRE_FONCEE)
    if rep:
        t.d.rectangle([0, 520, 720, 640], fill=BETON)
        for x in range(0, 720, 80):
            for y in (520, 560, 600):
                t.d.rectangle([x + (40 if y == 560 else 0), y, x + 76 + (40 if y == 560 else 0), y + 36], outline=BETON_FONCE, width=3)
        return
    for _ in range(30):
        x, y = t.h.randrange(300, 1000), t.h.randrange(560, 820)
        r = t.h.randrange(20, 60)
        t.d.ellipse([x - r, y - r, x + r, y + r * 0.8], fill=melange((140, 110, 80), (0, 0, 0), t.h.uniform(0, 0.3)))
    barriere(t, 1000, 840, 220)


def m_ravinement(t, rep):
    decor_nature(t)
    t.d.rectangle([0, 520, L, H], fill=TERRE)
    if rep:
        t.d.rectangle([0, 520, L, H], fill=HERBE)
        for x in range(80, L, 220):
            t.d.rectangle([x, 700, x + 140, 760], fill=(160, 150, 130))
        return
    for x in (200, 560, 900):
        t.d.polygon([(x, 520), (x + 60, 520), (x + 120, H), (x - 80, H)], fill=TERRE_FONCEE)
        t.d.polygon([(x + 20, 560), (x + 40, 560), (x + 60, H), (x - 20, H)], fill=(100, 64, 36))


def m_erosion_cotiere(t, rep):
    decor_nature(t, mer=True)
    t.d.polygon([(0, 520), (700, 520), (760, 620), (700, H), (0, H)], fill=SABLE)
    t.d.rectangle([380, 380, 580, 520], fill=MURS[1])
    t.d.polygon([(364, 380), (596, 380), (580, 330), (380, 330)], fill=TOLE)
    if rep:
        for _ in range(40):
            x, y = t.h.randrange(640, 820), t.h.randrange(540, 940)
            t.d.ellipse([x - 40, y - 30, x + 40, y + 30], fill=melange((130, 130, 126), (0, 0, 0), t.h.uniform(0, 0.25)))
    else:
        t.d.polygon([(560, 520), (700, 520), (640, 600), (600, 560)], fill=MER)
        t.d.line([(540, 520), (560, 470), (548, 420)], fill=(80, 50, 30), width=6)


def m_arbre_tombe(t, rep):
    decor_rue(t)
    if rep:
        t.d.rectangle([1000, SOL - 30, 1040, SOL + 10], fill=TRONC)
        arbre(t, 1060, SOL + 20, 0.5)
        return
    t.d.polygon([(260, 700), (1000, 640), (1010, 680), (270, 740)], fill=TRONC)
    for dx, dy, r in ((180, 700, 110), (300, 660, 90), (120, 640, 90), (250, 760, 80)):
        t.d.ellipse([dx - r, dy - r, dx + r, dy + r], fill=FEUILLAGE)
    barriere(t, 1060, 790, 180)


def m_coupe_arbres(t, rep):
    decor_nature(t)
    for x in range(120, L, 200):
        if rep:
            arbre(t, x, 720, 0.5)
        else:
            t.d.ellipse([x - 40, 700, x + 40, 730], fill=(200, 160, 110))
            t.d.rectangle([x - 40, 716, x + 40, 760], fill=TRONC)
    if not rep:
        t.d.polygon([(400, 860), (900, 830), (906, 860), (404, 890)], fill=TRONC)


def m_sable(t, rep):
    ciel(t, bas=420)
    t.d.rectangle([0, 420, L, 600], fill=MER)
    t.d.rectangle([0, 580, L, H], fill=SABLE)
    if rep:
        arbre(t, 1000, 700, 0.8)
        return
    for x in (200, 560, 900):
        t.d.ellipse([x - 140, 680, x + 140, 780], fill=(196, 170, 120))
    voiture(t, 760, 900, (220, 160, 40), bus=True)
    t.d.polygon([(300, 900), (500, 700), (700, 900)], fill=(220, 196, 140))


def m_fumees(t, rep):
    ciel(t, 'jour' if rep else 'fumee')
    maisons(t, 'tole', de=-20, a=440)
    t.d.rectangle([520, 280, 1160, SOL], fill=(170, 170, 176))
    t.d.rectangle([980, 80, 1060, 300], fill=(150, 150, 156))
    sol(t, SOL, (176, 150, 112))
    if rep:
        nuage(t, 1000, 40, 0.5, (255, 255, 255, 170))
    else:
        fumee(t, 1020, 40, 9, (40, 40, 40), 1.3)


def m_huiles(t, rep):
    decor_rue(t)
    if rep:
        return
    for i in range(3):
        x = 300 + i * 110
        t.d.rounded_rectangle([x, 600, x + 90, 760], radius=10, fill=(40, 80, 140))
        t.d.rectangle([x, 640, x + 90, 650], fill=(30, 60, 110))
    t.d.ellipse([600, 700, 1060, 790], fill=(26, 26, 30))
    for i, couleur in enumerate(((180, 80, 200), (60, 180, 200), (220, 200, 60))):
        t.d.arc([660 + i * 30, 716 + i * 8, 1000 - i * 30, 776 - i * 8], 190, 330, fill=alpha(couleur, 160), width=5)


def m_pollution_eau(t, rep):
    decor_nature(t, mer=True)
    if rep:
        return
    t.d.polygon([(200, 700), (700, 640), (1100, 720), (900, 860), (300, 840)], fill=(26, 26, 30, 220))
    for i, couleur in enumerate(((180, 80, 200), (60, 180, 200))):
        t.d.arc([360 + i * 40, 690, 900 - i * 40, 820], 190, 330, fill=alpha(couleur, 150), width=5)
    for _ in range(8):
        x, y = t.h.randrange(240, 1040), t.h.randrange(680, 840)
        t.d.ellipse([x - 24, y - 8, x + 24, y + 8], fill=(200, 200, 190))


def m_feu_brousse(t, rep):
    ciel(t, 'jour' if rep else 'fumee', 520)
    collines(t, 520, (96, 150, 92) if rep else (90, 80, 60))
    t.d.rectangle([0, 520, L, H], fill=HERBE if rep else HERBE_SECHE)
    if rep:
        for x in (240, 620, 1000):
            arbre(t, x, 700, 0.8)
        return
    for x in (240, 620, 1000):
        flammes(t, x, 720, 260, 260)
    fumee(t, 640, 380, 8, (70, 70, 70), 1.2)


def m_autre_environnement(t, rep):
    decor_nature(t)
    arbre(t, 300, 720)
    if not rep:
        question(t, 1000, 760)


def decor_sante(t, ferme=False, sale=False, propre=True):
    ciel(t)
    maisons(t, 'beton', de=-20, a=300)
    batiment(t, 340, SOL, 600, 300, (246, 240, 236) if propre else (210, 200, 190), croix=True, fissures=sale)
    porte = (580, SOL - 150, 700, SOL)
    t.d.rectangle(porte, fill=(110, 116, 122) if ferme else (90, 130, 160))
    if ferme:
        for y in range(porte[1] + 10, SOL, 16):
            t.d.line([(porte[0], y), (porte[2], y)], fill=(80, 86, 92), width=4)
        t.d.rounded_rectangle([628, SOL - 80, 652, SOL - 50], radius=4, fill=SIGNAL)
    trottoir(t, SOL, ROUTE_HAUT)
    route(t)
    trottoir(t, ROUTE_BAS, 860)
    sol(t, 860, (176, 150, 112))


def m_centre_ferme(t, rep):
    decor_sante(t, ferme=not rep)
    if rep:
        coche(t, 1080, 220)


def m_centre_insalubre(t, rep):
    decor_sante(t, sale=not rep, propre=rep)
    if not rep:
        sacs(t, 360, ROUTE_HAUT + 10, 8, 500)
        mouches(t, 640, SOL - 60, 16, 220)


def m_rupture(t, rep):
    t.d.rectangle([0, 0, L, H], fill=(236, 240, 236))
    t.d.rectangle([0, 820, L, H], fill=(200, 196, 186))
    for y in (220, 420, 620):
        t.d.rectangle([140, y, 1140, y + 20], fill=(160, 120, 80))
        if rep:
            for x in range(160, 1120, 70):
                t.d.rounded_rectangle([x, y - 110, x + 56, y], radius=6, fill=t.h.choice([(250, 250, 250), (120, 180, 230), (240, 160, 160), (150, 210, 150)]))
                t.d.rectangle([x + 10, y - 70, x + 46, y - 50], fill=(214, 51, 132))
    t.d.rectangle([120, 120, 140, 820], fill=(150, 110, 70))
    t.d.rectangle([1140, 120, 1160, 820], fill=(150, 110, 70))
    t.d.rectangle([520, 40, 760, 110], fill=(214, 51, 132))
    texte(t, 640, 75, '+', 70, BLANC)


def m_vente_rue(t, rep):
    decor_rue(t)
    if rep:
        return
    t.d.rectangle([460, 680, 820, 700], fill=(150, 104, 64))
    for px in (470, 800):
        t.d.rectangle([px, 700, px + 12, 790], fill=(120, 84, 50))
    for i in range(10):
        x = 474 + i * 34
        t.d.rounded_rectangle([x, 640, x + 30, 680], radius=4, fill=t.h.choice([(250, 250, 250), (120, 180, 230), (240, 160, 160), (240, 220, 120)]))
    t.d.pieslice([420, 380, 860, 640], 180, 360, fill=(240, 180, 40))


def m_contagion(t, rep):
    decor_sante(t)
    if rep:
        coche(t, 1080, 220)
        return
    panneau(t, 1060, SOL + 30, 'triangle', symbole='!')
    for x in (140, 260):
        t.d.rounded_rectangle([x, SOL - 160, x + 80, SOL], radius=30, fill=(200, 200, 196))


def m_chiens(t, rep):
    decor_rue(t)
    if rep:
        return
    for x, couleur in ((240, (170, 130, 90)), (560, (90, 70, 50)), (880, (210, 180, 140))):
        animal(t, x, 760 + t.h.randrange(-30, 30), 'chien', couleur)


def m_abattage(t, rep):
    decor_quartier(t)
    if rep:
        return
    for x in (360, 620):
        animal(t, x, 760, 'chevre', (230, 226, 214))
    t.d.line([(300, 700), (900, 700)], fill=TRONC, width=6)
    flaque(t, 860, 790, 120, 20, (120, 40, 40))
    mouches(t, 800, 640, 16, 160)


def m_aliments(t, rep):
    ciel(t)
    maisons(t, 'tole')
    sol(t, SOL, TERRE)
    etal(t, 520, 760, (40, 120, 200), sale=not rep)
    if rep:
        t.d.rectangle([520, 650, 720, 670], fill=(230, 240, 250, 200))


def m_autre_sante(t, rep):
    decor_sante(t)
    if not rep:
        question(t, 1100, SOL + 30)


def m_insecurite(t, rep):
    decor_rue(t, 'nuit')
    lampadaire(t, 300, allume=rep, nuit=True, casse=not rep)
    lampadaire(t, 900, allume=rep, nuit=True)
    if not rep:
        t.d.rectangle([0, 0, L, H], fill=(0, 0, 0, 60))


def m_barrage(t, rep):
    decor_rue(t)
    if rep:
        return
    for x in (300, 940):
        t.d.rounded_rectangle([x - 40, 620, x + 40, 760], radius=12, fill=(40, 90, 150))
    t.d.line([(260, 620), (1000, 600)], fill=(150, 104, 64), width=18)
    for x in (480, 720):
        cone(t, x, 780)


def m_carburant(t, rep):
    decor_rue(t)
    if rep:
        return
    t.d.rectangle([420, 640, 860, 660], fill=(150, 104, 64))
    for px in (430, 840):
        t.d.rectangle([px, 660, px + 12, 760], fill=(120, 84, 50))
    for i in range(9):
        x = 436 + i * 46
        t.d.rounded_rectangle([x, 520, x + 36, 640], radius=8, fill=(255, 200, 40, 200))
        t.d.rectangle([x + 12, 504, x + 24, 520], fill=(90, 90, 90))
    t.d.ellipse([500, 760, 900, 800], fill=(40, 40, 40, 140))


def m_bruit(t, rep):
    decor_rue(t, 'nuit', fenetres='allumees')
    for x in (520, 760):
        t.d.rounded_rectangle([x, 560, x + 120, 760], radius=10, fill=(30, 30, 34))
        t.d.ellipse([x + 20, 590, x + 100, 670], fill=(70, 70, 74))
        t.d.ellipse([x + 36, 690, x + 84, 738], fill=(70, 70, 74))
        if not rep:
            ondes_sonores(t, x + 60, 630)
    if rep:
        t.d.rectangle([500, 540, 900, 780], fill=(5, 15, 30, 120))


def m_animaux(t, rep):
    decor_rue(t)
    if rep:
        return
    animal(t, 240, 760, 'vache', (150, 100, 60))
    animal(t, 620, 720, 'vache', (220, 210, 196))
    animal(t, 960, 780, 'chevre', (80, 70, 60))


def m_squat(t, rep):
    decor_rue(t)
    batiment(t, 340, SOL, 600, 340, (220, 214, 200) if rep else (160, 156, 146), fissures=not rep, vitres_cassees=not rep)
    if not rep:
        for x in (420, 600, 780):
            t.d.line([(x, SOL - 60), (x + 60, SOL - 20)], fill=(200, 60, 60), width=6)
        sacs(t, 360, ROUTE_HAUT + 10, 6, 400)


def m_conduite_dangereuse(t, rep):
    decor_rue(t)
    x, base = (620, 740) if rep else (420, ROUTE_HAUT - 2)
    t.d.ellipse([x - 40, base - 70, x + 30, base], fill=(30, 30, 30))
    t.d.ellipse([x + 130, base - 70, x + 200, base], fill=(30, 30, 30))
    t.d.polygon([(x, base - 60), (x + 160, base - 60), (x + 130, base - 110), (x + 40, base - 110)], fill=(200, 40, 40))
    t.d.line([(x + 150, base - 110), (x + 170, base - 150)], fill=(60, 60, 60), width=8)
    if not rep:
        for i in range(4):
            t.d.line([(x - 200, base - 90 + i * 20), (x - 80, base - 90 + i * 20)], fill=(255, 255, 255, 200), width=6)
        panneau(t, 1000, SOL + 30, 'rond', symbole='!')


def m_autre_securite(t, rep):
    decor_rue(t)
    if not rep:
        question(t)


# ==========================================
# QUEL MOTIF POUR QUEL TYPE (par nom, identique sur chaque base)
# ==========================================

MOTIFS = {
    # Routes et voirie
    "Nid-de-poule ou chaussée dégradée": m_nid_de_poule,
    "Route en terre impraticable (boue, ravines)": m_route_terre,
    "Affaissement ou effondrement de chaussée": m_affaissement,
    "Pont ou passerelle endommagé": m_pont,
    "Trottoir dégradé ou absent": m_trottoir,
    "Feux tricolores en panne": m_feux,
    "Panneau de signalisation absent ou abîmé": m_panneau,
    "Passage piéton effacé": m_passage_pieton,
    "Ralentisseur dangereux ou non signalé": m_ralentisseur,
    "Carrefour ou tronçon accidentogène": m_carrefour,
    "Chantier routier abandonné": m_chantier_abandonne,
    "Véhicule ou épave abandonné sur la voie": m_epave,
    # Eau potable
    "Coupure d'eau prolongée (réseau SEG)": m_coupure_eau,
    "Pression faible ou eau seulement la nuit": m_pression,
    "Fuite sur une conduite": m_fuite,
    "Conduite éclatée (rue inondée d'eau propre)": m_conduite_eclatee,
    "Eau trouble, colorée ou malodorante": m_eau_trouble,
    "Borne-fontaine en panne": m_borne,
    "Forage ou puits public en panne": m_forage,
    "Branchement clandestin": m_branchement,
    "Compteur endommagé ou volé": m_compteur,
    # Électricité et éclairage public
    "Coupure de courant prolongée dans le quartier": m_coupure_courant,
    "Baisse de tension (courant faible)": m_baisse_tension,
    "Fils électriques tombés ou à nu": m_fils_tombes,
    "Câbles trop bas au-dessus de la rue": m_cables_bas,
    "Poteau penché, cassé ou pourri": m_poteau_penche,
    "Transformateur en panne ou en feu": m_transformateur,
    "Coffret électrique ouvert": m_coffret,
    "Branchements anarchiques (« toile d'araignée »)": m_toile_araignee,
    "Lampadaire éteint": m_lampadaire_eteint,
    "Lampadaire allumé en journée": m_lampadaire_jour,
    "Lampadaire endommagé ou volé": m_lampadaire_casse,
    "Rue sans éclairage public": m_rue_sombre,
    # Assainissement et drainage
    "Caniveau bouché": m_caniveau_bouche,
    "Caniveau sans dalle (trou ouvert)": m_caniveau_ouvert,
    "Caniveau cassé ou effondré": m_caniveau_casse,
    "Canal de drainage obstrué": m_canal_obstrue,
    "Égout ou regard qui déborde": m_egout_deborde,
    "Plaque d'égout manquante": m_plaque_manquante,
    "Eaux usées qui coulent dans la rue": m_eaux_usees,
    "Fosse septique pleine ou qui déborde": m_fosse,
    "Vidange de fosse déversée dans la nature": m_vidange,
    "Eau stagnante (gîte à moustiques)": m_eau_stagnante,
    "Rue qui reste inondée après la pluie": m_rue_inondee,
    # Déchets et salubrité
    "Dépôt sauvage d'ordures": m_depot_sauvage,
    "Ordures non ramassées (passage manqué)": m_ordures,
    "Point de collecte plein ou débordant": m_bac_plein,
    "Pas de point de collecte dans le quartier": m_pas_de_collecte,
    "Brûlage d'ordures": m_brulage,
    "Décharge qui déborde sur la voie": m_decharge,
    "Déchets sur une plage ou une berge": m_plage,
    "Déchets médicaux abandonnés": m_dechets_medicaux,
    "Gravats et déchets de chantier": m_gravats,
    "Carcasse d'animal": m_carcasse,
    "Marché insalubre": m_marche,
    "Toilettes publiques insalubres ou fermées": m_toilettes,
    # Urbanisme et domaine public
    "Construction sans autorisation": m_construction_illicite,
    "Construction sur la voie publique ou un caniveau": m_construction_voie,
    "Construction en zone à risque (bord de mer, ravin, sous ligne électrique)": m_zone_risque,
    "Bâtiment menaçant ruine": m_ruine,
    "Occupation anarchique du trottoir (étals, kiosques)": m_trottoir_occupe,
    "Garage ou atelier sur la voie publique": m_garage,
    "Parking ou gare routière sauvage": m_parking,
    "Terrain ou espace public accaparé": m_terrain_accapare,
    "Espace vert ou place publique dégradé": m_espace_vert,
    "Équipement public dégradé (école, marché, stade)": m_equipement,
    "Panneau publicitaire dangereux": m_publicite,
    "Chantier privé non sécurisé": m_chantier_prive,
    # Environnement et risques naturels
    "Inondation de quartier (habitations touchées)": m_inondation,
    "Éboulement ou glissement de terrain": m_eboulement,
    "Ravinement ou érosion du sol": m_ravinement,
    "Érosion côtière": m_erosion_cotiere,
    "Arbre tombé ou menaçant de tomber": m_arbre_tombe,
    "Coupe abusive d'arbres": m_coupe_arbres,
    "Extraction illégale de sable": m_sable,
    "Fumées d'usine ou d'atelier": m_fumees,
    "Rejet d'huiles de vidange ou de carburant": m_huiles,
    "Pollution de la mer ou d'un cours d'eau": m_pollution_eau,
    "Feu de brousse": m_feu_brousse,
    # Santé publique
    "Centre de santé fermé ou sans personnel": m_centre_ferme,
    "Structure de santé insalubre ou sans équipement": m_centre_insalubre,
    "Rupture de médicaments essentiels": m_rupture,
    "Vente de médicaments dans la rue": m_vente_rue,
    "Cas suspects de maladie contagieuse": m_contagion,
    "Chiens errants ou morsures (risque de rage)": m_chiens,
    "Abattage clandestin d'animaux": m_abattage,
    "Vente d'aliments avariés": m_aliments,
    # Sécurité et tranquillité publique
    "Zone d'insécurité (agressions fréquentes)": m_insecurite,
    "Barrage ou racket illégal": m_barrage,
    "Vente de carburant au bord de la route": m_carburant,
    "Nuisances sonores (bars, ateliers, haut-parleurs)": m_bruit,
    "Divagation d'animaux sur la voie": m_animaux,
    "Bâtiment abandonné squatté": m_squat,
    "Conduite dangereuse (trottoir, contresens, vitesse…)": m_conduite_dangereuse,
}

# Type absent de la liste (« Autre », ou un type créé par l'administrateur) :
# le décor de son service, avec un panneau « ? »
AUTRES = {
    'route': m_autre_route, 'gouttes': m_autre_eau, 'eclair': m_autre_elec, 'vagues': m_autre_assainissement,
    'poubelle': m_autre_dechets, 'batiment': m_autre_urbanisme, 'feuille': m_autre_environnement,
    'sante': m_autre_sante, 'bouclier': m_autre_securite,
}


def dessiner(nom_type, icone_service, repare, graine=0):
    """Octets JPEG (640 × 480) de l'illustration d'un type, avant ou après réparation."""
    motif = MOTIFS.get(nom_type) or AUTRES.get(icone_service, m_autre_route)
    toile = Toile(f'{nom_type}|{graine}')
    motif(toile, repare)
    image = toile.img.resize((L // 2, H // 2), Image.LANCZOS)
    mention(image)
    tampon = BytesIO()
    image.save(tampon, 'JPEG', quality=82, optimize=True)
    return tampon.getvalue()


def mention(image):
    """« Illustration » en bas à droite : ce n'est pas une vraie photo."""
    d = ImageDraw.Draw(image, 'RGBA')
    police = ImageFont.load_default(size=15)
    texte_mention = 'Illustration'
    gauche, haut, droite, bas = d.textbbox((0, 0), texte_mention, font=police)
    largeur, hauteur = droite - gauche, bas - haut
    x, y = image.width - largeur - 22, image.height - hauteur - 18
    d.rounded_rectangle([x - 9, y - 6, x + largeur + 9, y + hauteur + 8], radius=8, fill=(15, 42, 61, 170))
    d.text((x - gauche, y - haut), texte_mention, fill=(255, 255, 255), font=police)


class Illustrations:
    """Cache des illustrations d'une génération : une paire par type de problème."""

    def __init__(self):
        self._cache = {}

    def image(self, sous_categorie, categorie, repare):
        cle = (sous_categorie.pk, repare)
        if cle not in self._cache:
            self._cache[cle] = dessiner(sous_categorie.nom, categorie.icone, repare, sous_categorie.pk)
        return self._cache[cle]
