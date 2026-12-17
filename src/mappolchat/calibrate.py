"""Let the user drag a rectangle around the minimap once."""

from __future__ import annotations

import numpy as np


def pick_region(window_img: np.ndarray) -> list[int] | None:
    """Show the game window screenshot and return the dragged [x, y, w, h]."""
    import tkinter as tk

    from PIL import Image, ImageTk

    root = tk.Tk()
    root.title("MappolChat: sleep een rechthoek om de minimap, druk dan op Enter")
    img = Image.fromarray(window_img)
    photo = ImageTk.PhotoImage(img)
    canvas = tk.Canvas(root, width=img.width, height=img.height, cursor="cross")
    canvas.pack()
    canvas.create_image(0, 0, image=photo, anchor="nw")

    state: dict = {"start": None, "rect": None, "result": None}

    def on_press(event):
        state["start"] = (event.x, event.y)
        if state["rect"]:
            canvas.delete(state["rect"])
        state["rect"] = canvas.create_rectangle(event.x, event.y, event.x, event.y, outline="#00ff66", width=2)

    def on_drag(event):
        if state["start"]:
            x0, y0 = state["start"]
            canvas.coords(state["rect"], x0, y0, event.x, event.y)

    def on_release(event):
        if state["start"]:
            x0, y0 = state["start"]
            x1, y1 = event.x, event.y
            state["result"] = [min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)]

    def on_enter(_event):
        root.destroy()

    def on_escape(_event):
        state["result"] = None
        root.destroy()

    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_drag)
    canvas.bind("<ButtonRelease-1>", on_release)
    root.bind("<Return>", on_enter)
    root.bind("<Escape>", on_escape)
    root.mainloop()

    result = state["result"]
    if not result or result[2] < 10 or result[3] < 10:
        return None
    return result
