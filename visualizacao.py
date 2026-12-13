"""API de compatibilidade. O desenho principal está em caminho_visual.py."""

from caminho_visual import (
    COR_ATUAL,
    COR_DESTINO,
    COR_EXPLORADO,
    COR_INICIO,
    COR_TRAJETO,
    desenhar_progresso_trajeto,
    desenhar_trajeto,
    pintar_visitados,
)

COR_CAMINHO = COR_TRAJETO
COR_ORIGEM = COR_INICIO
desenhar_progresso_caminho = desenhar_progresso_trajeto
desenhar_caminho = desenhar_trajeto
