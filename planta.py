from dataclasses import dataclass
from pathlib import Path

from PIL import Image


ABERTA = 0
OBSTRUCAO = 1
EQUIPAMENTO = 2
MANUTENCAO = 3


def identificar_cor(r, g, b):
    if r < 85 and g < 85 and b < 85:
        return OBSTRUCAO
    if r > 145 and g < 105 and b < 105:
        return EQUIPAMENTO
    if g > 145 and r < 105 and b < 105:
        return MANUTENCAO
    return ABERTA


@dataclass(frozen=True)
class Planta:
    caminho: str
    largura: int
    altura: int
    matriz: tuple
    partidas: tuple
    manutencoes: frozenset

    @property
    def quantidade_celulas(self):
        return self.largura * self.altura


def ler_planta(caminho):
    arquivo = Path(caminho).expanduser()
    if not arquivo.is_file():
        raise FileNotFoundError("O arquivo informado não existe.")

    try:
        with Image.open(arquivo) as imagem:
            rgb = imagem.convert("RGB")
            largura, altura = rgb.size
            if largura == 0 or altura == 0:
                raise ValueError("A imagem não possui dimensões válidas.")
            pixels = rgb.load()

            matriz = []
            partidas = []
            manutencoes = set()
            for linha in range(altura):
                linha_atual = []
                for coluna in range(largura):
                    tipo = identificar_cor(*pixels[coluna, linha])
                    linha_atual.append(tipo)
                    if tipo == EQUIPAMENTO:
                        partidas.append((linha, coluna))
                    elif tipo == MANUTENCAO:
                        manutencoes.add((linha, coluna))
                matriz.append(tuple(linha_atual))

            if not partidas:
                raise ValueError("Nenhum ponto vermelho foi encontrado.")
            if not manutencoes:
                raise ValueError("Nenhuma área verde foi encontrada.")

            return Planta(
                str(arquivo),
                largura,
                altura,
                tuple(matriz),
                tuple(partidas),
                frozenset(manutencoes),
            )
    except (OSError, ValueError) as erro:
        if isinstance(erro, ValueError):
            raise
        raise OSError("Não foi possível ler esta imagem.") from erro
