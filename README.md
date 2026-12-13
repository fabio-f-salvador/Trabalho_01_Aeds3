# Planejador de Rota — CSI105 AEDS III

## Autores

- Fábio Salvador Profeta de Andrade. 25.2.8054
- Leandro Barbosa Pessoa Alvez. 25.2.8020

Programa que transforma uma planta bitmap em uma grade de células e determina
se o equipamento vermelho pode alcançar uma área verde de manutenção.

## Requisitos

- Python 3.8 ou superior
- Pillow

```text
python -m pip install -r requirements.txt
```

## Execução principal

No terminal, execute:

```text
python main.py
```

Também é possível informar o arquivo diretamente:

```text
python main.py dados/toy.bmp
python main.py dados/0_floor.bmp
```

A saída informa as dimensões da planta, o número de vértices e conexões,
confirma se existe uma rota e apresenta os movimentos mínimos.

## Interface gráfica

```text
python main.py --gui
```

Na janela, use **Escolher bitmap**, veja a planta processada e exporte o
resultado com **Exportar planta**. Movimentos não ortogonais não são
considerados; cada aresta possui peso unitário.

## Interface web

Abra `inter/index.html` em um navegador compatível. A página permite arrastar
ou escolher um BMP, executar a busca no navegador e visualizar ou exportar o
resultado.

## Organização

| Arquivo | Função |
| --- | --- |
| `planta.py` | Abre o bitmap e classifica seus pixels |
| `grade.py` | Monta a rede implícita e executa a BFS |
| `caminho_visual.py` | Desenha rota, origem e destino |
| `main.py` | Interação obrigatória por terminal |
| `app.py` | Interface gráfica Tkinter |
| `test_modelo.py` | Testes do caminho, da ausência de caminho e do mapa fornecido |
| `dados/` | Bitmaps fornecidos ou usados no trabalho |
| `inter/` | Versão independente no navegador |

Os arquivos `bitmap.py`, `grafo.py`, `interface.py` e `visualizacao.py`
mantêm nomes de compatibilidade, mas delegam para a implementação nova.
