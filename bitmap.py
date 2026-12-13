"""API de compatibilidade. A implementação principal está em planta.py."""

from planta import (
    ABERTA,
    OBSTRUCAO,
    EQUIPAMENTO,
    MANUTENCAO,
    Planta,
    identificar_cor,
    ler_planta,
)

LIVRE = ABERTA
PAREDE = OBSTRUCAO
Mapa = Planta
carregar_mapa = ler_planta
classificar_pixel = identificar_cor
