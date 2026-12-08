import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageTk

from bitmap import carregar_mapa
from grafo import GrafoDePixels, passos_do_caminho, comprimir_passos
from visualizacao import desenhar_caminho


class Aplicacao:
    def __init__(self, janela):
        self.janela = janela
        self.janela.title("T01 AEDS III | Rota de manutenção")
        self.janela.minsize(760, 560)
        self.caminho_arquivo = None
        self.imagem_resultado = None
        self.imagem_tk = None

        estilo = ttk.Style(janela)
        if "vista" in estilo.theme_names():
            estilo.theme_use("vista")

        topo = ttk.Frame(janela, padding=(16, 14))
        topo.pack(fill="x")
        ttk.Label(topo, text="Planejador de deslocamento", font=("Segoe UI", 17, "bold")).pack(anchor="w")
        ttk.Label(topo, text="Selecione uma planta bitmap para encontrar a rota mais curta até a manutenção.").pack(anchor="w", pady=(4, 10))

        botoes = ttk.Frame(topo)
        botoes.pack(anchor="w")
        ttk.Button(botoes, text="Abrir imagem", command=self.abrir).pack(side="left")
        self.botao_salvar = ttk.Button(botoes, text="Salvar imagem com rota", command=self.salvar, state="disabled")
        self.botao_salvar.pack(side="left", padx=(8, 0))
        self.arquivo_label = ttk.Label(topo, text="Nenhuma imagem selecionada", foreground="#596579")
        self.arquivo_label.pack(anchor="w", pady=(9, 0))

        corpo = ttk.Frame(janela, padding=(16, 0, 16, 10))
        corpo.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(corpo, background="#e9eef5", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._atualizar_preview)

        rodape = ttk.Frame(janela, padding=(16, 0, 16, 14))
        rodape.pack(fill="x")
        self.status = ttk.Label(rodape, text="Aguardando uma imagem.", font=("Segoe UI", 10, "bold"))
        self.status.pack(anchor="w")
        self.resumo = ttk.Label(rodape, text="", wraplength=900, justify="left")
        self.resumo.pack(anchor="w", pady=(5, 0))

    def abrir(self):
        arquivo = filedialog.askopenfilename(
            title="Escolha a planta bitmap",
            filetypes=[("Imagens bitmap", "*.bmp"), ("Imagens", "*.png *.jpg *.jpeg *.gif *.tif *.tiff"), ("Todos os arquivos", "*.*")],
        )
        if not arquivo:
            return

        self.status.config(text="Lendo imagem e procurando a rota...")
        self.janela.update_idletasks()
        try:
            mapa = carregar_mapa(arquivo)
            grafo = GrafoDePixels(mapa)
            caminho = grafo.busca_em_largura()
            imagem = desenhar_caminho(arquivo, caminho, mapa.largura)
        except (OSError, ValueError) as erro:
            messagebox.showerror("Não foi possível abrir a imagem", str(erro), parent=self.janela)
            self.status.config(text="Falha ao processar a imagem.")
            return

        self.caminho_arquivo = arquivo
        self.imagem_resultado = imagem
        self.arquivo_label.config(text=f"{Path(arquivo).name}  ·  {mapa.largura} × {mapa.altura} px")
        self.botao_salvar.config(state="normal")
        self._atualizar_preview()

        if caminho is None:
            self.status.config(text="Não existe caminho até a área verde.", foreground="#b42318")
            self.resumo.config(text="A busca em largura visitou todos os pixels alcançáveis sem encontrar a manutenção.")
            return

        passos = passos_do_caminho(caminho, mapa.largura)
        self.status.config(text=f"Rota encontrada · {len(passos)} passos · {grafo.quantidade_arestas():,} arestas", foreground="#16794a")
        if not passos:
            texto = "O equipamento já está na área de manutenção."
        elif len(passos) <= 100:
            texto = "Passos: " + " ".join(passos)
        else:
            texto = f"Resumo: {comprimir_passos(passos)}\nRota completa: {len(passos)} passos (a seta de cada pixel está representada em azul na imagem)."
        self.resumo.config(text=texto)

    def _atualizar_preview(self, _evento=None):
        if self.imagem_resultado is None:
            return
        largura = max(1, self.canvas.winfo_width() - 24)
        altura = max(1, self.canvas.winfo_height() - 24)
        previa = self.imagem_resultado.copy()
        previa.thumbnail((largura, altura))
        self.imagem_tk = ImageTk.PhotoImage(previa)
        self.canvas.delete("all")
        self.canvas.create_image(self.canvas.winfo_width() // 2, self.canvas.winfo_height() // 2, image=self.imagem_tk, anchor="center")

    def salvar(self):
        if self.imagem_resultado is None:
            return
        padrao = Path(self.caminho_arquivo).stem + "_rota.png"
        destino = filedialog.asksaveasfilename(
            title="Salvar imagem com a rota",
            initialfile=padrao,
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("Bitmap", "*.bmp")],
        )
        if not destino:
            return
        try:
            self.imagem_resultado.save(destino)
            self.status.config(text=f"Imagem salva em {destino}", foreground="#16794a")
        except OSError as erro:
            messagebox.showerror("Erro ao salvar", str(erro), parent=self.janela)


def abrir_interface():
    janela = tk.Tk()
    Aplicacao(janela)
    janela.mainloop()
