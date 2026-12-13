from collections import deque

from planta import ABERTA, OBSTRUCAO, EQUIPAMENTO, MANUTENCAO


VETORES = (
    ("CIMA", -1, 0, "↑"),
    ("DIREITA", 0, 1, "→"),
    ("BAIXO", 1, 0, "↓"),
    ("ESQUERDA", 0, -1, "←"),
)


class RedeDePlanta:
    def __init__(self, planta):
        self.planta = planta

    def coordenadas_validas(self, linha, coluna):
        return (
            0 <= linha < self.planta.altura
            and 0 <= coluna < self.planta.largura
            and self.planta.matriz[linha][coluna] != OBSTRUCAO
        )

    def adjacentes(self, ponto):
        linha, coluna = ponto
        for _, desloc_linha, desloc_coluna, _ in VETORES:
            vizinho = (linha + desloc_linha, coluna + desloc_coluna)
            if self.coordenadas_validas(*vizinho):
                yield vizinho

    def numero_conexoes(self):
        total = 0
        for linha in range(self.planta.altura):
            for coluna in range(self.planta.largura):
                ponto = (linha, coluna)
                if self.planta.matriz[linha][coluna] != OBSTRUCAO:
                    total += sum(1 for _ in self.adjacentes(ponto))
        return total // 2

    def encontrar_trajeto(self, registrar_visitados=False):
        fila = deque(self.planta.partidas)
        anterior = {ponto: None for ponto in self.planta.partidas}
        visitados = [] if registrar_visitados else None

        while fila:
            atual = fila.popleft()
            if registrar_visitados:
                visitados.append(atual)
            if atual in self.planta.manutencoes:
                trajeto = reconstruir(atual, anterior)
                return (trajeto, visitados) if registrar_visitados else trajeto

            for vizinho in self.adjacentes(atual):
                if vizinho not in anterior:
                    anterior[vizinho] = atual
                    fila.append(vizinho)
        return (None, visitados) if registrar_visitados else None


def reconstruir(destino, anterior):
    trajeto = []
    atual = destino
    while atual is not None:
        trajeto.append(atual)
        atual = anterior[atual]
    trajeto.reverse()
    return trajeto


def converter_movimentos(trajeto):
    if not trajeto:
        return []

    movimentos = []
    for origem, destino in zip(trajeto, trajeto[1:]):
        linha_origem, coluna_origem = origem
        linha_destino, coluna_destino = destino
        for _, desloc_linha, desloc_coluna, seta in VETORES:
            if (
                linha_destino - linha_origem == desloc_linha
                and coluna_destino - coluna_origem == desloc_coluna
            ):
                movimentos.append(seta)
                break
        else:
            raise ValueError("O trajeto possui uma ligação inválida.")
    return movimentos


def resumir_movimentos(movimentos):
    if not movimentos:
        return "0 movimentos"

    blocos = []
    atual = movimentos[0]
    quantidade = 1
    for movimento in movimentos[1:]:
        if movimento == atual:
            quantidade += 1
        else:
            blocos.append(f"{atual} × {quantidade}")
            atual = movimento
            quantidade = 1
    blocos.append(f"{atual} × {quantidade}")
    return "  ".join(blocos)
