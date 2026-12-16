"""Images dessinées par le programme : formes arrondies, icônes, logo et cartes bancaires.

Tkinter ne lisse pas ses formes. On calcule donc chaque pixel d'après sa distance au tracé.
"""

import base64
import math
import struct
import tkinter as tk
import zlib
from collections.abc import Callable, Sequence
from weakref import WeakKeyDictionary

Couleur = tuple[float, float, float]
Segment = tuple[float, float, float, float]
Cercle = tuple[float, float, float]
Anneau = tuple[float, str]

# Le K de KampusBank, dans un carré de côté 1.
LETTRE_K: tuple[Segment, ...] = (
    (0.36, 0.26, 0.36, 0.74), (0.64, 0.26, 0.38, 0.52), (0.46, 0.46, 0.66, 0.74),
)

# Icônes tracées dans un carré de côté 24 : 4 nombres pour un segment, 3 pour un cercle.
ICONES: dict[str, tuple[Segment | Cercle, ...]] = {
    "accueil": ((4, 11, 12, 4), (12, 4, 20, 11), (6, 10, 6, 20), (18, 10, 18, 20),
                (6, 20, 18, 20)),
    "carte": ((3.5, 6, 20.5, 6), (20.5, 6, 20.5, 18), (20.5, 18, 3.5, 18), (3.5, 18, 3.5, 6),
              (3.5, 10.2, 20.5, 10.2), (7, 14.5, 11, 14.5)),
    "echange": ((5, 8, 19, 8), (15.5, 4.5, 19, 8), (15.5, 11.5, 19, 8), (19, 16, 5, 16),
                (8.5, 12.5, 5, 16), (8.5, 19.5, 5, 16)),
    "horloge": ((12, 12, 8.5), (12, 7, 12, 12), (12, 12, 15.5, 14)),
    "personne": ((12, 8, 3.7), (4.5, 20, 5.5, 16.5), (5.5, 16.5, 9, 14.8), (9, 14.8, 15, 14.8),
                 (15, 14.8, 18.5, 16.5), (18.5, 16.5, 19.5, 20)),
    "clients": ((9, 8.5, 3.3), (3, 19.5, 4, 16.2), (4, 16.2, 7, 14.8), (7, 14.8, 11, 14.8),
                (11, 14.8, 14, 16.2), (14, 16.2, 15, 19.5), (16, 5.6, 18.3, 7),
                (18.3, 7, 18.3, 10), (18.3, 10, 16, 11.4), (17, 14.8, 20, 16.2),
                (20, 16.2, 21, 19.5)),
    "barres": ((5, 20, 5, 13), (12, 20, 12, 5), (19, 20, 19, 10)),
    "sortie": ((10, 4, 5, 4), (5, 4, 5, 20), (5, 20, 10, 20), (10, 12, 20, 12),
               (16, 8, 20, 12), (16, 16, 20, 12)),
    "depot": ((12, 4, 12, 16), (7, 11.5, 12, 16.5), (17, 11.5, 12, 16.5), (5, 20.5, 19, 20.5)),
    "retrait": ((12, 16.5, 12, 4.5), (7, 9.5, 12, 4.5), (17, 9.5, 12, 4.5),
                (5, 20.5, 19, 20.5)),
    "emis": ((6, 18, 18, 6), (9, 6, 18, 6), (18, 6, 18, 15)),
    "recu": ((18, 6, 6, 18), (6, 9, 6, 18), (6, 18, 15, 18)),
    "annuler": ((4, 9, 15, 9), (8, 5, 4, 9), (8, 13, 4, 9), (15, 9, 19, 11), (19, 11, 19.8, 14),
                (19.8, 14, 19, 17), (19, 17, 15, 19), (15, 19, 9, 19)),
    "document": ((6, 3.5, 14, 3.5), (14, 3.5, 18.5, 8), (18.5, 8, 18.5, 20.5),
                 (18.5, 20.5, 6, 20.5), (6, 20.5, 6, 3.5), (9.5, 12, 15, 12),
                 (9.5, 16, 15, 16)),
    "plus": ((12, 5, 12, 19), (5, 12, 19, 12)),
    "copier": ((9, 9, 20, 9), (20, 9, 20, 20), (20, 20, 9, 20), (9, 20, 9, 9), (15, 5, 5, 5),
               (5, 5, 5, 15)),
    "fermer": ((6, 6, 18, 18), (18, 6, 6, 18)),
    "valide": ((12, 12, 8.5), (8, 12.3, 11, 15.2), (11, 15.2, 16.2, 9.4)),
    "alerte": ((12, 12, 8.5), (12, 7.5, 12, 13), (12, 16.4, 12, 16.5)),
    "cadenas": ((6, 11, 18, 11), (18, 11, 18, 20), (18, 20, 6, 20), (6, 20, 6, 11),
                (8.5, 11, 8.5, 7.5), (8.5, 7.5, 10, 5), (10, 5, 14, 5), (14, 5, 15.5, 7.5),
                (15.5, 7.5, 15.5, 11)),
    "oeil": ((2.5, 12, 7, 7.2), (7, 7.2, 12, 5.8), (12, 5.8, 17, 7.2), (17, 7.2, 21.5, 12),
             (21.5, 12, 17, 16.8), (17, 16.8, 12, 18.2), (12, 18.2, 7, 16.8),
             (7, 16.8, 2.5, 12), (12, 12, 2.8)),
    "recherche": ((10.5, 10.5, 6), (15, 15, 20, 20)),
    "crayon": ((5, 19, 6, 15), (6, 15, 16, 5), (16, 5, 19, 8), (19, 8, 9, 18), (9, 18, 5, 19)),
    "poubelle": ((5, 7, 19, 7), (9, 7, 9.5, 4.5), (9.5, 4.5, 14.5, 4.5), (14.5, 4.5, 15, 7),
                 (7, 7, 8, 20), (8, 20, 16, 20), (16, 20, 17, 7)),
}
EPAISSEUR_ICONE = 1.7

_images: WeakKeyDictionary[tk.Misc, dict[tuple[object, ...], tk.PhotoImage]] = (
    WeakKeyDictionary()
)


def _memoriser(
    widget: tk.Misc, cle: tuple[object, ...], creer: Callable[[], tk.PhotoImage]
) -> tk.PhotoImage:
    """Garde chaque image dessinée : Tkinter efface celles que plus rien ne référence."""
    images = _images.setdefault(widget.nametowidget("."), {})
    if cle not in images:
        images[cle] = creer()
    return images[cle]


def _rvb(couleur: str) -> Couleur:
    rouge, vert, bleu = (int(couleur[i : i + 2], 16) for i in (1, 3, 5))
    return rouge, vert, bleu


def _melange(a: Couleur, b: Couleur, part: float) -> Couleur:
    """Mélange deux couleurs ; part = 1 donne la seconde."""
    return (
        a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part, a[2] + (b[2] - a[2]) * part
    )


def nuance(couleur: str, vers: str, part: float) -> str:
    """Couleur intermédiaire, au format #rrvvbb."""
    return "#{:02x}{:02x}{:02x}".format(*map(round, _melange(_rvb(couleur), _rvb(vers), part)))


def _couverture(distance: float) -> float:
    """Part d'un pixel couverte par une forme, pour lisser les bords."""
    return min(1.0, max(0.0, 0.5 - distance))


def _pixel(couleur: Couleur, opacite: float = 1.0) -> bytes:
    return bytes((round(couleur[0]), round(couleur[1]), round(couleur[2]), round(opacite * 255)))


def _image(widget: tk.Misc, lignes: Sequence[bytes]) -> tk.PhotoImage:
    """Crée une image PNG à partir de lignes de pixels (rouge, vert, bleu, opacité)."""
    def bloc(nom: bytes, contenu: bytes) -> bytes:
        controle = struct.pack(">I", zlib.crc32(nom + contenu))
        return struct.pack(">I", len(contenu)) + nom + contenu + controle

    taille = struct.pack(">IIBBBBB", len(lignes[0]) // 4, len(lignes), 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + bloc(b"IHDR", taille)
        + bloc(b"IDAT", zlib.compress(b"".join(b"\0" + ligne for ligne in lignes), 1))
        + bloc(b"IEND", b"")
    )
    return tk.PhotoImage(master=widget.nametowidget("."), data=base64.b64encode(png))


def _distance_coin(x: float, y: float, rayon: float) -> float:
    """Distance au bord, pour un point proche du coin supérieur gauche (négative dedans)."""
    if x < rayon and y < rayon:
        return math.hypot(rayon - x, rayon - y) - rayon
    return -min(x, y)


def _distance_segment(x: float, y: float, s: Segment) -> float:
    ax, ay, bx, by = s
    dx, dy = bx - ax, by - ay
    t = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


def _distance_trace(x: float, y: float, forme: Segment | Cercle) -> float:
    if len(forme) == 3:
        return abs(math.hypot(x - forme[0], y - forme[1]) - forme[2])
    return _distance_segment(x, y, forme)


def rectangle(
    widget: tk.Misc,
    largeur: int,
    hauteur: int,
    rayon: int,
    fond: str,
    anneaux: Sequence[Anneau] = (),
    derriere: str = "",
) -> tk.PhotoImage:
    """Rectangle arrondi. `anneaux` décrit ses bordures, de l'extérieur vers l'intérieur.

    Avec `derriere`, les coins sont opaques, ce que ttk affiche bien plus vite.
    """
    bord = max(rayon, math.ceil(sum(e for e, _ in anneaux)) + 1)

    def pixel(x: int, y: int) -> bytes:
        distance = _distance_coin(x + 0.5, y + 0.5, rayon)
        couleur, profondeur = _rvb(fond), sum(e for e, _ in anneaux)
        for epaisseur, teinte in reversed(anneaux):
            couleur = _melange(_rvb(teinte), couleur, _couverture(distance + profondeur))
            profondeur -= epaisseur
        if derriere:
            return _pixel(_melange(_rvb(derriere), couleur, _couverture(distance)))
        return _pixel(couleur, _couverture(distance))

    def creer() -> tk.PhotoImage:
        def ligne(y: int) -> bytes:
            gauche = [pixel(x, y) for x in range(bord)]
            milieu = pixel(bord, y) * (largeur - 2 * bord)
            return b"".join(gauche) + milieu + b"".join(reversed(gauche))

        haut = [ligne(y) for y in range(bord)]
        return _image(widget, haut + [ligne(bord)] * (hauteur - 2 * bord) + haut[::-1])

    cle = ("rectangle", largeur, hauteur, rayon, fond, tuple(anneaux), derriere)
    return _memoriser(widget, cle, creer)


def icone(widget: tk.Misc, nom: str, taille: int, couleur: str) -> tk.PhotoImage:
    """Icône au trait, sur fond transparent."""
    def creer() -> tk.PhotoImage:
        pas, rvb = 24 / taille, _rvb(couleur)

        def pixel(x: int, y: int) -> bytes:
            a, b = (x + 0.5) * pas, (y + 0.5) * pas
            distance = min(_distance_trace(a, b, f) for f in ICONES[nom])
            return _pixel(rvb, _couverture((distance - EPAISSEUR_ICONE / 2) / pas))

        return _image(widget, [
            b"".join(pixel(x, y) for x in range(taille)) for y in range(taille)
        ])

    return _memoriser(widget, ("icone", nom, taille, couleur), creer)


def logo(widget: tk.Misc, taille: int, fond: str, trait: str) -> tk.PhotoImage:
    """Logo de KampusBank : un K dans un carré arrondi."""
    def creer() -> tk.PhotoImage:
        rayon = taille * 0.26

        def pixel(x: float, y: float) -> bytes:
            lettre = min(_distance_segment(x / taille, y / taille, s) for s in LETTRE_K)
            couleur = _melange(_rvb(fond), _rvb(trait), _couverture((lettre - 0.05) * taille))
            bord = _distance_coin(min(x, taille - x), min(y, taille - y), rayon)
            return _pixel(couleur, _couverture(bord))

        return _image(widget, [
            b"".join(pixel(x + 0.5, y + 0.5) for x in range(taille)) for y in range(taille)
        ])

    return _memoriser(widget, ("logo", taille, fond, trait), creer)


def fond_carte(
    widget: tk.Misc, largeur: int, hauteur: int, rayon: int, couleur: str
) -> tk.PhotoImage:
    """Fond d'une carte bancaire : un grand K ton sur ton, coupé par les bords."""
    def creer() -> tk.PhotoImage:
        cote = hauteur * 2.5
        gauche, haut = largeur * 0.64 - 0.36 * cote, (hauteur - cote) / 2
        lettre = [
            (gauche + a * cote, haut + b * cote, gauche + c * cote, haut + d * cote)
            for a, b, c, d in LETTRE_K
        ]
        epaisseur = 0.05 * cote
        fond, clair = _rvb(couleur), _melange(_rvb(couleur), (255, 255, 255), 0.09)
        opacites = [
            [round(255 * _couverture(_distance_coin(x + 0.5, y + 0.5, rayon)))
             for x in range(rayon)]
            for y in range(rayon)
        ]

        def ligne(y: int) -> bytes:
            pixels, x = bytearray(), 0
            while x < largeur:
                distance = min(_distance_segment(x + 0.5, y + 0.5, s) for s in lettre)
                distance -= epaisseur
                # À n pixels du tracé, les n suivants ont forcément la même couleur.
                saut = min(max(1, int(abs(distance) - 0.5)), largeur - x)
                pixels += _pixel(_melange(fond, clair, _couverture(distance))) * saut
                x += saut
            bord = min(y, hauteur - 1 - y)
            if bord < rayon:
                for x, opacite in enumerate(opacites[bord]):
                    pixels[4 * x + 3] = pixels[4 * (largeur - 1 - x) + 3] = opacite
            return bytes(pixels)

        return _image(widget, [ligne(y) for y in range(hauteur)])

    return _memoriser(widget, ("carte", largeur, hauteur, rayon, couleur), creer)
