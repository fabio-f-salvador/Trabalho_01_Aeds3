# Trabalho Prático I — AEDS III

Solução em Python para localizar uma rota entre o equipamento (vermelho) e a área de manutenção (verde) em uma planta bitmap. O projeto atende às seções 1 a 4 do enunciado e inclui a interface gráfica da seção 5.

## Estrutura

| Arquivo/pasta | Responsabilidade |
| --- | --- |
| `main.py` | Entrada do programa e interação de terminal exigida no enunciado. |
| `bitmap.py` | Leitura da imagem, classificação dos pixels e validação das marcações. |
| `grafo.py` | Grafo de grade, vizinhança, contagem de arestas e busca em largura. |
| `visualizacao.py` | Desenho da rota e dos marcadores sobre a imagem original. |
| `interface.py` | Interface gráfica do tópico 5: seleção, exibição e salvamento. |
| `inter/` | Interface web independente, com BFS, visualização, simulação e downloads. |
| `dados/` | Os dois bitmaps fornecidos junto ao enunciado. |
| `RELATORIO.md` | Descrição detalhada da modelagem, algoritmo e decisões de implementação. |

## Requisitos e execução

- Python 3.8 ou superior.
- Pillow, instalado com `python -m pip install -r requirements.txt`.
- Tkinter para abrir a interface gráfica (normalmente incluído no Python para Windows).

No terminal, dentro desta pasta:

```text
python main.py
```

O programa solicita o caminho do bitmap, como pede o enunciado. Também é possível informar o caminho como argumento:

```text
python main.py dados/toy.bmp
python main.py dados/0_floor.bmp
```

Para abrir a interface gráfica (tópico 5):

```text
python main.py --gui
```

Na janela, escolha a imagem. A rota aparece em azul; o começo fica marcado em vermelho e a chegada em verde. **Salvar imagem com rota** exporta o resultado em PNG ou BMP. Para imagens grandes, a janela mostra um resumo dos trechos, sem ocultar o trajeto desenhado.

## Interface web (`inter/`)

Abra `inter/index.html` no navegador para usar a versão web. Ela não depende de bibliotecas externas e processa o bitmap localmente com JavaScript. Além da rota, permite acompanhar uma simulação e baixar um relatório `.txt` ou a planta marcada em `.png`. Mais detalhes estão em `inter/README.md`.

## Cores reconhecidas

- Preto: parede/obstáculo; não pode ser atravessado.
- Branco ou outras cores não reconhecidas: espaço livre.
- Vermelho: posição inicial do equipamento.
- Verde: região de manutenção; qualquer pixel verde pode encerrar a busca.

O leitor aceita imagens suportadas pelo Pillow, incluindo BMP. São aceitos vários pixels vermelhos (a BFS parte de todos) e vários pixels verdes. O bitmap `toy.bmp` e `0_floor.bmp` fornecidos têm um ponto vermelho e uma região de destino verde cada.
