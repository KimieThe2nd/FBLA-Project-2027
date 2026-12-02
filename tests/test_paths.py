import os
import sys
from unittest.mock import patch

from core.paths import app_data_dir, app_root_dir


def test_dev_mode_resolves_to_project_root_data_dir():
    root = app_root_dir()
    assert os.path.isdir(root)
    assert os.path.basename(app_data_dir()) == "data"
    assert app_data_dir() == os.path.join(root, "data")


def test_frozen_mode_resolves_next_to_executable(tmp_path):
    fake_exe = str(tmp_path / "ServeSync.exe")
    with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", fake_exe):
        assert app_root_dir() == str(tmp_path)
        assert app_data_dir() == str(tmp_path / "data")


def test_frozen_mode_does_not_use_module_file_location():
    """The whole point of this module: a frozen build's data dir must not
    depend on where the bundled .py files happen to be extracted to."""
    fake_exe = "C:\\Fake\\Install\\Dir\\ServeSync.exe"
    with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", fake_exe):
        assert app_root_dir() == "C:\\Fake\\Install\\Dir"
        assert "core" not in app_data_dir()
