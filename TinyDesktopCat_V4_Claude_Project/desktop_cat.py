import math
import random
import sys
import time
import socket
import threading
import queue
import io
import zipfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from PIL import Image, ImageChops, ImageDraw, ImageOps, ImageTk

# Tiny Desktop Cat v4 — smoother walk cycle + hide/show launcher
# Klik kiri: elus | Drag: pindahkan | Klik kanan: menu

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
ASSET_BUNDLE = BASE_DIR / "assets_bundle.zip"

WINDOW_W = 112
WINDOW_H = 112
CAT_MAX_W = 96
CAT_MAX_H = 86
TRANSPARENT_KEY = "#ff00ff"

# Gerak diproses mendekati 60 FPS; frame sprite 20 FPS agar tetap ringan.
MOVE_TICK_MS = 16
WALK_FRAME_MS = 52
IDLE_FRAME_MS = 90
WALK_SPEED = 138.0  # pixel per second
ACTIVATION_HOST = "127.0.0.1"
ACTIVATION_PORT = 49371
ACTIVATION_TOKEN = b"TINY_DESKTOP_CAT_V4_SHOW"

POSE_FILES = {
    "sit_front": "sit_front.png",
    "sit_side": "sit_side.png",
    "sit_back": "sit_back.png",
    "sit_back_dot": "sit_back_dot.png",
    "stand": "stand.png",
    "crouch": "crouch.png",
    "sleep": "sleep.png",
    "walk_left": "walk_left.png",
}


class DesktopCat:
    def __init__(self, root, activation_server=None):
        self.root = root
        self.activation_server = activation_server
        self.shutdown_event = threading.Event()
        self.ui_commands = queue.Queue()
        self.is_hidden = False
        self.root.title("Tiny Desktop Cat")
        self.root.overrideredirect(True)
        self.root.configure(bg=TRANSPARENT_KEY)

        try:
            self.root.wm_attributes("-transparentcolor", TRANSPARENT_KEY)
        except tk.TclError:
            self.root.attributes("-alpha", 0.97)

        self.root.wm_attributes("-topmost", True)
        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()
        self.x = max(8, self.screen_w - WINDOW_W - 28)
        self.y = max(8, self.screen_h - WINDOW_H - 82)
        self.root.geometry(f"{WINDOW_W}x{WINDOW_H}+{self.x}+{self.y}")

        self.canvas = tk.Canvas(
            self.root,
            width=WINDOW_W,
            height=WINDOW_H,
            bg=TRANSPARENT_KEY,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self.canvas.pack(fill="both", expand=True)

        self.images = {}
        self.walk_frames_left = []
        self.walk_frames_right = []
        self.idle_frames = []
        self._load_images()

        self.current_pose = "sit_front"
        self.is_moving = False
        self.is_sleeping = False
        self.direction = 1
        self.target_x = self.x
        self.walk_frame_index = 0
        self.idle_frame_index = 0

        self.auto_var = tk.BooleanVar(value=True)
        self.auto_after = None
        self.move_after = None
        self.walk_anim_after = None
        self.idle_anim_after = None
        self.bubble_after = None
        self.bubble_items = []

        self.walk_start_x = self.x
        self.walk_start_time = 0.0
        self.walk_duration = 1.0

        self.drag_origin = None
        self.window_origin = None
        self.dragged = False

        self.cat_item = self.canvas.create_image(
            WINDOW_W // 2,
            WINDOW_H - 3,
            image=self.images["sit_front"],
            anchor="s",
        )

        self._build_menu()
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Button-3>", self.show_menu)
        self.canvas.bind("<Button-2>", self.show_menu)
        self.root.bind("<Escape>", lambda _event: self.hide_cat())
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

        self._start_idle_animation()
        self._schedule_auto(1800)
        if self.activation_server is not None:
            threading.Thread(
                target=self._activation_server_loop,
                args=(self.activation_server,),
                daemon=True,
                name="TinyDesktopCat-Activation",
            ).start()
        self.root.after(120, self._poll_ui_commands)

    def _activation_server_loop(self, server):
        while not self.shutdown_event.is_set():
            try:
                conn, _address = server.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                with conn:
                    payload = conn.recv(128)
                    if payload == ACTIVATION_TOKEN:
                        conn.sendall(b"OK")
                        self.ui_commands.put("show")
            except OSError:
                continue

    def _poll_ui_commands(self):
        if self.shutdown_event.is_set():
            return
        try:
            while True:
                command = self.ui_commands.get_nowait()
                if command == "show":
                    self.show_cat()
                elif command == "hide":
                    self.hide_cat()
                elif command == "exit":
                    self.quit_app()
                    return
        except queue.Empty:
            pass
        try:
            self.root.after(120, self._poll_ui_commands)
        except tk.TclError:
            pass

    def show_cat(self):
        if self.shutdown_event.is_set():
            return
        self.is_hidden = False
        self.root.deiconify()
        self.root.wm_attributes("-topmost", True)
        self.root.lift()
        try:
            self.root.focus_force()
        except tk.TclError:
            pass
        if self.current_pose == "sit_front" and not self.is_moving:
            self._start_idle_animation()
        if self.auto_var.get() and not self.is_sleeping:
            self._schedule_auto(1200)

    def hide_cat(self):
        if self.is_hidden or self.shutdown_event.is_set():
            return
        self.is_hidden = True
        self._cancel("auto_after")
        self._cancel("bubble_after")
        self._hide_bubble()
        was_walking = self.is_moving
        self._stop_movement()
        if was_walking:
            self.current_pose = "sit_front"
            self.is_sleeping = False
            self.canvas.itemconfigure(self.cat_item, image=self.images["sit_front"])
        self.root.withdraw()

    def toggle_visibility(self):
        if self.is_hidden:
            self.show_cat()
        else:
            self.hide_cat()

    def quit_app(self):
        if self.shutdown_event.is_set():
            return
        self.shutdown_event.set()
        self._cancel("auto_after")
        self._cancel("move_after")
        self._cancel("walk_anim_after")
        self._cancel("idle_anim_after")
        self._cancel("bubble_after")
        if self.activation_server is not None:
            try:
                self.activation_server.close()
            except OSError:
                pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def _load_images(self):
        if not ASSET_BUNDLE.exists():
            raise FileNotFoundError(f"Asset bundle tidak ditemukan: {ASSET_BUNDLE}")

        # Semua sprite dikemas dalam satu arsip agar project mudah diunggah
        # sebagai paket kecil. Gambar dibaca langsung dari ZIP tanpa ekstraksi.
        with zipfile.ZipFile(ASSET_BUNDLE, "r") as bundle:
            for key, filename in POSE_FILES.items():
                try:
                    raw = bundle.read(filename)
                except KeyError as exc:
                    raise FileNotFoundError(
                        f"Asset tidak ditemukan di assets_bundle.zip: {filename}"
                    ) from exc
                img = Image.open(io.BytesIO(raw)).convert("RGBA")
                img.thumbnail((CAT_MAX_W, CAT_MAX_H), Image.Resampling.LANCZOS)
                self.images[key] = ImageTk.PhotoImage(img)

            frame_names = sorted(
                name for name in bundle.namelist()
                if name.startswith("walk_cycle/frame_") and name.lower().endswith(".png")
            )
            if len(frame_names) < 8:
                raise FileNotFoundError(
                    "Walk cycle di assets_bundle.zip membutuhkan minimal 8 frame."
                )

            self.walk_frames_left = []
            self.walk_frames_right = []
            for name in frame_names:
                frame = Image.open(io.BytesIO(bundle.read(name))).convert("RGBA")
                frame.thumbnail((CAT_MAX_W, CAT_MAX_H), Image.Resampling.LANCZOS)
                self.walk_frames_left.append(ImageTk.PhotoImage(frame))
                self.walk_frames_right.append(
                    ImageTk.PhotoImage(ImageOps.mirror(frame))
                )

            sitting = Image.open(
                io.BytesIO(bundle.read("sit_front.png"))
            ).convert("RGBA")

        idle_frames = self._make_idle_tail_frames(sitting)
        self.idle_frames = [ImageTk.PhotoImage(frame) for frame in idle_frames]

    @staticmethod
    def _make_wagged_sprite(source, polygon, root_x, tip_x, amplitude, phase):
        """Bengkokkan ekor per kolom supaya pangkal tetap menempel ke badan."""
        width, height = source.size
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).polygon(polygon, fill=255)

        alpha = source.getchannel("A")
        base = source.copy()
        base.putalpha(ImageChops.subtract(alpha, mask))

        tail = source.copy()
        tail.putalpha(ImageChops.multiply(alpha, mask))

        # Geser tiap kolom ekor secara bertahap. Pangkal hampir tidak bergerak,
        # sementara ujung ekor bergerak lebih jauh sehingga terlihat melengkung.
        warped = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        for x in range(width):
            t = max(0.0, min(1.0, (x - root_x) / max(1, tip_x - root_x)))
            dy = round(amplitude * (t ** 1.25) * math.sin(phase))
            if dy >= 0:
                if dy < height:
                    column = tail.crop((x, 0, x + 1, height - dy))
                    warped.paste(column, (x, dy))
            else:
                if -dy < height:
                    column = tail.crop((x, -dy, x + 1, height))
                    warped.paste(column, (x, 0))

        result = base.copy()
        result.alpha_composite(warped)
        return result

    def _make_idle_tail_frames(self, source):
        # Ekor pada pose duduk berada di kanan bawah gambar.
        tail_polygon = [
            (178, 323), (185, 312), (199, 303), (218, 298),
            (239, 302), (257, 313), (266, 326), (265, 338),
            (250, 344), (229, 343), (208, 339), (190, 337),
            (180, 333),
        ]

        frames = []
        count = 10
        for i in range(count):
            phase = (2.0 * math.pi * i) / count
            frame = self._make_wagged_sprite(
                source,
                tail_polygon,
                root_x=178,
                tip_x=266,
                amplitude=14,
                phase=phase,
            )
            thumb = frame.copy()
            thumb.thumbnail((64, 86), Image.Resampling.NEAREST)
            canvas = Image.new("RGBA", (96, 90), (0, 0, 0, 0))
            canvas.alpha_composite(thumb, ((96 - thumb.width) // 2, 2))
            frames.append(canvas)
        return frames

    def _build_menu(self):
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="🐾 Jalan sekarang", command=self.walk_once)
        self.menu.add_checkbutton(
            label="Jalan otomatis",
            variable=self.auto_var,
            command=self.toggle_auto,
        )
        self.menu.add_separator()
        self.menu.add_command(label="Duduk", command=lambda: self.set_pose("sit_front"))
        self.menu.add_command(label="Berdiri", command=lambda: self.set_pose("stand"))
        self.menu.add_command(label="Tidur", command=self.go_to_sleep)
        self.menu.add_command(label="Bangun", command=self.wake_up)
        self.menu.add_separator()
        self.menu.add_command(label="Pindah ke pojok kanan bawah", command=self.move_bottom_right)
        self.menu.add_separator()
        self.menu.add_command(
            label="Sembunyikan (klik ikon desktop untuk tampilkan lagi)",
            command=self.hide_cat,
        )
        self.menu.add_command(label="Keluar aplikasi", command=self.quit_app)

    def _cancel(self, attr):
        callback_id = getattr(self, attr)
        if callback_id is not None:
            try:
                self.root.after_cancel(callback_id)
            except tk.TclError:
                pass
            setattr(self, attr, None)

    def _stop_movement(self):
        self.is_moving = False
        self._cancel("move_after")
        self._cancel("walk_anim_after")
        self._cancel("idle_anim_after")

    def _start_idle_animation(self):
        self._cancel("idle_anim_after")
        if self.current_pose != "sit_front" or self.is_moving or self.is_sleeping:
            return
        self.idle_frame_index = 0
        self._animate_idle()

    def _animate_idle(self):
        if self.current_pose != "sit_front" or self.is_moving or self.is_sleeping:
            self.idle_anim_after = None
            return
        if self.idle_frames:
            self.canvas.itemconfigure(
                self.cat_item,
                image=self.idle_frames[self.idle_frame_index],
            )
            self.idle_frame_index = (self.idle_frame_index + 1) % len(self.idle_frames)
        self.idle_anim_after = self.root.after(IDLE_FRAME_MS, self._animate_idle)

    def set_pose(self, pose):
        self._stop_movement()
        if pose not in self.images:
            return
        self.current_pose = pose
        self.is_sleeping = pose == "sleep"
        self.canvas.itemconfigure(self.cat_item, image=self.images[pose])
        if pose == "sit_front":
            self._start_idle_animation()

    def show_bubble(self, message, duration=1800):
        self._cancel("bubble_after")
        for item in self.bubble_items:
            self.canvas.delete(item)
        self.bubble_items.clear()

        short_message = message[:22]
        bg = self.canvas.create_oval(
            3, 2, WINDOW_W - 3, 25,
            fill="#fff7e9",
            outline="#8a6246",
            width=1,
        )
        txt = self.canvas.create_text(
            WINDOW_W // 2,
            13,
            text=short_message,
            fill="#5b3b2c",
            font=("Segoe UI", 7, "bold"),
            width=WINDOW_W - 14,
        )
        self.bubble_items.extend([bg, txt])
        self.bubble_after = self.root.after(duration, self._hide_bubble)

    def _hide_bubble(self):
        for item in self.bubble_items:
            self.canvas.delete(item)
        self.bubble_items.clear()
        self.bubble_after = None

    def pet_cat(self):
        if self.is_sleeping:
            self.set_pose("sit_front")
            self.show_bubble("Meong! Bangun 😺")
        else:
            self.set_pose("sit_front")
            self.show_bubble(random.choice([
                "Purr... enak!",
                "Meong! Hai kamu!",
                "Semangat kerja!",
                "Miawww~",
            ]))
            if self.auto_var.get():
                self._schedule_auto(random.randint(2500, 5000))

    def on_press(self, event):
        self.drag_origin = (event.x_root, event.y_root)
        self.window_origin = (self.root.winfo_x(), self.root.winfo_y())
        self.dragged = False

    def on_drag(self, event):
        if not self.drag_origin or not self.window_origin:
            return
        dx = event.x_root - self.drag_origin[0]
        dy = event.y_root - self.drag_origin[1]
        if abs(dx) + abs(dy) > 4:
            self.dragged = True
        if self.dragged:
            self._stop_movement()
            self.current_pose = "sit_front"
            self.is_sleeping = False
            self.canvas.itemconfigure(self.cat_item, image=self.images["sit_front"])
            self.x = self.window_origin[0] + dx
            self.y = self.window_origin[1] + dy
            self.x = max(0, min(self.screen_w - WINDOW_W, self.x))
            self.y = max(0, min(self.screen_h - WINDOW_H, self.y))
            self.root.geometry(f"+{int(self.x)}+{int(self.y)}")

    def on_release(self, _event):
        if not self.dragged:
            self.pet_cat()
        else:
            self._start_idle_animation()
            if self.auto_var.get() and not self.is_sleeping:
                self._schedule_auto(1800)
        self.drag_origin = None
        self.window_origin = None

    def show_menu(self, event):
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def go_to_sleep(self):
        self.auto_var.set(False)
        self._cancel("auto_after")
        self.set_pose("sleep")
        self.show_bubble("Zzz... 😴", 2200)

    def wake_up(self):
        self.set_pose("sit_front")
        self.show_bubble("Sudah bangun! 😺")

    def walk_once(self):
        self.auto_var.set(False)
        self._cancel("auto_after")
        self.is_sleeping = False
        self._begin_walk()

    def toggle_auto(self):
        if self.auto_var.get():
            self.is_sleeping = False
            if self.current_pose == "sleep":
                self.set_pose("sit_front")
            self.show_bubble("Aku jalan-jalan ya!")
            self._schedule_auto(900)
        else:
            self._cancel("auto_after")
            self._stop_movement()
            self.current_pose = "sit_front"
            self.is_sleeping = False
            self.canvas.itemconfigure(self.cat_item, image=self.images["sit_front"])
            self._start_idle_animation()
            self.show_bubble("Oke, istirahat dulu")

    def _schedule_auto(self, delay):
        self._cancel("auto_after")
        if self.auto_var.get() and not self.is_sleeping:
            self.auto_after = self.root.after(delay, self._auto_walk)

    def _auto_walk(self):
        self.auto_after = None
        if self.auto_var.get() and not self.is_sleeping and not self.is_moving:
            self._begin_walk()

    def _begin_walk(self):
        self._stop_movement()
        self.is_sleeping = False
        min_x = 8
        max_x = max(min_x, self.screen_w - WINDOW_W - 8)
        current_x = self.root.winfo_x()
        possible_target = random.randint(min_x, max_x)
        if abs(possible_target - current_x) < 150:
            possible_target = max_x if current_x < self.screen_w // 2 else min_x

        self.walk_start_x = float(current_x)
        self.target_x = float(possible_target)
        self.direction = 1 if self.target_x >= current_x else -1
        self.walk_start_time = time.monotonic()
        distance = abs(self.target_x - self.walk_start_x)
        self.walk_duration = max(0.9, distance / WALK_SPEED)
        self.walk_frame_index = 0
        self.current_pose = "walk"
        self.is_moving = True
        self._show_walk_frame()
        self._animate_walk()
        self._move_step()

    def _show_walk_frame(self):
        frames = self.walk_frames_right if self.direction > 0 else self.walk_frames_left
        if frames:
            self.canvas.itemconfigure(self.cat_item, image=frames[self.walk_frame_index])

    def _animate_walk(self):
        if not self.is_moving:
            self.walk_anim_after = None
            return
        self.walk_frame_index = (self.walk_frame_index + 1) % len(self.walk_frames_left)
        self._show_walk_frame()
        self.walk_anim_after = self.root.after(WALK_FRAME_MS, self._animate_walk)

    def _move_step(self):
        if not self.is_moving:
            self.move_after = None
            return

        elapsed = time.monotonic() - self.walk_start_time
        t = max(0.0, min(1.0, elapsed / self.walk_duration))
        # Smoothstep: akselerasi dan deselerasi lembut, tidak berhenti mendadak.
        eased = t * t * (3.0 - 2.0 * t)
        current_x = self.walk_start_x + (self.target_x - self.walk_start_x) * eased
        self.x = current_x
        self.root.geometry(f"+{int(round(self.x))}+{int(self.y)}")

        if t >= 1.0:
            self.x = self.target_x
            self.root.geometry(f"+{int(round(self.x))}+{int(self.y)}")
            self._stop_movement()
            pose = random.choice(["sit_front", "stand", "crouch"])
            self.set_pose(pose)
            if self.auto_var.get():
                self._schedule_auto(random.randint(2800, 6200))
            return

        self.move_after = self.root.after(MOVE_TICK_MS, self._move_step)

    def move_bottom_right(self):
        self._stop_movement()
        self.x = max(8, self.screen_w - WINDOW_W - 18)
        self.y = max(8, self.screen_h - WINDOW_H - 70)
        self.root.geometry(f"+{int(self.x)}+{int(self.y)}")
        self.set_pose("sit_front")
        if self.auto_var.get():
            self._schedule_auto(1200)


def acquire_single_instance():
    """Bind one of several localhost ports, or signal the running cat to show."""
    for port in range(ACTIVATION_PORT, ACTIVATION_PORT + 10):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            server.bind((ACTIVATION_HOST, port))
            server.listen(4)
            server.settimeout(0.5)
            return server, False
        except OSError:
            server.close()
            try:
                with socket.create_connection((ACTIVATION_HOST, port), timeout=0.35) as client:
                    client.sendall(ACTIVATION_TOKEN)
                    if client.recv(16) == b"OK":
                        return None, True
            except OSError:
                continue
    return None, False


def main():
    activation_server, already_running = acquire_single_instance()
    if already_running:
        return

    root = tk.Tk()
    try:
        DesktopCat(root, activation_server=activation_server)
        root.mainloop()
    except Exception as exc:
        try:
            messagebox.showerror("Tiny Desktop Cat", str(exc))
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass
    finally:
        if activation_server is not None:
            try:
                activation_server.close()
            except OSError:
                pass


if __name__ == "__main__":
    main()
