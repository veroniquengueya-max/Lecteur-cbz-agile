import sqlite3

NOM_BDD = "bibliotheque.db"


def initialiser_bdd():
    """Crée la base de données et la table 'livres' si elles n'existent pas."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()

    curseur.execute("""
        CREATE TABLE IF NOT EXISTS livres (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titre_propre TEXT NOT NULL,
            serie TEXT,
            chemin_fichier TEXT UNIQUE NOT NULL,
            page_actuelle INTEGER DEFAULT 1,
            total_pages INTEGER DEFAULT 0
        )
    """)

    connexion.commit()
    connexion.close()
    print("Base de données SQLite initialisée avec succès !")


def ajouter_livre(titre_propre, serie, chemin_fichier, total_pages=0):
    """Ajoute un nouveau fichier CBZ dans la base de données."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()

    try:
        curseur.execute(
            """
            INSERT INTO livres (titre_propre, serie, chemin_fichier, total_pages)
            VALUES (?, ?, ?, ?)
        """,
            (titre_propre, serie, chemin_fichier, total_pages),
        )
        connexion.commit()
        print(f"Livre ajouté : {titre_propre}")
    except sqlite3.IntegrityError:
        print(f"Ce fichier est déjà dans la bibliothèque : {chemin_fichier}")
    finally:
        connexion.close()


def recuperer_tous_les_livres():
    """Renvoie la liste de tous les livres (utile pour l'écran Bibliothèque)."""
    connexion = sqlite3.connect(NOM_BDD)
    connexion.row_factory = sqlite3.Row  # Permet d'accéder aux colonnes par nom
    curseur = connexion.cursor()

    curseur.execute("SELECT * FROM livres ORDER BY serie, titre_propre")
    livres = [dict(ligne) for ligne in curseur.fetchall()]

    connexion.close()
    return livres

def sauvegarder_progression(chemin_fichier, page_actuelle, total_pages):
    """Save the reader's current page."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()

    curseur.execute(
        """
        UPDATE livres
        SET page_actuelle = ?, total_pages = ?
        WHERE chemin_fichier = ?
        """,
        (page_actuelle, total_pages, chemin_fichier)
    )

    connexion.commit()
    connexion.close()


def recuperer_progression(chemin_fichier):
    """Retrieve the last reading page."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()

    curseur.execute(
        """
        SELECT page_actuelle, total_pages
        FROM livres
        WHERE chemin_fichier = ?
        """,
        (chemin_fichier,)
    )

    resultat = curseur.fetchone()
    connexion.close()

    return resultat

# --- Zone de test ---
if __name__ == "__main__":
    initialiser_bdd()
    ajouter_livre("One Piece T01", "One Piece", "Dossier/One Piece T01.cbz", 190)
    print("Contenu actuel de la BDD :", recuperer_tous_les_livres())
