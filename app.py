import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from caminho_visual import desenhar_trajeto
from grade import RedeDePlanta, converter_movimentos, resumir_movimentos
from planta import ler_planta


class PainelRota:
    def __init__(self, janela):
        self.janela = janela
        self.janela.title("CSI105 | Planejador de acesso")
        self.janela.geometry("980x680")
        self.janela.minsize(760, 560)
        self.imagem_processada = None
        self.preview_tk = None
        self.arquivo_atual = None

        cabecalho = ttk.Frame(janela, padding=18)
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

        self.status.configure(text="Calculando o menor trajeto...")
        self.janela.update_idletasks()
        try:
            planta = ler_planta(arquivo)
            rede = RedeDePlanta(planta)
            trajeto = rede.encontrar_trajeto()
            imagem = desenhar_trajeto(arquivo, trajeto)
        except (OSError, ValueError) as erro:
            messagebox.showerror(
                "Falha no processamento",
                str(erro),
                parent=self.janela,
            )
            self.status.configure(text="O processamento não foi concluído.")
            return

        self.arquivo_atual = arquivo
        self.imagem_processada = imagem
        self.label_arquivo.configure(
            text=(
                f"{Path(arquivo).name}  |  "
                f"{planta.largura} × {planta.altura} px"
            )
        )
        self.botao_exportar.configure(state="normal")
        self.redimensionar_preview()

        if trajeto is None:
            self.status.configure(text="Não existe trajeto possível.")
            self.escrever_resumo(
                "A busca verificou todos os pixels alcançáveis "
                "e não encontrou uma área verde."
            )
            return

        movimentos = converter_movimentos(trajeto)
        self.status.configure(
            text=(
                f"Trajeto localizado: {len(movimentos)} movimentos "
                f"e {rede.numero_conexoes():,} conexões."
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

    def redimensionar_preview(self, _evento=None):
        if self.imagem_processada is None:
            return
        largura = max(1, self.tela.winfo_width() - 24)
        altura = max(1, self.tela.winfo_height() - 24)
        preview = self.imagem_processada.copy()
        preview.thumbnail((largura, altura), Image.Resampling.NEAREST)
        self.preview_tk = ImageTk.PhotoImage(preview)
        self.tela.delete("all")
        self.tela.create_image(
            self.tela.winfo_width() // 2,
            self.tela.winfo_height() // 2,
            image=self.preview_tk,
            anchor="center",
        )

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
            self.imagem_processada.save(destino)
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
