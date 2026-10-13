#!/usr/bin/env bash
# Liga o MediaMTX (servidor de video local) para receber a live do DJI Neo.
# Recebe RTMP em rtmp://<ip>:1935/neo e entrega RTSP em rtsp://127.0.0.1:8554/neo.
# Uso (Git Bash):  bash drone/iniciar_servidor.sh
set -e
cd "$(dirname "$0")"

if [ ! -f mediamtx.exe ]; then
    echo "Nao achei drone/mediamtx.exe."
    echo "Baixe o mediamtx_vX.Y.Z_windows_amd64.zip em https://github.com/bluenviron/mediamtx/releases"
    echo "e extraia nesta pasta (passo a passo em docs/drone-neo.md)."
    exit 1
fi

# Get-NetIPAddress nao depende do idioma do Windows (o ipconfig sai em portugues)
echo "Endereco para colar no DJI Fly (use o da rede em que o celular esta):"
powershell.exe -NoProfile -Command "
    [Console]::OutputEncoding = [Text.Encoding]::UTF8
    Get-NetIPAddress -AddressFamily IPv4 -AddressState Preferred |
        Where-Object { \$_.IPAddress -notlike '127.*' -and \$_.IPAddress -notlike '169.254.*' } |
        ForEach-Object { '  rtmp://' + \$_.IPAddress + ':1935/neo   (' + \$_.InterfaceAlias + ')' }
"
echo
echo "O MIRA le em rtsp://127.0.0.1:8554/neo  (python mira_webcam.py --drone)"
echo "Ctrl+C para desligar o servidor."
echo
exec ./mediamtx.exe
