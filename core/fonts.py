"""Loads the bundled Inter font so the app never falls back to the
platform's default UI font. Inter is a variable font (one file covers
every weight from Thin to Black), licensed under the SIL Open Font
License - see assets/fonts/OFL.txt.
"""

import os

from PySide6.QtGui import QFont, QFontDatabase

# A bundled, read-only asset - resolved relative to this module's own file
# location (works both in development and inside a PyInstaller bundle),
# unlike core.paths.app_data_dir() which is for writable user data.
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FONT_PATH = os.path.join(_PROJECT_ROOT, "assets", "fonts", "Inter.ttf")
_family_name: str | None = None
_loaded = False


def load_app_font() -> str:
    """Registers the bundled font with Qt. Safe to call more than once.
    Returns the usable font family name (falls back to "Segoe UI" if the
    bundled file can't be found/loaded, e.g. in an unusual packaging setup)."""
    global _family_name, _loaded
    if _loaded:
        return _family_name or "Segoe UI"

    _loaded = True
    if os.path.exists(_FONT_PATH):
        font_id = QFontDatabase.addApplicationFont(_FONT_PATH)
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            _family_name = families[0]

    return _family_name or "Segoe UI"


def font(size: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    family = load_app_font()
    f = QFont(family, size)
    f.setWeight(weight)
    return f
