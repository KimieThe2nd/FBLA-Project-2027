"""Light/dark theme tokens and the stylesheet builder.

style_template.qss contains ${token} placeholders (string.Template syntax).
Each theme is a flat dict of token -> color/size value. Building the
stylesheet is just substituting one dict into the same template, so light
and dark stay structurally identical and can't drift apart.
"""

import os
from string import Template

from core.enums import Theme

STYLES_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(STYLES_DIR, "style_template.qss")

LIGHT_TOKENS = {
    "bg": "#F6F7FB",
    "surface": "#FFFFFF",
    "surface_alt": "#F0F2F7",
    "border": "#E2E6ED",
    "text_primary": "#101B2D",
    "text_secondary": "#54607A",
    "text_muted": "#8691A8",
    "navy": "#0B1F3A",
    "navy_hover": "#132B4D",
    "teal": "#15998C",
    "teal_hover": "#117F74",
    "teal_pressed": "#0D6A61",
    "coral": "#E8734A",
    "success": "#1E9E6B",
    "warning": "#C98A1F",
    "error": "#D2483B",
    "on_navy": "#FFFFFF",
    "on_teal": "#FFFFFF",
    "input_bg": "#FFFFFF",
    "nav_bg": "#0B1F3A",
}

DARK_TOKENS = {
    "bg": "#0B1220",
    "surface": "#121B2D",
    "surface_alt": "#172135",
    "border": "#243049",
    "text_primary": "#EDF1F8",
    "text_secondary": "#A8B3C7",
    "text_muted": "#6E7993",
    "navy": "#0B1220",
    "navy_hover": "#172135",
    "teal": "#2BC2B0",
    "teal_hover": "#25A897",
    "teal_pressed": "#1E8B7D",
    "coral": "#F08A5D",
    "success": "#34C98B",
    "warning": "#E0A83D",
    "error": "#E36A5C",
    "on_navy": "#EDF1F8",
    "on_teal": "#0B1220",
    "input_bg": "#172135",
    "nav_bg": "#060B14",
}

_TOKENS_BY_THEME = {Theme.LIGHT: LIGHT_TOKENS, Theme.DARK: DARK_TOKENS}


def build_stylesheet(theme: Theme) -> str:
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as fh:
        template = Template(fh.read())
    return template.substitute(_TOKENS_BY_THEME[theme])
