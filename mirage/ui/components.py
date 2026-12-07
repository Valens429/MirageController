"""Piezas visuales reutilizables con el estilo de Mirage."""

import customtkinter as ctk

from mirage.ui import theme as T

# Color de texto y de fondo para la etiqueta de cada nivel de permiso
ROLE_CHIP = {
    "all": (T.SAFE, T.SAFE_DIM),
    "sub": (T.ACCENT, T.ACCENT_DIM),
    "mod": (T.WARN, T.WARN_DIM),
    "broadcaster": (T.PURPLE, T.PURPLE_DIM),
}

_BUTTON_STYLES = {
    "primary": dict(fg_color=T.ACCENT, hover_color=T.ACCENT_HOVER, text_color=T.ON_ACCENT),
    "ghost": dict(fg_color="transparent", hover_color=T.HOVER, text_color=T.TEXT,
                  border_width=1, border_color=T.BORDER),
    "subtle": dict(fg_color=T.HOVER, hover_color=T.HOVER_STRONG, text_color=T.TEXT),
    "danger": dict(fg_color=T.DANGER, hover_color="#FB7185", text_color="#FFFFFF"),
    "danger_ghost": dict(fg_color="transparent", hover_color=T.DANGER_DIM, text_color=T.DANGER,
                         border_width=1, border_color=T.DANGER_BORDER),
}


def label(parent, text="", size=13, weight="normal", color=None, **kw):
    kw.setdefault("height", 0)
    return ctk.CTkLabel(parent, text=text, font=T.font(size, weight),
                        text_color=color or T.TEXT, **kw)


def card(parent, **kw):
    opts = dict(fg_color=T.CARD, corner_radius=T.RADIUS, border_width=1, border_color=T.BORDER)
    opts.update(kw)
    return ctk.CTkFrame(parent, **opts)


def button(parent, text, command=None, kind="primary", **kw):
    opts = dict(text=text, command=command, font=T.font(13, "bold"), corner_radius=10, height=36)
    opts.update(_BUTTON_STYLES[kind])
    opts.update(kw)
    return ctk.CTkButton(parent, **opts)


def switch(parent, variable, command=None):
    return ctk.CTkSwitch(parent, text="", variable=variable, command=command,
                         width=46, switch_width=40, switch_height=20,
                         progress_color=T.ACCENT, button_color="#FFFFFF",
                         button_hover_color="#E5E7EB", fg_color="#2A3445")


def segmented(parent, values, variable=None, command=None):
    return ctk.CTkSegmentedButton(parent, values=values, variable=variable, command=command,
                                  font=T.font(12, "bold"), height=34, corner_radius=10,
                                  fg_color=T.CARD_ALT, selected_color=T.ACCENT_SOLID,
                                  selected_hover_color="#06B6D4", unselected_color=T.HOVER,
                                  unselected_hover_color=T.HOVER_STRONG, text_color="#FFFFFF")


def slider(parent, from_, to, command=None, steps=None):
    return ctk.CTkSlider(parent, from_=from_, to=to, number_of_steps=steps or (to - from_),
                         command=command, progress_color=T.ACCENT, button_color=T.ACCENT,
                         button_hover_color=T.ACCENT_HOVER, fg_color="#2A3445")


def entry(parent, **kw):
    opts = dict(fg_color=T.CARD_ALT, border_color=T.BORDER, border_width=1, text_color=T.TEXT,
                placeholder_text_color=T.FAINT, height=36, corner_radius=10, font=T.font(13))
    opts.update(kw)
    return ctk.CTkEntry(parent, **opts)


def badge(parent, text, size=48, fg=T.ACCENT, bg=T.ACCENT_DIM, font_size=20):
    """Círculo con un símbolo adentro (tamaño exacto, siempre redondo)."""
    frame = ctk.CTkFrame(parent, width=size, height=size, corner_radius=size // 2, fg_color=bg)
    frame.pack_propagate(False)
    frame.grid_propagate(False)
    inner = ctk.CTkLabel(frame, text=text, font=T.font(font_size), text_color=fg, fg_color="transparent",
                         width=0, height=0)
    inner.place(relx=0.5, rely=0.5, anchor="center")
    frame.symbol = inner
    return frame


def chip(parent, text, fg=T.MUTED, bg=T.HOVER):
    return ctk.CTkLabel(parent, text=f"  {text}  ", font=T.font(11, "bold"), text_color=fg,
                        fg_color=bg, corner_radius=8, height=22)


def role_chip(parent, text, role):
    fg, bg = ROLE_CHIP.get(role, (T.MUTED, T.HOVER))
    return chip(parent, text, fg, bg)


def page_header(parent, title, subtitle=""):
    """Título + subtítulo a la izquierda y un espacio (header.actions) para botones a la derecha."""
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    frame.grid_columnconfigure(0, weight=1)
    label(frame, title, 26, "bold", anchor="w").grid(row=0, column=0, sticky="w")
    if subtitle:
        label(frame, subtitle, 13, color=T.MUTED, anchor="w").grid(row=1, column=0, sticky="w", pady=(2, 0))
    frame.actions = ctk.CTkFrame(frame, fg_color="transparent", width=0, height=0)
    frame.actions.grid(row=0, column=1, rowspan=2, sticky="e")
    return frame


def section_title(parent, text, count=None):
    row = ctk.CTkFrame(parent, fg_color="transparent")
    label(row, text, 15, "bold").pack(side="left")
    if count is not None:
        chip(row, str(count)).pack(side="left", padx=8)
    return row
