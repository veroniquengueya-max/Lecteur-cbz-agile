
import tkinter as tk
from tkinter import ttk, messagebox
import os

from PIL import Image, ImageTk

try:
    from .moteur_lecture import MoteurLecture
    from .database import (
        sauvegarder_progression,
        recuperer_progression,
        modifier_mode_lecture
    )
except ImportError:
    from moteur_lecture import MoteurLecture
    from database import (
        sauvegarder_progression,
        recuperer_progression,
        modifier_mode_lecture
    )


class ReaderScreen:

    def __init__(self, parent, cbz_path, comic_title="Comic",
                 mode_lecture="BD"):

        self.cbz_path = cbz_path
        self.comic_title = comic_title

        self.current_page = 0
        self.zoom = 1.0
        self.mode_lecture = mode_lecture

        self.engine = None
        self.page_image = None
        self.webtoon_images = []

        self.after_id = None
        self.closed = False
        self.webtoon_loading = False
        self.webtoon_saved_position = 0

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

            progression = recuperer_progression(cbz_path)

            if progression:
                saved_page = progression[0]

                self.current_page = max(
                    0,
                    min(saved_page - 1, self.engine.total_pages - 1)
                )

            self.webtoon_saved_position = self.current_page

            self.update_interface_for_mode()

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

        self.title_label = tk.Label(
            self.window,
            text=self.comic_title,
            font=("Arial", 16, "bold"),
            bg="#222222",
            fg="white"
        )
        self.title_label.pack(pady=10)

        # Reading mode selector
        mode_frame = tk.Frame(
            self.window,
            bg="#222222"
        )
        mode_frame.pack(pady=5)

        tk.Label(
            mode_frame,
            text="Reading mode:",
            bg="#222222",
            fg="white",
            font=("Arial", 10, "bold")
        ).pack(side="left", padx=5)

        self.mode_var = tk.StringVar(value=self.mode_lecture)

        self.mode_selector = ttk.Combobox(
            mode_frame,
            textvariable=self.mode_var,
            values=("Manga", "BD", "Webtoon"),
            state="readonly",
            width=15
        )
        self.mode_selector.pack(side="left", padx=5)

        self.mode_selector.bind(
            "<<ComboboxSelected>>",
            self.change_reading_mode
        )

        # Main page area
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

        # Normal single-page display
        self.page_label = tk.Label(
            self.page_area,
            text="Loading page...",
            bg="#333333",
            fg="white",
            font=("Arial", 14)
        )

        # Webtoon scrolling display
        self.webtoon_frame = tk.Frame(
            self.page_area,
            bg="#333333"
        )

        self.webtoon_canvas = tk.Canvas(
            self.webtoon_frame,
            bg="#333333",
            highlightthickness=0
        )

        self.webtoon_scrollbar = ttk.Scrollbar(
            self.webtoon_frame,
            orient="vertical",
            command=self.webtoon_canvas.yview
        )

        self.webtoon_canvas.configure(
            yscrollcommand=self.webtoon_scrollbar.set
        )

        self.webtoon_scrollbar.pack(
            side="right",
            fill="y"
        )

        self.webtoon_canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.webtoon_content = tk.Frame(
            self.webtoon_canvas,
            bg="#333333"
        )

        self.webtoon_window_id = self.webtoon_canvas.create_window(
            (0, 0),
            window=self.webtoon_content,
            anchor="nw"
        )

        self.webtoon_content.bind(
            "<Configure>",
            self.update_webtoon_scrollregion
        )

        self.webtoon_canvas.bind(
            "<Configure>",
            self.resize_webtoon_content
        )

        self.webtoon_canvas.bind_all(
            "<MouseWheel>",
            self.webtoon_mousewheel
        )

        self.webtoon_canvas.bind(
            "<Button-4>",
            lambda event: self.webtoon_canvas.yview_scroll(-1, "units")
        )

        self.webtoon_canvas.bind(
            "<Button-5>",
            lambda event: self.webtoon_canvas.yview_scroll(1, "units")
        )

        self.webtoon_canvas.bind(
            "<Configure>",
            self.on_webtoon_scroll
        )

        self.webtoon_canvas.bind(
            "<MouseWheel>",
            self.on_webtoon_scroll,
            add="+"
        )

        # Progress bar style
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

        # Progress section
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

        # Navigation controls
        self.controls = tk.Frame(
            self.window,
            bg="#222222"
        )
        self.controls.pack(pady=15)

        self.previous_button = ttk.Button(
            self.controls,
            text="← Previous",
            command=self.previous_page
        )
        self.previous_button.pack(
            side="left",
            padx=8
        )

        self.page_counter = tk.Label(
            self.controls,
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
            self.controls,
            text="Next →",
            command=self.next_page
        )
        self.next_button.pack(
            side="left",
            padx=8
        )

        # Zoom and fullscreen controls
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

        self.window.bind(
            "<Left>",
            self.handle_left_key
        )

        self.window.bind(
            "<Right>",
            self.handle_right_key
        )

        self.window.bind(
            "<Escape>",
            lambda event: self.exit_fullscreen()
        )

    # --------------------------------
    # KEYBOARD NAVIGATION
    # --------------------------------

    def handle_left_key(self, event=None):

        if self.mode_lecture == "Manga":
            self.next_page()
        elif self.mode_lecture == "BD":
            self.previous_page()

    def handle_right_key(self, event=None):

        if self.mode_lecture == "Manga":
            self.previous_page()
        elif self.mode_lecture == "BD":
            self.next_page()

    # --------------------------------
    # CHANGE READING MODE
    # --------------------------------

    def change_reading_mode(self, event=None):

        new_mode = self.mode_var.get()

        if new_mode not in ("Manga", "BD", "Webtoon"):
            return

        if new_mode == self.mode_lecture:
            return

        self.save_progress()

        try:
            modifier_mode_lecture(
                self.cbz_path,
                new_mode
            )

            self.mode_lecture = new_mode
            self.update_interface_for_mode()

        except Exception as error:

            messagebox.showerror(
                "Mode error",
                str(error)
            )

            self.mode_var.set(self.mode_lecture)

    # --------------------------------
    # UPDATE INTERFACE FOR MODE
    # --------------------------------

    def update_interface_for_mode(self):

        if self.closed or not self.engine:
            return

        if self.after_id:
            try:
                self.window.after_cancel(self.after_id)
            except tk.TclError:
                pass

            self.after_id = None

        if self.mode_lecture == "Webtoon":

            self.page_label.pack_forget()
            self.webtoon_frame.pack(
                fill="both",
                expand=True
            )

            self.previous_button.config(state="disabled")
            self.next_button.config(state="disabled")

            self.start_webtoon_loading()

        else:

            self.webtoon_frame.pack_forget()

            self.page_label.pack(expand=True)

            self.previous_button.config(
                text=(
                    "Previous →"
                    if self.mode_lecture == "Manga"
                    else "← Previous"
                )
            )

            self.next_button.config(
                text=(
                    "← Next"
                    if self.mode_lecture == "Manga"
                    else "Next →"
                )
            )

            self.update_page()

    # --------------------------------
    # UPDATE READING PROGRESS
    # --------------------------------

    def update_progress(self):

        if not self.engine:
            return

        total_pages = self.engine.total_pages

        if total_pages == 0:
            return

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
    # UPDATE NORMAL PAGE
    # --------------------------------

    def update_page(self):

        if self.closed or not self.engine:
            return

        if self.mode_lecture == "Webtoon":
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
    # REQUEST NORMAL PAGE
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
    # CHECK NORMAL PAGE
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
    # WEBTOON CONTINUOUS SCROLLING
    # --------------------------------

    def start_webtoon_loading(self):

        if self.closed or not self.engine:
            return

        self.webtoon_loading = True

        for widget in self.webtoon_content.winfo_children():
            widget.destroy()

        self.webtoon_images.clear()

        self.webtoon_canvas.yview_moveto(0)

        self.page_counter.config(
            text=f"Loading 0 / {self.engine.total_pages}"
        )

        self.request_webtoon_page(0)

    def request_webtoon_page(self, index):

        if self.closed or not self.engine:
            return

        if index >= self.engine.total_pages:

            self.webtoon_loading = False

            self.page_counter.config(
                text=f"{self.engine.total_pages} / {self.engine.total_pages}"
            )

            self.update_progress()
            return

        width = max(
            300,
            self.webtoon_canvas.winfo_width() - 30
        )

        self.webtoon_width = int(width * self.zoom)
        self.webtoon_height = 10000

        self.engine.demander(
            index,
            self.webtoon_width,
            self.webtoon_height
        )

        self.check_webtoon_page(index)

    def check_webtoon_page(self, index):

        if self.closed or not self.engine:
            return

        try:
            page = self.engine.page_prete(
                index,
                self.webtoon_width,
                self.webtoon_height
            )

            if page is None:

                self.after_id = self.window.after(
                    50,
                    lambda: self.check_webtoon_page(index)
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

            photo = ImageTk.PhotoImage(display_page)

            page_label = tk.Label(
                self.webtoon_content,
                image=photo,
                bg="#333333",
                bd=0
            )

            page_label.image = photo

            page_label.pack(
                pady=5,
                anchor="center"
            )

            self.webtoon_images.append(photo)

            self.page_counter.config(
                text=f"{index + 1} / {self.engine.total_pages}"
            )

            self.update_webtoon_scrollregion()

            # Restore the saved position once its page is loaded.
            if index == self.webtoon_saved_position:
                self.window.after_idle(
                    lambda: self.webtoon_canvas.yview_moveto(
                        index / max(1, self.engine.total_pages)
                    )
                )

            self.after_id = self.window.after(
                10,
                lambda: self.request_webtoon_page(index + 1)
            )

        except Exception as error:

            tk.Label(
                self.webtoon_content,
                text=f"Could not load page {index + 1}: {error}",
                bg="#333333",
                fg="white"
            ).pack(pady=10)

            self.after_id = self.window.after(
                10,
                lambda: self.request_webtoon_page(index + 1)
            )

    # --------------------------------
    # WEBTOON SCROLL HELPERS
    # --------------------------------

    def update_webtoon_scrollregion(self, event=None):

        self.webtoon_canvas.configure(
            scrollregion=self.webtoon_canvas.bbox("all")
        )

    def resize_webtoon_content(self, event):

        self.webtoon_canvas.itemconfigure(
            self.webtoon_window_id,
            width=event.width
        )

    def webtoon_mousewheel(self, event):

        if self.mode_lecture == "Webtoon":
            self.webtoon_canvas.yview_scroll(
                int(-1 * (event.delta / 120)),
                "units"
            )

    def on_webtoon_scroll(self, event=None):

        if self.mode_lecture != "Webtoon" or not self.engine:
            return

        total_pages = self.engine.total_pages

        if total_pages == 0:
            return

        position = self.webtoon_canvas.yview()[0]

        self.current_page = min(
            total_pages - 1,
            max(0, int(position * total_pages))
        )

        self.page_counter.config(
            text=f"{self.current_page + 1} / {total_pages}"
        )

        self.update_progress()

    # --------------------------------
    # NEXT PAGE
    # --------------------------------

    def next_page(self):

        if (
            self.engine
            and self.mode_lecture != "Webtoon"
            and self.current_page < self.engine.total_pages - 1
        ):

            self.current_page += 1
            self.save_progress()
            self.update_page()

    # --------------------------------
    # PREVIOUS PAGE
    # --------------------------------

    def previous_page(self):

        if (
            self.engine
            and self.mode_lecture != "Webtoon"
            and self.current_page > 0
        ):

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

        if self.mode_lecture == "Webtoon":
            self.start_webtoon_loading()
        else:
            self.update_page()

    def zoom_out(self):

        self.zoom = max(
            0.4,
            self.zoom - 0.2
        )

        if self.mode_lecture == "Webtoon":
            self.start_webtoon_loading()
        else:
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

        self.window.unbind_all("<MouseWheel>")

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
        "Sample Comic",
        "BD"
    )

    root.mainloop()
