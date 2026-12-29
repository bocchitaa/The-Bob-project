@echo off
setlocal
title Install Bob
cd /d "%~dp0"
if not exist "build.bat" goto notextracted
if not exist "start_bob.pyw" goto notextracted
echo.
echo  Bob, the voice assistant.
echo  He is set up in this folder:  %~dp0
echo  It takes some minutes and needs the internet (about 210 MB for his ears).
echo  If Bob is running, he is closed first.
echo.
choice /c YN /m "Install Bob now"
if errorlevel 2 goto cancelled

rem Bob is built on this PC, with Python.
set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 goto build
set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 goto build
echo.
echo  Bob needs Python 3.11 or newer. Get it from python.org, then run this again.
goto failed

:build
call "%~dp0build.bat" auto
if errorlevel 1 goto failed
echo.
echo  Bob is ready. If Smooth Bocchita Edition is installed too, he shows up on its bar.
start "" "%~dp0dist\BOB\BOB.exe"
echo.
pause
exit /b 0

:notextracted
echo.
echo  Some files are missing.
echo  Right-click the zip, choose "Extract All", then run this from the extracted folder.
goto failed

:cancelled
echo  Nothing was installed.
pause
exit /b 0

:failed
echo.
echo  Bob was NOT set up.
pause
exit /b 1
