from PIL import Image, ImageDraw

from planta import ABERTA


COR_TRAJETO = (34, 112, 220)
COR_EXPLORADO = (140, 200, 255)
COR_INICIO = (190, 45, 45)
COR_DESTINO = (24, 145, 78)
COR_ATUAL = (255, 185, 0)


def pintar_visitados(imagem, visitados, inicio, fim, matriz=None):
    if inicio >= fim:
        return
    pixels = imagem.load()
    for indice in range(inicio, fim):
        linha, coluna = visitados[indice]
        if matriz is not None and matriz[linha][coluna] != ABERTA:
            continue
        pixels[coluna, linha] = COR_EXPLORADO


def desenhar_progresso_trajeto(imagem_base, trajeto, passo_atual=None, espessura=None):
    resultado = imagem_base.copy()
    if not trajeto:
        return resultado

    if passo_atual is None:
        passo_atual = len(trajeto) - 1
    passo_atual = max(0, min(passo_atual, len(trajeto) - 1))

    largura, altura = resultado.size
    pontos = [(coluna, linha) for linha, coluna in trajeto]
    subpontos = pontos[:passo_atual + 1]

    if espessura is None and max(largura, altura) < 200:
        for coluna, linha in subpontos[1:]:
            resultado.putpixel((coluna, linha), COR_TRAJETO)
        resultado.putpixel(pontos[0], COR_INICIO)
        if len(pontos) > 1:
            resultado.putpixel(pontos[-1], COR_DESTINO)
        if passo_atual < len(pontos) - 1 or len(pontos) == 1:
            resultado.putpixel(pontos[passo_atual], COR_ATUAL)
        return resultado

    if espessura is None:
        espessura = max(1, min(10, round(max(largura, altura) / 300)))

    desenho = ImageDraw.Draw(resultado)
    if len(subpontos) > 1:
        desenho.line(subpontos, fill=COR_TRAJETO, width=espessura, joint="curve")

    raio = max(2, espessura + 2)
    desenho.ellipse(
        (
            pontos[0][0] - raio,
            pontos[0][1] - raio,
            pontos[0][0] + raio,
            pontos[0][1] + raio,
        ),
        fill=COR_INICIO,
        outline="white",
        width=max(1, espessura // 2),
    )
    desenho.ellipse(
        (
            pontos[-1][0] - raio,
            pontos[-1][1] - raio,
            pontos[-1][0] + raio,
            pontos[-1][1] + raio,
        ),
        fill=COR_DESTINO,
        outline="white",
        width=max(1, espessura // 2),
    )

    if passo_atual < len(pontos) - 1:
        ax, ay = pontos[passo_atual]
        raio_atual = raio + 2
        desenho.ellipse(
            (ax - raio_atual, ay - raio_atual, ax + raio_atual, ay + raio_atual),
            fill=COR_ATUAL,
            outline="black",
        )
    return resultado


def desenhar_trajeto(caminho_imagem, trajeto, espessura=None):
    with Image.open(caminho_imagem) as original:
        imagem_base = original.convert("RGB")
    return desenhar_progresso_trajeto(imagem_base, trajeto, espessura=espessura)
