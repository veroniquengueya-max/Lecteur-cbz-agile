
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
import zipfile
from io import BytesIO

from PIL import Image, ImageTk

# Allow imports from the src folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import (
    initialiser_bdd,
    ajouter_livre,
    recuperer_tous_les_livres
)

from reader import ReaderScreen


class LibraryScreen:

    def __init__(self, root):
        self.root = root
        self.root.title("Lecteur CBZ - My Library")
        self.root.geometry("1100x700")
        self.root.configure(bg="#f5f5f5")

        self.cover_images = []

        initialiser_bdd()
        self.create_widgets()
        self.load_comics()

    # --------------------------------
    # CREATE LIBRARY INTERFACE
    # --------------------------------

    def create_widgets(self):

        header = tk.Frame(self.root, bg="#f5f5f5")
        header.pack(fill="x", padx=30, pady=20)

        title = tk.Label(
            header,
            text="My Comic Library",
            font=("Arial", 25, "bold"),
            bg="#f5f5f5"
        )
        title.pack(side="left")

        import_button = ttk.Button(
            header,
            text="+ Import CBZ",
            command=self.import_cbz
        )
        import_button.pack(side="right")

        self.search_entry = ttk.Entry(
            self.root,
            font=("Arial", 12),
            width=45
        )
        self.search_entry.pack(pady=10)

        self.search_entry.insert(0, "Search comics...")
        self.search_entry.bind(
            "<KeyRelease>",
            self.search_comics
        )

        self.counter_label = tk.Label(
            self.root,
            text="0 Comics",
            font=("Arial", 11),
            bg="#f5f5f5"
        )
        self.counter_label.pack(pady=10)

        self.comics_frame = tk.Frame(
            self.root,
            bg="#f5f5f5"
        )
        self.comics_frame.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=10
        )

    # --------------------------------
    # IMPORT CBZ FILE
    # --------------------------------

    def import_cbz(self):

        file_path = filedialog.askopenfilename(
            title="Select a CBZ file",
            filetypes=[("Comic Book ZIP", "*.cbz")]
        )

        if not file_path:
            return

        if not zipfile.is_zipfile(file_path):
            messagebox.showerror(
                "Invalid file",
                "The selected file is not a valid CBZ archive."
            )
            return

        file_name = os.path.basename(file_path)
        title = os.path.splitext(file_name)[0]

        self.select_reading_mode(file_path, title)

    # --------------------------------
    # SELECT READING MODE
    # --------------------------------

    def select_reading_mode(self, file_path, title):

        mode_window = tk.Toplevel(self.root)
        mode_window.title("Choose Reading Mode")
        mode_window.geometry("400x300")
        mode_window.configure(bg="#f5f5f5")
        mode_window.resizable(False, False)

        mode_window.transient(self.root)
        mode_window.grab_set()

        tk.Label(
            mode_window,
            text="Choose Reading Mode",
            font=("Arial", 18, "bold"),
            bg="#f5f5f5"
        ).pack(pady=(25, 10))

        tk.Label(
            mode_window,
            text=f"Comic: {title}",
            font=("Arial", 10),
            bg="#f5f5f5",
            wraplength=350
        ).pack(pady=5)

        mode_var = tk.StringVar(value="BD")

        modes = [
            ("Manga - Right to Left", "Manga"),
            ("BD - Left to Right", "BD"),
            ("Webtoon - Vertical Scroll", "Webtoon")
        ]

        for label, value in modes:
            ttk.Radiobutton(
                mode_window,
                text=label,
                variable=mode_var,
                value=value
            ).pack(anchor="w", padx=65, pady=8)

        def confirm_import():

            selected_mode = mode_var.get()

            try:
                ajouter_livre(
                    title,
                    "Unclassified",
                    file_path,
                    mode_lecture=selected_mode
                )

                mode_window.destroy()
                self.load_comics()

                messagebox.showinfo(
                    "Import successful",
                    f"{title} has been imported.\n"
                    f"Reading mode: {selected_mode}"
                )

            except Exception as error:
                messagebox.showerror(
                    "Import error",
                    str(error)
                )

        ttk.Button(
            mode_window,
            text="Import Comic",
            command=confirm_import
        ).pack(pady=20)

    # --------------------------------
    # GENERATE COMIC COVER
    # --------------------------------

    def generate_cover(self, cbz_path, comic_title):

        try:
            with zipfile.ZipFile(cbz_path, "r") as archive:

                image_files = sorted([
                    name for name in archive.namelist()
                    if name.lower().endswith(
                        (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")
                    )
                    and not name.startswith("__MACOSX/")
                ])

                if not image_files:
                    return None

                image_data = archive.read(image_files[0])

                with Image.open(BytesIO(image_data)) as image:
                    image = image.convert("RGB")
                    image.thumbnail((150, 200))

                    return ImageTk.PhotoImage(image)

        except Exception as error:
            print(f"Cover error for {comic_title}: {error}")
            return None

    # --------------------------------
    # OPEN COMIC IN READER
    # --------------------------------

    def open_comic(self, comic):

        comic_path = comic["chemin_fichier"]

        if not os.path.exists(comic_path):
            messagebox.showerror(
                "File not found",
                "The comic file could not be found."
            )
            return

        try:
            ReaderScreen(
                self.root,
                comic_path,
                comic["titre_propre"],
                comic.get("mode_lecture", "BD")
            )

        except Exception as error:
            messagebox.showerror(
                "Reader error",
                str(error)
            )

    # --------------------------------
    # MAKE COMIC CARD CLICKABLE
    # --------------------------------

    def make_card_clickable(self, widget, comic):

        widget.configure(cursor="hand2")

        widget.bind(
            "<Button-1>",
            lambda event, selected=comic:
                self.open_comic(selected)
        )

        for child in widget.winfo_children():
            self.make_card_clickable(child, comic)

    # --------------------------------
    # DISPLAY COMIC CARD
    # --------------------------------

    def display_comic_card(self, comic):

        card = tk.Frame(
            self.comics_frame,
            bg="white",
            bd=1,
            relief="solid",
            padx=10,
            pady=10
        )

        card.pack(
            side="left",
            padx=10,
            pady=10
        )

        cover = self.generate_cover(
            comic["chemin_fichier"],
            comic["titre_propre"]
        )

        if cover:
            cover_label = tk.Label(
                card,
                image=cover,
                bg="white"
            )
            cover_label.pack()

            self.cover_images.append(cover)

        else:
            placeholder = tk.Label(
                card,
                text="No Cover\nAvailable",
                width=18,
                height=9,
                bg="#e5e5e5",
                font=("Arial", 10)
            )
            placeholder.pack()

        title = tk.Label(
            card,
            text=comic["titre_propre"],
            font=("Arial", 11, "bold"),
            bg="white",
            wraplength=150
        )
        title.pack(pady=8)

        series = tk.Label(
            card,
            text=comic["serie"] or "Unclassified",
            font=("Arial", 9),
            bg="white",
            fg="gray"
        )
        series.pack()

        mode = tk.Label(
            card,
            text=f"Mode: {comic.get('mode_lecture', 'BD')}",
            font=("Arial", 9),
            bg="white",
            fg="#8064B1"
        )
        mode.pack(pady=5)

        self.make_card_clickable(card, comic)

    # --------------------------------
    # LOAD COMICS FROM DATABASE
    # --------------------------------

    def load_comics(self, comics=None):

        for widget in self.comics_frame.winfo_children():
            widget.destroy()

        self.cover_images.clear()

        if comics is None:
            comics = recuperer_tous_les_livres()

        self.counter_label.config(
            text=f"{len(comics)} Comics"
        )

        if not comics:
            tk.Label(
                self.comics_frame,
                text="Your library is empty. Import a comic!",
                font=("Arial", 13),
                bg="#f5f5f5"
            ).pack(pady=30)

            return

        for comic in comics:
            self.display_comic_card(comic)

    # --------------------------------
    # SEARCH COMICS
    # --------------------------------

    def search_comics(self, event=None):

        search_text = self.search_entry.get().lower().strip()

        if search_text == "search comics...":
            search_text = ""

        comics = recuperer_tous_les_livres()

        filtered_comics = [
            comic for comic in comics
            if search_text in comic["titre_propre"].lower()
            or search_text in (comic["serie"] or "").lower()
        ]

        self.load_comics(filtered_comics)


# --------------------------------
# RUN APPLICATION
# --------------------------------

if __name__ == "__main__":

    window = tk.Tk()
    app = LibraryScreen(window)

    window.mainloop()
