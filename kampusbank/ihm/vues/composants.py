"""Composants graphiques réutilisables."""

import tkinter as tk
from collections.abc import Callable, Sequence
from pathlib import Path
from tkinter import filedialog, ttk

from kampusbank.ihm.vues.dessin import icone, logo
from kampusbank.ihm.vues.style import (
    BLANC,
    BLEU,
    BLEU_FONCE,
    CORPS,
    ENCRE,
    GRIS,
    POLICE_FORTE,
    ROUGE,
    VERT,
    px,
)

DUREE_INFO = 5000
DUREE_ERREUR = 10000
COULEURS_ICONES = {"TButton": BLANC, "Page.TButton": BLANC, "DangerPlein.TButton": BLANC,
                   "Danger.TButton": ROUGE, "Lien.TButton": BLEU}


def bouton(
    parent: tk.Misc, texte: str, action: Callable[[], None], style: str = "TButton", image: str = ""
) -> ttk.Button:
    """Crée un bouton, avec une icône facultative de la couleur de son texte."""
    cree = ttk.Button(parent, text=texte, command=action, style=style)
    if image:
        couleur = COULEURS_ICONES.get(style, ENCRE)
        cree.configure(compound="left", image=icone(parent, image, px(parent, 18), couleur))
    return cree


def entete_carte(bloc: ttk.Frame, titre: str) -> ttk.Frame:
    """Ajoute un titre de bloc et renvoie sa ligne, qui peut recevoir un bouton à droite."""
    entete = ttk.Frame(bloc, style="Blanc.TFrame")
    entete.pack(fill="x")
    ttk.Label(entete, text=titre, style="Section.TLabel").pack(side="left")
    return entete


def carte(parent: tk.Misc, titre: str = "") -> ttk.Frame:
    """Crée un bloc blanc arrondi, avec un titre facultatif."""
    cadre = ttk.Frame(parent, style="Carte.TFrame", padding=(px(parent, 20), px(parent, 16)))
    if titre:
        ttk.Label(cadre, text=titre, style="Section.TLabel").pack(
            anchor="w", pady=(0, px(parent, 8))
        )
    return cadre


def barre_filtres(parent: tk.Misc) -> ttk.Frame:
    """Crée un bloc de recherche : ses champs ont déjà une marge en bas."""
    cadre = carte(parent)
    cadre.configure(padding=(px(parent, 20), px(parent, 14), px(parent, 20), px(parent, 4)))
    return cadre


class Avis(ttk.Frame):
    """Message affiché dans la page, sans bloquer l'utilisateur ; un clic le retire."""

    def __init__(
        self, parent: tk.Misc, placer: Callable[[], None], largeur: int = 360
    ) -> None:
        super().__init__(parent, padding=(px(parent, 12), px(parent, 9)))
        self._placer = placer
        self._image = ttk.Label(self)
        self._image.pack(side="left", anchor="n", padx=(0, px(self, 10)))
        self._texte = ttk.Label(self, wraplength=px(self, largeur), justify="left")
        self._texte.pack(side="left", fill="x", expand=True)
        self._minuterie = ""
        for widget in (self, self._image, self._texte):
            widget.bind("<Button-1>", lambda _e: self.cacher())

    def montrer(self, message: str, erreur: bool, duree: int = 0) -> None:
        """Affiche le message ; `duree` en millisecondes, ou 0 pour le laisser."""
        self.cacher()
        style, nom, couleur = (
            ("Erreur", "alerte", ROUGE) if erreur else ("Succes", "valide", VERT)
        )
        self.configure(style=f"{style}.TFrame")
        self._image.configure(
            style=f"{style}.TLabel", image=icone(self, nom, px(self, 20), couleur)
        )
        self._texte.configure(style=f"{style}.TLabel", text=message)
        self._placer()
        self.lift()
        if duree:
            self._minuterie = self.after(duree, self.cacher)

    def cacher(self) -> None:
        """Retire le message."""
        if self._minuterie:
            self.after_cancel(self._minuterie)
            self._minuterie = ""
        if self.winfo_manager() == "place":
            self.place_forget()
        elif self.winfo_manager() == "pack":
            self.pack_forget()


class Fenetre(tk.Toplevel):
    """Petite fenêtre centrée, qui bloque la principale ; Échap la ferme."""

    def __init__(self, parent: tk.Misc, titre: str) -> None:
        super().__init__(parent, background=BLANC, padx=px(parent, 24), pady=px(parent, 20))
        self.withdraw()
        self.title(titre)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.bind("<Escape>", lambda _e: self.destroy())
        ttk.Label(self, text=titre, style="Section.TLabel").pack(anchor="w")

    def ouvrir(self) -> None:
        """Centre la fenêtre sur la principale et l'affiche."""
        principale = self.master.winfo_toplevel()
        self.update_idletasks()
        x = principale.winfo_rootx() + (principale.winfo_width() - self.winfo_reqwidth()) // 2
        y = principale.winfo_rooty() + (principale.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.deiconify()
        self.wait_visibility()
        self.grab_set()


class Confirmation(Fenetre):
    """Demande une confirmation avant une action importante."""

    def __init__(self, parent: tk.Misc, titre: str, texte: str, action: str) -> None:
        super().__init__(parent, titre)
        self.acceptee = False
        ttk.Label(
            self, text=texte, style="Corps.TLabel", wraplength=px(self, 400), justify="left"
        ).pack(anchor="w", pady=(px(self, 8), px(self, 20)))
        boutons = ttk.Frame(self, style="Blanc.TFrame")
        boutons.pack(anchor="e")
        renoncer = bouton(boutons, "Non, revenir", self.destroy, "Discret.TButton")
        renoncer.pack(side="left", padx=(0, px(self, 8)))
        bouton(boutons, action, self._accepter, "DangerPlein.TButton").pack(side="left")
        self.ouvrir()
        renoncer.focus_set()

    def _accepter(self) -> None:
        self.acceptee = True
        self.destroy()


class Vue(ttk.Frame):
    """Cadre de base capable d'afficher des messages."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self._flottant = Avis(self, lambda: self._flottant.place(
            relx=0.5, rely=1, x=px(self, 110), y=-px(self, 24), anchor="s"
        ))

    def avis_de_page(self) -> Avis | None:
        """Emplacement prévu dans la page pour les erreurs, s'il y en a un."""
        return None

    def effacer_messages(self) -> None:
        """Retire les messages de l'action précédente."""
        self._flottant.cacher()
        local = self.avis_de_page()
        if local is not None:
            local.cacher()

    def afficher_erreur(self, message: str) -> None:
        """Affiche un message d'erreur, près de la saisie si possible."""
        local = self.avis_de_page()
        if local is not None:
            local.montrer(message, erreur=True)
        else:
            self._flottant.montrer(message, erreur=True, duree=DUREE_ERREUR)

    def afficher_info(self, message: str) -> None:
        """Affiche une information."""
        self._flottant.montrer(message, erreur=False, duree=DUREE_INFO)

    def confirmer(self, titre: str, texte: str, action: str) -> bool:
        """Demande une confirmation ; `action` est le texte du bouton qui accepte."""
        demande = Confirmation(self, titre, texte, action)
        self.wait_window(demande)
        return demande.acceptee

    def choisir_pdf(self, nom: str) -> Path | None:
        """Demande où enregistrer un document ; `nom` est proposé. None si on renonce."""
        documents = Path.home() / "Documents"
        choix = filedialog.asksaveasfilename(
            parent=self, title="Enregistrer le PDF", initialfile=nom, defaultextension=".pdf",
            filetypes=[("Document PDF", "*.pdf")],
            initialdir=documents if documents.is_dir() else Path.home(),
        )
        return Path(choix) if choix else None


class Page(ttk.Frame):
    """Page du menu : un titre, une aide et des actions à droite."""

    def __init__(self, parent: tk.Misc, nom: str, aide: str) -> None:
        super().__init__(parent)
        entete = ttk.Frame(self)
        entete.pack(fill="x", pady=(0, px(self, 16)))
        self.actions = ttk.Frame(entete)
        self.actions.pack(side="right", anchor="center")
        self.titre = ttk.Label(entete, text=nom, style="Titre.TLabel")
        self.titre.pack(anchor="w")
        ttk.Label(entete, text=aide, style="Aide.TLabel").pack(anchor="w")


class Menu(ttk.Frame):
    """Menu latéral : chaque bouton affiche une page."""

    def __init__(self, parent: tk.Misc, deconnexion: Callable[[], None]) -> None:
        super().__init__(parent)
        barre = ttk.Frame(self, style="Blanc.TFrame", padding=(px(self, 14), px(self, 20)))
        barre.pack(side="left", fill="y")
        ttk.Frame(self, style="Trait.TFrame", width=1).pack(side="left", fill="y")
        ttk.Label(
            barre, text="KampusBank", compound="left", style="Marque.TLabel",
            image=logo(self, px(self, 36), BLEU, BLANC),
        ).pack(anchor="w", padx=(px(self, 4), px(self, 30)), pady=(0, px(self, 26)))
        self._liens = ttk.Frame(barre, style="Blanc.TFrame")
        self._liens.pack(fill="x")
        self._lien(barre, "Déconnexion", "sortie", deconnexion).pack(side="bottom", fill="x")
        self._nom = ttk.Label(barre, style="Fort.TLabel", wraplength=px(self, 170))
        self._role = ttk.Label(barre, style="Discret.TLabel")
        self._role.pack(side="bottom", anchor="w", padx=px(self, 12), pady=(0, px(self, 8)))
        self._nom.pack(side="bottom", anchor="w", padx=px(self, 12))
        self._zone = ttk.Frame(self, padding=(px(self, 28), px(self, 20)))
        self._zone.pack(side="left", fill="both", expand=True)
        self._pages: dict[str, tuple[ttk.Button, Page]] = {}

    def _lien(
        self, parent: tk.Misc, texte: str, image: str, action: Callable[[], None]
    ) -> ttk.Button:
        normale, vive = (icone(self, image, px(self, 20), c) for c in (GRIS, BLEU_FONCE))
        etats = (normale, "selected", vive, "active", vive)
        return ttk.Button(
            parent, text=texte, style="Menu.TButton", compound="left", command=action,
            image=etats,  # type: ignore[arg-type]
        )

    def identifier(self, nom: str, role: str) -> None:
        """Indique en bas du menu qui est connecté."""
        self._nom.configure(text=nom)
        self._role.configure(text=role)

    def ajouter(self, nom: str, aide: str, image: str) -> Page:
        """Crée une page et son bouton dans le menu."""
        page = Page(self._zone, nom, aide)
        lien = self._lien(self._liens, nom, image, lambda: self.montrer(nom))
        lien.pack(fill="x", pady=px(self, 2))
        self._pages[nom] = (lien, page)
        if len(self._pages) == 1:
            self.montrer(nom)
        return page

    def montrer(self, nom: str) -> None:
        """Affiche une page et met son bouton en évidence."""
        if any(page.winfo_manager() for _, page in self._pages.values()):
            self.event_generate("<<PageChangee>>")  # retire les messages affichés
        for cle, (lien, page) in self._pages.items():
            lien.state(["selected" if cle == nom else "!selected"])
            if cle == nom:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()

    def page_visible(self) -> str:
        """Nom de la page affichée."""
        return next(nom for nom, (_, page) in self._pages.items() if page.winfo_manager())


class Indicateurs(ttk.Frame):
    """Rangée de cartes « icône, libellé, valeur »."""

    def __init__(self, parent: tk.Misc, libelles: dict[str, str]) -> None:
        super().__init__(parent)
        self._valeurs: list[ttk.Label] = []
        for colonne, (libelle, image) in enumerate(libelles.items()):
            bloc = carte(self)
            bloc.grid(
                row=0, column=colonne, sticky="nsew", padx=(px(self, 16) if colonne else 0, 0)
            )
            self.columnconfigure(colonne, weight=1, uniform="indicateurs")
            ttk.Label(
                bloc, text=libelle, style="Discret.TLabel", compound="left",
                image=icone(self, image, px(self, 20), BLEU),
            ).pack(anchor="w")
            valeur = ttk.Label(bloc, style="Chiffre.TLabel")
            valeur.pack(anchor="w", pady=(px(self, 4), 0))
            self._valeurs.append(valeur)

    def definir(self, *valeurs: str) -> None:
        """Affiche les valeurs, dans l'ordre des libellés."""
        for etiquette, valeur in zip(self._valeurs, valeurs, strict=True):
            etiquette.configure(text=valeur)


class Formulaire(ttk.Frame):
    """Champs de saisie, chacun sous son libellé, répartis sur une ou plusieurs colonnes."""

    def __init__(
        self,
        parent: tk.Misc,
        champs: dict[str, str],
        secrets: Sequence[str] = (),
        colonnes: int = 1,
        largeur: int = 30,
    ) -> None:
        super().__init__(parent, style="Blanc.TFrame")
        self._variables: dict[str, tk.StringVar] = {}
        self._entrees: list[ttk.Entry] = []
        for rang, (cle, libelle) in enumerate(champs.items()):
            ligne, colonne = divmod(rang, colonnes)
            # L'écart est partagé entre les colonnes : tous les champs ont la même largeur.
            part = px(self, 16) / colonnes
            marge = (round(colonne * part), round((colonnes - 1 - colonne) * part))
            variable = tk.StringVar(self)
            self._variables[cle] = variable
            ttk.Label(self, text=libelle, style="Champ.TLabel").grid(
                row=2 * ligne, column=colonne, sticky="w", padx=marge
            )
            entree = ttk.Entry(self, textvariable=variable, width=largeur, font=CORPS)
            entree.grid(
                row=2 * ligne + 1, column=colonne, sticky="nsew", padx=marge,
                pady=(px(self, 4), px(self, 12)),
            )
            if cle in secrets:
                self._masquer(entree)
            self.columnconfigure(colonne, weight=1, uniform="champs")
            self._entrees.append(entree)

    def _masquer(self, entree: ttk.Entry) -> None:
        """Masque la saisie ; un bouton en forme d'œil permet de la relire."""
        entree.configure(show="•")

        def basculer() -> None:
            entree.configure(show="" if str(entree.cget("show")) else "•")

        oeil = ttk.Button(
            self, text="Afficher ou masquer", compound="image", style="Icone.TButton",
            image=icone(self, "oeil", px(self, 18), GRIS), command=basculer,
        )
        oeil.place(in_=entree, relx=1, x=-px(self, 4), rely=0.5, anchor="e")

    def valider_avec_entree(self, action: Callable[[], None]) -> None:
        """Associe la touche Entrée à une action."""
        for entree in self._entrees:
            entree.bind("<Return>", lambda _evenement: action())

    def suivre(self, action: Callable[[], None]) -> None:
        """Appelle `action` à chaque modification."""
        for variable in self._variables.values():
            variable.trace_add("write", lambda *_: action())

    def agrandir(self, rang: int) -> None:
        """Écrit un champ en grand, pour la valeur la plus importante."""
        self._entrees[rang].configure(font=(POLICE_FORTE, 15))

    def placer_curseur(self) -> None:
        """Place le curseur dans le premier champ vide."""
        vides = [e for e in self._entrees if not e.get()]
        (vides or self._entrees)[0].focus_set()

    def valeurs(self) -> dict[str, str]:
        """Valeurs saisies."""
        return {cle: v.get() for cle, v in self._variables.items()}

    def remplir(self, valeurs: dict[str, str]) -> None:
        """Remplit le composant."""
        for cle, variable in self._variables.items():
            variable.set(valeurs.get(cle, ""))

    def vider(self) -> None:
        """Efface les champs."""
        self.remplir({})


class Liste(ttk.Combobox):
    """Liste déroulante associant une clé à chaque libellé."""

    def __init__(
        self, parent: tk.Misc, largeur: int = 30, action: Callable[[], None] | None = None
    ) -> None:
        super().__init__(parent, state="readonly", width=largeur, font=CORPS)
        self._cles: list[str] = []
        if action is not None:
            self.bind("<<ComboboxSelected>>", lambda _e: action())

    def definir(self, choix: dict[str, str]) -> None:
        """Remplace les choix, en gardant celui qui est sélectionné s'il existe encore."""
        precedente = self.cle()
        self._cles = list(choix)
        self["values"] = list(choix.values())
        if self._cles:
            self.current(self._cles.index(precedente) if precedente in self._cles else 0)
        else:
            self.set("")

    def choisir(self, cle: str) -> None:
        """Sélectionne un choix."""
        self.current(self._cles.index(cle))

    def cle(self) -> str:
        """Clé du choix sélectionné."""
        index = self.current()
        return self._cles[index] if 0 <= index < len(self._cles) else ""


class Segments(ttk.Frame):
    """Choix exclusif entre quelques options, toutes visibles."""

    def __init__(
        self, parent: tk.Misc, choix: dict[str, str], action: Callable[[], None] | None = None
    ) -> None:
        super().__init__(parent, style="Segments.TFrame", padding=px(parent, 4))
        self._action = action
        self._boutons: dict[str, ttk.Button] = {}
        for colonne, (cle, texte) in enumerate(choix.items()):
            option = ttk.Button(
                self, text=texte, style="Segment.TButton",
                command=lambda cle=cle: self.choisir(cle),  # type: ignore[misc]
            )
            option.grid(row=0, column=colonne, sticky="ew")
            self.columnconfigure(colonne, weight=1, uniform="segments")
            self._boutons[cle] = option
        self._cle = ""
        self._marquer(next(iter(choix)))

    def _marquer(self, cle: str) -> None:
        self._cle = cle
        for nom, option in self._boutons.items():
            option.state(["selected" if nom == cle else "!selected"])

    def choisir(self, cle: str) -> None:
        """Change l'option choisie."""
        self._marquer(cle)
        if self._action is not None:
            self._action()

    def cle(self) -> str:
        """Clé de l'option choisie."""
        return self._cle


class Details(ttk.Frame):
    """Liste de renseignements « libellé, valeur »."""

    def __init__(self, parent: tk.Misc, largeur: int) -> None:
        super().__init__(parent, style="Blanc.TFrame")
        self._largeur = px(self, largeur)

    def definir(self, renseignements: dict[str, str]) -> None:
        """Remplace les renseignements."""
        for ancien in self.winfo_children():
            ancien.destroy()
        for libelle, valeur in renseignements.items():
            ttk.Label(self, text=libelle, style="Discret.TLabel").pack(anchor="w")
            ttk.Label(
                self, text=valeur, style="Corps.TLabel", wraplength=self._largeur, justify="left"
            ).pack(anchor="w", pady=(0, px(self, 6)))
