"""
MIRA - janela de abertura
Escolhe os EPIs cobrados e a camera, e abre o mira_webcam.py com essas
opcoes (como outro processo; o video abre na janela de sempre).

Uso:  MIRA.bat (duplo clique)   ou   python mira_interface.py
"""
import os
import subprocess
import sys
import threading
import tkinter as tk
from collections import deque
from tkinter import filedialog, messagebox, ttk

PASTA = os.path.dirname(os.path.abspath(__file__))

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
NEGRITO = ("Segoe UI", 10, "bold")


class Janela:
    def __init__(self, raiz):
        self.raiz = raiz
        self.processo = None
        self.leitor = None
        self.saida = deque(maxlen=15)  # ultimas linhas escritas pelo MIRA

        raiz.title("MIRA - Verificação de EPI")
        raiz.resizable(False, False)
        raiz.protocol("WM_DELETE_WINDOW", self.fechar)
        q = ttk.Frame(raiz, padding=16)
        q.grid()

        # O que verificar
        ttk.Label(q, text="O que verificar", font=NEGRITO).grid(row=0, column=0, columnspan=3, sticky="w")
        self.marcados = {}
        linha = 1
        for nome, texto, arquivo, lembrete in EPIS:
            var = tk.BooleanVar(value=nome in PADRAO)
            caixa = ttk.Checkbutton(q, text=texto, variable=var)
            caixa.grid(row=linha, column=0, sticky="w")
            # Sem o arquivo do modelo, o EPI nao pode ser escolhido
            if not os.path.exists(os.path.join(PASTA, arquivo)):
                var.set(False)
                caixa.state(["disabled"])
                lembrete = f"(falta {arquivo})"
            ttk.Label(q, text=lembrete, foreground="gray").grid(row=linha, column=1, columnspan=2, sticky="w")
            self.marcados[nome] = var
            linha += 1

        # Camera
        ttk.Label(q, text="Câmera", font=NEGRITO).grid(row=linha, column=0, columnspan=3, sticky="w", pady=(12, 0))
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

        # Iniciar e status
        self.botao = ttk.Button(q, text="Iniciar", command=self.iniciar)
        self.botao.grid(row=linha, column=0, columnspan=3, pady=(16, 4))
        linha += 1
        self.status = tk.StringVar()
        ttk.Label(q, textvariable=self.status, foreground="gray", wraplength=420).grid(
            row=linha, column=0, columnspan=3)
        linha += 1
        ttk.Label(q, text="No vídeo:  Q fecha   |   F tela cheia   |   S salva foto").grid(
            row=linha, column=0, columnspan=3, pady=(8, 0))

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
    raiz = tk.Tk()
    Janela(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
