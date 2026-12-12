import argparse
import sys

from grade import RedeDePlanta, converter_movimentos, resumir_movimentos
from planta import ler_planta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def mostrar_saida(texto):
    try:
        print(texto)
    except UnicodeEncodeError:
        texto = texto.translate(str.maketrans({
            "↑": "CIMA",
            "→": "DIREITA",
            "↓": "BAIXO",
            "←": "ESQUERDA",
        }))
        print(texto)


def processar_planta(caminho):
    planta = ler_planta(caminho)
    rede = RedeDePlanta(planta)
    trajeto = rede.encontrar_trajeto()

    mostrar_saida(
        f"Planta analisada: {planta.largura} × {planta.altura} "
        f"({planta.quantidade_celulas:,} vértices)"
    )
    mostrar_saida(f"Conexões da grade: {rede.numero_conexoes():,}")

    if trajeto is None:
        mostrar_saida(
            "Não é possível deslocar o equipamento até a área de manutenção."
        )
        return 1

    movimentos = converter_movimentos(trajeto)
    if not movimentos:
        mostrar_saida(
            "O equipamento já está na área de manutenção: 0 movimentos."
        )
        return 0

    mostrar_saida("É possível deslocar o equipamento:")
    mostrar_saida(" ".join(movimentos))
    mostrar_saida(f"Distância mínima: {len(movimentos)} movimentos")
    if len(movimentos) > 50:
        mostrar_saida(f"Resumo: {resumir_movimentos(movimentos)}")
    return 0


def principal():
    parser = argparse.ArgumentParser(
        description="Localiza o menor trajeto em uma planta bitmap."
    )
    parser.add_argument(
        "bitmap",
        nargs="?",
        help="arquivo BMP, PNG ou outro formato suportado pelo Pillow",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="abre o visualizador gráfico",
    )
    argumentos = parser.parse_args()

    if argumentos.gui:
        from app import iniciar_aplicativo
        iniciar_aplicativo()
        return 0

    caminho = argumentos.bitmap
    if not caminho:
        caminho = input("Informe o arquivo bitmap: ").strip().strip('"')
    if not caminho:
        mostrar_saida("Nenhum arquivo bitmap foi informado.")
        return 2

    mostrar_saida("Processando...")
    try:
        return processar_planta(caminho)
    except (OSError, ValueError) as erro:
        mostrar_saida(f"Não foi possível processar o bitmap: {erro}")
        return 2


if __name__ == "__main__":
    sys.exit(principal())
