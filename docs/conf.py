"""Sphinx configuration."""

project = "SPIDB"
author = "Daniel Kadyrov"
copyright = "2024, Daniel Kadyrov"
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "myst_parser",
    "sphinx.ext.intersphinx",
    "sphinx_copybutton",
]
autodoc_typehints = "description"
html_theme = "furo"
master_doc = "index"
html_title = "SPIDB"
