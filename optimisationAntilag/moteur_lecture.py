"""Moteur de lecture CBZ anti-lag, indépendant de l'interface (Tkinter ou PyQt).

L'interface appelle demander() puis page_prete() ; aucune des deux ne bloque.
Toute la lecture et le redimensionnement se font dans un fil d'arrière-plan.
"""
# Outils de Python : lire des octets en mémoire (io), trier (re),
# travailler en parallèle (threading), ouvrir un CBZ (zipfile).
import io
import re
import threading
import zipfile
# OrderedDict : un dictionnaire qui retient l'ordre d'utilisation.
from collections import OrderedDict

# Pillow : la bibliothèque qui ouvre et redimensionne les images.
from PIL import Image, ImageOps

# Seuls ces fichiers de l'archive sont considérés comme des pages.
EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")


# Découpe le nom en texte et en nombres pour comparer les nombres
# comme des nombres.
def _tri_naturel(nom):
    """Place page2 avant page10."""
    return [int(m) if m.isdecimal() else m.lower() for m in re.split(r"(\d+)", nom)]


# Mémoire occupée par une image, en octets (0 pour une erreur).
def _poids(image):
    if not isinstance(image, Image.Image):
        return 0
    return image.width * image.height * len(image.getbands())

def creer_miniature(chemin_cbz, taille=(200, 300), sortie=None):
    """Extrait et redimensionne la couverture (1re page) d'un fichier CBZ.

    Si `sortie` est fourni (ex: "couverture.jpg"), sauvegarde la miniature sur le disque.
    Sinon, renvoie l'objet Image PIL redimensionné.
    """
    with zipfile.ZipFile(chemin_cbz, "r") as archive:
        pages = sorted(
            (n for n in archive.namelist()
             if n.lower().endswith(EXTENSIONS) and not n.startswith("__MACOSX")),
            key=_tri_naturel,
        )
        if not pages:
            return None

        donnees = archive.read(pages[0])
        with Image.open(io.BytesIO(donnees)) as image:
            image.draft("RGB", taille)  # décodage rapide
            if image.mode != "RGB":
                image = image.convert("RGB")
            miniature = ImageOps.contain(image, taille, Image.Resampling.LANCZOS)
            if sortie:
                miniature.save(sortie, "JPEG", quality=85)
                return sortie
            return miniature


# Un objet MoteurLecture correspond à un livre ouvert.
class MoteurLecture:
    # avance / arriere : nombre de pages préparées après et avant.
    # cache_max_mo : mémoire maximale pour les pages gardées.
    def __init__(self, chemin_cbz, avance=3, arriere=1, cache_max_mo=200):
        # L'archive reste ouverte pendant toute la lecture.
        self._archive = zipfile.ZipFile(chemin_cbz, "r")
        # Liste des images, triées, sans les fichiers cachés ajoutés par macOS.
        self._pages = sorted(
            (n for n in self._archive.namelist()
             if n.lower().endswith(EXTENSIONS) and not n.startswith("__MACOSX")),
            key=_tri_naturel,
        )
        self._avance = avance
        self._arriere = arriere
        self._cache_max = cache_max_mo * 1024 * 1024
        # Le cache : les pages déjà préparées.
        self._cache = OrderedDict()   # (index, taille) -> image ou erreur
        # La liste des pages à préparer.
        self._voulues = []            # par ordre de priorité
        # Verrou qui protège les données partagées entre les deux fils,
        # et qui permet de réveiller le fil d'arrière-plan.
        self._condition = threading.Condition()
        self._actif = True
        # Lancement du fil d'arrière-plan : c'est lui qui évite le lag.
        self._fil = threading.Thread(target=self._travailler, daemon=True)
        self._fil.start()

    # Nombre de pages du livre.
    @property
    def total_pages(self):
        return len(self._pages)

    # Appelée par l'interface : note ce qu'il faut préparer, sans attendre.
    def demander(self, index, largeur, hauteur):
        """Demande une page ; ses voisines seront préparées ensuite."""
        if not 0 <= index < self.total_pages:
            return
        taille = (max(1, largeur), max(1, hauteur))
        # La page affichée d'abord, puis les suivantes, puis la précédente.
        ordre = [index]
        ordre += [index + i for i in range(1, self._avance + 1)]
        ordre += [index - i for i in range(1, self._arriere + 1)]
        # On écrit la liste sous verrou, puis on réveille le fil.
        with self._condition:
            if not self._actif:
                return
            # Remplace l'ancienne liste : les demandes périmées sont abandonnées.
            self._voulues = [(i, taille) for i in ordre if 0 <= i < self.total_pages]
            self._condition.notify()

    # Appelée par l'interface : regarde seulement dans le cache.
    def page_prete(self, index, largeur, hauteur):
        """Renvoie l'image PIL si elle est prête, sinon None.

        Lève une exception si la page est illisible.
        """
        cle = (index, (max(1, largeur), max(1, hauteur)))
        with self._condition:
            if not self._actif:
                return None
            resultat = self._cache.get(cle)
            if resultat is not None:
                # Cette page vient de servir : elle sera supprimée en dernier.
                self._cache.move_to_end(cle)
        if isinstance(resultat, Exception):
            raise resultat
        return resultat

    # Arrête proprement le fil, puis ferme l'archive.
    def fermer(self):
        with self._condition:
            self._actif = False
            self._condition.notify()
        self._fil.join()
        self._archive.close()

    # Première page voulue qui n'est pas encore prête.
    def _prochaine(self):
        return next((c for c in self._voulues if c not in self._cache), None)

    # Boucle du fil d'arrière-plan.
    def _travailler(self):
        while True:
            with self._condition:
                # Rien à faire : le fil dort sans consommer le processeur.
                while self._actif and self._prochaine() is None:
                    self._condition.wait()
                if not self._actif:
                    return
                cle = self._prochaine()
            # La préparation se fait hors du verrou, pour ne pas bloquer l'interface.
            # Une page abîmée est notée comme erreur, sans arrêter le fil.
            try:
                resultat = self._preparer(*cle)
            except Exception as erreur:
                resultat = erreur
            with self._condition:
                self._cache[cle] = resultat
                self._cache.move_to_end(cle)
                self._liberer()

    # Lit, décode et redimensionne une page.
    def _preparer(self, index, taille):
        donnees = self._archive.read(self._pages[index])
        with Image.open(io.BytesIO(donnees)) as image:
            image.draft("RGB", taille)  # décodage JPEG bien plus rapide
            # Évite une copie mémoire inutile si l'image est déjà en RGB.
            if image.mode != "RGB":
                image = image.convert("RGB")
            # Ajuste à la fenêtre en gardant les proportions.
            return ImageOps.contain(image, taille, Image.Resampling.LANCZOS)

    # Vide le cache quand il dépasse la limite.
    def _liberer(self):
        total = sum(_poids(v) for v in self._cache.values())
        # D'abord les pages dont on n'a plus besoin, les plus anciennes en premier.
        for cle in [c for c in self._cache if c not in self._voulues]:
            if total <= self._cache_max:
                return
            total -= _poids(self._cache.pop(cle))
        # Sinon on réduit le préchargement en cache, sans jamais retirer la page affichée.
        for cle in list(reversed(self._voulues[1:])):
            if total <= self._cache_max:
                return
            if cle in self._cache:
                total -= _poids(self._cache.pop(cle))
                self._voulues.remove(cle)