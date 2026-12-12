"""API de compatibilidade. A implementação principal está em grade.py."""


class GrafoDePixels:
    def __init__(self, mapa):
        if not isinstance(mapa, Mapa):
            raise TypeError("GrafoDePixels precisa receber um objeto Mapa")
        self.mapa = mapa

    def coordenadas(self, no):
        return divmod(no, self.mapa.largura)

    def vizinhos(self, no):
        largura = self.mapa.largura
        altura = self.mapa.altura
        linha, coluna = divmod(no, largura)
        celulas = self.mapa.celulas

        if linha > 0 and celulas[no - largura] != PAREDE:
            yield no - largura
        if coluna + 1 < largura and celulas[no + 1] != PAREDE:
            yield no + 1
        if linha + 1 < altura and celulas[no + largura] != PAREDE:
            yield no + largura
        if coluna > 0 and celulas[no - 1] != PAREDE:
            yield no - 1

    def quantidade_arestas(self):
        total = 0
        for no, tipo in enumerate(self.mapa.celulas):
            if tipo == PAREDE:
                continue
            total += sum(1 for _ in self.vizinhos(no))
        return total // 2

    def busca_em_largura(self, registrar_visitados=False):
        quantidade = self.mapa.quantidade_nos
        nao_visitado = -2
        anterior = array("i", [nao_visitado]) * quantidade
        fila = array("I")
        visitados = array("I") if registrar_visitados else None

        for origem in self.mapa.origens:
            anterior[origem] = -1
            fila.append(origem)

        inicio_fila = 0
        destino_encontrado = -1
        while inicio_fila < len(fila):
            atual = fila[inicio_fila]
            inicio_fila += 1
            if registrar_visitados:
                visitados.append(atual)

            if self.mapa.destinos[atual]:
                destino_encontrado = atual
                break

            for proximo in self.vizinhos(atual):
                if anterior[proximo] == nao_visitado:
                    anterior[proximo] = atual
                    fila.append(proximo)

        if destino_encontrado == -1:
            return (None, visitados) if registrar_visitados else None

        caminho = []
        atual = destino_encontrado
        while atual != -1:
            caminho.append(atual)
            atual = anterior[atual]
        caminho.reverse()
        return (caminho, visitados) if registrar_visitados else caminho


def passos_do_caminho(caminho, largura):
    if not caminho:
        return []
    passos = []
    for anterior, atual in zip(caminho, caminho[1:]):
        diferenca = atual - anterior
        if diferenca == -largura:
            passos.append("↑")
        elif diferenca == 1:
            passos.append("→")
        elif diferenca == largura:
            passos.append("↓")
        elif diferenca == -1:
            passos.append("←")
        else:
            raise ValueError("o caminho contém vértices que não são vizinhos")
    return passos


def comprimir_passos(passos):
    if not passos:
        return "(nenhum passo)"
    grupos = []
    seta_atual = passos[0]
    quantidade = 1
    for seta in passos[1:]:
        if seta == seta_atual:
            quantidade += 1
        else:
            grupos.append(f"{seta_atual} × {quantidade}")
            seta_atual, quantidade = seta, 1
    grupos.append(f"{seta_atual} × {quantidade}")
    return "   ".join(grupos)
