# -*- coding: utf-8 -*-
"""Gerador de runbook operacional a partir do codigo dos robos (stdlib pura)."""
from .extrator import extrair, secoes_docstring
from .gerador import impressao, ordem_execucao, para_html, para_markdown
from .verificador import comparar, verificar

__all__ = [
    "extrair", "secoes_docstring", "impressao", "ordem_execucao",
    "para_html", "para_markdown", "comparar", "verificar",
]
__version__ = "1.0.0"
