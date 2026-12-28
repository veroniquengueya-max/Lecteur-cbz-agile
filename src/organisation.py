import os
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET
from database import ajouter_livre, initialiser_bdd

DOSSIER_BIBLIOTHEQUE = "Bibliotheque_CBZ"


def analyser_et_nettoyer_nom(chemin_fichier):
    """Extrait le titre propre et la catégorie (série) d'un fichier CBZ,

    même si le nom est mal formaté ou générique.
    """
    nom_brut = os.path.splitext(os.path.basename(chemin_fichier))[0]

    # 1. Vérifier s'il y a un fichier ComicInfo.xml interne (utile pour les fichiers "sans nom")
    try:
        with zipfile.ZipFile(chemin_fichier, "r") as archive:
            if "ComicInfo.xml" in archive.namelist():
                xml_data = archive.read("ComicInfo.xml")
                racine = ET.fromstring(xml_data)
                serie_xml = racine.findtext("Series")
                titre_xml = racine.findtext("Title")
                if serie_xml:
                    categorie = serie_xml.strip()
                    titre_propre = (
                        f"{categorie} - {titre_xml}".strip(" -")
                        if titre_xml
                        else categorie
                    )
                    return titre_propre, categorie
    except Exception:
        pass  # Si l'archive n'a pas de XML valide, on continue avec le nom du fichier

    # 2. Nettoyage du nom de fichier (supprime [...], (...), remplace _ et . par des espaces)
    nom_propre = re.sub(r"\[.*?\]|\(.*?\)", "", nom_brut)
    nom_propre = nom_propre.replace("_", " ").replace(".", " ")
    nom_propre = re.sub(r"\s+", " ", nom_propre).strip()

    # 3. Détection des fichiers génériques ("scan1", "fichier", "nouveau", uniquement des chiffres)
    if not nom_propre or re.match(
        r"^(scan|fichier|document|nouveau|img|page|\d+)+$",
        nom_propre,
        re.IGNORECASE,
    ):
        return (
            nom_propre if nom_propre else "Fichier_Inconnu",
            "Non_Classes",
        )

    # 4. Extraction de la catégorie / série (tout ce qui précède le numéro de tome/chapitre)
    # Ex: "One Piece T01" -> Catégorie = "One Piece"
    # Ex: "Batman - Tome 3" -> Catégorie = "Batman"
    match_categorie = re.split(
        r"\b(tome|t|vol|volume|chapitre|ch|c|#|\d+)\b",
        nom_propre,
        maxsplit=1,
        flags=re.IGNORECASE,
    )
    categorie = match_categorie[0].strip(" -_")

    if not categorie:
        categorie = nom_propre

    return nom_propre, categorie


def scanner_et_ranger_dossier(dossier_a_scanner):
    """Scanne un dossier en vrac, crée les dossiers de catégories manquants,

    déplace les fichiers CBZ et met à jour SQLite.
    """
    if not os.path.exists(DOSSIER_BIBLIOTHEQUE):
        os.makedirs(DOSSIER_BIBLIOTHEQUE)

    for fichier in os.listdir(dossier_a_scanner):
        if fichier.lower().endswith(".cbz"):
            chemin_source = os.path.join(dossier_a_scanner, fichier)

            # Analyse du fichier
            titre_propre, categorie = analyser_et_nettoyer_nom(chemin_source)

            # Création automatique du dossier de la catégorie s'il n'existe pas encore
            dossier_categorie = os.path.join(DOSSIER_BIBLIOTHEQUE, categorie)
            if not os.path.exists(dossier_categorie):
                os.makedirs(dossier_categorie)
                print(f"Nouveau dossier de catégorie créé : {categorie}")

            # Déplacement du fichier vers sa catégorie
            chemin_destination = os.path.join(
                dossier_categorie, f"{titre_propre}.cbz"
            )
            shutil.move(chemin_source, chemin_destination)

            # Enregistrement dans la base de données SQLite
            ajouter_livre(titre_propre, categorie, chemin_destination)
            print(f"Classé : '{fichier}' -> [{categorie}]")


# --- Zone de test ---
if __name__ == "__main__":
    initialiser_bdd()
    # Créez un dossier 'Telechargements_Test' avec quelques fichiers .cbz mal nommés pour tester :
    if os.path.exists("Telechargements_Test"):
        scanner_et_ranger_dossier("Telechargements_Test")

