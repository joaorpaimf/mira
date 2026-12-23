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
import http.client
import json
import os
import platform
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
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

# Cartao com o QR code do site e o "Aponte a camera do celular" (--qrcode).
# O texto ja vem na imagem porque o putText nao escreve acento.
ARQUIVO_QRCODE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "marca", "mira-qrcode.png")
QRCODE = cv2.imread(ARQUIVO_QRCODE) if os.path.exists(ARQUIVO_QRCODE) else None
_qrcode_na_escala = {}  # (altura, largura) do quadro -> cartao ja redimensionado

# --girar: camera montada de lado (TV em pe); o quadro e endireitado logo
# depois da leitura. "direita" = 90 graus no sentido horario
GIRO = {"direita": cv2.ROTATE_90_CLOCKWISE, "esquerda": cv2.ROTATE_90_COUNTERCLOCKWISE}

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


# Faixa de altura (fracao da caixa da pessoa, 0 = topo) onde o centro do EPI
# precisa estar para contar para ela. Capacete na cabeca, colete no tronco.
# Nao vale no drone: visto de cima, a cabeca fica no meio da caixa.
FAIXA_ALTURA = {
    CAPACETE: (float("-inf"), 0.40),
    SEM_CAPACETE: (float("-inf"), 0.40),
    COLETE: (0.15, 0.85),
    SEM_COLETE: (0.15, 0.85),
}


def na_faixa(classe, ponto, caixa):
    """Centro do EPI na faixa de altura da classe (classes sem faixa: sempre)."""
    if classe not in FAIXA_ALTURA:
        return True
    baixo, alto = FAIXA_ALTURA[classe]
    altura = (ponto[1] - caixa[1]) / max(caixa[3] - caixa[1], 1e-6)
    return baixo <= altura <= alto


def dono_do_epi(classe, caixa_epi, pessoas, com_faixa):
    """
    Indice da unica pessoa que fica com o EPI (ou None): entre as que contem
    o centro dele (e, com_faixa, na altura certa), a mais alinhada na
    horizontal (distancia / largura da pessoa); empate fica com a menor caixa.
    """
    ponto = centro(caixa_epi)
    melhor, chave_melhor = None, None
    for i, (_, _, caixa) in enumerate(pessoas):
        if not dentro(ponto, caixa) or (com_faixa and not na_faixa(classe, ponto, caixa)):
            continue
        largura = max(caixa[2] - caixa[0], 1e-6)
        chave = (abs(ponto[0] - centro(caixa)[0]) / largura,
                 largura * (caixa[3] - caixa[1]))
        if chave_melhor is None or chave < chave_melhor:
            melhor, chave_melhor = i, chave
    return melhor


def pes_na_area(caixa, area):
    """Meio da base da caixa (os pes) dentro do poligono da area (em pixels)."""
    pes = (float((caixa[0] + caixa[2]) / 2), float(caixa[3]))
    return cv2.pointPolygonTest(area, pes, False) >= 0


def avaliar_frame(deteccoes, exigidos=frozenset({"capacete", "colete"}), frame_inteiro=True,
                  area=None):
    """
    Recebe lista de (classe, conf, caixa) e decide o status do frame.
    exigidos: nomes de EPIS cobrados; os outros nao sao verificados.
    Cada EPI conta para uma pessoa so (dono_do_epi). Fora do drone, capacete
    e colete tambem precisam estar na faixa de altura (FAIXA_ALTURA).
    Com frame_inteiro=False (drone), sem nenhuma pessoa detectada o
    resultado e SEM_PESSOA, mesmo com EPIs soltos.
    area: poligono em pixels (float32, Nx1x2) ou None. Com area, so conta
    quem tem os pes dentro dela; os EPIs continuam divididos entre todas as
    pessoas, para o de quem esta fora nao ir para quem esta dentro.
    Retorna (status, faltando, pessoas, ocultar)
      status: "OK", "NAO_CONFORME" ou "SEM_PESSOA"
      faltando: set com os nomes dos EPIs exigidos que faltam
      pessoas: lista de (caixa, ok, faltando) para desenhar; ok None = fora da area
      ocultar: indices (em deteccoes) dos EPIs que nao sao de ninguem na area
    """
    pessoas = [d for d in deteccoes if d[0] == PESSOA]
    epis = [(i, d) for i, d in enumerate(deteccoes) if d[0] != PESSOA]
    ocultar = set()

    # Na camera de perto (webcam) a pessoa pode ficar tao perto que o
    # modelo nao acha a "pessoa" inteira. Nesse caso, avaliamos
    # o frame todo como se fosse uma pessoa so. No drone (vista aerea,
    # varias pessoas) isso misturaria EPIs de pessoas diferentes. Com area
    # tambem nao: sem a caixa nao da para saber se a pessoa esta dentro.
    if not pessoas:
        if not epis or not frame_inteiro or area is not None:
            return "SEM_PESSOA", set(), [], {i for i, _ in epis} if area is not None else set()
        pessoas = [(PESSOA, 1.0, None)]
        epis_da_pessoa = [{c for _, (c, _, _) in epis}]
    else:
        epis_da_pessoa = [set() for _ in pessoas]
        na_area = [area is None or pes_na_area(caixa, area) for _, _, caixa in pessoas]
        for i, (c, _, b) in epis:
            dono = dono_do_epi(c, b, pessoas, frame_inteiro)
            if dono is not None:
                epis_da_pessoa[dono].add(c)
            if area is not None and (dono is None or not na_area[dono]):
                ocultar.add(i)

    resultado = []
    faltando_geral = set()
    for n, ((_, _, caixa), tem) in enumerate(zip(pessoas, epis_da_pessoa)):
        if caixa is not None and area is not None and not na_area[n]:
            resultado.append((caixa, None, set()))  # fora da area: nao avalia
            continue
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

    if all(ok is None for _, ok, _ in resultado):
        return "SEM_PESSOA", set(), resultado, ocultar  # ninguem na area
    status = "OK" if not faltando_geral else "NAO_CONFORME"
    return status, faltando_geral, resultado, ocultar


def desenhar_caixa(frame, caixa, cor, texto, espessura=2):
    x1, y1, x2, y2 = map(int, caixa)
    cv2.rectangle(frame, (x1, y1), (x2, y2), cor, espessura)
    (tw, th), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
    y_txt = max(y1, th + 8)
    cv2.rectangle(frame, (x1, y_txt - th - 8), (x1 + tw + 8, y_txt), cor, -1)
    cv2.putText(frame, texto, (x1 + 4, y_txt - 5), cv2.FONT_HERSHEY_SIMPLEX,
                0.55, BRANCO, 1, cv2.LINE_AA)


def barra_de_baixo(h, w):
    """Altura da barra de status: 40 px, ou 64 px (duas linhas) no quadro em pe."""
    return 64 if h > w else 40


def desenhar_painel(frame, status, faltando, fps, fps_ia, titulo="MIRA | Verificacao de EPI",
                    nomes=()):
    """nomes: pessoas reconhecidas sem caixa propria (frame inteiro como uma
    pessoa, caso da webcam de perto); vao depois do detalhe."""
    h, w = frame.shape[:2]
    if status == "OK":
        cor, texto = VERDE, "CONFORME"
        detalhe = "EPI completo"
    elif status == "NAO_CONFORME":
        cor, texto = VERMELHO, "NAO CONFORME"
        detalhe = "Falta: " + ", ".join(sorted(faltando))
        if nomes:
            detalhe += " | " + ", ".join(sorted(nomes))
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
    # FPS da tela e FPS do modelo (IA), que pode ser menor. No quadro em pe
    # (estreito) encosta na direita, senao fica colado no titulo
    texto_fps = f"{fps:4.1f} FPS | IA {fps_ia:4.1f}"
    x_fps = w - 200
    if h > w:
        (fw, _), _ = cv2.getTextSize(texto_fps, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
        x_fps = w - fw - 12
    cv2.putText(frame, texto_fps, (x_fps, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, BRANCO, 1, cv2.LINE_AA)

    if h > w:
        # Quadro em pe (camera de lado, TV em pe): status e detalhe em duas
        # linhas; a letra do detalhe diminui ate caber na largura
        cv2.rectangle(frame, (0, h - barra_de_baixo(h, w)), (w, h), cor, -1)
        cv2.putText(frame, texto, (12, h - 36), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, BRANCO, 2, cv2.LINE_AA)
        for escala in (0.6, 0.55, 0.5, 0.45):
            (tw, _), _ = cv2.getTextSize(detalhe, cv2.FONT_HERSHEY_SIMPLEX, escala, 1)
            if tw <= w - 24:
                break
        cv2.putText(frame, detalhe, (12, h - 12), cv2.FONT_HERSHEY_SIMPLEX,
                    escala, BRANCO, 1, cv2.LINE_AA)
        return

    # Barra inferior com o status e o detalhe na mesma linha
    cv2.rectangle(frame, (0, h - barra_de_baixo(h, w)), (w, h), cor, -1)
    cv2.putText(frame, texto, (12, h - 13), cv2.FONT_HERSHEY_SIMPLEX,
                0.8, BRANCO, 2, cv2.LINE_AA)
    (tw, _), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
    cv2.putText(frame, detalhe, (12 + tw + 20, h - 13), cv2.FONT_HERSHEY_SIMPLEX,
                0.6, BRANCO, 1, cv2.LINE_AA)


def colar_qrcode(frame):
    """Cola o cartao do QR code no canto superior esquerdo, abaixo da barra de
    cima, com ~22% da altura do quadro. No quadro em pe, 25% da largura
    (pela altura cobriria mais da metade da imagem)."""
    h, w = frame.shape[:2]
    cartao = _qrcode_na_escala.get((h, w))
    if cartao is None:
        if h > w:
            cw = int(w * 0.25)
            ch = int(QRCODE.shape[0] * cw / QRCODE.shape[1])
        else:
            ch = int(h * 0.22)
            cw = int(QRCODE.shape[1] * ch / QRCODE.shape[0])
        cartao = _qrcode_na_escala[(h, w)] = cv2.resize(QRCODE, (cw, ch), interpolation=cv2.INTER_AREA)
    ch, cw = cartao.shape[:2]
    y, x = 36 + 8, 8  # logo abaixo da barra de cima (36 px)
    if y + ch > h - barra_de_baixo(h, w) or x + cw > w:
        return  # quadro pequeno demais para o cartao
    frame[y:y + ch, x:x + cw] = cartao


def desenhar_area(frame, area):
    """Contorno da area de verificacao (pontos em fracao da imagem)."""
    if not area:
        return
    h, w = frame.shape[:2]
    pts = np.array([[x * w, y * h] for x, y in area], np.int32)
    cv2.polylines(frame, [pts], True, BRANCO, 2, cv2.LINE_AA)
    # Nome da area em cima do canto mais alto
    x, y = pts[pts[:, 1].argmin()]
    texto = "AREA DE VERIFICACAO"
    (tw, th), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
    x = int(min(max(x, 0), w - tw - 8))
    y = int(max(y, 36 + th + 8))
    cv2.rectangle(frame, (x, y - th - 8), (x + tw + 8, y), AZUL_PROFUNDO, -1)
    cv2.putText(frame, texto, (x + 4, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, BRANCO, 1, cv2.LINE_AA)


def desenhar_marcacao(frame, pontos):
    """Modo de marcar a area (tecla A): instrucao e cantos ja clicados."""
    h, w = frame.shape[:2]
    texto = "Clique nos cantos da area | Enter conclui | Esc cancela"
    cv2.rectangle(frame, (0, 36), (w, 66), AZUL_PROFUNDO, -1)
    cv2.putText(frame, texto, (12, 57), cv2.FONT_HERSHEY_SIMPLEX, 0.6, BRANCO, 1, cv2.LINE_AA)
    pts = np.array([[x * w, y * h] for x, y in pontos], np.int32)
    if len(pts) > 1:
        cv2.polylines(frame, [pts], False, AMARELO, 2, cv2.LINE_AA)
    for p in pts:
        cv2.circle(frame, (int(p[0]), int(p[1])), 5, AMARELO, -1, cv2.LINE_AA)


# Escala e deslocamento da ultima imagem mostrada (encaixar_na_tela), para
# levar o clique do mouse na tela de volta ao quadro da camera
ENCAIXE = {"escala": 1.0, "x": 0, "y": 0}


def encaixar_na_tela(frame, largura, altura):
    """Aumenta o frame para o tamanho da tela sem distorcer (faixas pretas nas sobras)."""
    if largura <= 0 or altura <= 0:
        ENCAIXE.update(escala=1.0, x=0, y=0)
        return frame
    h, w = frame.shape[:2]
    escala = min(largura / w, altura / h)
    nw, nh = int(w * escala), int(h * escala)
    tela = np.zeros((altura, largura, 3), dtype=frame.dtype)
    x, y = (largura - nw) // 2, (altura - nh) // 2
    tela[y:y + nh, x:x + nw] = cv2.resize(frame, (nw, nh))
    ENCAIXE.update(escala=escala, x=x, y=y)
    return tela


ARQUIVO_AREAS = "areas.json"  # {fonte: [[x, y], ...]}, pontos em fracao da imagem


def carregar_area(fonte):
    """Area salva para esta fonte (lista de pontos) ou None."""
    try:
        with open(ARQUIVO_AREAS, encoding="utf-8") as f:
            area = json.load(f).get(str(fonte))
    except (OSError, ValueError):
        return None
    return area if area and len(area) >= 3 else None


def salvar_area(fonte, area):
    """Grava (ou apaga, com area None) a area desta fonte no areas.json."""
    try:
        with open(ARQUIVO_AREAS, encoding="utf-8") as f:
            areas = json.load(f)
    except (OSError, ValueError):
        areas = {}
    if area:
        areas[str(fonte)] = [[round(x, 4), round(y, 4)] for x, y in area]
    else:
        areas.pop(str(fonte), None)
    with open(ARQUIVO_AREAS, "w", encoding="utf-8") as f:
        json.dump(areas, f, ensure_ascii=False, indent=2)


class Registro:
    """Salva cada verificacao em CSV + foto quando for nao conforme."""

    def __init__(self, pasta="registros"):
        self.pasta = pasta
        self.envio = None    # EnvioPortal, quando houver portal.json
        self.momento = None  # arquivo de video: segundos do quadro sendo analisado
        os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
        self.csv = os.path.join(pasta, "verificacoes.csv")
        cabecalho = ["data_hora", "status", "faltando", "foto", "pessoas"]
        if not os.path.exists(self.csv):
            with open(self.csv, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(cabecalho)
        else:
            # CSV de antes da coluna pessoas: reescreve com a coluna vazia
            with open(self.csv, newline="", encoding="utf-8") as f:
                linhas = list(csv.reader(f))
            if linhas and linhas[0] == cabecalho[:4]:
                with open(self.csv, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerows([cabecalho] + [l + [""] for l in linhas[1:]])

    def salvar(self, status, faltando, frame, pessoas=()):
        """pessoas: nomes reconhecidos (confirmados) entre quem esta sem EPI."""
        agora = datetime.now()
        foto = ""
        if status == "NAO_CONFORME":
            foto = os.path.join(self.pasta, "fotos",
                                agora.strftime("%Y%m%d_%H%M%S") + ".jpg")
            cv2.imwrite(foto, frame)
        with open(self.csv, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([agora.strftime("%Y-%m-%d %H:%M:%S"), status,
                                    "|".join(sorted(faltando)), foto,
                                    "|".join(sorted(pessoas))])
        quem = f" ({', '.join(sorted(pessoas))})" if pessoas else ""
        print(f"[{agora:%H:%M:%S}] {status} {', '.join(sorted(faltando))}{quem}")
        if self.envio:
            self.envio.enfileirar(status, faltando, agora, self.momento, pessoas, foto)


# Reconhecimento facial: modelos do OpenCV Zoo (YuNet acha o rosto, SFace tira
# a assinatura). Cadastro em rostos/<Nome>/ (fotos, fora do git).
PASTA_MODELOS_ROSTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelos_rosto")
LIMIAR_ROSTO = 0.363  # similaridade de cosseno recomendada pelo SFace
MIN_VEZES_NOME = 3    # o nome so vai no evento se reconhecido 3 vezes na janela


def ler_imagem(caminho):
    """cv2.imread nao abre caminho com acento no Windows (ex.: rostos/Joao com til)."""
    try:
        return cv2.imdecode(np.fromfile(caminho, np.uint8), cv2.IMREAD_COLOR)
    except (OSError, ValueError):
        return None


class Rostos:
    """Reconhece as pessoas cadastradas. Fotos e assinaturas ficam so no
    notebook; para o portal vai so o nome."""

    def __init__(self, cadastro, detector, reconhecedor):
        self.cadastro = cadastro  # lista de (nome, assinatura)
        self.detector = detector
        self.reconhecedor = reconhecedor

    def _achar(self, img):
        h, w = img.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(img)
        return [] if faces is None else list(faces)

    def _assinatura(self, img, face):
        return self.reconhecedor.feature(self.reconhecedor.alignCrop(img, face))

    def quem(self, frame, caixa=None):
        """Nome da pessoa cadastrada mais parecida com um rosto da caixa (ou do
        frame inteiro, com caixa None), ou None."""
        img = frame
        if caixa is not None:
            h, w = frame.shape[:2]
            x1, y1 = max(int(caixa[0]), 0), max(int(caixa[1]), 0)
            x2, y2 = min(int(caixa[2]), w), min(int(caixa[3]), h)
            if x2 - x1 < 20 or y2 - y1 < 20:
                return None
            img = frame[y1:y2, x1:x2]
        melhor_nome, melhor = None, LIMIAR_ROSTO
        for face in self._achar(img):
            assinatura = self._assinatura(img, face)
            for nome, cadastrada in self.cadastro:
                s = self.reconhecedor.match(assinatura, cadastrada, cv2.FaceRecognizerSF_FR_COSINE)
                if s >= melhor:
                    melhor_nome, melhor = nome, s
        return melhor_nome


def carregar_rostos(pasta="rostos"):
    """Le rostos/<Nome>/* (uma pasta por pessoa). Sem ninguem cadastrado, None."""
    if not os.path.isdir(pasta):
        return None
    pessoas = sorted(n for n in os.listdir(pasta) if os.path.isdir(os.path.join(pasta, n)))
    if not pessoas:
        return None
    yunet = os.path.join(PASTA_MODELOS_ROSTO, "yunet.onnx")
    sface = os.path.join(PASTA_MODELOS_ROSTO, "sface.onnx")
    if not (os.path.exists(yunet) and os.path.exists(sface)):
        print("Rostos: faltam os modelos em modelos_rosto/; reconhecimento desligado")
        return None
    rostos = Rostos([], cv2.FaceDetectorYN.create(yunet, "", (320, 320), 0.8),
                    cv2.FaceRecognizerSF.create(sface, ""))
    for nome in pessoas:
        fotos = 0
        for arquivo in sorted(os.listdir(os.path.join(pasta, nome))):
            caminho = os.path.join(pasta, nome, arquivo)
            img = ler_imagem(caminho) if os.path.isfile(caminho) else None
            if img is None:
                continue
            # Foto de celular (4000 px) fica lenta e nao melhora a assinatura
            escala = 1280 / max(img.shape[:2])
            if escala < 1:
                img = cv2.resize(img, None, fx=escala, fy=escala)
            faces = rostos._achar(img)
            if not faces:
                print(f"Rostos: sem rosto na foto {nome}/{arquivo}")
                continue
            maior = max(faces, key=lambda f: f[2] * f[3])
            rostos.cadastro.append((nome, rostos._assinatura(img, maior)))
            fotos += 1
        print(f"Rostos: {nome} cadastrado com {fotos} foto(s)")
    if not rostos.cadastro:
        print("Rostos: nenhuma foto com rosto em rostos/; reconhecimento desligado")
        return None
    return rostos


def sobreposicao(a, b):
    """Intersecao sobre uniao de duas caixas xyxy."""
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    uniao = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / uniao if uniao > 0 else 0.0


class RostosEmThread:
    """
    Reconhece os rostos numa thread propria. Cada rosto leva ~0,2 s no CPU;
    na thread do EPI, a verificacao cairia para ~4 FPS durante o NAO_CONFORME.
    Fica so com o pedido mais recente (os que chegam com ela ocupada sao
    descartados). Guarda cada nome reconhecido com a hora do frame.
    """

    VALIDADE = 1.0     # s: resultado mais velho que isso nao vai para o desenho
    MEMORIA = 300      # s: nomes vistos guardados para a confirmacao

    def __init__(self, rostos):
        self.rostos = rostos
        self.lock = threading.Lock()
        self.novo_pedido = threading.Event()
        self.pedido = None   # (hora, frame, caixas)
        self.vistos = []     # (hora do frame, nome)
        self.ultimo = (0.0, [])  # (hora, [(caixa, nome)])
        self.rodando = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def enviar(self, frame, caixas):
        """Pede o reconhecimento das caixas (None = frame inteiro) sem esperar.
        Copia o frame, porque o loop principal desenha por cima dele."""
        with self.lock:
            self.pedido = (time.time(), frame.copy(), caixas)
        self.novo_pedido.set()

    def nomes_desde(self, inicio):
        """Nomes reconhecidos MIN_VEZES_NOME vezes ou mais em frames desde inicio."""
        with self.lock:
            vistos = [n for hora, n in self.vistos if hora >= inicio]
        return {n for n in vistos if vistos.count(n) >= MIN_VEZES_NOME}

    def nome_da_caixa(self, caixa):
        """Nome do ultimo resultado para a caixa mais parecida (ou None)."""
        with self.lock:
            hora, resultado = self.ultimo
        if time.time() - hora > self.VALIDADE:
            return None
        if caixa is None:
            return next((n for c, n in resultado if c is None), None)
        melhor_nome, melhor = None, 0.3
        for c, n in resultado:
            if c is not None and sobreposicao(c, caixa) >= melhor:
                melhor_nome, melhor = n, sobreposicao(c, caixa)
        return melhor_nome

    def zerar(self):
        with self.lock:
            self.pedido = None
            self.vistos = []
            self.ultimo = (0.0, [])

    def parar(self):
        self.rodando = False
        self.novo_pedido.set()
        self.thread.join()

    def _loop(self):
        while self.rodando:
            self.novo_pedido.wait()
            self.novo_pedido.clear()
            with self.lock:
                pedido, self.pedido = self.pedido, None
            if pedido is None:
                continue
            hora, frame, caixas = pedido
            resultado = [(c, self.rostos.quem(frame, c)) for c in caixas]
            with self.lock:
                self.ultimo = (hora, resultado)
                self.vistos = [v for v in self.vistos if hora - v[0] < self.MEMORIA]
                self.vistos += [(hora, n) for _, n in resultado if n]


# Fotos e videos ficam 7 dias no notebook (LGPD e espaco; pedido de 06/11/2026).
# O portal apaga os dele no mesmo prazo (mira-portal, rota /api/limpeza).
DIAS_GUARDAR = 7
LIMPEZA_S = 6 * 3600  # de quanto em quanto tempo confere de novo


def _caminhos_na_fila(pasta):
    """Arquivos (foto ou video) que ainda esperam subir ao portal."""
    caminhos = set()
    try:
        with open(os.path.join(pasta, "fila_portal.jsonl"), encoding="utf-8") as f:
            for linha in f:
                try:
                    caminho = json.loads(linha).get("caminho")
                except (ValueError, AttributeError):
                    continue
                if caminho:
                    caminhos.add(os.path.normcase(os.path.abspath(caminho)))
    except OSError:
        pass
    return caminhos


def limpar_arquivos_antigos(base="registros"):
    """Apaga de fotos/ e videos/ (normal e drone) os arquivos com mais de
    DIAS_GUARDAR dias. Nao toca no que ainda esta na fila do portal, na planilha
    verificacoes.csv, nas fotos da tecla S (ficam direto em registros/) nem em
    rostos/. Devolve quantos apagou."""
    limite = time.time() - DIAS_GUARDAR * 86400
    apagados = 0
    for pasta in (base, os.path.join(base, "drone")):
        na_fila = _caminhos_na_fila(pasta)
        for sub in ("fotos", "videos"):
            try:
                entradas = list(os.scandir(os.path.join(pasta, sub)))
            except OSError:
                continue
            for e in entradas:
                try:
                    if (e.is_file() and e.stat().st_mtime < limite
                            and os.path.normcase(os.path.abspath(e.path)) not in na_fila):
                        os.remove(e.path)
                        apagados += 1
                except OSError:
                    pass  # arquivo aberto ou ja apagado: tenta na proxima
    if apagados:
        print(f"Limpeza: {apagados} foto(s)/video(s) com mais de {DIAS_GUARDAR} dias apagados")
    return apagados


def _limpeza_periodica(base="registros"):
    while True:
        limpar_arquivos_antigos(base)
        time.sleep(LIMPEZA_S)


def carregar_portal(caminho="portal.json"):
    """Le o portal.json (ver portal.exemplo.json). Sem o arquivo, None."""
    if not os.path.exists(caminho):
        return None
    try:
        with open(caminho, encoding="utf-8") as f:
            config = json.load(f)
        if not (config.get("url") and config.get("chave_publica")):
            raise ValueError("faltam url ou chave_publica")
        if not isinstance(config.setdefault("cameras", {}), dict):
            raise ValueError("cameras precisa ser uma lista de fonte: chave")
    except (OSError, ValueError, AttributeError) as erro:
        print(f"Portal: {caminho} com problema ({erro}); so grava no CSV")
        return None
    return config


class EnvioPortal:
    """Manda os eventos ao portal (Supabase) numa thread, com fila em arquivo.

    Cada evento fica em <pasta>/fila_portal.jsonl ate o portal confirmar. Sem
    internet, tenta de novo a cada ESPERA segundos; o que sobrar ao fechar vai
    na proxima vez que o MIRA abrir. O id_local evita evento repetido.

    Dois tipos na fila:
    - camera: vai para registrar_evento. Guarda a fonte, nao a chave: a chave
      sai do "cameras" do portal.json na hora do envio ("padrao" de reserva).
    - video (arquivo de video, que nao e camera): vai para registrar_video com
      a "chave_video" do portal.json. O primeiro item registra o video (aparece
      no portal mesmo sem evento); os outros levam o momento no video.
    - foto: foto do NAO CONFORME de camera, atras do evento (o Storage so
      aceita a foto de um evento ja registrado). So com "enviar_fotos": true
      no portal.json e se a empresa ligou as fotos no portal (empresas.envia_fotos).

    Fonte de camera (nao arquivo de video) tambem manda um sinal de vida a cada
    SINAL_S segundos, fora da fila, enquanto a imagem esta chegando: o portal
    mostra "Online" ou "Sem sinal" na tela Cameras."""

    ESPERA = 30
    SINAL_S = 60           # intervalo do sinal de vida
    QUADRO_RECENTE_S = 10  # sem quadro ha mais que isso: camera parada, sem sinal
    FOTO_LARGURA = 1280    # foto vai reduzida para no maximo essa largura

    def __init__(self, config, pasta, fonte, video=None):
        url = config["url"].rstrip("/") + "/rest/v1/rpc/"
        self.endpoint = {"camera": url + "registrar_evento", "video": url + "registrar_video"}
        self.url_sinal = url + "registrar_sinal"
        # Storage: <id_local do video>/video.mp4 no bucket privado "videos"
        self.url_arquivos = config["url"].rstrip("/") + "/storage/v1/object/videos/"
        # Storage: <id_local do evento>.jpg no bucket privado "fotos"
        self.url_fotos = config["url"].rstrip("/") + "/storage/v1/object/fotos/"
        self.ultimo_quadro = 0.0  # o main marca a hora de cada quadro lido
        self.avisou_foto = False  # recusa de foto: avisa uma vez so
        self.chave_publica = config["chave_publica"]
        self.cameras = config["cameras"]
        self.chave_video = config.get("chave_video")
        self.fonte = fonte
        self.video = None
        if video:
            self.video = {"id_local": str(uuid.uuid4()), "nome_arquivo": video["nome_arquivo"],
                          "analisado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
                          "epis": sorted(video["epis"])}
            self.ligado = bool(self.chave_video)
        else:
            self.ligado = self._chave(fonte) is not None
        self.fila = os.path.join(pasta, "fila_portal.jsonl")
        self.pendentes = []
        if os.path.exists(self.fila):
            with open(self.fila, encoding="utf-8") as f:
                for linha in f:
                    try:
                        self.pendentes.append(json.loads(linha))
                    except ValueError:
                        pass  # linha cortada (programa fechado no meio da escrita)
        self.trava = threading.Lock()
        self.acordar = threading.Event()
        self.parado = False   # portal recusou: para ate a proxima abertura
        self.fora = False     # ultima tentativa falhou por rede
        # Fotos: so de camera (o arquivo de video ja tem o video marcado)
        self.enviar_fotos = bool(config.get("enviar_fotos")) and not self.video and self.ligado
        if self.pendentes:
            print(f"Portal: {len(self.pendentes)} evento(s) na fila da ultima vez")
            self.acordar.set()
        if self.video and self.ligado:
            print(f"Portal: enviando este video ({self.video['nome_arquivo']}) para a secao Videos")
            self._por_na_fila({"tipo": "video", "video": self.video})
        elif self.video:
            print("Portal: sem chave_video no portal.json; o video so grava no CSV")
        elif self.ligado:
            print(f"Portal: enviando os eventos desta fonte ({fonte})")
            if self.enviar_fotos:
                print("Portal: as fotos das nao conformidades vao junto")
        else:
            print(f"Portal: a fonte {fonte} nao tem chave no portal.json; so grava no CSV")
        threading.Thread(target=self._rodar, daemon=True).start()
        if self.ligado and not self.video:
            threading.Thread(target=self._sinais, daemon=True).start()

    def _chave(self, fonte):
        return self.cameras.get(fonte) or self.cameras.get("padrao")

    def enfileirar(self, status, faltando, quando, momento=None, pessoas=(), foto=""):
        if not self.ligado:
            return
        if self.video:
            item = {"tipo": "video", "video": self.video,
                    "evento": {"id_local": str(uuid.uuid4()),
                               "momento_s": round(momento or 0.0, 1),
                               "status": status, "faltando": sorted(faltando),
                               "pessoas": sorted(pessoas)}}
        else:
            item = {"tipo": "camera", "fonte": self.fonte, "id_local": str(uuid.uuid4()),
                    "data_hora": quando.astimezone().isoformat(timespec="seconds"),
                    "status": status, "faltando": sorted(faltando),
                    "pessoas": sorted(pessoas)}
        self._por_na_fila(item)
        if foto and self.enviar_fotos and status == "NAO_CONFORME":
            self._por_na_fila({"tipo": "foto", "id_local": item["id_local"], "caminho": foto})

    def enfileirar_arquivo(self, caminho):
        """Video marcado (ate 1 min, analisado ate o fim): sobe para o Storage.
        Vai atras do registro do video na fila, que o Storage exige antes."""
        if self.ligado and self.video:
            self._por_na_fila({"tipo": "arquivo_video", "id_local": self.video["id_local"],
                               "caminho": caminho})

    def _por_na_fila(self, evento):
        with self.trava:
            self.pendentes.append(evento)
            with open(self.fila, "a", encoding="utf-8") as f:
                f.write(json.dumps(evento) + "\n")
        self.acordar.set()

    def _gravar_fila(self):
        temporario = self.fila + ".tmp"
        with open(temporario, "w", encoding="utf-8") as f:
            for evento in self.pendentes:
                f.write(json.dumps(evento) + "\n")
        os.replace(temporario, self.fila)

    def _rodar(self):
        while not self.parado:
            self.acordar.wait(self.ESPERA)
            self.acordar.clear()
            self._enviar_pendentes()

    def _enviar_pendentes(self):
        while not self.parado:
            with self.trava:
                if not self.pendentes:
                    return
                evento = self.pendentes[0]
            # Item sem "tipo" e de antes dos videos: camera
            tipo = evento.get("tipo", "camera")
            if tipo == "foto":
                dados = self._ler_foto(evento["caminho"])
                if dados is None:
                    print(f"Portal: foto {evento['caminho']} sumiu do notebook; sai da fila sem enviar")
                    self._tirar_da_fila()
                    continue
                pedido = urllib.request.Request(
                    self.url_fotos + evento["id_local"] + ".jpg", data=dados,
                    method="POST", headers={"apikey": self.chave_publica,
                                            "Content-Type": "image/jpeg", "x-upsert": "false"})
                limite = 30
            elif tipo == "arquivo_video":
                try:
                    with open(evento["caminho"], "rb") as f:
                        dados = f.read()
                except OSError:
                    print(f"Portal: video marcado {evento['caminho']} sumiu do notebook; "
                          "sai da fila sem enviar")
                    self._tirar_da_fila()
                    continue
                print(f"Portal: enviando o video marcado ({len(dados) / 1e6:.1f} MB)...")
                pedido = urllib.request.Request(
                    self.url_arquivos + evento["id_local"] + "/video.mp4", data=dados,
                    method="POST", headers={"apikey": self.chave_publica,
                                            "Content-Type": "video/mp4", "x-upsert": "false"})
                limite = 120
            else:
                if tipo == "video":
                    chave = self.chave_video
                    corpo = {k: evento[k] for k in ("video", "evento") if k in evento}
                else:
                    chave = self._chave(evento["fonte"])
                    # Item da fila de antes do reconhecimento facial vai sem pessoas
                    corpo = {k: evento[k] for k in ("id_local", "data_hora", "status",
                                                    "faltando", "pessoas") if k in evento}
                if chave is None:
                    self.parado = True
                    origem = "de video" if tipo == "video" else f"da fonte {evento['fonte']}"
                    print(f"Portal: evento na fila {origem}, sem chave no portal.json; envio parado")
                    return
                corpo["chave"] = chave
                pedido = urllib.request.Request(
                    self.endpoint[tipo], data=json.dumps(corpo).encode("utf-8"), method="POST",
                    headers={"apikey": self.chave_publica, "Content-Type": "application/json"})
                limite = 10
            try:
                with urllib.request.urlopen(pedido, timeout=limite):
                    pass
                if tipo == "arquivo_video":
                    print("Portal: video marcado enviado; ja pode ser baixado na secao Videos")
            except urllib.error.HTTPError as erro:
                # O Storage responde "Duplicate" (409, ou 400 com 409 no corpo)
                # quando o arquivo ja subiu antes: conta como enviado.
                if tipo in ("arquivo_video", "foto") and (erro.code == 409 or b"Duplicate" in erro.read()):
                    self._tirar_da_fila()
                    continue
                # Foto recusada (empresa sem fotos ligadas no portal, ou 0009
                # nao rodada): tira so a foto, sem parar os registros.
                if tipo == "foto" and 400 <= erro.code < 500:
                    if not self.avisou_foto:
                        self.avisou_foto = True
                        print(f"Portal recusou a foto (HTTP {erro.code}); confira se a empresa "
                              "ligou as fotos no portal. Os registros continuam")
                    self._tirar_da_fila()
                    continue
                if 400 <= erro.code < 500:
                    self.parado = True
                    print(f"Portal recusou o envio (HTTP {erro.code}); confira as chaves no "
                          "portal.json. Os eventos ficam na fila")
                    return
                self._ficou_fora(f"HTTP {erro.code}")
                return
            except (urllib.error.URLError, OSError, http.client.HTTPException) as erro:
                self._ficou_fora(getattr(erro, "reason", erro))
                return
            restantes = self._tirar_da_fila()
            if self.fora:
                self.fora = False
                print(f"Portal: conexao de volta, {restantes} evento(s) ainda na fila")

    def _ler_foto(self, caminho):
        """Foto do NAO CONFORME reduzida (largura maxima FOTO_LARGURA, JPEG 80),
        ou None se o arquivo sumiu."""
        img = ler_imagem(caminho)
        if img is None:
            return None
        altura, largura = img.shape[:2]
        if largura > self.FOTO_LARGURA:
            img = cv2.resize(img, (self.FOTO_LARGURA, round(altura * self.FOTO_LARGURA / largura)),
                             interpolation=cv2.INTER_AREA)
        ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
        return jpg.tobytes() if ok else None

    def _sinais(self):
        """Sinal de vida da camera, fora da fila (sinal velho nao serve). So
        manda se chegou quadro ha pouco: camera caida aparece "Sem sinal" no
        portal. Falha de rede: tenta no proximo minuto, sem aviso. Recusa 4xx
        (0010 nao rodada ou chave errada): avisa uma vez e para so os sinais."""
        ultimo_envio = 0.0
        while True:
            time.sleep(5)
            agora = time.time()
            if agora - ultimo_envio < self.SINAL_S or agora - self.ultimo_quadro > self.QUADRO_RECENTE_S:
                continue
            chave = self._chave(self.fonte)
            if chave is None:
                return
            ultimo_envio = agora
            pedido = urllib.request.Request(
                self.url_sinal, data=json.dumps({"chave": chave}).encode("utf-8"), method="POST",
                headers={"apikey": self.chave_publica, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(pedido, timeout=10):
                    pass
            except urllib.error.HTTPError as erro:
                if 400 <= erro.code < 500:
                    print(f"Portal recusou o sinal da camera (HTTP {erro.code}); rode a "
                          "0010_sinal.sql no Supabase. Os registros continuam")
                    return
            except (urllib.error.URLError, OSError, http.client.HTTPException):
                pass

    def _tirar_da_fila(self):
        with self.trava:
            self.pendentes.pop(0)
            self._gravar_fila()
            return len(self.pendentes)

    def _ficou_fora(self, motivo):
        if not self.fora:
            self.fora = True
            print(f"Portal fora do alcance ({motivo}); eventos na fila, "
                  f"tentando de novo a cada {self.ESPERA} s")

    def finalizar(self, limite=3):
        """Da ate `limite` segundos para a fila esvaziar antes de fechar (60 s se
        houver video marcado na fila, que demora mais para subir)."""
        with self.trava:
            if any(e.get("tipo") == "arquivo_video" for e in self.pendentes):
                limite = max(limite, 60)
        self.acordar.set()
        fim = time.time() + limite
        while time.time() < fim and not self.parado:
            with self.trava:
                if not self.pendentes:
                    return
            time.sleep(0.1)
        with self.trava:
            if self.pendentes:
                print(f"Portal: {len(self.pendentes)} evento(s) ficam na fila para a proxima vez")


LIMITE_VIDEO_S = 60  # video marcado so vai para o portal ate 1 minuto


def abrir_gravador(cap, caminho, girado=False):
    """VideoWriter do video marcado, com o FPS e o tamanho do original
    (largura e altura trocadas com --girar; com o tamanho errado o VideoWriter
    descarta os quadros sem avisar).
    H.264 (avc1) toca no navegador; se nao abrir neste computador, mp4v.
    None se o video passar de LIMITE_VIDEO_S ou a duracao for desconhecida."""
    fps_video = cap.get(cv2.CAP_PROP_FPS)
    quadros = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    if fps_video <= 0 or quadros <= 0 or quadros / fps_video > LIMITE_VIDEO_S:
        print(f"Portal: video com mais de {LIMITE_VIDEO_S} s (ou duracao desconhecida); "
              "so os registros vao para o portal")
        return None
    tamanho = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    if girado:
        tamanho = tamanho[::-1]
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    for codigo in ("avc1", "mp4v"):
        gravador = cv2.VideoWriter(caminho, cv2.VideoWriter_fourcc(*codigo), fps_video, tamanho)
        if gravador.isOpened():
            print(f"Portal: gravando o video marcado ({codigo}) para baixar no portal")
            return gravador
        gravador.release()
    print("Portal: nao consegui gravar o video marcado; so os registros vao para o portal")
    return None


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


def aguardar_fonte(fonte, status, titulo, tela_cheia, inferencia, em_pe=False):
    """
    Tela de espera quando nao ha video (camera caiu ou drone ainda sem
    transmitir). Tenta abrir a fonte a cada 3 s; Q sai e F alterna tela cheia.
    em_pe: camera de lado (--girar), a tela de espera tambem fica em pe.
    Retorna (cap, tela_cheia); cap e None se apertou Q.
    """
    preto = np.zeros((848, 480, 3) if em_pe else (480, 848, 3), np.uint8)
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
                 exigidos=frozenset({"capacete", "colete"}), conf_epi=0.5, rostos=None):
        self.modelo = modelo
        # Reconhecimento facial (RostosEmThread) ou None; so em quem esta sem EPI
        self.rostos = rostos
        # Confianca minima so de capacete e colete (o --conf vale para o resto)
        self.conf_epi = conf_epi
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
        # Hora de cada frame da janela: o nome conta se visto desde o mais antigo
        self.horas = deque(maxlen=janela)
        self.status_confirmado = "SEM_PESSOA"
        self.faltando_confirmado = set()
        # Area de verificacao (pontos em fracao da imagem) ou None; o main troca
        # por trocar_area()
        self.area = None
        self.zerar_pendente = False

    def trocar_area(self, area):
        """Chamado pelo main. O historico e zerado no proximo processar(), na
        thread de inferencia, para nao mexer nele no meio de uma inferencia."""
        self.area = area
        self.zerar_pendente = True

    def zerar(self):
        """Esquece os frames anteriores (usado ao reconectar a camera)."""
        self.historico.clear()
        self.horas.clear()
        if self.rostos:
            self.rostos.zerar()
        self.status_confirmado = "SEM_PESSOA"
        self.faltando_confirmado = set()

    def detectar(self, modelo, frame, deslocamento=0):
        res = modelo.predict(frame, conf=self.conf, imgsz=self.imgsz, verbose=False)[0]
        return [(int(c) + deslocamento, float(p), b.tolist()) for c, p, b in
                zip(res.boxes.cls, res.boxes.conf, res.boxes.xyxy)]

    def processar(self, frame):
        """Retorna (deteccoes, pessoas, painel, faltando_confirmado)."""
        if self.zerar_pendente:  # area trocada: o status de antes nao vale
            self.zerar_pendente = False
            self.zerar()
        deteccoes = self.detectar(self.modelo, frame)
        if self.modelo_maos is not None:
            deteccoes += self.detectar(self.modelo_maos, frame, DESLOCAMENTO_MAOS)
        if self.modelo_cinturao is not None:
            deteccoes += self.detectar(self.modelo_cinturao, frame, DESLOCAMENTO_CINTURAO)
        deteccoes = [d for d in deteccoes if d[0] in self.classes and
                     (d[0] not in (CAPACETE, COLETE) or d[1] >= self.conf_epi)]

        area = self.area  # le uma vez: o main pode trocar no meio
        area_px = None
        if area:
            h, w = frame.shape[:2]
            area_px = np.array([[x * w, y * h] for x, y in area], np.float32).reshape(-1, 1, 2)
        status, faltando, pessoas, ocultar = avaliar_frame(deteccoes, self.exigidos,
                                                           self.frame_inteiro, area_px)
        # EPIs de quem esta fora da area nao sao desenhados
        deteccoes = [d for i, d in enumerate(deteccoes) if i not in ocultar]
        # Rosto so de quem esta na area e sem EPI (ok False; None = fora), na
        # thread de rostos (sem esperar); cada pessoa ganha o nome do ultimo
        # resultado dela (ou None)
        if self.rostos and status == "NAO_CONFORME":
            self.rostos.enviar(frame, [caixa for caixa, ok, _ in pessoas if ok is False])
        pessoas = [(caixa, ok, falt,
                    self.rostos.nome_da_caixa(caixa) if self.rostos and ok is False else None)
                   for caixa, ok, falt in pessoas]
        self.horas.append(time.time())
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
                    # Nome confirmado como o status: reconhecido MIN_VEZES_NOME
                    # vezes desde o frame mais antigo da janela
                    nomes = set()
                    if self.rostos and self.status_confirmado == "NAO_CONFORME":
                        nomes = self.rostos.nomes_desde(self.horas[0])
                    self.registro.salvar(self.status_confirmado, self.faltando_confirmado,
                                         frame, nomes)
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


def desenhar_deteccoes(frame, deteccoes, pessoas, porcentagem=True):
    # porcentagem=False (--sem-porcentagem): so o nome do EPI, sem a certeza
    # do modelo; a confianca continua valendo na avaliacao
    for c, p, b in deteccoes:
        if c not in (PESSOA, ROSTO):
            texto = f"{NOME_TELA[c]} {p:.0%}" if porcentagem else NOME_TELA[c]
            desenhar_caixa(frame, b, COR_CLASSE[c], texto)
    for caixa, ok_p, falt, nome in pessoas:
        if caixa is not None and ok_p is None:
            desenhar_caixa(frame, caixa, CINZA, "pessoa", 1)  # fora da area
        elif caixa is not None:
            cor = VERDE if ok_p else VERMELHO
            txt = "OK" if ok_p else "falta: " + ", ".join(sorted(falt))
            if nome:
                txt = f"{nome} | {txt}"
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
    ap.add_argument("--conf-epi", type=float, default=0.5,
                    help="confianca minima de capacete e colete (mais alto = menos verde falso)")
    ap.add_argument("--imgsz", type=int, default=480,
                    help="tamanho da imagem no modelo (menor = mais rapido)")
    ap.add_argument("--janela", type=int, default=45,
                    help="frames usados para confirmar o status (evita piscar; 45 = 1,5 s a 30 FPS)")
    ap.add_argument("--qrcode", action="store_true",
                    help="mostra o QR code do site no canto do video (so na tela)")
    ap.add_argument("--sem-porcentagem", action="store_true",
                    help="tira a porcentagem da IA das caixas dos EPIs")
    ap.add_argument("--girar", choices=list(GIRO), default=None,
                    help="camera de lado (TV em pe): gira a imagem 90 graus para a direita "
                         "(horario) ou para a esquerda")
    args = ap.parse_args()
    if args.girar and args.drone:
        ap.error("--girar nao vale para o drone")
    if args.qrcode and QRCODE is None:
        print("Sem marca/mira-qrcode.png: o video abre sem o QR code")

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
    # Ao abrir e a cada 6 h: fotos e videos com mais de 7 dias saem do notebook
    threading.Thread(target=_limpeza_periodica, daemon=True).start()
    # Reconhecimento facial so com alguem em rostos/; no drone (de cima) nao
    rostos = None if args.drone else carregar_rostos()
    rostos = RostosEmThread(rostos) if rostos else None
    verificador = Verificador(modelo, args.conf, args.imgsz, args.janela, modelo_maos,
                              pasta, frame_inteiro=not args.drone,
                              modelo_cinturao=modelo_cinturao, exigidos=frozenset(exigidos),
                              conf_epi=args.conf_epi, rostos=rostos)
    # Portal: so com portal.json. Arquivo de video nao e camera: vai para a
    # secao Videos (chave_video) e nunca usa o "cameras" nem o "padrao". As
    # outras fontes viram o nome usado em "cameras".
    envio = None
    config_portal = carregar_portal()
    if config_portal:
        if not args.drone and os.path.isfile(fonte):
            envio = EnvioPortal(config_portal, pasta, "video",
                                video={"nome_arquivo": os.path.basename(fonte), "epis": exigidos})
        else:
            envio = EnvioPortal(config_portal, pasta, "drone" if args.drone else fonte)
        verificador.registro.envio = envio
    # Video de ate 1 min indo para o portal: grava o video marcado para baixar
    gravador, video_marcado, chegou_ao_fim = None, None, False
    if envio and envio.video and envio.ligado:
        video_marcado = os.path.join(pasta, "videos", envio.video["id_local"] + ".mp4")
        gravador = abrir_gravador(cap, video_marcado, girado=bool(args.girar))
    # Arquivo de video roda frame a frame (senao a leitura dispara e pula
    # quase todos os frames). Webcam e RTSP usam a thread de inferencia.
    inferencia = None if os.path.isfile(fonte) else InferenciaEmThread(verificador)
    titulo = "MIRA | Drone" if args.drone else "MIRA | Verificacao de EPI"
    fps, t_ant = 0.0, time.time()

    cv2.namedWindow(TITULO, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(TITULO, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    tela_cheia = True

    # Area de verificacao (tecla A + cliques). No drone nao: a camera se move
    marcacao = {"ligada": False, "pontos": [], "tamanho": (1, 1)}
    # Com a camera de lado a area e outra (fracao da imagem girada): fica
    # separada da area da mesma camera sem girar
    chave_area = f"{fonte} girada para a {args.girar}" if args.girar else fonte
    if not args.drone:
        verificador.trocar_area(carregar_area(chave_area))
        if verificador.area:
            print("Area de verificacao carregada do areas.json (A para marcar de novo)")

        def clique(evento, x, y, _flags, _param):
            if evento != cv2.EVENT_LBUTTONDOWN or not marcacao["ligada"]:
                return
            w, h = marcacao["tamanho"]
            fx = (x - ENCAIXE["x"]) / ENCAIXE["escala"] / w
            fy = (y - ENCAIXE["y"]) / ENCAIXE["escala"] / h
            if 0 <= fx <= 1 and 0 <= fy <= 1:  # clique nas faixas pretas nao conta
                marcacao["pontos"].append((fx, fy))

        cv2.setMouseCallback(TITULO, clique)

    print("MIRA rodando. Q para sair, S para salvar foto, F tela cheia.")
    if not cap.isOpened():
        cap.release()
        cap, tela_cheia = aguardar_fonte(fonte, "AGUARDANDO_DRONE", titulo, tela_cheia, inferencia)
    while cap is not None:
        ok, frame = cap.read()
        if not ok:
            if not inferencia:
                chegou_ao_fim = True
                break  # fim do arquivo de video
            # Webcam/RTSP caiu: mostra SEM SINAL e reconecta em vez de fechar
            cap.release()
            print(f"[{datetime.now():%H:%M:%S}] Sem sinal, reconectando...")
            cap, tela_cheia = aguardar_fonte(fonte, "SEM_SINAL", titulo, tela_cheia, inferencia,
                                             em_pe=bool(args.girar))
            continue
        if args.girar:
            # Antes de tudo: o modelo, as fotos, a gravacao e o clique da
            # area ja usam o quadro em pe
            frame = cv2.rotate(frame, GIRO[args.girar])

        if envio:
            envio.ultimo_quadro = time.time()  # sinal de vida da camera no portal
        if inferencia:
            inferencia.enviar(frame.copy())
            (deteccoes, pessoas, painel, faltando), fps_ia = inferencia.ultimo()
        else:
            # Arquivo de video: o evento leva o momento do quadro no video
            verificador.registro.momento = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
            deteccoes, pessoas, painel, faltando = verificador.processar(frame)

        desenhar_deteccoes(frame, deteccoes, pessoas, porcentagem=not args.sem_porcentagem)
        if not marcacao["ligada"]:
            desenhar_area(frame, verificador.area)

        agora = time.time()
        fps = 0.9 * fps + 0.1 * (1 / max(agora - t_ant, 1e-6))
        t_ant = agora
        desenhar_painel(frame, painel, faltando, fps, fps_ia if inferencia else fps, titulo,
                        [p[3] for p in pessoas if p[0] is None and p[3]])
        if gravador:
            gravador.write(frame)
        # QR code so na tela: o video marcado e as fotos saem sem ele
        tela = frame
        if args.qrcode and QRCODE is not None:
            tela = frame.copy()
            colar_qrcode(tela)
        if marcacao["ligada"]:
            # Instrucao e cantos so na tela (o video marcado sai sem eles)
            tela = tela.copy() if tela is frame else tela
            marcacao["tamanho"] = (frame.shape[1], frame.shape[0])
            desenhar_marcacao(tela, marcacao["pontos"])

        try:
            _, _, largura, altura = cv2.getWindowImageRect(TITULO)
        except cv2.error:
            largura = altura = 0  # janela fechada no X; o imshow recria
        cv2.imshow(TITULO, encaixar_na_tela(tela, largura, altura))
        tecla = cv2.waitKey(1) & 0xFF
        if marcacao["ligada"]:
            if tecla == 13:  # Enter: conclui (com menos de 3 cantos, apaga a area)
                area = marcacao["pontos"] if len(marcacao["pontos"]) >= 3 else None
                verificador.trocar_area(area)
                salvar_area(chave_area, area)
                marcacao["ligada"] = False
                print("Area de verificacao salva" if area else
                      "Area de verificacao apagada: vale a imagem inteira")
            elif tecla == 27:  # Esc: cancela e mantem a area anterior
                marcacao["ligada"] = False
            continue
        if tecla == ord("a") and not args.drone:
            marcacao["ligada"], marcacao["pontos"] = True, []
            continue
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
    if rostos:
        rostos.parar()
    if cap is not None:
        cap.release()
    cv2.destroyAllWindows()
    if gravador:
        gravador.release()
        if chegou_ao_fim:
            envio.enfileirar_arquivo(video_marcado)
        else:
            print("Portal: video interrompido; o video marcado fica so no notebook")
    if envio:
        envio.finalizar()


if __name__ == "__main__":
    main()
