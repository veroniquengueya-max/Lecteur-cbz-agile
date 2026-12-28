# Démonstration Tkinter : python demo_tk.py mon_livre.cbz
import sys
import tkinter as tk

from PIL import ImageTk

from moteur_lecture import MoteurLecture

# Ouvre le livre donné sur la ligne de commande.
moteur = MoteurLecture(sys.argv[1])
# page : page voulue (0 = première). affichee : page déjà à l'écran.
page = 0
affichee = None

# Création de la fenêtre et de la zone qui montre l'image.
fenetre = tk.Tk()
fenetre.geometry("800x1000")
zone = tk.Label(fenetre, bg="black", fg="white")
zone.pack(fill="both", expand=True)


# Vérifie s'il y a quelque chose de nouveau à afficher.
def actualiser():
    global affichee
    largeur, hauteur = zone.winfo_width() - 4, zone.winfo_height() - 4
    cle = (page, largeur, hauteur)
    if cle != affichee and largeur > 1:
        moteur.demander(*cle)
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
    page = max(0, min(moteur.total_pages - 1, page + pas))


# Ferme le moteur avant la fenêtre.
def quitter():
    moteur.fermer()
    fenetre.destroy()


# Flèches du clavier et bouton de fermeture.
fenetre.bind("<Right>", lambda e: tourner(1))
fenetre.bind("<Left>", lambda e: tourner(-1))
fenetre.protocol("WM_DELETE_WINDOW", quitter)
# Démarrage.
actualiser()
fenetre.mainloop()
