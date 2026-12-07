"""Punto de entrada de Mirage Controller."""

import os

import customtkinter as ctk

from mirage.app import MirageController
from mirage.constants import ICON_FILE


def main():
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    MirageController(root)
    if os.path.exists(ICON_FILE):
        # CustomTkinter pone su ícono por defecto unos 200 ms después de abrir; lo pisamos después.
        root.after(300, lambda: root.iconbitmap(ICON_FILE))
    root.mainloop()


if __name__ == "__main__":
    main()
