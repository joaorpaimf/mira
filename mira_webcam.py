"""
MIRA - Modelo de Inspecao e Resposta Autonoma
MVP: verificacao de EPI (capacete + colete; luvas + oculos com --modelo-maos;
cinturao com --modelo-cinturao) pela webcam.

Uso:
    python mira_webcam.py                 # webcam padrao
    python mira_webcam.py --camera 1      # outra camera
    python mira_webcam.py --fonte video.mp4
    python mira_webcam.py --modelo-maos mira_maos.pt   # tambem luvas e oculos
    python mira_webcam.py --modelo-cinturao mira_cinturao.pt   # tambem cinturao
    python mira_webcam.py --epis cinturao # escolhe os EPIs cobrados (aqui so cinturao)
    python mira_webcam.py --drone         # DJI Neo via MediaMTX (ver docs/drone-neo.md)

Teclas:  Q = sair   |   S = salvar foto do frame atual   |   F = tela cheia
"""
import argparse
import csv
import ctypes
import os
import platform
import shutil
import sys
import threading
import time
from collections import deque
from datetime import datetime

import cv2
import numpy as np
import yaml
from ultralytics import YOLO

# Classes do modelo treinado
CAPACETE, SEM_CAPACETE, COLETE, SEM_COLETE, PESSOA = 0, 1, 2, 3, 4
# Classes do modelo de maos/rosto (mira_maos.pt): ids 0..3 dele somados a
# DESLOCAMENTO_MAOS, para nao colidir com as de cima
DESLOCAMENTO_MAOS = 5
LUVAS, MAOS, OCULOS, ROSTO = 5, 6, 7, 8
# Classes do modelo de cinturao (mira_cinturao.pt): ids 0..1 dele somados a
# DESLOCAMENTO_CINTURAO
DESLOCAMENTO_CINTURAO = 9
CINTURAO, SEM_CINTURAO = 9, 10

# Nome de cada EPI (usado em --epis e na janela de abertura) e as classes dele
EPIS = {
    "capacete": (CAPACETE, SEM_CAPACETE),
    "colete": (COLETE, SEM_COLETE),
    "luvas": (LUVAS, MAOS),
    "oculos": (OCULOS,),
    "cinturao": (CINTURAO, SEM_CINTURAO),
}

# Cores (BGR)
VERDE = (60, 180, 75)
VERMELHO = (40, 40, 220)
AMARELO = (0, 200, 255)
CINZA = (160, 160, 160)
BRANCO = (255, 255, 255)
# Azul Profundo da marca (#021849), o mesmo do fundo do simbolo da barra
AZUL_PROFUNDO = (73, 24, 2)

COR_CLASSE = {
    CAPACETE: VERDE,
    COLETE: VERDE,
    SEM_CAPACETE: VERMELHO,
    SEM_COLETE: VERMELHO,
    PESSOA: CINZA,
    LUVAS: VERDE,
    OCULOS: VERDE,
    MAOS: VERMELHO,
    ROSTO: CINZA,
    CINTURAO: VERDE,
    SEM_CINTURAO: VERMELHO,
}
NOME_TELA = {
    CAPACETE: "capacete",
    COLETE: "colete",
    SEM_CAPACETE: "SEM capacete",
    SEM_COLETE: "SEM colete",
    PESSOA: "pessoa",
    LUVAS: "luva",
    OCULOS: "oculos",
    MAOS: "mao SEM luva",
    ROSTO: "rosto",
    CINTURAO: "cinturao",
    SEM_CINTURAO: "SEM cinturao",
}

TITULO = "MIRA - Verificacao de EPI"

# Simbolo da marca na barra de cima; sem o arquivo, a barra fica so com o titulo
ARQUIVO_SIMBOLO = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "marca", "mira-simbolo-barra.png")
SIMBOLO = cv2.imread(ARQUIVO_SIMBOLO) if os.path.exists(ARQUIVO_SIMBOLO) else None

# Modo drone: o DJI Fly publica RTMP no MediaMTX, que entrega RTSP aqui
FONTE_DRONE = "rtsp://127.0.0.1:8554/neo"


def centro(b):
    return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)


def dentro(ponto, caixa, folga=0.1):
    """Ponto dentro da caixa (com uma folga proporcional ao tamanho da caixa)."""
    x, y = ponto
    w, h = caixa[2] - caixa[0], caixa[3] - caixa[1]
    return (caixa[0] - folga * w <= x <= caixa[2] + folga * w and
            caixa[1] - folga * h <= y <= caixa[3] + folga * h)


def avaliar_frame(deteccoes, exigidos=frozenset({"capacete", "colete"}), frame_inteiro=True):
    """
    Recebe lista de (classe, conf, caixa) e decide o status do frame.
    exigidos: nomes de EPIS cobrados; os outros nao sao verificados.
    Com frame_inteiro=False (drone), sem nenhuma pessoa detectada o
    resultado e SEM_PESSOA, mesmo com EPIs soltos.
    Retorna (status, faltando, pessoas)
      status: "OK", "NAO_CONFORME" ou "SEM_PESSOA"
      faltando: set com os nomes dos EPIs exigidos que faltam
      pessoas: lista de (caixa, ok, faltando) para desenhar
    """
    pessoas = [d for d in deteccoes if d[0] == PESSOA]
    epis = [d for d in deteccoes if d[0] != PESSOA]

    # Na camera de perto (webcam) a pessoa pode ficar tao perto que o
    # modelo nao acha a "pessoa" inteira. Nesse caso, avaliamos
    # o frame todo como se fosse uma pessoa so. No drone (vista aerea,
    # varias pessoas) isso misturaria EPIs de pessoas diferentes.
    if not pessoas:
        if not epis or not frame_inteiro:
            return "SEM_PESSOA", set(), []
        pessoas = [(PESSOA, 1.0, None)]

    resultado = []
    faltando_geral = set()
    for _, _, caixa in pessoas:
        tem = {c for c, _, b in epis if caixa is None or dentro(centro(b), caixa)}
        faltando = set()
        if "capacete" in exigidos and (CAPACETE not in tem or SEM_CAPACETE in tem):
            faltando.add("capacete")
        if "colete" in exigidos and (COLETE not in tem or SEM_COLETE in tem):
            faltando.add("colete")
        if "luvas" in exigidos and (LUVAS not in tem or MAOS in tem):
            faltando.add("luvas")
        # Oculos nao tem classe negativa: falta se nao aparecer
        if "oculos" in exigidos and OCULOS not in tem:
            faltando.add("oculos")
        if "cinturao" in exigidos and (CINTURAO not in tem or SEM_CINTURAO in tem):
            faltando.add("cinturao")
        resultado.append((caixa, not faltando, faltando))
        faltando_geral |= faltando

    status = "OK" if not faltando_geral else "NAO_CONFORME"
    return status, faltando_geral, resultado


def desenhar_caixa(frame, caixa, cor, texto, espessura=2):
    x1, y1, x2, y2 = map(int, caixa)
    cv2.rectangle(frame, (x1, y1), (x2, y2), cor, espessura)
    (tw, th), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
    y_txt = max(y1, th + 8)
    cv2.rectangle(frame, (x1, y_txt - th - 8), (x1 + tw + 8, y_txt), cor, -1)
    cv2.putText(frame, texto, (x1 + 4, y_txt - 5), cv2.FONT_HERSHEY_SIMPLEX,
                0.55, BRANCO, 1, cv2.LINE_AA)


def desenhar_painel(frame, status, faltando, fps, fps_ia, titulo="MIRA | Verificacao de EPI"):
    h, w = frame.shape[:2]
    if status == "OK":
        cor, texto = VERDE, "CONFORME"
        detalhe = "EPI completo"
    elif status == "NAO_CONFORME":
        cor, texto = VERMELHO, "NAO CONFORME"
        detalhe = "Falta: " + ", ".join(sorted(faltando))
    elif status == "VERIFICANDO":
        cor, texto = AMARELO, "VERIFICANDO..."
        detalhe = "Analisando a imagem"
    elif status == "SEM_SINAL":
        cor, texto = AMARELO, "SEM SINAL"
        detalhe = "Reconectando a camera..."
    elif status == "AGUARDANDO_DRONE":
        cor, texto = CINZA, "AGUARDANDO DRONE"
        detalhe = "Inicie a transmissao RTMP no DJI Fly"
    else:
        cor, texto = CINZA, "AGUARDANDO"
        detalhe = "Nenhuma pessoa na imagem"

    # Barra superior com a marca
    cv2.rectangle(frame, (0, 0), (w, 36), AZUL_PROFUNDO, -1)
    x_titulo = 12
    if SIMBOLO is not None:
        sh, sw = SIMBOLO.shape[:2]
        frame[4:4 + sh, 6:6 + sw] = SIMBOLO
        x_titulo = 40
    cv2.putText(frame, titulo, (x_titulo, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, BRANCO, 2, cv2.LINE_AA)
    # FPS da tela e FPS do modelo (IA), que pode ser menor
    cv2.putText(frame, f"{fps:4.1f} FPS | IA {fps_ia:4.1f}", (w - 200, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, BRANCO, 1, cv2.LINE_AA)

    # Barra inferior com o status e o detalhe na mesma linha
    cv2.rectangle(frame, (0, h - 40), (w, h), cor, -1)
    cv2.putText(frame, texto, (12, h - 13), cv2.FONT_HERSHEY_SIMPLEX,
                0.8, BRANCO, 2, cv2.LINE_AA)
    (tw, _), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
    cv2.putText(frame, detalhe, (12 + tw + 20, h - 13), cv2.FONT_HERSHEY_SIMPLEX,
                0.6, BRANCO, 1, cv2.LINE_AA)


def encaixar_na_tela(frame, largura, altura):
    """Aumenta o frame para o tamanho da tela sem distorcer (faixas pretas nas sobras)."""
    if largura <= 0 or altura <= 0:
        return frame
    h, w = frame.shape[:2]
    escala = min(largura / w, altura / h)
    nw, nh = int(w * escala), int(h * escala)
    tela = np.zeros((altura, largura, 3), dtype=frame.dtype)
    x, y = (largura - nw) // 2, (altura - nh) // 2
    tela[y:y + nh, x:x + nw] = cv2.resize(frame, (nw, nh))
    return tela


class Registro:
    """Salva cada verificacao em CSV + foto quando for nao conforme."""

    def __init__(self, pasta="registros"):
        self.pasta = pasta
        os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
        self.csv = os.path.join(pasta, "verificacoes.csv")
        if not os.path.exists(self.csv):
            with open(self.csv, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(["data_hora", "status", "faltando", "foto"])

    def salvar(self, status, faltando, frame):
        agora = datetime.now()
        foto = ""
        if status == "NAO_CONFORME":
            foto = os.path.join(self.pasta, "fotos",
                                agora.strftime("%Y%m%d_%H%M%S") + ".jpg")
            cv2.imwrite(foto, frame)
        with open(self.csv, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([agora.strftime("%Y-%m-%d %H:%M:%S"), status,
                                    "|".join(sorted(faltando)), foto])
        print(f"[{agora:%H:%M:%S}] {status} {', '.join(sorted(faltando))}")


def abrir_fonte(fonte):
    if fonte.isdigit():
        idx = int(fonte)
        # No Windows o backend DirectShow abre a webcam bem mais rapido.
        # Em 1280x720 o DirectShow so entrega YUY2 a 10 FPS; em 848x480
        # (16:9, preenche a tela cheia) chega a 30 FPS. O modelo roda em
        # 480px, entao nao perde deteccao.
        if platform.system() == "Windows":
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
        else:
            cap = cv2.VideoCapture(idx)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 848)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
    elif os.path.isfile(fonte):
        cap = cv2.VideoCapture(fonte)
    else:
        # Fonte de rede (RTSP do CFTV ou do drone): TCP e sem buffer na
        # abertura. No Windows o plugin FFmpeg do OpenCV le o ambiente pelo
        # msvcrt.dll, que nao enxerga o os.environ do Python; grava nos dois.
        opcoes = "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay"
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = opcoes
        if platform.system() == "Windows":
            ctypes.cdll.msvcrt._putenv(("OPENCV_FFMPEG_CAPTURE_OPTIONS=" + opcoes).encode())
        # Sem os limites, rede caida trava a abertura/leitura por ~30 s
        cap = cv2.VideoCapture(fonte, cv2.CAP_FFMPEG,
                               [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000,
                                cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000])
        # O BUFFERSIZE nao vale no FFmpeg: le numa thread e fica so com o
        # frame mais recente, senao o atraso acumula (ver LeitorEmThread)
        return LeitorEmThread(cap) if cap.isOpened() else cap
    # Nao acumula frames atrasados no buffer
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


def aguardar_fonte(fonte, status, titulo, tela_cheia, inferencia):
    """
    Tela de espera quando nao ha video (camera caiu ou drone ainda sem
    transmitir). Tenta abrir a fonte a cada 3 s; Q sai e F alterna tela cheia.
    Retorna (cap, tela_cheia); cap e None se apertou Q.
    """
    preto = np.zeros((480, 848, 3), np.uint8)
    proxima = time.time() + 3
    while True:
        tela = preto.copy()
        desenhar_painel(tela, status, set(), 0.0, 0.0, titulo)
        try:
            _, _, largura, altura = cv2.getWindowImageRect(TITULO)
        except cv2.error:
            largura = altura = 0  # janela fechada no X; o imshow recria
        cv2.imshow(TITULO, encaixar_na_tela(tela, largura, altura))
        tecla = cv2.waitKey(100) & 0xFF
        if tecla == ord("q"):
            return None, tela_cheia
        if tecla == ord("f"):
            tela_cheia = not tela_cheia
            modo = cv2.WINDOW_FULLSCREEN if tela_cheia else cv2.WINDOW_NORMAL
            cv2.setWindowProperty(TITULO, cv2.WND_PROP_FULLSCREEN, modo)
        if time.time() >= proxima:
            cap = abrir_fonte(fonte)
            if cap.isOpened() and cap.read()[0]:
                msg = "Drone conectado" if status == "AGUARDANDO_DRONE" else "Camera reconectada"
                print(f"[{datetime.now():%H:%M:%S}] {msg}")
                # Comeca do zero: nada do que foi visto antes da queda vale agora
                if inferencia:
                    inferencia.zerar()
                return cap, tela_cheia
            cap.release()
            proxima = time.time() + 3


def carregar_modelo(caminho, imgsz):
    """
    No CPU o OpenVINO roda a inferencia ~4x mais rapido que o PyTorch.
    Na primeira execucao exporta o .pt para OpenVINO (leva ~1 min) e depois
    reaproveita a pasta. Se nao der, segue com o .pt mesmo.
    """
    if not caminho.endswith(".pt"):
        return aquecer(YOLO(caminho, task="detect"), imgsz)
    pasta = caminho[:-3] + "_openvino_model"
    meta = os.path.join(pasta, "metadata.yaml")
    if os.path.exists(meta):
        with open(meta, encoding="utf-8") as f:
            imgsz_exportado = yaml.safe_load(f).get("imgsz")
        if imgsz_exportado != [imgsz, imgsz]:
            shutil.rmtree(pasta)  # exportado com outro --imgsz
    if not os.path.exists(pasta):
        try:
            print("Exportando modelo para OpenVINO (so na primeira vez)...")
            YOLO(caminho).export(format="openvino", imgsz=imgsz)
        except Exception as e:
            print("Sem OpenVINO, usando PyTorch (mais lento):", e)
            return aquecer(YOLO(caminho), imgsz)
    return aquecer(YOLO(pasta, task="detect"), imgsz)


def aquecer(modelo, imgsz):
    """A 1a inferencia carrega/compila o modelo (varios segundos). Faz antes
    de abrir a camera para o video nao comecar travado."""
    print("Carregando modelo...")
    modelo.predict(np.zeros((480, 640, 3), np.uint8), imgsz=imgsz, verbose=False)
    return modelo


class Verificador:
    """Roda o modelo num frame e estabiliza o status com os ultimos frames."""

    def __init__(self, modelo, conf, imgsz, janela, modelo_maos=None,
                 pasta="registros", frame_inteiro=True, modelo_cinturao=None,
                 exigidos=frozenset({"capacete", "colete"})):
        self.modelo = modelo
        self.modelo_maos = modelo_maos
        self.modelo_cinturao = modelo_cinturao
        self.exigidos = exigidos
        # So avalia e desenha as classes dos EPIs exigidos (mais pessoa e rosto)
        self.classes = {PESSOA, ROSTO}.union(*(EPIS[e] for e in exigidos))
        self.conf = conf
        self.imgsz = imgsz
        self.frame_inteiro = frame_inteiro
        self.registro = Registro(pasta)
        self.historico = deque(maxlen=janela)
        self.status_confirmado = "SEM_PESSOA"
        self.faltando_confirmado = set()

    def zerar(self):
        """Esquece os frames anteriores (usado ao reconectar a camera)."""
        self.historico.clear()
        self.status_confirmado = "SEM_PESSOA"
        self.faltando_confirmado = set()

    def detectar(self, modelo, frame, deslocamento=0):
        res = modelo.predict(frame, conf=self.conf, imgsz=self.imgsz, verbose=False)[0]
        return [(int(c) + deslocamento, float(p), b.tolist()) for c, p, b in
                zip(res.boxes.cls, res.boxes.conf, res.boxes.xyxy)]

    def processar(self, frame):
        """Retorna (deteccoes, pessoas, painel, faltando_confirmado)."""
        deteccoes = self.detectar(self.modelo, frame)
        if self.modelo_maos is not None:
            deteccoes += self.detectar(self.modelo_maos, frame, DESLOCAMENTO_MAOS)
        if self.modelo_cinturao is not None:
            deteccoes += self.detectar(self.modelo_cinturao, frame, DESLOCAMENTO_CINTURAO)
        deteccoes = [d for d in deteccoes if d[0] in self.classes]

        status, faltando, pessoas = avaliar_frame(deteccoes, self.exigidos, self.frame_inteiro)
        historico = self.historico
        historico.append((status, frozenset(faltando)))

        # So muda o status quando a maioria dos ultimos frames concorda
        votos = [s for s, _ in historico]
        mais_comum = max(set(votos), key=votos.count)
        if votos.count(mais_comum) >= 0.7 * len(historico) and len(historico) == historico.maxlen:
            falt = [f for s, f in historico if s == mais_comum]
            novo_faltando = set(max(set(falt), key=falt.count))
            if mais_comum != self.status_confirmado or novo_faltando != self.faltando_confirmado:
                self.status_confirmado, self.faltando_confirmado = mais_comum, novo_faltando
                if self.status_confirmado != "SEM_PESSOA":
                    self.registro.salvar(self.status_confirmado, self.faltando_confirmado, frame)
        painel = self.status_confirmado
        if status != "SEM_PESSOA" and self.status_confirmado == "SEM_PESSOA":
            painel = "VERIFICANDO"
        return deteccoes, pessoas, painel, self.faltando_confirmado


class LeitorEmThread:
    """
    Le a fonte de rede numa thread, no ritmo do stream, e guarda so o frame
    mais recente. Se o loop principal ficar mais lento que o stream (CPU
    ocupada, janela em segundo plano), os frames velhos sao descartados em
    vez de acumular atraso na fila do FFmpeg/MediaMTX. Mesmo contrato do
    cv2.VideoCapture para o resto do script (read, isOpened, release).
    """

    def __init__(self, cap):
        self.cap = cap
        self.lock = threading.Lock()
        self.novo_frame = threading.Event()
        self.ok, self.frame = True, None
        self.rodando = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        while self.rodando:
            ok, frame = self.cap.read()
            with self.lock:
                self.ok, self.frame = ok, frame
                self.novo_frame.set()
            if not ok:
                break

    def read(self):
        """Espera um frame que ainda nao foi entregue (ou a falha da leitura)."""
        self.novo_frame.wait()
        with self.lock:
            if self.ok:
                self.novo_frame.clear()
            return self.ok, self.frame

    def isOpened(self):
        return self.cap.isOpened()

    def release(self):
        # Espera a leitura em andamento (ate o timeout de 5 s) antes de soltar
        self.rodando = False
        self.thread.join()
        self.cap.release()


class InferenciaEmThread:
    """
    Roda o Verificador numa thread, sempre no frame mais recente da camera.
    Assim a tela anda na velocidade da camera (30 FPS) mesmo que o modelo
    seja mais lento; as caixas mostradas sao as da ultima inferencia.
    """

    def __init__(self, verificador):
        self.verificador = verificador
        self.lock = threading.Lock()
        self.novo_frame = threading.Event()
        self.frame = None
        self.resultado = ([], [], "SEM_PESSOA", set())
        self.fps = 0.0
        self.rodando = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def enviar(self, frame):
        with self.lock:
            self.frame = frame
        self.novo_frame.set()

    def ultimo(self):
        with self.lock:
            return self.resultado, self.fps

    def parar(self):
        self.rodando = False
        self.novo_frame.set()
        self.thread.join()

    def zerar(self):
        """Chamado ao reconectar. A thread esta parada (sem frame novo ha
        pelo menos 3 s), entao nao ha inferencia antiga em andamento."""
        with self.lock:
            self.frame = None
            self.resultado = ([], [], "SEM_PESSOA", set())
            self.fps = 0.0
        self.verificador.zerar()

    def _loop(self):
        t_ant = time.time()
        while self.rodando:
            self.novo_frame.wait()
            self.novo_frame.clear()
            with self.lock:
                frame, self.frame = self.frame, None
            if frame is None:
                continue
            resultado = self.verificador.processar(frame)
            agora = time.time()
            with self.lock:
                self.resultado = resultado
                self.fps = 0.9 * self.fps + 0.1 * (1 / max(agora - t_ant, 1e-6))
            t_ant = agora


def desenhar_deteccoes(frame, deteccoes, pessoas):
    for c, p, b in deteccoes:
        if c not in (PESSOA, ROSTO):
            desenhar_caixa(frame, b, COR_CLASSE[c], f"{NOME_TELA[c]} {p:.0%}")
    for caixa, ok_p, falt in pessoas:
        if caixa is not None:
            cor = VERDE if ok_p else VERMELHO
            txt = "OK" if ok_p else "falta: " + ", ".join(sorted(falt))
            desenhar_caixa(frame, caixa, cor, txt, 3)


def main():
    ap = argparse.ArgumentParser(description="MIRA - MVP de verificacao de EPI")
    ap.add_argument("--modelo", default="mira_ppe.pt", help="arquivo do modelo")
    ap.add_argument("--modelo-maos", default=None,
                    help="modelo de luvas e oculos (ex.: mira_maos.pt); sem ele verifica so capacete e colete")
    ap.add_argument("--modelo-cinturao", default=None,
                    help="modelo de cinturao (ex.: mira_cinturao.pt); use so em camera de trabalho em altura")
    ap.add_argument("--epis", default=None,
                    help="EPIs cobrados, separados por virgula: " + ",".join(EPIS) +
                         " (sem a opcao: capacete,colete e os dos --modelo-* passados)")
    ap.add_argument("--camera", default="0", help="indice da webcam (0, 1, ...)")
    ap.add_argument("--fonte", default=None, help="video ou stream (ex.: RTSP de CFTV)")
    ap.add_argument("--drone", action="store_true",
                    help="video do DJI Neo via MediaMTX (ver docs/drone-neo.md)")
    ap.add_argument("--conf", type=float, default=0.35, help="confianca minima")
    ap.add_argument("--imgsz", type=int, default=480,
                    help="tamanho da imagem no modelo (menor = mais rapido)")
    ap.add_argument("--janela", type=int, default=45,
                    help="frames usados para confirmar o status (evita piscar; 45 = 1,5 s a 30 FPS)")
    args = ap.parse_args()

    if args.epis is None:
        # Sem --epis, como antes: cada modelo extra passado liga os EPIs dele
        exigidos = {"capacete", "colete"}
        if args.modelo_maos:
            exigidos |= {"luvas", "oculos"}
        if args.modelo_cinturao:
            exigidos.add("cinturao")
    else:
        exigidos = {e.strip() for e in args.epis.split(",") if e.strip()}
        if not exigidos:
            ap.error("--epis vazio; use " + ",".join(EPIS))
        desconhecidos = exigidos - set(EPIS)
        if desconhecidos:
            ap.error("EPI desconhecido em --epis: " + ", ".join(sorted(desconhecidos)) +
                     "; use " + ",".join(EPIS))
        # Com --epis, cada modelo extra so carrega se algum EPI dele for cobrado
        args.modelo_maos = ((args.modelo_maos or "mira_maos.pt")
                            if exigidos & {"luvas", "oculos"} else None)
        args.modelo_cinturao = ((args.modelo_cinturao or "mira_cinturao.pt")
                                if "cinturao" in exigidos else None)
        for arquivo in (args.modelo, args.modelo_maos, args.modelo_cinturao):
            if arquivo and not os.path.exists(arquivo):
                ap.error("arquivo do modelo nao encontrado: " + arquivo)

    modelo = carregar_modelo(args.modelo, args.imgsz)
    modelo_maos = carregar_modelo(args.modelo_maos, args.imgsz) if args.modelo_maos else None
    modelo_cinturao = (carregar_modelo(args.modelo_cinturao, args.imgsz)
                       if args.modelo_cinturao else None)
    fonte = args.fonte or (FONTE_DRONE if args.drone else args.camera)
    cap = abrir_fonte(fonte)
    # No drone o MIRA costuma ser ligado antes da live: espera em vez de sair
    if not cap.isOpened() and not args.drone:
        # Codigo 1 para a janela de abertura saber que deu errado
        sys.exit("Nao consegui abrir a camera/fonte. Tente --camera 1")

    pasta = os.path.join("registros", "drone") if args.drone else "registros"
    verificador = Verificador(modelo, args.conf, args.imgsz, args.janela, modelo_maos,
                              pasta, frame_inteiro=not args.drone,
                              modelo_cinturao=modelo_cinturao, exigidos=frozenset(exigidos))
    # Arquivo de video roda frame a frame (senao a leitura dispara e pula
    # quase todos os frames). Webcam e RTSP usam a thread de inferencia.
    inferencia = None if os.path.isfile(fonte) else InferenciaEmThread(verificador)
    titulo = "MIRA | Drone" if args.drone else "MIRA | Verificacao de EPI"
    fps, t_ant = 0.0, time.time()

    cv2.namedWindow(TITULO, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(TITULO, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    tela_cheia = True

    print("MIRA rodando. Q para sair, S para salvar foto, F tela cheia.")
    if not cap.isOpened():
        cap.release()
        cap, tela_cheia = aguardar_fonte(fonte, "AGUARDANDO_DRONE", titulo, tela_cheia, inferencia)
    while cap is not None:
        ok, frame = cap.read()
        if not ok:
            if not inferencia:
                break  # fim do arquivo de video
            # Webcam/RTSP caiu: mostra SEM SINAL e reconecta em vez de fechar
            cap.release()
            print(f"[{datetime.now():%H:%M:%S}] Sem sinal, reconectando...")
            cap, tela_cheia = aguardar_fonte(fonte, "SEM_SINAL", titulo, tela_cheia, inferencia)
            continue

        if inferencia:
            inferencia.enviar(frame.copy())
            (deteccoes, pessoas, painel, faltando), fps_ia = inferencia.ultimo()
        else:
            deteccoes, pessoas, painel, faltando = verificador.processar(frame)

        desenhar_deteccoes(frame, deteccoes, pessoas)

        agora = time.time()
        fps = 0.9 * fps + 0.1 * (1 / max(agora - t_ant, 1e-6))
        t_ant = agora
        desenhar_painel(frame, painel, faltando, fps, fps_ia if inferencia else fps, titulo)

        try:
            _, _, largura, altura = cv2.getWindowImageRect(TITULO)
        except cv2.error:
            largura = altura = 0  # janela fechada no X; o imshow recria
        cv2.imshow(TITULO, encaixar_na_tela(frame, largura, altura))
        tecla = cv2.waitKey(1) & 0xFF
        if tecla == ord("q"):
            break
        if tecla == ord("s"):
            nome = datetime.now().strftime("captura_%Y%m%d_%H%M%S.jpg")
            cv2.imwrite(os.path.join(verificador.registro.pasta, nome), frame)
            print("Foto salva:", nome)
        if tecla == ord("f"):
            tela_cheia = not tela_cheia
            modo = cv2.WINDOW_FULLSCREEN if tela_cheia else cv2.WINDOW_NORMAL
            cv2.setWindowProperty(TITULO, cv2.WND_PROP_FULLSCREEN, modo)

    if inferencia:
        inferencia.parar()
    if cap is not None:
        cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
