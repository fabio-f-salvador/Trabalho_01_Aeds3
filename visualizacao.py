from PIL import Image, ImageDraw

COR_CAMINHO = (30, 105, 245)


def desenhar_caminho(caminho_imagem, caminho, largura_grade, largura_linha=None):
    imagem = Image.open(caminho_imagem).convert("RGB")
    if not caminho:
        return imagem

    pontos = []
    for no in caminho:
        y, x = divmod(no, largura_grade)
        pontos.append((x, y))

    if largura_linha is None and max(imagem.size) < 200:
        for x, y in pontos[1:-1]:
            imagem.putpixel((x, y), COR_CAMINHO)
        imagem.putpixel(pontos[0], (220, 35, 35))
        if len(pontos) > 1:
            imagem.putpixel(pontos[-1], (0, 150, 60))
        return imagem

    if largura_linha is None:
        largura_linha = max(2, min(12, max(imagem.size) // 350))

    desenho = ImageDraw.Draw(imagem)
    if len(pontos) > 1:
        desenho.line(pontos, fill=COR_CAMINHO, width=largura_linha, joint="curve")

    raio = max(3, largura_linha + 1)
    for (x, y), cor in ((pontos[0], (220, 35, 35)), (pontos[-1], (0, 150, 60))):
        desenho.ellipse((x - raio, y - raio, x + raio, y + raio), fill=cor, outline="white")
    return imagem
