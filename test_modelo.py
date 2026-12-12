import unittest
import os
import tempfile

from PIL import Image

from grade import RedeDePlanta, converter_movimentos
from planta import ler_planta


class TestesDoModelo(unittest.TestCase):
    def test_rota_do_toy_bitmap_fornecido(self):
        planta = ler_planta("dados/toy.bmp")
        rede = RedeDePlanta(planta)

        trajeto = rede.encontrar_trajeto()
        movimentos = converter_movimentos(trajeto)

        self.assertIsNotNone(trajeto)
        self.assertTrue(movimentos)
        self.assertEqual(len(movimentos), 15)


class TestesSinteticos(unittest.TestCase):
    def criar_mapa_temporario(self, linhas):
        cores = {
            ".": (255, 255, 255),
            "#": (0, 0, 0),
            "R": (255, 0, 0),
            "G": (0, 255, 0),
        }
        altura = len(linhas)
        largura = len(linhas[0])
        arquivo = tempfile.NamedTemporaryFile(suffix=".bmp", delete=False)
        arquivo.close()
        imagem = Image.new("RGB", (largura, altura))
        for linha, texto in enumerate(linhas):
            for coluna, simbolo in enumerate(texto):
                imagem.putpixel((coluna, linha), cores[simbolo])
        imagem.save(arquivo.name)
        return arquivo.name

    def test_caminho_simples(self):
        arquivo = self.criar_mapa_temporario(["R.G"])
        try:
            planta = ler_planta(arquivo)
            trajeto = RedeDePlanta(planta).encontrar_trajeto()
            self.assertEqual(converter_movimentos(trajeto), ["→", "→"])
        finally:
            os.unlink(arquivo)

    def test_sem_caminho(self):
        arquivo = self.criar_mapa_temporario(["R#G"])
        try:
            planta = ler_planta(arquivo)
            self.assertIsNone(RedeDePlanta(planta).encontrar_trajeto())
        finally:
            os.unlink(arquivo)


if __name__ == "__main__":
    unittest.main()
