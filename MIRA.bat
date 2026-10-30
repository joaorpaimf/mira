@echo off
rem Abre a janela do MIRA (duplo clique)
cd /d "%~dp0"
if not exist venv\Scripts\pythonw.exe (
    echo Falta o ambiente Python do MIRA ^(pasta venv^).
    echo Veja a secao 3 do README.md: Instalacao em outro computador.
    pause
    exit /b 1
)
venv\Scripts\python.exe -c "import tkinter" 2>nul || (
    echo O Python deste computador nao tem o Tkinter, usado pela janela do MIRA.
    echo Reinstale o Python marcando a opcao "tcl/tk and IDLE".
    pause
    exit /b 1
)
start "" venv\Scripts\pythonw.exe mira_interface.py
