# Put the repo root on sys.path so the tests run from a clean clone without installing the package.
# Without this, pytest inserts only the tests directory and the import fails - measured 2026-12-04.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
