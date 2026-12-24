# 📚 Lecteur CBZ Intelligent (Projet Agile)

Application de lecture de bandes dessinées et mangas au format `.cbz` intégrant un système de **classement automatique par dossiers de séries** et un **scan intelligent** pour identifier les fichiers sans nom ou mal nommés.

---

## 🎯 Fonctionnalités principales

* **Lecteur CBZ fluide :** Extraction rapide en mémoire et affichage ordonné des pages (tri naturel).
* **Classement automatique par dossiers :** Création automatique d'un dossier par série détectée (ex. : `/Bibliothèque/Naruto/Tome_01.cbz`) et regroupement des nouveaux tomes reçus dans le dossier existant.
* **Scan d'identification avancé :** Extraction du nom de la série via le nom du fichier, les métadonnées internes (`ComicInfo.xml`), ou l'analyse de la couverture (OCR) pour les archives sans nom.

---

## 🛠️ Technologies & Architecture

* **Langage / Framework :** *[À compléter : ex. Python (PyQt / Tkinter) ou Java / Web]*
* **Gestion de projet :** Méthode Agile (Scrum / Kanban) sur [Trello](https://trello.com)
* **Structure du dépôt :**
  * `src/` : Code source de l'application (Interface, lecteur, module de scan/tri)
  * `tests/` : Fichiers `.cbz` de test et tests unitaires
  * `docs/` : Documentation technique et diagrammes

---

## 🚀 Installation et Lancement

```bash
# 1. Cloner le dépôt
git clone https://github.com[votre-pseudo]/lecteur-cbz-agile.git

# 2. Accéder au dossier
cd lecteur-cbz-agile

# 3. Lancer l'application
# [Ajouter la commande de lancement selon votre langage]
```

---

## 👥 Équipe & Règles Git / Agile

* **Membres :** *[NGUEYA AUDREY]*, *[HANGBAN JEAN CLAUDE]*, *[BISSEKIE NDONGO ANDRE]*, *[MBOZO'O DOMINQUE]*, *[MEKOULOU ELOUNDOU YVES]*, *[AHANDA ZOUA ELISABETH]*
* **Workflow Git :**
  1. Créer une branche depuis `dev` pour chaque carte Trello (`feature/nom-de-la-tache`).
  2. Ouvrir une **Pull Request** vers `dev` une fois le code terminé (passage en colonne **Review / Test** sur Trello).
  3. Fusionner vers `main` uniquement après validation par un coéquipier.

 ## Sprint 1 (À faire) — Le lecteur de base (MVP):
 1- [Setup] Initialiser le dépôt GitHub, les branches (main/dev) et le README
 2- [Backend] Développer la fonction d'ouverture et d'extraction d'une archive .cbz 
 3- [Logique] Implémenter le tri naturel des images (page 2 avant page 10)
 4- [UI] Créer la fenêtre principale avec l'affichage de la page courante
 5- [UI] Ajouter les contrôles de navigation (Suivant, Précédent, Zoom, Plein écran)

## Product Backlog (Idées & Règles) — Le Scan & Tri Intelligent (Sprint 2)
 1- [Scan Niv. 1] Nettoyer le nom du fichier .cbz pour extraire le nom de la série
 2- [Scan Niv. 1] Lire les métadonnées internes (ComicInfo.xml) si présentes dans l'archive
 3- [Dossiers] Vérifier les dossiers existants dans la bibliothèque (ignorer majuscules/minuscules)
 4- [Dossiers] Créer un dossier de série s'il n'existe pas et y déplacer le fichier .cbz
 5- [Scan Niv. 2] Identifier un fichier .cbz totalement sans nom (via OCR couverture ou Hash)
 6- [UI] Afficher l'accueil de la bibliothèque sous forme de dossiers de séries

