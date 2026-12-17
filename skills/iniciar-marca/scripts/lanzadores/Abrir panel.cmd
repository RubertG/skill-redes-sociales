@echo off
rem Abre el panel de planificacion de esta marca. Doble clic desde el Explorador.
rem Cierra esta ventana para cerrar el panel.
chcp 65001 >nul
cd /d "%~dp0"
title Panel de la marca
set "PY=python"
where python >nul 2>nul || set "PY=py -3"
%PY% tools\redes.py panel
echo.
pause
