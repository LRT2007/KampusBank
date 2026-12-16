"""Tableau dessiné : lignes à deux niveaux, icônes, pastilles de statut et montants colorés."""

import tkinter as tk
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from tkinter import font as tkfont
from tkinter import ttk

from kampusbank.ihm.vues.dessin import icone, nuance, rectangle
from kampusbank.ihm.vues.style import (
    BLANC,
    BLEU,
    BLEU_PALE,
    BORDURE,
    CORPS,
    CORPS_FORT,
    GRIS,
    PETIT,
    PETIT_FORT,
    SURVOL,
    TEXTE,
    px,
)

HAUTEUR_LIGNE = 54
HAUTEUR_ENTETE = 32
MARGE = 12
TAILLE_SYMBOLE = 34
PLACE_DEFILEMENT = 14


@dataclass(frozen=True)
class Cellule:
    """Contenu d'une case : un texte, un détail dessous et un symbole facultatif devant."""

    texte: str
    detail: str = ""
    couleur: str = TEXTE
    gras: bool = False
    symbole: str = ""  # nom d'icône, ou initiales en majuscules
    teinte: str = BLEU
    pastille: str = ""  # couleur de fond, pour un statut


@dataclass(frozen=True)
class Colonne:
    """Colonne du tableau ; la place restante est répartie selon `poids`."""

    titre: str
    largeur: int
    poids: int = 0
    a_droite: bool = False


Ligne = tuple[int, tuple[Cellule, ...]]


class Tableau(ttk.Frame):
    """Liste de lignes, sélectionnables à la souris ou au clavier si `au_choix` est fourni.

    Seules les lignes visibles sont dessinées : un long historique reste fluide.
    """

    def __init__(
        self,
        parent: tk.Misc,
        colonnes: Sequence[Colonne],
        vide: str,
        au_choix: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent, style="Blanc.TFrame")
        self._colonnes = colonnes
        self._vide = vide
        self._au_choix = au_choix
        self._lignes: list[Ligne] = []
        self._choisie: int | None = None
        self._survolee = -1
        self._decalage = 0
        self._au_clavier = False
        self._polices = {
            police: tkfont.Font(self, font=police)
            for police in (CORPS, CORPS_FORT, PETIT, PETIT_FORT)
        }
        self._entete = tk.Canvas(
            self, height=px(self, HAUTEUR_ENTETE), background=BLANC, highlightthickness=0
        )
        self._toile = tk.Canvas(
            self, width=1, height=1, background=BLANC, highlightthickness=0, takefocus=True
        )
        self._barre = ttk.Scrollbar(self, orient="vertical", command=self._defiler)
        self.columnconfigure(0, weight=1)
        # Place réservée : la barre qui apparaît ne déplace pas les colonnes.
        self.columnconfigure(1, minsize=px(self, PLACE_DEFILEMENT))
        self.rowconfigure(1, weight=1)
        self._entete.grid(row=0, column=0, sticky="ew")
        self._toile.grid(row=1, column=0, sticky="nsew")
        self._barre.grid(row=1, column=1, sticky="ns", padx=(4, 0))
        self._relier()

    def _relier(self) -> None:
        toile = self._toile
        toile.bind("<Configure>", lambda _e: self._dessiner())
        toile.bind("<Button-1>", self._cliquer)
        toile.bind("<Motion>", lambda e: self._survoler(self._rang(e.y)))
        toile.bind("<Leave>", lambda _e: self._survoler(-1))
        toile.bind("<MouseWheel>", lambda e: self._deplacer(-e.delta / 120 * HAUTEUR_LIGNE))
        toile.bind("<Button-4>", lambda _e: self._deplacer(-HAUTEUR_LIGNE))
        toile.bind("<Button-5>", lambda _e: self._deplacer(HAUTEUR_LIGNE))
        toile.bind("<FocusIn>", lambda _e: self._activer(True))
        toile.bind("<FocusOut>", lambda _e: self._activer(False))
        toile.bind("<Up>", lambda _e: self._avancer(-1))
        toile.bind("<Down>", lambda _e: self._avancer(1))
        toile.bind("<Prior>", lambda _e: self._avancer(-5))
        toile.bind("<Next>", lambda _e: self._avancer(5))

    # --- contenu ---

    def remplir(self, lignes: list[Ligne]) -> None:
        """Remplace les lignes ; garde la sélection, ou choisit la première ligne."""
        self._lignes = lignes
        self._survolee = -1
        identifiants = [identifiant for identifiant, _ in lignes]
        if self._choisie not in identifiants:
            self._decalage = 0
            self._choisie = identifiants[0] if identifiants and self._au_choix else None
        self._dessiner()
        self._prevenir()

    def identifiants(self) -> list[int]:
        """Identifiants des lignes affichées."""
        return [identifiant for identifiant, _ in self._lignes]

    def selection(self) -> int | None:
        """Identifiant de la ligne sélectionnée."""
        return self._choisie

    def selectionner(self, identifiant: int) -> None:
        """Sélectionne une ligne et la rend visible."""
        rang = next(i for i, (cle, _) in enumerate(self._lignes) if cle == identifiant)
        self._choisie = identifiant
        haut = rang * self._pas()
        visible = self._toile.winfo_height()
        self._decalage = min(max(self._decalage, haut + self._pas() - visible), haut)
        self._dessiner()
        self._prevenir()

    def _prevenir(self) -> None:
        if self._au_choix is not None:
            self._au_choix()

    # --- souris et clavier ---

    def _activer(self, actif: bool) -> None:
        self._au_clavier = actif
        self._dessiner()

    def _pas(self) -> int:
        return px(self, HAUTEUR_LIGNE)

    def _rang(self, y: int) -> int:
        rang = (y + self._decalage) // self._pas()
        return rang if 0 <= rang < len(self._lignes) else -1

    def _cliquer(self, evenement: "tk.Event[tk.Canvas]") -> None:
        self._toile.focus_set()
        rang = self._rang(evenement.y)
        if rang >= 0 and self._au_choix is not None:
            self.selectionner(self._lignes[rang][0])

    def _avancer(self, pas: int) -> None:
        if self._au_choix is None or not self._lignes:
            self._deplacer(pas * HAUTEUR_LIGNE)
            return
        rangs = [i for i, (cle, _) in enumerate(self._lignes) if cle == self._choisie]
        rang = min(max((rangs[0] if rangs else -1) + pas, 0), len(self._lignes) - 1)
        self.selectionner(self._lignes[rang][0])

    def _survoler(self, rang: int) -> None:
        if rang != self._survolee and self._au_choix is not None:
            self._survolee = rang
            self._toile.configure(cursor="hand2" if rang >= 0 else "")
            self._dessiner()

    def _deplacer(self, distance: float) -> None:
        self._decalage += px(self, distance)
        self._dessiner()

    def _defiler(self, action: str, valeur: str, unite: str = "") -> None:
        """Appelée par la barre de défilement."""
        if action == "moveto":
            self._decalage = round(float(valeur) * len(self._lignes) * self._pas())
            self._dessiner()
        else:
            self._deplacer(int(valeur) * HAUTEUR_LIGNE * (4 if unite == "pages" else 1))

    # --- dessin ---

    def _positions(self, largeur: int) -> list[tuple[int, int]]:
        """Début et largeur de chaque colonne."""
        voulues = [px(self, c.largeur) for c in self._colonnes]
        reste = largeur - sum(voulues)
        poids = sum(c.poids for c in self._colonnes)
        positions, x = [], 0
        for colonne, voulue in zip(self._colonnes, voulues, strict=True):
            taille = voulue + reste * colonne.poids // poids
            positions.append((x, taille))
            x += taille
        return positions

    def _dessiner(self) -> None:
        toile, pas = self._toile, self._pas()
        largeur, hauteur = toile.winfo_width(), toile.winfo_height()
        if largeur <= 1:
            return
        total = len(self._lignes) * pas
        self._decalage = max(0, min(self._decalage, total - hauteur))
        toile.delete("all")
        positions = self._positions(largeur)
        self._dessiner_entete(positions, largeur)
        if not self._lignes:
            toile.create_text(
                largeur // 2, hauteur // 2, text=self._vide, fill=GRIS, font=CORPS,
                width=largeur - 4 * px(self, MARGE), justify="center",
            )
        debut = self._decalage // pas
        for rang in range(debut, min(len(self._lignes), debut + hauteur // pas + 2)):
            self._dessiner_ligne(rang, rang * pas - self._decalage, positions, largeur)
        if total > hauteur:
            self._barre.set(self._decalage / total, (self._decalage + hauteur) / total)
            self._barre.grid()
        else:
            self._barre.grid_remove()

    def _dessiner_entete(self, positions: list[tuple[int, int]], largeur: int) -> None:
        self._entete.delete("all")
        bas, marge = px(self, HAUTEUR_ENTETE), px(self, MARGE)
        for colonne, (x, taille) in zip(self._colonnes, positions, strict=True):
            self._entete.create_text(
                x + (taille - marge if colonne.a_droite else marge), bas // 2 - 2,
                text=colonne.titre, fill=GRIS, font=PETIT_FORT,
                anchor="e" if colonne.a_droite else "w",
            )
        self._entete.create_line(0, bas - 1, largeur, bas - 1, fill=BORDURE)

    def _dessiner_ligne(
        self, rang: int, y: int, positions: list[tuple[int, int]], largeur: int
    ) -> None:
        identifiant, cellules = self._lignes[rang]
        pas, toile = self._pas(), self._toile
        choisie = identifiant == self._choisie
        fond = BLEU_PALE if choisie else SURVOL if rang == self._survolee else BLANC
        toile.create_rectangle(0, y, largeur, y + pas - 1, fill=fond, outline="")
        toile.create_line(0, y + pas - 1, largeur, y + pas - 1, fill=BORDURE)
        if choisie:
            toile.create_rectangle(0, y, px(self, 3), y + pas - 1, fill=BLEU, outline="")
            if self._au_clavier:
                toile.create_rectangle(1, y + 1, largeur - 2, y + pas - 2, outline=BLEU, width=2)
        for colonne, cellule, (x, taille) in zip(
            self._colonnes, cellules, positions, strict=True
        ):
            self._dessiner_cellule(colonne, cellule, x, y + pas // 2, taille, choisie)

    def _dessiner_cellule(
        self, colonne: Colonne, cellule: Cellule, x: int, milieu: int, taille: int,
        choisie: bool,
    ) -> None:
        marge = px(self, MARGE)
        if cellule.pastille:
            self._dessiner_pastille(cellule, x + marge, milieu)
            return
        gauche, droite = x + marge, x + taille - marge
        if cellule.symbole:
            self._dessiner_symbole(cellule, gauche, milieu, choisie)
            gauche += px(self, TAILLE_SYMBOLE + 12)
        ecart = px(self, 10) if cellule.detail else 0
        for texte, police, couleur, decalage in (
            (cellule.texte, CORPS_FORT if cellule.gras else CORPS, cellule.couleur, -ecart),
            (cellule.detail, PETIT, GRIS, ecart),
        ):
            self._toile.create_text(
                droite if colonne.a_droite else gauche, milieu + decalage,
                text=self._raccourcir(texte, police, droite - gauche), font=police,
                fill=couleur, anchor="e" if colonne.a_droite else "w",
            )

    def _dessiner_symbole(self, cellule: Cellule, x: int, milieu: int, choisie: bool) -> None:
        cote = px(self, TAILLE_SYMBOLE)
        couleur = BLANC if choisie else nuance(cellule.teinte, BLANC, 0.88)
        fond = rectangle(self, cote, cote, px(self, 10), couleur)
        self._toile.create_image(x, milieu, image=fond, anchor="w")
        centre = x + cote // 2
        if cellule.symbole.isupper():
            self._toile.create_text(
                centre, milieu, text=cellule.symbole, fill=cellule.teinte, font=PETIT_FORT
            )
        else:
            image = icone(self, cellule.symbole, px(self, 18), cellule.teinte)
            self._toile.create_image(centre, milieu, image=image)

    def _dessiner_pastille(self, cellule: Cellule, x: int, milieu: int) -> None:
        hauteur = px(self, 24)
        largeur = self._polices[PETIT_FORT].measure(cellule.texte) + px(self, 20)
        image = rectangle(self, largeur, hauteur, hauteur // 2 - 1, cellule.pastille)
        self._toile.create_image(x, milieu, image=image, anchor="w")
        self._toile.create_text(
            x + largeur // 2, milieu, text=cellule.texte, fill=cellule.couleur, font=PETIT_FORT
        )

    def _raccourcir(self, texte: str, police: tuple[str, int], place: int) -> str:
        mesure = self._polices[police]
        if mesure.measure(texte) <= place:
            return texte
        while texte and mesure.measure(texte + "…") > place:
            texte = texte[:-1]
        return texte.rstrip() + "…"
