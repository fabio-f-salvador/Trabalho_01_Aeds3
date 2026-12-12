"""API de compatibilidade. O desenho principal está em caminho_visual.py."""

from bitmap import LIVRE

COR_CAMINHO = (30, 105, 245)
COR_EXPLORADO = (165, 215, 255)
COR_ORIGEM = (220, 35, 35)
COR_DESTINO = (0, 150, 60)
COR_ATUAL = (255, 190, 0)


def pintar_visitados(imagem, visitados, inicio, fim, largura_grade, celulas=None):
    if inicio >= fim:
        return
    pixels = imagem.load()
    for indice in range(inicio, fim):
        no = visitados[indice]
        if celulas is not None and celulas[no] != LIVRE:
            continue
        y, x = divmod(no, largura_grade)
        pixels[x, y] = COR_EXPLORADO


def desenhar_progresso_caminho(imagem_base, caminho, largura_grade, passo_atual=None, largura_linha=None):
    imagem = imagem_base.copy()
    if not caminho:
        return imagem

    if passo_atual is None:
        passo_atual = len(caminho) - 1
    passo_atual = max(0, min(passo_atual, len(caminho) - 1))

    pontos = [divmod(no, largura_grade)[::-1] for no in caminho]
    subpontos = pontos[:passo_atual + 1]

    if largura_linha is None and max(imagem.size) < 200:
        for x, y in subpontos[1:]:
            imagem.putpixel((x, y), COR_CAMINHO)
        imagem.putpixel(pontos[0], COR_ORIGEM)
        if len(pontos) > 1:
            imagem.putpixel(pontos[-1], COR_DESTINO)
        if passo_atual < len(pontos) - 1 or len(pontos) == 1:
            imagem.putpixel(pontos[passo_atual], COR_ATUAL)
        return imagem

    if largura_linha is None:
        largura_linha = max(2, min(12, max(imagem.size) // 350))

    desenho = ImageDraw.Draw(imagem)
    if len(subpontos) > 1:
        desenho.line(subpontos, fill=COR_CAMINHO, width=largura_linha, joint="curve")

    raio = max(3, largura_linha + 1)
    for (x, y), cor in ((pontos[0], COR_ORIGEM), (pontos[-1], COR_DESTINO)):
        desenho.ellipse((x - raio, y - raio, x + raio, y + raio), fill=cor, outline="white")

    if passo_atual < len(pontos) - 1:
        ax, ay = pontos[passo_atual]
        raio_atual = raio + 2
        desenho.ellipse((ax - raio_atual, ay - raio_atual, ax + raio_atual, ay + raio_atual), fill=COR_ATUAL, outline="black")

    return imagem


def desenhar_caminho(caminho_imagem, caminho, largura_grade, largura_linha=None):
    with Image.open(caminho_imagem) as imagem_original:
        imagem_base = imagem_original.convert("RGB")
    return desenhar_progresso_caminho(imagem_base, caminho, largura_grade, largura_linha=largura_linha)
