import math
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from bitmap import LIVRE, carregar_mapa
from grafo import GrafoDePixels, passos_do_caminho, comprimir_passos
from visualizacao import COR_ATUAL, desenhar_progresso_caminho, pintar_visitados


class Aplicacao:
    def __init__(self, janela):
        self.janela = janela
        self.janela.title("T01 AEDS III | Rota de manutenção")
        self.janela.minsize(760, 560)
        self.caminho_arquivo = None
        self.imagem_base = None
        self._buffer_busca = None
        self._visitados_pintados = 0
        self.imagem_resultado = None
        self.imagem_tk = None
        self.caminho = None
        self.visitados = None
        self.celulas_mapa = None
        self.largura_mapa = 0
        self.passo_animacao = 0
        self.animando = False
        self._timer_animacao = None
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

        controles_animacao = ttk.Frame(topo)
        controles_animacao.pack(anchor="w", pady=(8, 0))
        self.botao_animar = ttk.Button(controles_animacao, text="▶ Animar", command=self.alternar_animacao, state="disabled")
        self.botao_animar.pack(side="left")
        self.botao_reiniciar = ttk.Button(controles_animacao, text="↺ Reiniciar", command=self.reiniciar_animacao, state="disabled")
        self.botao_reiniciar.pack(side="left", padx=(4, 0))
        self.botao_passo_ant = ttk.Button(controles_animacao, text="‹", width=3, command=lambda: self._mover_passo(-1), state="disabled")
        self.botao_passo_ant.pack(side="left", padx=(8, 0))
        self.botao_passo_prox = ttk.Button(controles_animacao, text="›", width=3, command=lambda: self._mover_passo(1), state="disabled")
        self.botao_passo_prox.pack(side="left", padx=(2, 0))

        ttk.Label(controles_animacao, text="Velocidade:").pack(side="left", padx=(14, 4))
        self.velocidade_var = tk.DoubleVar(value=5.0)
        self.escala_velocidade = ttk.Scale(
            controles_animacao,
            from_=1,
            to=10,
            orient="horizontal",
            length=130,
            variable=self.velocidade_var,
            command=self._ao_mudar_velocidade,
        )
        self.escala_velocidade.pack(side="left")
        self.velocidade_label = ttk.Label(controles_animacao, text="5×", width=4, foreground="#596579")
        self.velocidade_label.pack(side="left", padx=(4, 0))
        self.progresso_label = ttk.Label(controles_animacao, text="", foreground="#596579")
        self.progresso_label.pack(side="left", padx=(10, 0))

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

        self._parar_animacao()
        self.status.config(text="Lendo imagem e procurando a rota...")
        self.janela.update_idletasks()
        try:
            mapa = carregar_mapa(arquivo)
            grafo = GrafoDePixels(mapa)
            caminho, visitados = grafo.busca_em_largura(registrar_visitados=True)
            with Image.open(arquivo) as imagem_original:
                imagem_base = imagem_original.convert("RGB")
        except (OSError, ValueError) as erro:
            messagebox.showerror("Não foi possível abrir a imagem", str(erro), parent=self.janela)
            self.status.config(text="Falha ao processar a imagem.")
            return

        self.caminho_arquivo = arquivo
        self.imagem_base = imagem_base
        self._buffer_busca = imagem_base.copy()
        self._visitados_pintados = 0
        self.caminho = caminho
        self.visitados = visitados
        self.celulas_mapa = mapa.celulas
        self.largura_mapa = mapa.largura
        self.passo_animacao = 0
        self.modo_ajuste = True
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.arquivo_label.config(text=f"{Path(arquivo).name}  ·  {mapa.largura} × {mapa.altura} px")
        for botao in (self.botao_salvar, self.botao_zoom_menos, self.botao_zoom_mais, self.botao_ajustar):
            botao.config(state="normal")

        if caminho is None:
            self.status.config(text="Não existe caminho até a área verde.", foreground="#b42318")
            self.resumo.config(text="A busca em largura visitou todos os pixels alcançáveis sem encontrar a manutenção.")
        else:
            passos = passos_do_caminho(caminho, mapa.largura)
            self.status.config(text=f"Rota encontrada · {len(passos)} passos · {len(visitados):,} nós explorados · {grafo.quantidade_arestas():,} arestas", foreground="#16794a")
            if not passos:
                texto = "O equipamento já está na área de manutenção."
            elif len(passos) <= 100:
                texto = "Passos: " + " ".join(passos)
            else:
                texto = f"Resumo: {comprimir_passos(passos)}\nRota completa: {len(passos)} passos (a seta de cada pixel está representada em azul na imagem)."
            self.resumo.config(text=texto)

        pode_animar = self._total_frames() > 1
        estado_anim = "normal" if pode_animar else "disabled"
        for botao in (self.botao_animar, self.botao_reiniciar, self.botao_passo_ant, self.botao_passo_prox):
            botao.config(state=estado_anim)

        if pode_animar:
            self.reiniciar_animacao(iniciar=True)
        else:
            self._renderizar_passo(0)

    def _total_visitados(self):
        return len(self.visitados) if self.visitados else 0

    def _total_frames(self):
        total_v = self._total_visitados()
        total_c = len(self.caminho) if self.caminho else 0
        return total_v + total_c

    def _ao_mudar_velocidade(self, _valor=None):
        vel = max(1, min(10, int(round(self.velocidade_var.get()))))
        self.velocidade_label.config(text=f"{vel}×")

    def _parametros_animacao(self):
        vel = max(1, min(10, int(round(self.velocidade_var.get()))))
        total_v = self._total_visitados()
        if self.passo_animacao < total_v:
            if total_v <= 150:
                atraso = max(20, int(round(450 * (0.72 ** (vel - 1)))))
                return 1, atraso
            if vel <= 2:
                return 1, (90, 35)[vel - 1]
            salto = max(1, int((total_v / 220) * (1.8 ** (vel - 5))))
            return salto, 25

        total_c = max(1, len(self.caminho) - 1) if self.caminho else 1
        if total_c <= 80:
            atraso = max(25, int(round(580 * (0.72 ** (vel - 1)))))
            return 1, atraso
        if vel <= 3:
            atraso = (160, 80, 35)[vel - 1]
            return 1, atraso
        salto = max(1, int((total_c / 300) * (2 ** (vel - 5))))
        return salto, 25

    def _atualizar_buffer_busca(self, quantidade):
        if self.imagem_base is None or not self.visitados:
            return
        quantidade = max(0, min(quantidade, len(self.visitados)))
        if quantidade < self._visitados_pintados or self._buffer_busca is None:
            self._buffer_busca = self.imagem_base.copy()
            self._visitados_pintados = 0
        if quantidade > self._visitados_pintados:
            pintar_visitados(
                self._buffer_busca,
                self.visitados,
                self._visitados_pintados,
                quantidade,
                self.largura_mapa,
                self.celulas_mapa,
            )
            self._visitados_pintados = quantidade

    def _renderizar_passo(self, passo):
        if self.imagem_base is None:
            return
        total_frames = self._total_frames()
        if total_frames == 0:
            self.imagem_resultado = self.imagem_base.copy()
            self.progresso_label.config(text="")
            self._atualizar_preview()
            return

        ultimo = total_frames - 1
        self.passo_animacao = max(0, min(passo, ultimo))
        total_v = self._total_visitados()

        if self.passo_animacao < total_v:
            qtd_visitados = self.passo_animacao + 1
            self._atualizar_buffer_busca(qtd_visitados)
            frame = self._buffer_busca.copy()
            if max(frame.size) < 200:
                no_atual = self.visitados[self.passo_animacao]
                if self.celulas_mapa is None or self.celulas_mapa[no_atual] == LIVRE:
                    y, x = divmod(no_atual, self.largura_mapa)
                    frame.putpixel((x, y), COR_ATUAL)
            self.imagem_resultado = frame
            self.progresso_label.config(text=f"Explorando BFS: {qtd_visitados:,} / {total_v:,} nós")
        else:
            self._atualizar_buffer_busca(total_v)
            passo_rota = self.passo_animacao - total_v
            self.imagem_resultado = desenhar_progresso_caminho(
                self._buffer_busca,
                self.caminho,
                self.largura_mapa,
                passo_atual=passo_rota,
            )
            total_passos = max(0, len(self.caminho) - 1)
            self.progresso_label.config(text=f"Percorrendo rota: {passo_rota} / {total_passos} passos")

        self._atualizar_preview()

    def _parar_animacao(self):
        if self._timer_animacao is not None:
            self.janela.after_cancel(self._timer_animacao)
            self._timer_animacao = None
        self.animando = False
        self.botao_animar.config(text="▶ Animar")

    def alternar_animacao(self):
        if self._total_frames() <= 1:
            return
        if self.animando:
            self._parar_animacao()
            return
        if self.passo_animacao >= self._total_frames() - 1:
            self.passo_animacao = 0
            self._renderizar_passo(0)
        self.animando = True
        self.botao_animar.config(text="⏸ Pausar")
        self._agendar_proximo_passo()

    def reiniciar_animacao(self, iniciar=False):
        if self._total_frames() == 0:
            return
        self._parar_animacao()
        self._renderizar_passo(0)
        if iniciar and self._total_frames() > 1:
            self.animando = True
            self.botao_animar.config(text="⏸ Pausar")
            self._agendar_proximo_passo()

    def _mover_passo(self, delta):
        if self._total_frames() == 0:
            return
        self._parar_animacao()
        self._renderizar_passo(self.passo_animacao + delta)

    def _agendar_proximo_passo(self):
        if not self.animando or self._total_frames() == 0:
            return
        _, atraso = self._parametros_animacao()
        self._timer_animacao = self.janela.after(atraso, self._executar_passo_animacao)

    def _executar_passo_animacao(self):
        self._timer_animacao = None
        if not self.animando or self._total_frames() == 0:
            return
        salto, _ = self._parametros_animacao()
        ultimo = self._total_frames() - 1
        proximo = min(ultimo, self.passo_animacao + salto)
        self._renderizar_passo(proximo)
        if proximo >= ultimo:
            self._parar_animacao()
            return
        self._agendar_proximo_passo()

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
            imagem_para_salvar = (
                desenhar_progresso_caminho(self.imagem_base, self.caminho, self.largura_mapa)
                if self.imagem_base is not None and self.caminho
                else self.imagem_resultado
            )
            imagem_para_salvar.save(destino)
            self.status.config(text=f"Imagem salva em {destino}", foreground="#16794a")
        except OSError as erro:
            messagebox.showerror("Erro ao salvar", str(erro), parent=self.janela)


def abrir_interface():
    janela = tk.Tk()
    Aplicacao(janela)
    janela.mainloop()
