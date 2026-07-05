@echo off
title Sistema de Gestion de Cobranza - Solicont
:: Cambiar al directorio donde se encuentra este archivo .bat
cd /d "%~dp0"

echo ==========================================================
echo       INICIANDO SISTEMA DE GESTION DE COBRANZA
echo                      SOLICONT
echo ==========================================================
echo.

:: 1. Intentar usar el entorno virtual (.venv) si existe y tiene streamlit
if exist ".venv\Scripts\streamlit.exe" (
    echo [ENTORNO] Usando entorno virtual local venv...
    .venv\Scripts\python.exe -c "import fpdf" >nul 2>nul
    if errorlevel 1 (
        echo [INSTALACION] Instalando fpdf2 en el entorno virtual...
        .venv\Scripts\python.exe -m pip install fpdf2
    )
    echo Abriendo la aplicacion en tu navegador...
    call .venv\Scripts\streamlit.exe run main.py
    exit
)

:: 2. Si no existe .venv, intentar usar el Python global del sistema
echo [ENTORNO] Carpeta venv no encontrada. Intentando iniciar de manera global...
echo.

:: Verificar si Python está instalado en el sistema
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python no esta instalado en este sistema o no se encuentra en las variables de entorno PATH.
    echo Por favor, instala Python 3.x desde python.org y marca la casilla Add Python to PATH durante la instalacion.
    echo.
    pause
    exit /b
)

:: Verificar si streamlit y fpdf2 están instalados en el Python global
python -c "import streamlit; import fpdf" >nul 2>nul
if errorlevel 1 (
    echo [INSTALACION] Dependencias no encontradas o incompletas en tu Python global.
    echo Instalando librerias necesarias directamente en el sistema - requiere internet la primera vez...
    echo.
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo [ERROR] Hubo un problema al instalar las dependencias globales.
        echo Asegurate de estar conectado a internet y tener permisos de administrador.
        echo.
        pause
        exit /b
    )
)

:: Iniciar con Streamlit global
echo.
echo Listo. Abriendo la aplicacion en tu navegador de internet usando Python global...
echo Por favor, deja esta ventana negra abierta mientras uses el sistema.
echo.

python -m streamlit run main.py

exit
