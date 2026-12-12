"""API de compatibilidade. O desenho principal está em caminho_visual.py."""

from caminho_visual import COR_DESTINO, COR_INICIO, COR_TRAJETO, desenhar_trajeto


def desenhar_caminho(caminho_imagem, caminho, largura_grade, largura_linha=None):
    del largura_grade
    return desenhar_trajeto(caminho_imagem, caminho, largura_linha)
