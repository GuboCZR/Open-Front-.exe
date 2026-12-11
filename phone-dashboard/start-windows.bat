@echo off
chcp 65001 >nul
title Tableau de bord telephone

where python >nul 2>nul
if errorlevel 1 (
    echo Python n'est pas installe ou absent du PATH.
    echo Telecharge-le sur https://www.python.org/downloads/
    pause
    exit /b 1
)

where adb >nul 2>nul
if errorlevel 1 (
    echo adb introuvable : dezippe platform-tools et ajoute-le au PATH
    echo https://developer.android.com/tools/releases/platform-tools
    echo Le serveur va quand meme demarrer, branche le telephone ensuite.
)

cd /d "%~dp0"
start "" http://127.0.0.1:8765
python server.py
pause
