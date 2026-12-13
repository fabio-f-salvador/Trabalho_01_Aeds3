import math
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from caminho_visual import (
    COR_ATUAL,
    desenhar_progresso_trajeto,
    pintar_visitados,
)
from grade import RedeDePlanta, converter_movimentos, resumir_movimentos
from planta import ABERTA, ler_planta


class PainelRota:
    def __init__(self, janela):
        self.janela = janela
        self.janela.title("CSI105 | Planejador de acesso")
        self.janela.geometry("1040x700")
        self.janela.minsize(780, 560)

        self.arquivo_atual = None
        self.planta_atual = None
        self.imagem_base = None
        self._buffer_busca = None
        self._visitados_pintados = 0
        self.imagem_processada = None
        self.preview_tk = None
        self.trajeto = None
        self.visitados = None
        self.passo_animacao = 0
        self.animando = False
        self._timer_animacao = None

        self.modo_ajuste = True
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._arrasto_inicio = None

        cabecalho = ttk.Frame(janela, padding=(18, 14, 18, 10))
        cabecalho.pack(fill="x")
        ttk.Label(
            cabecalho,
            text="Planejador de deslocamento",
            font=("Segoe UI", 19, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            cabecalho,
            text="Selecione uma planta e calcule o trajeto mínimo até a manutenção.",
        ).pack(anchor="w", pady=(3, 10))

        botoes = ttk.Frame(cabecalho)
        botoes.pack(anchor="w")
        ttk.Button(botoes, text="Escolher bitmap", command=self.escolher).pack(side="left")
        self.botao_exportar = ttk.Button(
            botoes,
            text="Exportar planta",
            command=self.exportar,
            state="disabled",
        )
        self.botao_exportar.pack(side="left", padx=(8, 0))

        self.botao_zoom_menos = ttk.Button(
            botoes,
            text="Zoom −",
            command=lambda: self._alterar_zoom(1 / 1.25),
            state="disabled",
        )
        self.botao_zoom_menos.pack(side="left", padx=(16, 0))
        self.botao_zoom_mais = ttk.Button(
            botoes,
            text="Zoom +",
            command=lambda: self._alterar_zoom(1.25),
            state="disabled",
        )
        self.botao_zoom_mais.pack(side="left", padx=(4, 0))
        self.botao_ajustar = ttk.Button(
            botoes,
            text="Ajustar",
            command=self.ajustar_na_tela,
            state="disabled",
        )
        self.botao_ajustar.pack(side="left", padx=(4, 0))
        self.zoom_label = ttk.Label(botoes, text="")
        self.zoom_label.pack(side="left", padx=(8, 0))

        controles_anim = ttk.Frame(cabecalho)
        controles_anim.pack(anchor="w", pady=(8, 0))
        self.botao_animar = ttk.Button(
            controles_anim,
            text="▶ Animar",
            command=self.alternar_animacao,
            state="disabled",
        )
        self.botao_animar.pack(side="left")
        self.botao_reiniciar = ttk.Button(
            controles_anim,
            text="↺ Reiniciar",
            command=self.reiniciar_animacao,
            state="disabled",
        )
        self.botao_reiniciar.pack(side="left", padx=(4, 0))
        self.botao_passo_ant = ttk.Button(
            controles_anim,
            text="‹",
            width=3,
            command=lambda: self._mover_passo(-1),
            state="disabled",
        )
        self.botao_passo_ant.pack(side="left", padx=(8, 0))
        self.botao_passo_prox = ttk.Button(
            controles_anim,
            text="›",
            width=3,
            command=lambda: self._mover_passo(1),
            state="disabled",
        )
        self.botao_passo_prox.pack(side="left", padx=(2, 0))

        ttk.Label(controles_anim, text="Velocidade:").pack(side="left", padx=(14, 4))
        self.velocidade_var = tk.DoubleVar(value=5.0)
        self.escala_velocidade = ttk.Scale(
            controles_anim,
            from_=1,
            to=10,
            orient="horizontal",
            length=120,
            variable=self.velocidade_var,
            command=self._ao_mudar_velocidade,
        )
        self.escala_velocidade.pack(side="left")
        self.velocidade_label = ttk.Label(controles_anim, text="5×", width=4)
        self.velocidade_label.pack(side="left", padx=(4, 0))

        self.mostrar_bfs_var = tk.BooleanVar(value=True)
        self.check_bfs = ttk.Checkbutton(
            controles_anim,
            text="Mostrar cálculo completo (BFS)",
            variable=self.mostrar_bfs_var,
            command=self._ao_alternar_bfs,
        )
        self.check_bfs.pack(side="left", padx=(14, 0))

        self.progresso_label = ttk.Label(controles_anim, text="")
        self.progresso_label.pack(side="left", padx=(12, 0))

        self.label_arquivo = ttk.Label(cabecalho, text="Nenhum arquivo escolhido")
        self.label_arquivo.pack(anchor="w", pady=(8, 0))

        principal = ttk.PanedWindow(janela, orient="horizontal")
        principal.pack(fill="both", expand=True, padx=18, pady=(0, 12))

        visual = ttk.Frame(principal)
        principal.add(visual, weight=3)
        self.tela = tk.Canvas(
            visual,
            background="#eef2f7",
            highlightthickness=1,
            highlightbackground="#ccd4df",
        )
        self.tela.pack(fill="both", expand=True)
        self.tela.bind("<Configure>", self.redimensionar_preview)
        self.tela.bind("<MouseWheel>", self._ao_rolar_mouse)
        self.tela.bind("<Button-4>", lambda e: self._alterar_zoom(1.25, (e.x, e.y)))
        self.tela.bind("<Button-5>", lambda e: self._alterar_zoom(1 / 1.25, (e.x, e.y)))
        self.tela.bind("<ButtonPress-1>", self._iniciar_arrasto)
        self.tela.bind("<B1-Motion>", self._arrastar)

        lateral = ttk.Frame(principal, width=300)
        principal.add(lateral, weight=1)
        self.status = ttk.Label(
            lateral,
            text="Aguardando uma planta.",
            font=("Segoe UI", 11, "bold"),
            wraplength=280,
        )
        self.status.pack(anchor="w", pady=(6, 12))
        self.resumo = tk.Text(
            lateral,
            height=14,
            wrap="word",
            font=("Consolas", 10),
            relief="flat",
            padx=10,
            pady=10,
        )
        self.resumo.pack(fill="both", expand=True)
        self.resumo.configure(state="disabled")

    def escrever_resumo(self, texto):
        self.resumo.configure(state="normal")
        self.resumo.delete("1.0", "end")
        self.resumo.insert("1.0", texto)
        self.resumo.configure(state="disabled")

    def escolher(self):
        arquivo = filedialog.askopenfilename(
            title="Escolha a planta bitmap",
            filetypes=[
                ("Bitmap", "*.bmp"),
                ("Imagens", "*.png *.jpg *.jpeg *.gif *.tif *.tiff"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if not arquivo:
            return

        self._parar_animacao()
        self.status.configure(text="Calculando o menor trajeto...")
        self.janela.update_idletasks()
        try:
            planta = ler_planta(arquivo)
            rede = RedeDePlanta(planta)
            trajeto, visitados = rede.encontrar_trajeto(registrar_visitados=True)
            with Image.open(arquivo) as original:
                imagem_base = original.convert("RGB")
        except (OSError, ValueError) as erro:
            messagebox.showerror(
                "Falha no processamento",
                str(erro),
                parent=self.janela,
            )
            self.status.configure(text="O processamento não foi concluído.")
            return

        self.arquivo_atual = arquivo
        self.planta_atual = planta
        self.imagem_base = imagem_base
        self._buffer_busca = imagem_base.copy()
        self._visitados_pintados = 0
        self.trajeto = trajeto
        self.visitados = visitados
        self.passo_animacao = 0
        self.modo_ajuste = True
        self.pan_x = 0.0
        self.pan_y = 0.0

        self.label_arquivo.configure(
            text=(
                f"{Path(arquivo).name}  |  "
                f"{planta.largura} × {planta.altura} px"
            )
        )
        for botao in (
            self.botao_exportar,
            self.botao_zoom_menos,
            self.botao_zoom_mais,
            self.botao_ajustar,
        ):
            botao.configure(state="normal")

        if trajeto is None:
            self.status.configure(text="Não existe trajeto possível.")
            self.escrever_resumo(
                "A busca verificou todos os pixels alcançáveis "
                f"({len(visitados):,} nós) e não encontrou uma área verde."
            )
        else:
            movimentos = converter_movimentos(trajeto)
            self.status.configure(
                text=(
                    f"Trajeto localizado: {len(movimentos)} movimentos, "
                    f"{len(visitados):,} nós explorados e "
                    f"{rede.numero_conexoes():,} conexões."
                )
            )
            if not movimentos:
                texto = "O equipamento já está na manutenção."
            elif len(movimentos) <= 100:
                texto = "Movimentos:\n" + " ".join(movimentos)
            else:
                texto = (
                    f"Resumo: {resumir_movimentos(movimentos)}\n\n"
                    f"Total: {len(movimentos)} movimentos."
                )
            self.escrever_resumo(texto)

        self._sincronizar_modo_animacao(iniciar=True)

    def _mostrar_bfs_ativo(self):
        return bool(self.mostrar_bfs_var.get())

    def _total_visitados_ativos(self):
        if not self._mostrar_bfs_ativo() or not self.visitados:
            return 0
        return len(self.visitados)

    def _total_frames(self):
        total_v = self._total_visitados_ativos()
        total_t = len(self.trajeto) if self.trajeto else 0
        return total_v + total_t

    def _sincronizar_modo_animacao(self, iniciar=False):
        if self.imagem_base is None:
            return
        pode_animar = self._total_frames() > 1
        estado_anim = "normal" if pode_animar else "disabled"
        for botao in (
            self.botao_animar,
            self.botao_reiniciar,
            self.botao_passo_ant,
            self.botao_passo_prox,
        ):
            botao.configure(state=estado_anim)

        if pode_animar:
            self.reiniciar_animacao(iniciar=iniciar)
        else:
            self._parar_animacao()
            self._renderizar_passo(0)

    def _ao_alternar_bfs(self):
        if self.imagem_base is None:
            return
        estava_animando = self.animando
        self._sincronizar_modo_animacao(iniciar=estava_animando)

    def _ao_mudar_velocidade(self, _valor=None):
        vel = max(1, min(10, int(round(self.velocidade_var.get()))))
        self.velocidade_label.configure(text=f"{vel}×")

    def _parametros_animacao(self):
        vel = max(1, min(10, int(round(self.velocidade_var.get()))))
        total_v = self._total_visitados_ativos()
        if self.passo_animacao < total_v:
            if total_v <= 150:
                atraso = max(20, int(round(450 * (0.72 ** (vel - 1)))))
                return 1, atraso
            if vel <= 2:
                return 1, (90, 35)[vel - 1]
            salto = max(1, int((total_v / 220) * (1.8 ** (vel - 5))))
            return salto, 25

        total_t = max(1, len(self.trajeto) - 1) if self.trajeto else 1
        if total_t <= 80:
            atraso = max(25, int(round(580 * (0.72 ** (vel - 1)))))
            return 1, atraso
        if vel <= 3:
            atraso = (160, 80, 35)[vel - 1]
            return 1, atraso
        salto = max(1, int((total_t / 300) * (2 ** (vel - 5))))
        return salto, 25

    def _atualizar_buffer_busca(self, quantidade):
        if self.imagem_base is None or not self.visitados:
            return
        quantidade = max(0, min(quantidade, len(self.visitados)))
        if quantidade < self._visitados_pintados or self._buffer_busca is None:
            self._buffer_busca = self.imagem_base.copy()
            self._visitados_pintados = 0
        if quantidade > self._visitados_pintados:
            matriz = self.planta_atual.matriz if self.planta_atual else None
            pintar_visitados(
                self._buffer_busca,
                self.visitados,
                self._visitados_pintados,
                quantidade,
                matriz=matriz,
            )
            self._visitados_pintados = quantidade

    def _renderizar_passo(self, passo):
        if self.imagem_base is None:
            return
        total_frames = self._total_frames()
        if total_frames == 0:
            self.imagem_processada = self.imagem_base.copy()
            self.progresso_label.configure(text="")
            self.redimensionar_preview()
            return

        ultimo = total_frames - 1
        self.passo_animacao = max(0, min(passo, ultimo))
        total_v = self._total_visitados_ativos()

        if self.passo_animacao < total_v:
            qtd_visitados = self.passo_animacao + 1
            self._atualizar_buffer_busca(qtd_visitados)
            frame = self._buffer_busca.copy()
            if max(frame.size) < 200:
                linha, coluna = self.visitados[self.passo_animacao]
                if self.planta_atual is None or self.planta_atual.matriz[linha][coluna] == ABERTA:
                    frame.putpixel((coluna, linha), COR_ATUAL)
            self.imagem_processada = frame
            self.progresso_label.configure(
                text=f"Explorando BFS: {qtd_visitados:,} / {total_v:,} nós"
            )
        else:
            if total_v > 0:
                self._atualizar_buffer_busca(total_v)
                base_rota = self._buffer_busca
            else:
                base_rota = self.imagem_base
            passo_rota = self.passo_animacao - total_v
            self.imagem_processada = desenhar_progresso_trajeto(
                base_rota,
                self.trajeto,
                passo_atual=passo_rota,
            )
            total_passos = max(0, len(self.trajeto) - 1)
            self.progresso_label.configure(
                text=f"Percorrendo rota: {passo_rota} / {total_passos} passos"
            )

        self.redimensionar_preview()

    def _parar_animacao(self):
        if self._timer_animacao is not None:
            self.janela.after_cancel(self._timer_animacao)
            self._timer_animacao = None
        self.animando = False
        self.botao_animar.configure(text="▶ Animar")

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
        self.botao_animar.configure(text="⏸ Pausar")
        self._agendar_proximo_passo()

    def reiniciar_animacao(self, iniciar=False):
        if self._total_frames() == 0:
            return
        self._parar_animacao()
        self._renderizar_passo(0)
        if iniciar and self._total_frames() > 1:
            self.animando = True
            self.botao_animar.configure(text="⏸ Pausar")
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
        total_v = self._total_visitados_ativos()
        ultimo = self._total_frames() - 1
        if self.passo_animacao < total_v - 1:
            proximo = min(total_v - 1, self.passo_animacao + salto)
        elif self.passo_animacao == total_v - 1 and total_v < self._total_frames():
            proximo = total_v
        else:
            proximo = min(ultimo, self.passo_animacao + salto)
        self._renderizar_passo(proximo)
        if proximo >= ultimo:
            self._parar_animacao()
            return
        self._agendar_proximo_passo()

    def ajustar_na_tela(self):
        if self.imagem_processada is None:
            return
        self.modo_ajuste = True
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.redimensionar_preview()

    def _alterar_zoom(self, fator, ancora=None):
        if self.imagem_processada is None:
            return
        zoom_anterior = self.zoom
        novo_zoom = max(0.05, min(80.0, zoom_anterior * fator))
        if abs(novo_zoom - zoom_anterior) < 1e-6:
            return

        if ancora is not None:
            canvas_w = max(1, self.tela.winfo_width())
            canvas_h = max(1, self.tela.winfo_height())
            mx, my = ancora
            dx = mx - (canvas_w / 2 + self.pan_x)
            dy = my - (canvas_h / 2 + self.pan_y)
            escala = novo_zoom / zoom_anterior
            self.pan_x -= dx * (escala - 1)
            self.pan_y -= dy * (escala - 1)

        self.modo_ajuste = False
        self.zoom = novo_zoom
        self.redimensionar_preview()

    def _ao_rolar_mouse(self, evento):
        if evento.delta > 0:
            self._alterar_zoom(1.25, (evento.x, evento.y))
        elif evento.delta < 0:
            self._alterar_zoom(1 / 1.25, (evento.x, evento.y))

    def _iniciar_arrasto(self, evento):
        self._arrasto_inicio = (evento.x, evento.y)

    def _arrastar(self, evento):
        if self.imagem_processada is None or self._arrasto_inicio is None:
            return
        dx = evento.x - self._arrasto_inicio[0]
        dy = evento.y - self._arrasto_inicio[1]
        self._arrasto_inicio = (evento.x, evento.y)
        self.modo_ajuste = False
        self.pan_x += dx
        self.pan_y += dy
        self.redimensionar_preview()

    def redimensionar_preview(self, _evento=None):
        if self.imagem_processada is None:
            return
        canvas_w = self.tela.winfo_width()
        canvas_h = self.tela.winfo_height()
        if canvas_w <= 1 or canvas_h <= 1:
            return

        img_w, img_h = self.imagem_processada.size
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

        self.tela.delete("all")
        if vis_x1 <= vis_x0 or vis_y1 <= vis_y0:
            return

        crop_x0 = max(0, int((vis_x0 - origin_x) / self.zoom))
        crop_y0 = max(0, int((vis_y0 - origin_y) / self.zoom))
        crop_x1 = min(img_w, max(crop_x0 + 1, int(math.ceil((vis_x1 - origin_x) / self.zoom))))
        crop_y1 = min(img_h, max(crop_y0 + 1, int(math.ceil((vis_y1 - origin_y) / self.zoom))))

        target_w = max(1, int(round((crop_x1 - crop_x0) * self.zoom)))
        target_h = max(1, int(round((crop_y1 - crop_y0) * self.zoom)))

        filtro = (
            Image.Resampling.NEAREST
            if (self.zoom >= 1.0 or max(img_w, img_h) < 200)
            else Image.Resampling.BILINEAR
        )
        recorte = self.imagem_processada.crop((crop_x0, crop_y0, crop_x1, crop_y1))
        previa = recorte.resize((target_w, target_h), filtro)
        self.preview_tk = ImageTk.PhotoImage(previa)

        pos_x = int(round(origin_x + crop_x0 * self.zoom))
        pos_y = int(round(origin_y + crop_y0 * self.zoom))
        self.tela.create_image(pos_x, pos_y, image=self.preview_tk, anchor="nw")
        self.zoom_label.configure(text=f"{round(self.zoom * 100)}%")

    def exportar(self):
        if self.imagem_processada is None:
            return
        destino = filedialog.asksaveasfilename(
            title="Exportar planta processada",
            initialfile=Path(self.arquivo_atual).stem + "_trajeto.png",
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("Bitmap", "*.bmp")],
        )
        if not destino:
            return
        try:
            if self.imagem_base is not None and self.trajeto:
                if self._mostrar_bfs_ativo() and self.visitados:
                    self._atualizar_buffer_busca(len(self.visitados))
                    base = self._buffer_busca
                else:
                    base = self.imagem_base
                imagem_para_salvar = desenhar_progresso_trajeto(base, self.trajeto)
            else:
                imagem_para_salvar = self.imagem_processada
            imagem_para_salvar.save(destino)
            self.status.configure(text=f"Planta exportada em {destino}")
        except OSError as erro:
            messagebox.showerror(
                "Erro ao exportar",
                str(erro),
                parent=self.janela,
            )


def iniciar_aplicativo():
    janela = tk.Tk()
    PainelRota(janela)
    janela.mainloop()
