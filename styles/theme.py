"""Light/dark design tokens and the stylesheet builder.

style_template.qss contains ${token} placeholders (string.Template syntax).
Each theme is a flat dict of token -> color/size value. Building the
stylesheet is just substituting one dict into the same template, so light
and dark stay structurally identical and can't drift apart.

`tokens()` exposes whichever theme is currently active so custom-painted
widgets (which QSS can't reach - QCircularProgress, Avatar, icons, the
Living Impact visual) can pick matching colors without every widget
needing the theme threaded through its constructor.
"""

import os
from string import Template

from core.enums import Theme

STYLES_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(STYLES_DIR, "style_template.qss")

LIGHT_TOKENS = {
    # Deliberately NOT equal to brand_dark here (unlike DARK_TOKENS) - the
    # hero/navbar/footer stay a fixed dark "brand moment" in both themes,
    # so in light mode they contrast against the page instead of blending.
    "bg": "#F7F9FC",
    "surface": "#FFFFFF",
    "surface_alt": "#F1F4F9",
    "elevated_surface": "#FFFFFF",
    "border": "#E5EAF1",
    "border_strong": "#D3DAE6",
    "text_primary": "#101828",
    "text_secondary": "#667085",
    "text_muted": "#98A2B3",
    "text_on_accent": "#FFFFFF",
    "brand_dark": "#0B1020",
    "brand_dark_alt": "#121A30",
    "on_brand_dark": "#F8FAFC",
    "on_brand_dark_muted": "#94A3B8",
    "accent": "#0D9488",
    "accent_hover": "#0B7F74",
    "accent_pressed": "#0A6F65",
    "accent_soft_bg": "rgba(13, 148, 136, 0.10)",
    "accent_border": "rgba(13, 148, 136, 0.35)",
    "accent_secondary": "#6366F1",
    "accent_secondary_soft_bg": "rgba(99, 102, 241, 0.10)",
    "success": "#15803D",
    "success_soft_bg": "rgba(21, 128, 61, 0.10)",
    "warning": "#B45309",
    "warning_soft_bg": "rgba(180, 83, 9, 0.10)",
    "error": "#B91C1C",
    "error_soft_bg": "rgba(185, 28, 28, 0.10)",
    "sidebar_bg": "#FFFFFF",
    "sidebar_border": "#E5EAF1",
    "sidebar_active_bg": "rgba(13, 148, 136, 0.08)",
    "sidebar_hover_bg": "#F1F4F9",
    "sidebar_text": "#475467",
    "sidebar_text_muted": "#98A2B3",
    "topbar_bg": "#FFFFFF",
    "topbar_border": "#E5EAF1",
    "input_bg": "#FFFFFF",
    "input_border": "#E5EAF1",
}

DARK_TOKENS = {
    # Matches brand_dark exactly: in dark mode the whole app is already the
    # same dark navy as the fixed-dark marketing chrome, so the hero/navbar
    # blend into the page instead of standing out the way they do in light mode.
    "bg": "#0B1020",
    "surface": "#111827",
    "surface_alt": "#16202E",
    "elevated_surface": "#182235",
    "border": "#1F2A3D",
    "border_strong": "#2A3650",
    "text_primary": "#F8FAFC",
    "text_secondary": "#94A3B8",
    "text_muted": "#64748B",
    "text_on_accent": "#0B1020",
    "brand_dark": "#0B1020",
    "brand_dark_alt": "#111827",
    "on_brand_dark": "#F8FAFC",
    "on_brand_dark_muted": "#94A3B8",
    "accent": "#5EEAD4",
    "accent_hover": "#4DD8C3",
    "accent_pressed": "#3FC2AE",
    "accent_soft_bg": "rgba(94, 234, 212, 0.12)",
    "accent_border": "rgba(94, 234, 212, 0.35)",
    "accent_secondary": "#818CF8",
    "accent_secondary_soft_bg": "rgba(129, 140, 248, 0.14)",
    "success": "#34D399",
    "success_soft_bg": "rgba(52, 211, 153, 0.12)",
    "warning": "#FBBF24",
    "warning_soft_bg": "rgba(251, 191, 36, 0.12)",
    "error": "#F87171",
    "error_soft_bg": "rgba(248, 113, 113, 0.12)",
    "sidebar_bg": "#111827",
    "sidebar_border": "#1F2A3D",
    "sidebar_active_bg": "rgba(94, 234, 212, 0.10)",
    "sidebar_hover_bg": "#182235",
    "sidebar_text": "#94A3B8",
    "sidebar_text_muted": "#64748B",
    "topbar_bg": "#111827",
    "topbar_border": "#1F2A3D",
    "input_bg": "#182235",
    "input_border": "#1F2A3D",
}

_TOKENS_BY_THEME = {Theme.LIGHT: LIGHT_TOKENS, Theme.DARK: DARK_TOKENS}
_active_theme = Theme.LIGHT


def set_active_theme(theme: Theme) -> None:
    global _active_theme
    _active_theme = theme


def active_theme() -> Theme:
    return _active_theme


def tokens() -> dict:
    """The currently active theme's token dict - for custom-painted
    widgets QSS can't reach."""
    return _TOKENS_BY_THEME[_active_theme]


def build_stylesheet(theme: Theme) -> str:
    # Must happen before returning the stylesheet string, not after: custom-
    # painted widgets (CircularProgress, Avatar, icons, Living Impact) read
    # tokens() live during their next paintEvent, which Qt triggers as soon
    # as the caller applies this stylesheet - so the active theme has to
    # already be updated by then.
    set_active_theme(theme)
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as fh:
        template = Template(fh.read())
    return template.substitute(_TOKENS_BY_THEME[theme])
