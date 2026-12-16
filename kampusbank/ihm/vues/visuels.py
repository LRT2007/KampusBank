"""Cartes des comptes, à la façon de cartes bancaires."""

import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from tkinter import ttk

from kampusbank.domaine.montants import euros
from kampusbank.ihm.vues.dessin import fond_carte, icone, nuance, rectangle
from kampusbank.ihm.vues.style import (
    BLANC,
    BLEU,
    CORPS_FORT,
    ENCRE,
    FOND,
    PETIT,
    PETIT_FORT,
    POLICE_FORTE,
    RAYON_CARTE,
    SARCELLE,
    SOLEIL,
    px,
)

PETITE_CARTE = (208, 132)
GRANDE_CARTE = (260, 160)
CARTE_ACCUEIL = (320, 196)
COULEURS_COMPTES = {"COURANT": ENCRE, "LIVRET_A": BLEU, "PEL": SARCELLE}
COULEUR_INACTIF = "#5d647b"


@dataclass(frozen=True)
class FicheCompte:
    """Ce que l'interface affiche d'un compte."""

    id: int
    code: str
    type: str
    iban: str
    solde: Decimal
    statut: str
    actif: bool
    ouvert_le: str
    titulaire: str = ""

    @property
    def couleur(self) -> str:
        """Couleur du type de compte, grise si le compte est bloqué ou clôturé."""
        return COULEURS_COMPTES.get(self.code, ENCRE) if self.actif else COULEUR_INACTIF

    @property
    def couleur_type(self) -> str:
        """Couleur du type de compte."""
        return COULEURS_COMPTES.get(self.code, ENCRE)


class CarteCompte(tk.Canvas):
    """Compte présenté comme une carte bancaire ; cliquable si une action est donnée."""

    def __init__(
        self,
        parent: tk.Misc,
        taille: tuple[int, int],
        fond: str = BLANC,
        action: Callable[[], None] | None = None,
    ) -> None:
        # Marge autour de la carte : place de l'anneau qui indique le clavier.
        self._marge = px(parent, 3)
        self._largeur, self._hauteur = (px(parent, t) for t in taille)
        super().__init__(
            parent, width=self._largeur + 2 * self._marge, height=self._hauteur + 2 * self._marge,
            background=fond, highlightthickness=0, takefocus=action is not None,
        )
        self._fond = fond
        if action is not None:
            self.configure(cursor="hand2")
            self.bind("<Button-1>", lambda _e: action())
            self.bind("<Return>", lambda _e: action())
            self.bind("<space>", lambda _e: action())
            self.bind("<FocusIn>", lambda _e: self._entourer(True))
            self.bind("<FocusOut>", lambda _e: self._entourer(False))

    def _entourer(self, visible: bool) -> None:
        self.delete("anneau")
        if visible:
            m, rayon = self._marge, px(self, RAYON_CARTE)
            image = rectangle(
                self, self._largeur + 2 * m, self._hauteur + 2 * m, rayon + m, self._fond,
                ((2, BLEU),),
            )
            self.create_image(0, 0, image=image, anchor="nw", tags="anneau")
            self.tag_lower("anneau")

    def definir(self, fiche: FicheCompte | None) -> None:
        """Dessine le compte."""
        self.delete("all")
        if fiche is None:
            return
        m, bord = self._marge, px(self, 16)
        largeur, hauteur = self._largeur, self._hauteur
        image = fond_carte(self, largeur, hauteur, px(self, RAYON_CARTE), fiche.couleur)
        self.create_image(m, m, image=image, anchor="nw")
        self.create_text(
            m + bord, m + bord, text=fiche.type, fill=BLANC, font=CORPS_FORT, anchor="nw"
        )
        if not fiche.actif:
            cadenas = icone(self, "cadenas", px(self, 16), SOLEIL)
            self.create_image(m + largeur - bord, m + bord + 2, image=cadenas, anchor="ne")
        self.create_text(
            m + bord, m + hauteur // 2 + px(self, 6), text=euros(fiche.solde), fill=BLANC,
            font=(POLICE_FORTE, 17), anchor="w",
        )
        self.create_text(
            m + bord, m + hauteur - bord, anchor="sw", font=PETIT,
            text=f"•••• {fiche.iban[-12:]}" if fiche.actif
            else f"{fiche.statut} · •••• {fiche.iban[-3:]}",
            fill=nuance(fiche.couleur, BLANC, 0.8),
        )


class PileCartes(tk.Canvas):
    """Trois cartes empilées, une par type de compte, pour l'écran d'accueil."""

    def __init__(self, parent: tk.Misc, types: dict[str, str]) -> None:
        largeur, hauteur = (px(parent, t) for t in CARTE_ACCUEIL)
        pas, bord = px(parent, 46), px(parent, 18)
        super().__init__(
            parent, width=largeur, height=hauteur + pas * (len(types) - 1), background=ENCRE,
            highlightthickness=0,
        )
        rayon = px(self, RAYON_CARTE)
        for rang, (code, nom) in enumerate(reversed(types.items())):
            # Le bleu nuit de la carte se confondrait avec le fond de l'écran.
            couleur = {"COURANT": "#26336e"}.get(code, COULEURS_COMPTES.get(code, BLEU))
            haut = rang * pas
            image = fond_carte(self, largeur, hauteur, rayon, couleur)
            ombre = rectangle(self, largeur, hauteur, rayon, nuance(ENCRE, couleur, 0.35))
            if rang:
                self.create_image(0, haut - px(self, 2), image=ombre, anchor="nw")
            self.create_image(0, haut, image=image, anchor="nw")
            self.create_text(
                bord, haut + px(self, 14), text=nom, fill=BLANC, font=CORPS_FORT, anchor="nw"
            )
        bas = hauteur + pas * (len(types) - 1)
        puce = rectangle(self, px(self, 38), px(self, 28), px(self, 6), SOLEIL)
        self.create_image(bord, bas - px(self, 92), image=puce, anchor="w")
        self.create_text(
            bord, bas - bord, text="KampusBank", fill="#c3cbea", font=PETIT_FORT, anchor="sw"
        )


class RangeeComptes(ttk.Frame):
    """Cartes des comptes du client, puis une case pour aller plus loin."""

    PLACES = 3

    def __init__(
        self,
        parent: tk.Misc,
        ouvrir_compte: Callable[[], None],
        voir_comptes: Callable[[], None],
        choisir: Callable[[int], None],
    ) -> None:
        super().__init__(parent)
        self._ouvrir_compte, self._voir_comptes = ouvrir_compte, voir_comptes
        self._choisir = choisir

    def definir(self, fiches: list[FicheCompte]) -> None:
        """Affiche les comptes ; au-delà de trois, la dernière case mène à la liste."""
        for ancienne in self.winfo_children():
            ancienne.destroy()
        trop = len(fiches) > self.PLACES
        for fiche in fiches[: self.PLACES - trop]:
            carte = CarteCompte(
                self, PETITE_CARTE, FOND, lambda f=fiche: self._choisir(f.id)  # type: ignore[misc]
            )
            carte.definir(fiche)
            carte.pack(side="left", padx=(0, px(self, 10)))
        if trop:
            self._case(f"Voir mes {len(fiches)} comptes", "carte", self._voir_comptes)
        elif len(fiches) < self.PLACES:
            self._case("Nouveau compte", "plus", self._ouvrir_compte)

    def _case(self, texte: str, image: str, action: Callable[[], None]) -> None:
        largeur, hauteur = PETITE_CARTE
        cadre = ttk.Frame(self, width=px(self, largeur), height=px(self, hauteur))
        cadre.pack_propagate(False)
        cadre.pack(side="left", pady=px(self, 3), padx=px(self, 3))
        ttk.Button(
            cadre, text=texte, compound="top", style="PageDiscret.TButton", command=action,
            image=icone(self, image, px(self, 24), BLEU),
        ).pack(fill="both", expand=True)
