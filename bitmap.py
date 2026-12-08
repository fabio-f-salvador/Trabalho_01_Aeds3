from PIL import Image
from dataclasses import dataclass
from pathlib import Path


LIVRE = 0
PAREDE = 1
EQUIPAMENTO = 2
MANUTENCAO = 3


def classificar_pixel(rgb):
    vermelho, verde, azul = rgb
    if max(rgb) < 80:
        return PAREDE
    if vermelho > 140 and verde < 110 and azul < 110:
        return EQUIPAMENTO
    if verde > 140 and vermelho < 110 and azul < 110:
        return MANUTENCAO
    return LIVRE


@dataclass
class Mapa:
    largura: int
    altura: int
    celulas: bytearray
    origens: list
    destinos: bytearray

    @property
    def quantidade_nos(self):
        return self.largura * self.altura

    @property
    def quantidade_paredes(self):
        return self.celulas.count(PAREDE)


def carregar_mapa(caminho):
    arquivo = Path(caminho).expanduser()
    if not arquivo.is_file():
        raise FileNotFoundError(f"arquivo não encontrado: {arquivo}")

    with Image.open(arquivo) as imagem_original:
        imagem = imagem_original.convert("RGB")
        largura, altura = imagem.size
        if largura == 0 or altura == 0:
            raise ValueError("a imagem não possui dimensões válidas")

        celulas = bytearray(largura * altura)
        origens = []
        destinos = bytearray(largura * altura)
        pixels = imagem.load()

        for y in range(altura):
            inicio = y * largura
            for x in range(largura):
                indice = inicio + x
                tipo = classificar_pixel(pixels[x, y])
                celulas[indice] = tipo
                if tipo == EQUIPAMENTO:
                    origens.append(indice)
                elif tipo == MANUTENCAO:
                    destinos[indice] = 1

    if not origens:
        raise ValueError("não foi encontrado nenhum pixel vermelho (equipamento)")
    if not any(destinos):
        raise ValueError("não foi encontrado nenhum pixel verde (manutenção)")

    return Mapa(largura, altura, celulas, origens, destinos)
