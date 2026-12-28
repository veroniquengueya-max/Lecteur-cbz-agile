import os
import re

def nettoyer_nom_fichier(chemin_fichier: str) -> dict:
    """
    Prend un chemin ou nom de fichier .cbz et retourne un dictionnaire propre :
    {'serie': 'One Piece', 'tome': '01', 'nom_propre': 'One Piece - Tome 01.cbz'}
    """
    # 1. Récupérer uniquement le nom sans le dossier ni l'extension .cbz
    nom_brut = os.path.basename(chemin_fichier)
    nom_sans_ext, ext = os.path.splitext(nom_brut)

    # 2. Supprimer tout ce qui est entre crochets [] ou parenthèses () (ex: [TeamScan], (2023), (FR))
    nom = re.sub(r'\[.*?\]|\(.*?\)', '', nom_sans_ext)

    # 3. Remplacer les underscores (_) et les points (.) par des espaces
    nom = re.sub(r'[._]+', ' ', nom)

    # 4. Supprimer les mentions techniques courantes (v2, HQ, Digital, FR, VF, Scan...)
    nom = re.sub(r'\b(v\d+|hq|digital|fr|vf|vostfr|scan|complet)\b', '', nom, flags=re.IGNORECASE)

    # 5. Extraire le numéro de tome ou chapitre (ex: "Tome 01", "T01", "Vol. 2", "Ch 15", ou un nombre à la fin)
    match_tome = re.search(r'(?:tome|vol|volume|ch|chapitre|t|c|#)?\s*0*(\d+(?:\.\d+)?)\s*$', nom, flags=re.IGNORECASE)
    
    if match_tome:
        numero = match_tome.group(1)
        # Formater sur 2 chiffres minimum (ex: '1' -> '01') pour un tri alphabétique parfait
        numero_formate = numero.zfill(2) if numero.isdigit() else numero
        # Retirer le numéro et le mot-clé (ex: "Tome 01") du titre de la série
        serie = nom[:match_tome.start()].strip(" -–_")
    else:
        numero_formate = "00"
        serie = nom.strip(" -–_")

    # 6. Nettoyer les espaces multiples et mettre une majuscule à chaque mot
    serie = re.sub(r'\s+', ' ', serie).strip().title()

    # Sécurité si le nom était entièrement composé de balises supprimées
    if not serie:
        serie = "Inconnu"

    nom_propre = f"{serie} - Tome {numero_formate}{ext.lower()}" if numero_formate != "00" else f"{serie}{ext.lower()}"

    return {
        "serie": serie,
        "tome": numero_formate,
        "nom_propre": nom_propre
    }

# --- Bloc de test rapide ---
if __name__ == "__main__":
    exemples = [
        "[Team-Manga]_Naruto_Tome_01_(FR)_[HQ].cbz",
        "One.Piece.Vol.105.Digital.v2.cbz",
        "Attack on Titan - 03 (2021).cbz",
        "[ScanFR] 004521.cbz" # Cas d'un fichier sans nom (sera géré par ta prochaine carte !)
    ]
    for fichier in exemples:
        print(fichier, " --> ", nettoyer_nom_fichier(fichier))
