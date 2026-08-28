# -*- coding: utf-8 -*-
"""Permite `python -m runbook gerar` e `python -m runbook --verificar`."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
