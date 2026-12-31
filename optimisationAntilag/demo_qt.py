# Démonstration PyQt6 : python demo_qt.py mon_livre.cbz
import sys

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import QApplication, QLabel

from moteur_lecture import MoteurLecture


# La fenêtre du lecteur est une zone d'image.
class Lecteur(QLabel):
    def __init__(self, chemin):
        super().__init__()
        # Ouvre le livre. page : page voulue. affichee : page à l'écran.
        self.moteur = MoteurLecture(chemin)
        self.page = 0
        self.affichee = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(200, 200)
        self.resize(800, 1000)
        # Minuteur : appelle actualiser() toutes les 15 ms.
        self.minuteur = QTimer(self)
        self.minuteur.timeout.connect(self.actualiser)
        self.minuteur.start(15)

    # Vérifie s'il y a quelque chose de nouveau à afficher.
    def actualiser(self):
        cle = (self.page, self.width(), self.height())
        # Même page et même taille : rien à faire.
        if cle == self.affichee:
            return
        self.moteur.demander(*cle)
        try:
            image = self.moteur.page_prete(*cle)
        except Exception:
            self.setText("Page illisible")
            self.affichee = cle
            return
        if image:
            # Convertit l'image Pillow au format de Qt.
            qimage = QImage(image.tobytes(), image.width, image.height,
                            3 * image.width, QImage.Format.Format_RGB888)
            self.setPixmap(QPixmap.fromImage(qimage))
            self.affichee = cle

    # Flèches gauche et droite, sans dépasser le début ni la fin.
    def keyPressEvent(self, event):
        pas = {Qt.Key.Key_Right: 1, Qt.Key.Key_Left: -1}.get(event.key(), 0)
        self.page = max(0, min(self.moteur.total_pages - 1, self.page + pas))

    # À la fermeture : arrête le minuteur et le moteur.
    def closeEvent(self, event):
        self.minuteur.stop()
        self.moteur.fermer()
        event.accept()


# Démarrage de l'application.
app = QApplication(sys.argv)
lecteur = Lecteur(sys.argv[1])
lecteur.show()
sys.exit(app.exec())
