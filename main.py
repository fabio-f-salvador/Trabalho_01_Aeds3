import argparse
import sys

from bitmap import carregar_mapa
from grafo import GrafoDePixels, passos_do_caminho, comprimir_passos


def imprimir_compativel(texto):
    codificacao = sys.stdout.encoding or "utf-8"
    try:
        texto.encode(codificacao)
    except UnicodeEncodeError:
        substituicoes = str.maketrans({
            "↑": "CIMA",
            "→": "DIREITA",
            "↓": "BAIXO",
            "←": "ESQUERDA",
        })
        texto = texto.translate(substituicoes)
    print(texto)


def executar_terminal(caminho_arquivo=None):
    if caminho_arquivo is None:
        caminho_arquivo = input("Informe o arquivo bitmap: ").strip().strip('"')
    if not caminho_arquivo:
        print("Nenhum arquivo foi informado.")
        return 2

    print("Processando...")
    try:
        mapa = carregar_mapa(caminho_arquivo)
        grafo = GrafoDePixels(mapa)
        caminho = grafo.busca_em_largura()
    except (OSError, ValueError) as erro:
        print(f"Não foi possível processar a imagem: {erro}")
        return 2

    print(f"Imagem: {mapa.largura} × {mapa.altura} pixels")
    print(f"Grafo: {mapa.quantidade_nos:,} nós; {grafo.quantidade_arestas():,} arestas")

    if caminho is None:
        print("Não é possível deslocar o equipamento até a área de manutenção.")
        return 1

    passos = passos_do_caminho(caminho, mapa.largura)
    print("É possível deslocar o equipamento:")
    if passos:
        imprimir_compativel(" ".join(passos))
        print(f"\nTotal: {len(passos)} passos")
        if len(passos) > 40:
            imprimir_compativel(f"Resumo: {comprimir_passos(passos)}")
    else:
        print("O equipamento já está na área de manutenção (0 passos).")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Encontra um trajeto no bitmap usando grafo e BFS.")
    parser.add_argument("arquivo", nargs="?", help="bitmap BMP, PNG ou outro formato suportado pelo Pillow")
    parser.add_argument("--gui", action="store_true", help="abrir a interface gráfica (tópico 5)")
    argumentos = parser.parse_args()

    if argumentos.gui:
        from interface import abrir_interface
        abrir_interface()
        return 0
    return executar_terminal(argumentos.arquivo)


if __name__ == "__main__":
    sys.exit(main())
