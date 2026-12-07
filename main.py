"""Punto de entrada de Mirage Controller."""

import customtkinter as ctk

from mirage.app import MirageController


def main():
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    MirageController(root)
    root.mainloop()


if __name__ == "__main__":
    main()
