"""Path helper untuk test add-on. Tidak mengubah conftest.py yang lama."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path.home()))
