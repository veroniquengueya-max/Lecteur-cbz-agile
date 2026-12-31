
import tkinter as tk
from tkinter import ttk, messagebox
import os

from PIL import Image, ImageTk

try:
    from .moteur_lecture import MoteurLecture
    from .database import (
        sauvegarder_progression,
        recuperer_progression
    )
except ImportError:
    from moteur_lecture import MoteurLecture
    from database import (
        sauvegarder_progression,
        recuperer_progression
    )


class ReaderScreen:

    def __init__(self, parent, cbz_path, comic_title="Comic"):

        self.cbz_path = cbz_path
        self.comic_title = comic_title

        self.current_page = 0
        self.zoom = 1.0
        self.engine = None
        self.page_image = None
        self.after_id = None
        self.closed = False

        self.window = tk.Toplevel(parent)
        self.window.title(f"Reading - {comic_title}")
        self.window.geometry("1000x700")
        self.window.configure(bg="#222222")

        self.create_widgets()

        try:
            self.engine = MoteurLecture(cbz_path)

            if self.engine.total_pages == 0:
                messagebox.showerror(
                    "Empty comic",
                    "No readable image pages were found."
                )
                self.close()
                return

            # Restore the last saved reading position
            progression = recuperer_progression(cbz_path)

            if progression:
                saved_page = progression[0]

                self.current_page = max(
                    0,
                    min(saved_page - 1, self.engine.total_pages - 1)
                )

            self.update_page()

        except Exception as error:
            messagebox.showerror(
                "Reader error",
                f"Could not open comic:\n{error}"
            )
            self.close()
            return

        self.window.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

    # --------------------------------
    # CREATE READER INTERFACE
    # --------------------------------

    def create_widgets(self):

        # Comic title
        self.title_label = tk.Label(
            self.window,
            text=self.comic_title,
            font=("Arial", 16, "bold"),
            bg="#222222",
            fg="white"
        )
        self.title_label.pack(pady=10)

        # Comic page display area
        self.page_area = tk.Frame(
            self.window,
            bg="#333333"
        )
        self.page_area.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        self.page_label = tk.Label(
            self.page_area,
            text="Loading page...",
            bg="#333333",
            fg="white",
            font=("Arial", 14)
        )
        self.page_label.pack(expand=True)

        # --------------------------------
        # CUSTOM PROGRESS BAR STYLE
        # --------------------------------

        style = ttk.Style(self.window)
        style.theme_use("clam")

        style.configure(
            "Comic.Horizontal.TProgressbar",
            troughcolor="#41404D",
            background="#B69AFF",
            bordercolor="#222222",
            lightcolor="#B69AFF",
            darkcolor="#B69AFF",
            thickness=12
        )

        # --------------------------------
        # STYLISH READING PROGRESS
        # --------------------------------

        progress_frame = tk.Frame(
            self.window,
            bg="#222222"
        )
        progress_frame.pack(
            fill="x",
            padx=100,
            pady=12
        )

        progress_header = tk.Frame(
            progress_frame,
            bg="#222222"
        )
        progress_header.pack(
            fill="x",
            pady=(0, 8)
        )

        self.progress_label = tk.Label(
            progress_header,
            text="YOUR READING PROGRESS",
            bg="#222222",
            fg="#D8D3E8",
            font=("Arial", 9, "bold")
        )
        self.progress_label.pack(side="left")

        self.progress_percentage = tk.Label(
            progress_header,
            text="0%",
            bg="#222222",
            fg="#B69AFF",
            font=("Arial", 12, "bold")
        )
        self.progress_percentage.pack(side="right")

        self.progress_bar = ttk.Progressbar(
            progress_frame,
            orient="horizontal",
            mode="determinate",
            maximum=100,
            value=0,
            style="Comic.Horizontal.TProgressbar"
        )
        self.progress_bar.pack(fill="x")

        # --------------------------------
        # NAVIGATION CONTROLS
        # --------------------------------

        controls = tk.Frame(
            self.window,
            bg="#222222"
        )
        controls.pack(pady=15)

        self.previous_button = ttk.Button(
            controls,
            text="← Previous",
            command=self.previous_page
        )
        self.previous_button.pack(
            side="left",
            padx=8
        )

        self.page_counter = tk.Label(
            controls,
            text="0 / 0",
            bg="#222222",
            fg="white",
            font=("Arial", 12)
        )
        self.page_counter.pack(
            side="left",
            padx=15
        )

        self.next_button = ttk.Button(
            controls,
            text="Next →",
            command=self.next_page
        )
        self.next_button.pack(
            side="left",
            padx=8
        )

        # --------------------------------
        # ZOOM AND FULLSCREEN CONTROLS
        # --------------------------------

        extra_controls = tk.Frame(
            self.window,
            bg="#222222"
        )
        extra_controls.pack(pady=(0, 15))

        ttk.Button(
            extra_controls,
            text="− Zoom out",
            command=self.zoom_out
        ).pack(side="left", padx=5)

        ttk.Button(
            extra_controls,
            text="+ Zoom in",
            command=self.zoom_in
        ).pack(side="left", padx=5)

        ttk.Button(
            extra_controls,
            text="Full screen",
            command=self.toggle_fullscreen
        ).pack(side="left", padx=5)

        self.fullscreen = False

        # Keyboard navigation
        self.window.bind(
            "<Left>",
            lambda event: self.previous_page()
        )

        self.window.bind(
            "<Right>",
            lambda event: self.next_page()
        )

        self.window.bind(
            "<Escape>",
            lambda event: self.exit_fullscreen()
        )

    # --------------------------------
    # UPDATE READING PROGRESS
    # --------------------------------

    def update_progress(self):

        if not self.engine:
            return

        total_pages = self.engine.total_pages
        current_page = self.current_page + 1

        percentage = (current_page / total_pages) * 100

        self.progress_bar["value"] = percentage

        self.progress_percentage.config(
            text=f"{percentage:.0f}%"
        )

    # --------------------------------
    # SAVE READING PROGRESS
    # --------------------------------

    def save_progress(self):

        if not self.engine:
            return

        try:
            sauvegarder_progression(
                self.cbz_path,
                self.current_page + 1,
                self.engine.total_pages
            )

        except Exception as error:
            print(
                f"Could not save reading progress: {error}"
            )

    # --------------------------------
    # UPDATE CURRENT PAGE
    # --------------------------------

    def update_page(self):

        if self.closed or not self.engine:
            return

        self.page_counter.config(
            text=f"{self.current_page + 1} / {self.engine.total_pages}"
        )

        self.update_progress()

        self.previous_button.config(
            state=(
                "normal"
                if self.current_page > 0
                else "disabled"
            )
        )

        self.next_button.config(
            state=(
                "normal"
                if self.current_page < self.engine.total_pages - 1
                else "disabled"
            )
        )

        self.page_label.config(
            image="",
            text="Loading page..."
        )

        self.window.after_idle(self.request_page)

    # --------------------------------
    # REQUEST PAGE FROM READER ENGINE
    # --------------------------------

    def request_page(self):

        if self.closed or not self.engine:
            return

        width = max(
            300,
            self.page_area.winfo_width() - 30
        )

        height = max(
            300,
            self.page_area.winfo_height() - 30
        )

        self.page_width = width
        self.page_height = height

        self.engine.demander(
            self.current_page,
            width,
            height
        )

        self.check_page()

    # --------------------------------
    # CHECK IF PAGE IS READY
    # --------------------------------

    def check_page(self):

        if self.closed or not self.engine:
            return

        try:
            page = self.engine.page_prete(
                self.current_page,
                self.page_width,
                self.page_height
            )

            if page is None:

                self.after_id = self.window.after(
                    50,
                    self.check_page
                )
                return

            display_width = max(
                1,
                int(page.width * self.zoom)
            )

            display_height = max(
                1,
                int(page.height * self.zoom)
            )

            display_page = page.resize(
                (display_width, display_height),
                Image.Resampling.LANCZOS
            )

            self.page_image = ImageTk.PhotoImage(
                display_page
            )

            self.page_label.config(
                image=self.page_image,
                text=""
            )

        except Exception as error:

            self.page_label.config(
                image="",
                text=f"Could not load page:\n{error}"
            )

    # --------------------------------
    # NEXT PAGE
    # --------------------------------

    def next_page(self):

        if (
            self.engine
            and self.current_page < self.engine.total_pages - 1
        ):

            self.current_page += 1
            self.save_progress()
            self.update_page()

    # --------------------------------
    # PREVIOUS PAGE
    # --------------------------------

    def previous_page(self):

        if self.current_page > 0:

            self.current_page -= 1
            self.save_progress()
            self.update_page()

    # --------------------------------
    # ZOOM CONTROLS
    # --------------------------------

    def zoom_in(self):

        self.zoom = min(
            2.0,
            self.zoom + 0.2
        )

        self.update_page()

    def zoom_out(self):

        self.zoom = max(
            0.4,
            self.zoom - 0.2
        )

        self.update_page()

    # --------------------------------
    # FULLSCREEN
    # --------------------------------

    def toggle_fullscreen(self):

        self.fullscreen = not self.fullscreen

        self.window.attributes(
            "-fullscreen",
            self.fullscreen
        )

    def exit_fullscreen(self):

        if self.fullscreen:

            self.fullscreen = False

            self.window.attributes(
                "-fullscreen",
                False
            )

    # --------------------------------
    # CLOSE READER
    # --------------------------------

    def close(self):

        if self.closed:
            return

        self.save_progress()
        self.closed = True

        if self.after_id:

            try:
                self.window.after_cancel(
                    self.after_id
                )

            except tk.TclError:
                pass

        if self.engine:

            self.engine.fermer()
            self.engine = None

        self.window.destroy()


# --------------------------------
# TEST READER INDEPENDENTLY
# --------------------------------

if __name__ == "__main__":

    root = tk.Tk()
    root.withdraw()

    comic_path = os.path.join(
        os.path.expanduser("~"),
        "Downloads",
        "sample_comic_for_testing.cbz"
    )

    ReaderScreen(
        root,
        comic_path,
        "Sample Comic"
    )

    root.mainloop()
