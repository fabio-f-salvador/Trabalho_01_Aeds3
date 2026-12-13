"""API de compatibilidade. A implementação principal está em grade.py."""

from grade import (
    VETORES,
    RedeDePlanta,
    converter_movimentos,
    reconstruir,
    resumir_movimentos,
)

GrafoDePixels = RedeDePlanta
passos_do_caminho = converter_movimentos
comprimir_passos = resumir_movimentos
