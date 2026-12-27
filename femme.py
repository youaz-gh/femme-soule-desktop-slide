import ctypes
import sys
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path

from PIL import Image, ImageChops, ImageSequence, ImageTk

GIF_PATH = Path(__file__).with_name("slide.gif")
START_X = 2000
END_X = -500
SPEED = 50
BOTTOM_MARGIN = -120
WHITE_THRESHOLD = 240
SCALE = 0.8

KEY_RGB = (255, 0, 254)
KEY_HEX = "#ff00fe"


def get_work_area():
    rect = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)
    return rect.left, rect.top, rect.right, rect.bottom


def key_out_white(frame):
    rgba = frame.convert("RGBA")
    if SCALE != 1.0:
        size = (max(1, round(rgba.width * SCALE)), max(1, round(rgba.height * SCALE)))
        rgba = rgba.resize(size, Image.NEAREST)

    r, g, b, a = rgba.split()
    darkest = ImageChops.darker(ImageChops.darker(r, g), b)
    white = darkest.point(lambda v: 255 if v >= WHITE_THRESHOLD else 0)
    clear = a.point(lambda v: 255 if v < 128 else 0)

    out = rgba.convert("RGB")
    out.paste(KEY_RGB, mask=ImageChops.lighter(white, clear))
    return out


def load_frames():
    frames, delays = [], []
    with Image.open(GIF_PATH) as gif:
        for frame in ImageSequence.Iterator(gif):
            delays.append(max(20, frame.info.get("duration") or 100))
            frames.append(key_out_white(frame))
    return frames, delays


def main():
    if sys.platform != "win32":
        sys.exit("This script is made for Windows.")
    if not GIF_PATH.exists():
        sys.exit(f"Picture not found: {GIF_PATH}")

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        ctypes.windll.user32.SetProcessDPIAware()

    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-transparentcolor", KEY_HEX)
    root.config(bg=KEY_HEX)

    frames, delays = load_frames()
    images = [ImageTk.PhotoImage(f) for f in frames]
    width, height = frames[0].size

    label = tk.Label(root, image=images[0], bg=KEY_HEX, bd=0, highlightthickness=0)
    label.pack()
    label.bind("<Button-3>", lambda e: root.destroy())

    left, _, right, bottom = get_work_area()
    start_x = right - width if START_X is None else START_X
    end_x = left if END_X is None else END_X
    direction = -1 if end_x < start_x else 1
    print(f"Sliding from x={start_x} to x={end_x} (screen: {left} to {right})")
    y = bottom - height - BOTTOM_MARGIN

    x = float(start_x)
    last_time = time.perf_counter()

    def move():
        nonlocal x, last_time
        now = time.perf_counter()
        x += direction * SPEED * (now - last_time)
        last_time = now

        if (x - end_x) * direction >= 0:
            x = float(start_x)

        root.geometry(f"{width}x{height}+{round(x)}+{y}")
        root.after(15, move)

    def animate(index=0):
        label.config(image=images[index])
        root.after(delays[index], animate, (index + 1) % len(images))

    def keep_alive():
        root.after(200, keep_alive)

    move()
    animate()
    keep_alive()

    try:
        root.mainloop()
    except KeyboardInterrupt:
        root.destroy()


if __name__ == "__main__":
    main()
