import math
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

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
        self.modo_ajuste = True
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._arrasto_inicio = None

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

        self.botao_zoom_menos = ttk.Button(botoes, text="Zoom −", command=lambda: self._alterar_zoom(1 / 1.25), state="disabled")
        self.botao_zoom_menos.pack(side="left", padx=(16, 0))
        self.botao_zoom_mais = ttk.Button(botoes, text="Zoom +", command=lambda: self._alterar_zoom(1.25), state="disabled")
        self.botao_zoom_mais.pack(side="left", padx=(4, 0))
        self.botao_ajustar = ttk.Button(botoes, text="Ajustar", command=self.ajustar_na_tela, state="disabled")
        self.botao_ajustar.pack(side="left", padx=(4, 0))
        self.zoom_label = ttk.Label(botoes, text="", foreground="#596579")
        self.zoom_label.pack(side="left", padx=(8, 0))

        self.arquivo_label = ttk.Label(topo, text="Nenhuma imagem selecionada", foreground="#596579")
        self.arquivo_label.pack(anchor="w", pady=(9, 0))

        corpo = ttk.Frame(janela, padding=(16, 0, 16, 10))
        corpo.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(corpo, background="#e9eef5", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._atualizar_preview)
        self.canvas.bind("<MouseWheel>", self._ao_rolar_mouse)
        self.canvas.bind("<Button-4>", lambda e: self._alterar_zoom(1.25, (e.x, e.y)))
        self.canvas.bind("<Button-5>", lambda e: self._alterar_zoom(1 / 1.25, (e.x, e.y)))
        self.canvas.bind("<ButtonPress-1>", self._iniciar_arrasto)
        self.canvas.bind("<B1-Motion>", self._arrastar)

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
        self.modo_ajuste = True
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.arquivo_label.config(text=f"{Path(arquivo).name}  ·  {mapa.largura} × {mapa.altura} px")
        for botao in (self.botao_salvar, self.botao_zoom_menos, self.botao_zoom_mais, self.botao_ajustar):
            botao.config(state="normal")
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

    def ajustar_na_tela(self):
        if self.imagem_resultado is None:
            return
        self.modo_ajuste = True
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._atualizar_preview()

    def _alterar_zoom(self, fator, ancora=None):
        if self.imagem_resultado is None:
            return
        zoom_anterior = self.zoom
        novo_zoom = max(0.05, min(80.0, zoom_anterior * fator))
        if abs(novo_zoom - zoom_anterior) < 1e-6:
            return

        if ancora is not None:
            canvas_w = max(1, self.canvas.winfo_width())
            canvas_h = max(1, self.canvas.winfo_height())
            mx, my = ancora
            dx = mx - (canvas_w / 2 + self.pan_x)
            dy = my - (canvas_h / 2 + self.pan_y)
            escala = novo_zoom / zoom_anterior
            self.pan_x -= dx * (escala - 1)
            self.pan_y -= dy * (escala - 1)

        self.modo_ajuste = False
        self.zoom = novo_zoom
        self._atualizar_preview()

    def _ao_rolar_mouse(self, evento):
        if evento.delta > 0:
            self._alterar_zoom(1.25, (evento.x, evento.y))
        elif evento.delta < 0:
            self._alterar_zoom(1 / 1.25, (evento.x, evento.y))

    def _iniciar_arrasto(self, evento):
        self._arrasto_inicio = (evento.x, evento.y)

    def _arrastar(self, evento):
        if self.imagem_resultado is None or self._arrasto_inicio is None:
            return
        dx = evento.x - self._arrasto_inicio[0]
        dy = evento.y - self._arrasto_inicio[1]
        self._arrasto_inicio = (evento.x, evento.y)
        self.modo_ajuste = False
        self.pan_x += dx
        self.pan_y += dy
        self._atualizar_preview()

    def _atualizar_preview(self, _evento=None):
        if self.imagem_resultado is None:
            return
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w <= 1 or canvas_h <= 1:
            return

        img_w, img_h = self.imagem_resultado.size
        disp_w = max(1, canvas_w - 24)
        disp_h = max(1, canvas_h - 24)

        if self.modo_ajuste:
            self.zoom = min(disp_w / img_w, disp_h / img_h)
            self.pan_x = 0.0
            self.pan_y = 0.0

        scaled_w = img_w * self.zoom
        scaled_h = img_h * self.zoom

        if scaled_w <= canvas_w:
            self.pan_x = 0.0
        else:
            limite_x = (scaled_w - canvas_w) / 2 + 24
            self.pan_x = max(-limite_x, min(limite_x, self.pan_x))

        if scaled_h <= canvas_h:
            self.pan_y = 0.0
        else:
            limite_y = (scaled_h - canvas_h) / 2 + 24
            self.pan_y = max(-limite_y, min(limite_y, self.pan_y))

        origin_x = (canvas_w - scaled_w) / 2 + self.pan_x
        origin_y = (canvas_h - scaled_h) / 2 + self.pan_y

        vis_x0 = max(0.0, origin_x)
        vis_y0 = max(0.0, origin_y)
        vis_x1 = min(float(canvas_w), origin_x + scaled_w)
        vis_y1 = min(float(canvas_h), origin_y + scaled_h)

        self.canvas.delete("all")
        if vis_x1 <= vis_x0 or vis_y1 <= vis_y0:
            return

        crop_x0 = max(0, int((vis_x0 - origin_x) / self.zoom))
        crop_y0 = max(0, int((vis_y0 - origin_y) / self.zoom))
        crop_x1 = min(img_w, max(crop_x0 + 1, int(math.ceil((vis_x1 - origin_x) / self.zoom))))
        crop_y1 = min(img_h, max(crop_y0 + 1, int(math.ceil((vis_y1 - origin_y) / self.zoom))))

        target_w = max(1, int(round((crop_x1 - crop_x0) * self.zoom)))
        target_h = max(1, int(round((crop_y1 - crop_y0) * self.zoom)))

        filtro = Image.Resampling.NEAREST if (self.zoom >= 1.0 or max(img_w, img_h) < 200) else Image.Resampling.BILINEAR
        recorte = self.imagem_resultado.crop((crop_x0, crop_y0, crop_x1, crop_y1))
        previa = recorte.resize((target_w, target_h), filtro)
        self.imagem_tk = ImageTk.PhotoImage(previa)

        pos_x = int(round(origin_x + crop_x0 * self.zoom))
        pos_y = int(round(origin_y + crop_y0 * self.zoom))
        self.canvas.create_image(pos_x, pos_y, image=self.imagem_tk, anchor="nw")
        self.zoom_label.config(text=f"{round(self.zoom * 100)}%")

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
