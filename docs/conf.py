import os
import sys

import django

sys.path.insert(0, os.path.abspath(".."))
os.environ["DJANGO_SETTINGS_MODULE"] = "news_project.settings"

# Safe placeholder values so the docs can be built without a real .env
# file or a running MariaDB server. These are only used by Sphinx.
os.environ.setdefault("DJANGO_SECRET_KEY", "sphinx-docs-build-only")
os.environ.setdefault("DB_ENGINE", "sqlite")
os.environ.setdefault("DB_PASSWORD", "unused")
os.environ.setdefault("INTERNAL_API_TOKEN", "unused")

django.setup()

# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'The Daily Byte'
copyright = '2026, Joshua Botha'
author = 'Joshua Botha'

version = '1.0'
release = '1.0.0'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.viewcode",
    "sphinx.ext.napoleon",
]

autodoc_member_order = "bysource"

# Don't print database querysets (they would run a query while building).
autodoc_default_options = {"exclude-members": "queryset"}

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

language = 'en'

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']
