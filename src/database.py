
import sqlite3

NOM_BDD = "bibliotheque.db"


def initialiser_bdd():
    """Crée ou met à jour la base de données."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()

    curseur.execute("""
        CREATE TABLE IF NOT EXISTS livres (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titre_propre TEXT NOT NULL,
            serie TEXT,
            chemin_fichier TEXT UNIQUE NOT NULL,
            page_actuelle INTEGER DEFAULT 1,
            total_pages INTEGER DEFAULT 0,
            mode_lecture TEXT DEFAULT 'BD'
        )
    """)

    # Vérifie si la colonne existe déjà (pour les anciennes bases).
    curseur.execute("PRAGMA table_info(livres)")
    colonnes = [colonne[1] for colonne in curseur.fetchall()]

    if "mode_lecture" not in colonnes:
        curseur.execute("""
            ALTER TABLE livres
            ADD COLUMN mode_lecture TEXT DEFAULT 'BD'
        """)

    connexion.commit()
    connexion.close()
    print("Base de données SQLite initialisée avec succès !")


def ajouter_livre(titre_propre, serie, chemin_fichier,
                  total_pages=0, mode_lecture="BD"):
    """Ajoute un nouveau fichier CBZ dans la base de données."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()

    try:
        curseur.execute(
            """
            INSERT INTO livres
            (titre_propre, serie, chemin_fichier, total_pages, mode_lecture)
            VALUES (?, ?, ?, ?, ?)
            """,
            (titre_propre, serie, chemin_fichier,
             total_pages, mode_lecture),
        )
        connexion.commit()
        print(f"Livre ajouté : {titre_propre}")

    except sqlite3.IntegrityError:
        print(f"Ce fichier est déjà dans la bibliothèque : {chemin_fichier}")

    finally:
        connexion.close()


def recuperer_tous_les_livres():
    """Renvoie tous les livres de la bibliothèque."""
    connexion = sqlite3.connect(NOM_BDD)
    connexion.row_factory = sqlite3.Row
    curseur = connexion.cursor()

    curseur.execute("SELECT * FROM livres ORDER BY serie, titre_propre")
    livres = [dict(ligne) for ligne in curseur.fetchall()]

    connexion.close()
    return livres


def sauvegarder_progression(chemin_fichier, page_actuelle, total_pages):
    """Enregistre la page actuelle du lecteur."""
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
    """Récupère la dernière page lue."""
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


def modifier_mode_lecture(chemin_fichier, mode_lecture):
    """Modifie le mode de lecture d'un comic."""
    modes_valides = ("Manga", "BD", "Webtoon")

    if mode_lecture not in modes_valides:
        raise ValueError("Mode de lecture invalide.")

    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()

    curseur.execute(
        """
        UPDATE livres
        SET mode_lecture = ?
        WHERE chemin_fichier = ?
        """,
        (mode_lecture, chemin_fichier)
    )

    connexion.commit()
    connexion.close()


# --- Zone de test ---
if __name__ == "__main__":
    initialiser_bdd()
    print("Contenu actuel de la BDD :", recuperer_tous_les_livres())
