@echo off
setlocal
title Uninstall Bob
cd /d "%~dp0"
set "BOB=%~dp0dist\BOB\BOB.exe"
if not exist "%BOB%" (
  echo  Bob is not installed in this folder.
  pause
  exit /b 0
)
echo.
echo  This removes Bob: the program, his speech models, saved voices, chat, lists, notes and settings.
echo  Your screenshots, Python, his code files and Smooth Bocchita Edition stay.
choice /c YN /m "Remove Bob"
if errorlevel 2 exit /b 0
taskkill /im BOB.exe /f >nul 2>&1
rem He deletes his own files, a few seconds after he has closed.
start "" /wait "%BOB%" --remove
if errorlevel 1 (
  echo  That did not work. You can also remove him in his window: System, Remove Bob.
  pause
  exit /b 1
)
echo  Removing him, one moment...
ping -n 25 127.0.0.1 >nul
if exist "%BOB%" (echo  Some files are still in use. Restart the PC and run this again.) else (echo  Bob is gone.)
echo.
pause
exit /b 0
