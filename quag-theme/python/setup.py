"""Builds the shared C core (libquag) into the package as `quag._core`, with cffi (see build_core.py)."""
from setuptools import setup

setup(cffi_modules=["build_core.py:ffibuilder"])
