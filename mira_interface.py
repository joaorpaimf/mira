"""
MIRA - janela de abertura
Escolhe os EPIs cobrados e a camera, e abre o mira_webcam.py com essas
opcoes (como outro processo; o video abre na janela de sempre).

Uso:  "MIRA (clique aqui).bat" (duplo clique)   ou   python mira_interface.py
"""
import ctypes
import os
import subprocess
import sys
import threading
import tkinter as tk
from collections import deque
from tkinter import filedialog, font, messagebox, ttk

PASTA = os.path.dirname(os.path.abspath(__file__))
MARCA = os.path.join(PASTA, "marca")

# Paleta da marca (guia de design do MIRA)
AZUL_PROFUNDO = "#021849"
AZUL_ACO = "#2D4273"
BRANCO_GELO = "#F2F2EE"
CINZA_TECNICO = "#4F5870"
NEVOA = "#A9B1C6"

# (nome em --epis, texto na janela, arquivo do modelo, lembrete)
# Mesmos nomes do EPIS do mira_webcam.py
EPIS = [
    ("capacete", "Capacete", "mira_ppe.pt", ""),
    ("colete", "Colete", "mira_ppe.pt", ""),
    ("luvas", "Luvas", "mira_maos.pt", "câmera de perto"),
    ("oculos", "Óculos", "mira_maos.pt", "câmera de perto"),
    ("cinturao", "Cinturão", "mira_cinturao.pt", "só câmera de trabalho em altura"),
]
PADRAO = ("capacete", "colete")
NEGRITO = ("Segoe UI", 14, "bold")


def aplicar_cores(raiz):
    """Cores da marca. Usa o tema clam porque o tema nativo do Windows
    ignora a cor dos botoes. Letra maior que a padrao (9), porque a janela
    abre em tela cheia."""
    for nome in ("TkDefaultFont", "TkTextFont"):
        font.nametofont(nome).configure(family="Segoe UI", size=12)
    estilo = ttk.Style(raiz)
    estilo.theme_use("clam")
    raiz.configure(background=BRANCO_GELO)
    estilo.configure(".", background=BRANCO_GELO, foreground=AZUL_PROFUNDO)
    estilo.configure("TCheckbutton", padding=4)
    estilo.configure("TRadiobutton", padding=4)
    estilo.map("TCheckbutton", background=[("active", BRANCO_GELO)])
    estilo.map("TRadiobutton", background=[("active", BRANCO_GELO)])
    estilo.configure("Apoio.TLabel", foreground=CINZA_TECNICO)
    estilo.configure("Iniciar.TButton", background=AZUL_PROFUNDO, foreground=BRANCO_GELO,
                     font=NEGRITO, padding=(36, 9), borderwidth=0)
    estilo.map("Iniciar.TButton",
               background=[("disabled", NEVOA), ("pressed", AZUL_ACO), ("active", AZUL_ACO)],
               foreground=[("disabled", BRANCO_GELO)])
    # Fechar discreto: so texto, porque em tela cheia nao ha o X da janela
    estilo.configure("Fechar.TButton", background=BRANCO_GELO, foreground=CINZA_TECNICO,
                     borderwidth=0, padding=(12, 4))
    estilo.map("Fechar.TButton", background=[("active", BRANCO_GELO), ("pressed", BRANCO_GELO)],
               foreground=[("active", AZUL_PROFUNDO)])


class Janela:
    def __init__(self, raiz):
        self.raiz = raiz
        self.processo = None
        self.leitor = None
        self.saida = deque(maxlen=15)  # ultimas linhas escritas pelo MIRA

        raiz.title("MIRA - Verificação de EPI")
        raiz.resizable(False, False)
        raiz.protocol("WM_DELETE_WINDOW", self.fechar)
        aplicar_cores(raiz)
        # Sem os arquivos da marca, a janela abre sem icone e sem logo
        try:
            raiz.iconbitmap(default=os.path.join(MARCA, "mira.ico"))
        except tk.TclError:
            pass
        # Abre em tela cheia, com o bloco no centro (celula do grid com peso
        # e sem sticky). F11 alterna; Esc sai. F nao, porque se digita nos campos.
        raiz.attributes("-fullscreen", True)
        raiz.bind("<F11>", lambda e: raiz.attributes(
            "-fullscreen", not raiz.attributes("-fullscreen")))
        raiz.bind("<Escape>", lambda e: raiz.attributes("-fullscreen", False))
        raiz.grid_rowconfigure(0, weight=1)
        raiz.grid_columnconfigure(0, weight=1)
        q = ttk.Frame(raiz, padding=24)
        q.grid(row=0, column=0)
        try:
            self.logo = tk.PhotoImage(file=os.path.join(MARCA, "mira-logo.png"))
            ttk.Label(q, image=self.logo).grid(row=0, column=0, columnspan=3, pady=(0, 12))
        except tk.TclError:
            pass

        # O que verificar
        ttk.Label(q, text="O que verificar", font=NEGRITO).grid(row=1, column=0, columnspan=3, sticky="w")
        self.marcados = {}
        linha = 2
        for nome, texto, arquivo, lembrete in EPIS:
            var = tk.BooleanVar(value=nome in PADRAO)
            caixa = ttk.Checkbutton(q, text=texto, variable=var)
            caixa.grid(row=linha, column=0, sticky="w")
            # Sem o arquivo do modelo, o EPI nao pode ser escolhido
            if not os.path.exists(os.path.join(PASTA, arquivo)):
                var.set(False)
                caixa.state(["disabled"])
                lembrete = f"(falta {arquivo})"
            ttk.Label(q, text=lembrete, style="Apoio.TLabel").grid(row=linha, column=1, columnspan=2, sticky="w")
            self.marcados[nome] = var
            linha += 1

        # Camera
        ttk.Label(q, text="Câmera", font=NEGRITO).grid(row=linha, column=0, columnspan=3, sticky="w", pady=(16, 0))
        self.fonte = tk.StringVar(value="webcam")
        self.numero_webcam = tk.StringVar(value="0")
        self.video = tk.StringVar()
        self.endereco = tk.StringVar(value="rtsp://")
        self.numero_obs = tk.StringVar(value="1")
        linha += 1
        ttk.Radiobutton(q, text="Webcam nº", variable=self.fonte, value="webcam").grid(row=linha, column=0, sticky="w")
        ttk.Spinbox(q, from_=0, to=9, width=4, textvariable=self.numero_webcam).grid(row=linha, column=1, sticky="w")
        linha += 1
        ttk.Radiobutton(q, text="Arquivo de vídeo", variable=self.fonte, value="video").grid(row=linha, column=0, sticky="w")
        ttk.Entry(q, textvariable=self.video, width=34).grid(row=linha, column=1, sticky="we")
        ttk.Button(q, text="Procurar...", command=self.procurar).grid(row=linha, column=2, padx=(4, 0))
        linha += 1
        ttk.Radiobutton(q, text="Câmera de rede", variable=self.fonte, value="rede").grid(row=linha, column=0, sticky="w")
        ttk.Entry(q, textvariable=self.endereco, width=34).grid(row=linha, column=1, columnspan=2, sticky="we")
        linha += 1
        ttk.Radiobutton(q, text="Drone pelo celular (OBS), câmera nº", variable=self.fonte,
                        value="drone_obs").grid(row=linha, column=0, sticky="w")
        ttk.Spinbox(q, from_=0, to=9, width=4, textvariable=self.numero_obs).grid(row=linha, column=1, sticky="w")
        linha += 1
        ttk.Radiobutton(q, text="Drone por RTMP (controle RC-N3)", variable=self.fonte,
                        value="drone_rtmp").grid(row=linha, column=0, columnspan=3, sticky="w")
        linha += 1

        # No video
        ttk.Label(q, text="No vídeo", font=NEGRITO).grid(row=linha, column=0, columnspan=3, sticky="w", pady=(16, 0))
        linha += 1
        self.qrcode = tk.BooleanVar(value=False)
        caixa = ttk.Checkbutton(q, text="Mostrar QR code do site", variable=self.qrcode)
        caixa.grid(row=linha, column=0, sticky="w")
        lembrete = "Aponte a câmera do celular"
        # Sem o cartao, a opcao nao pode ser escolhida
        if not os.path.exists(os.path.join(MARCA, "mira-qrcode.png")):
            caixa.state(["disabled"])
            lembrete = "(falta marca/mira-qrcode.png)"
        ttk.Label(q, text=lembrete, style="Apoio.TLabel").grid(row=linha, column=1, columnspan=2, sticky="w")
        linha += 1
        # Desmarcada, as caixas dos EPIs mostram so o nome (--sem-porcentagem)
        self.porcentagem = tk.BooleanVar(value=True)
        ttk.Checkbutton(q, text="Mostrar a porcentagem da IA", variable=self.porcentagem).grid(
            row=linha, column=0, sticky="w")
        ttk.Label(q, text="Certeza da IA ao lado do nome", style="Apoio.TLabel").grid(
            row=linha, column=1, columnspan=2, sticky="w")
        linha += 1
        # Camera montada de lado com a TV em pe: o MIRA endireita a imagem (--girar)
        self.de_lado = tk.BooleanVar(value=False)
        self.girar = tk.StringVar(value="direita")
        ttk.Checkbutton(q, text="Câmera de lado (TV em pé)", variable=self.de_lado).grid(
            row=linha, column=0, sticky="w")
        lados = ttk.Frame(q)
        lados.grid(row=linha, column=1, columnspan=2, sticky="w")
        ttk.Radiobutton(lados, text="girar para a direita", variable=self.girar,
                        value="direita").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(lados, text="para a esquerda", variable=self.girar,
                        value="esquerda").grid(row=0, column=1, sticky="w", padx=(12, 0))
        linha += 1

        # Iniciar e status
        self.botao = ttk.Button(q, text="Iniciar", style="Iniciar.TButton", command=self.iniciar)
        self.botao.grid(row=linha, column=0, columnspan=3, pady=(20, 4))
        linha += 1
        ttk.Button(q, text="Fechar", style="Fechar.TButton", command=self.fechar).grid(
            row=linha, column=0, columnspan=3)
        linha += 1
        self.status = tk.StringVar()
        ttk.Label(q, textvariable=self.status, style="Apoio.TLabel", wraplength=560).grid(
            row=linha, column=0, columnspan=3)
        linha += 1
        ttk.Label(q, text="No vídeo:  Q fecha   |   F tela cheia   |   S salva foto   |   A marca a área",
                  style="Apoio.TLabel").grid(row=linha, column=0, columnspan=3, pady=(8, 0))

    def procurar(self):
        arquivo = filedialog.askopenfilename(
            title="Escolha o vídeo",
            filetypes=[("Vídeos", "*.mp4 *.avi *.mov *.mkv"), ("Todos os arquivos", "*.*")])
        if arquivo:
            self.video.set(arquivo)
            self.fonte.set("video")

    def avisar(self, texto):
        messagebox.showwarning("MIRA", texto, parent=self.raiz)

    def comando(self):
        """Monta o comando do mira_webcam.py; None (com aviso) se falta algo."""
        epis = [nome for nome, var in self.marcados.items() if var.get()]
        if not epis:
            self.avisar("Marque pelo menos um EPI.")
            return None
        cmd = [sys.executable, os.path.join(PASTA, "mira_webcam.py"), "--epis", ",".join(epis)]
        fonte = self.fonte.get()
        if fonte in ("webcam", "drone_obs"):
            numero = (self.numero_webcam if fonte == "webcam" else self.numero_obs).get().strip()
            if not numero.isdigit():
                self.avisar("O número da câmera precisa ser 0, 1, 2...")
                return None
            cmd += ["--camera", numero] if fonte == "webcam" else ["--drone", "--fonte", numero]
        elif fonte == "video":
            if not os.path.isfile(self.video.get()):
                self.avisar("Escolha um arquivo de vídeo.")
                return None
            cmd += ["--fonte", self.video.get()]
        elif fonte == "rede":
            endereco = self.endereco.get().strip()
            if endereco in ("", "rtsp://"):
                self.avisar("Digite o endereço da câmera (rtsp://...).")
                return None
            cmd += ["--fonte", endereco]
        else:
            cmd += ["--drone"]
        if self.qrcode.get():
            cmd += ["--qrcode"]
        if not self.porcentagem.get():
            cmd += ["--sem-porcentagem"]
        if self.de_lado.get():
            if fonte.startswith("drone"):
                self.avisar("A câmera de lado não vale para o drone.")
                return None
            cmd += ["--girar", self.girar.get()]
        return cmd

    def iniciar(self):
        cmd = self.comando()
        if cmd is None:
            return
        self.saida.clear()
        # Sem buffer, para as mensagens chegarem na hora, e em UTF-8, para
        # caracteres que o Windows nao sabe escrever nao derrubarem o MIRA
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        self.processo = subprocess.Popen(cmd, cwd=PASTA, env=env, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT, text=True,
                                         encoding="utf-8", errors="replace")
        self.leitor = threading.Thread(target=self.ler_saida, args=(self.processo,), daemon=True)
        self.leitor.start()
        self.botao.state(["disabled"])
        self.status.set("Abrindo o MIRA... na primeira vez com um EPI novo pode levar 1 min")
        self.raiz.after(300, self.acompanhar)

    def ler_saida(self, processo):
        # Roda numa thread: so guarda as linhas, a janela le em acompanhar()
        for linha in processo.stdout:
            if linha.strip():
                self.saida.append(linha.strip())

    def acompanhar(self):
        """A cada 300 ms enquanto o MIRA esta aberto."""
        if self.saida:
            self.status.set(self.saida[-1])
        codigo = self.processo.poll()
        if codigo is None:
            self.raiz.after(300, self.acompanhar)
            return
        self.leitor.join(timeout=2)  # pega as ultimas linhas
        self.processo = None
        self.botao.state(["!disabled"])
        self.status.set("")
        if codigo != 0:
            messagebox.showerror("MIRA", "O MIRA fechou com erro:\n\n" + "\n".join(self.saida),
                                 parent=self.raiz)

    def fechar(self):
        if self.processo is not None:
            if not messagebox.askyesno("MIRA", "O MIRA está aberto. Fechar ele também?",
                                       parent=self.raiz):
                return
            self.processo.terminate()
        self.raiz.destroy()


def main():
    # Id proprio no Windows: sem ele a barra de tarefas agrupa a janela com o
    # pythonw.exe e mostra o icone do Python
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MIRA.Verificacao")
        except (AttributeError, OSError):
            pass
    raiz = tk.Tk()
    Janela(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
