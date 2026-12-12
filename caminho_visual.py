from PIL import Image, ImageDraw


COR_TRAJETO = (34, 112, 220)
COR_INICIO = (190, 45, 45)
COR_DESTINO = (24, 145, 78)


def desenhar_trajeto(caminho_imagem, trajeto, espessura=None):
    with Image.open(caminho_imagem) as original:
        resultado = original.convert("RGB")

    if not trajeto:
        return resultado

    largura, altura = resultado.size
    if espessura is None:
        espessura = max(1, min(10, round(max(largura, altura) / 300)))

    pontos = [(coluna, linha) for linha, coluna in trajeto]
    desenho = ImageDraw.Draw(resultado)
    if len(pontos) > 1:
        desenho.line(pontos, fill=COR_TRAJETO, width=espessura, joint="curve")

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
    return resultado
