# Démonstration Tkinter : python demo_tk.py [mon_livre.cbz]
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import ImageTk

from moteur_lecture import MoteurLecture

moteur = None
# page : page voulue (0 = première). affichee : page déjà à l'écran.
page = 0
affichee = None
demandee = None

# Création de la fenêtre et de la zone qui montre l'image.
fenetre = tk.Tk()
fenetre.title("Lecteur CBZ")
fenetre.geometry("800x1000")
zone = tk.Label(fenetre, bg="black", fg="white", text="Fichier > Ouvrir (Ctrl+O) pour choisir un CBZ")
zone.pack(fill="both", expand=True)


# Ouvre un fichier CBZ depuis un chemin donné.
def charger_livre(chemin):
    global moteur, page, affichee, demandee
    try:
        nouveau_moteur = MoteurLecture(chemin)
        if nouveau_moteur.total_pages == 0:
            nouveau_moteur.fermer()
            messagebox.showwarning("Archive vide", "Ce fichier CBZ ne contient aucune image.")
            return
    except Exception as erreur:
        messagebox.showerror("Erreur d'ouverture", f"Impossible d'ouvrir le fichier :\n{erreur}")
        return

    # Ferme proprement l'ancien livre pour libérer la mémoire.
    if moteur is not None:
        moteur.fermer()
    moteur = nouveau_moteur
    page = 0
    affichee = None
    demandee = None
    fenetre.title(f"Lecteur CBZ - {chemin}")


# Ouvre la fenêtre de sélection de fichier.
def ouvrir_fichier(event=None):
    chemin = filedialog.askopenfilename(
        title="Ouvrir un fichier CBZ",
        filetypes=[("Archives CBZ", "*.cbz"), ("Tous les fichiers", "*.*")],
    )
    if chemin:
        charger_livre(chemin)


# Vérifie s'il y a quelque chose de nouveau à afficher.
def actualiser():
    global affichee, demandee
    if moteur is not None:
        largeur, hauteur = zone.winfo_width() - 4, zone.winfo_height() - 4
        cle = (page, largeur, hauteur)
        if cle != affichee and largeur > 1:
            if cle != demandee:
                moteur.demander(*cle)
                demandee = cle
            try:
                image = moteur.page_prete(*cle)
                if image:
                    # On garde une référence, sinon Tkinter efface l'image.
                    zone.photo = ImageTk.PhotoImage(image)
                    zone.config(image=zone.photo, text="")
                    affichee = cle
            except Exception:
                zone.config(image="", text="Page illisible")
                affichee = cle
    # Se relance dans 15 ms sans bloquer la fenêtre.
    fenetre.after(15, actualiser)


# Change de page sans dépasser le début ni la fin.
def tourner(pas):
    global page
    if moteur is not None:
        page = max(0, min(moteur.total_pages - 1, page + pas))


# Ferme le moteur avant la fenêtre.
def quitter():
    if moteur is not None:
        moteur.fermer()
    fenetre.destroy()


# Barre de menu (Fichier -> Ouvrir / Quitter).
barre_menu = tk.Menu(fenetre)
menu_fichier = tk.Menu(barre_menu, tearoff=0)
menu_fichier.add_command(label="Ouvrir...", accelerator="Ctrl+O", command=ouvrir_fichier)
menu_fichier.add_separator()
menu_fichier.add_command(label="Quitter", command=quitter)
barre_menu.add_cascade(label="Fichier", menu=menu_fichier)
fenetre.config(menu=barre_menu)

# Raccourcis clavier et bouton de fermeture.
fenetre.bind("<Control-o>", ouvrir_fichier)
fenetre.bind("<Right>", lambda e: tourner(1))
fenetre.bind("<Left>", lambda e: tourner(-1))
fenetre.protocol("WM_DELETE_WINDOW", quitter)

# Si un fichier est passé en ligne de commande, on l'ouvre tout de suite.
if len(sys.argv) > 1:
    charger_livre(sys.argv[1])

# Démarrage.
actualiser()
fenetre.mainloop()