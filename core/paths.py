"""Where user data lives, independent of how the app is run.

In development, repository modules derive their data directory from their
own file location (../data relative to repositories/), which works because
the source tree is stable. In a PyInstaller-frozen executable, a module's
__file__ points into a temporary extraction folder that's deleted when the
process exits - writing user data there would silently lose everything
between runs. This resolves to a persistent location in both cases.
"""

import os
import sys


def app_root_dir() -> str:
    """The directory that data/ lives under: next to the executable when
    frozen (PyInstaller), otherwise the project root."""
    if getattr(sys, "frozen", False):  # set by PyInstaller, not plain Python
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def app_data_dir() -> str:
    return os.path.join(app_root_dir(), "data")
