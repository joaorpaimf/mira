#!/usr/bin/env bash
# Simula o DJI Fly: publica um video em loop no MediaMTX local, via RTMP.
# Uso (Git Bash, com o servidor ligado):  bash drone/simular_drone.sh video.mp4
set -e

if [ $# -ne 1 ] || [ ! -f "$1" ]; then
    echo "Uso: bash drone/simular_drone.sh <video.mp4>"
    exit 1
fi
if ! command -v ffmpeg > /dev/null; then
    echo "ffmpeg nao encontrado. Instale com: winget install --id Gyan.FFmpeg -e --source winget (e abra outro terminal)"
    exit 1
fi

# -re: no ritmo real do video. H.264 em FLV e o formato do RTMP.
# -g 30: um quadro-chave por segundo, para a imagem aparecer rapido ao conectar.
exec ffmpeg -re -stream_loop -1 -i "$1" -an \
    -c:v libx264 -preset veryfast -tune zerolatency -pix_fmt yuv420p -g 30 \
    -f flv rtmp://127.0.0.1:1935/neo
