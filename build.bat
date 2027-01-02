@echo off
setlocal
cd /d "%~dp0"
rem "build.bat auto" is how the installer calls this: no waiting for a key.
if not defined PY set "PY=python"
set "DATA=%~dp0data"
rem Everything this makes or downloads stays in Bob's own folder.
set "PIP_CACHE_DIR=%~dp0build\pip"
set "PYINSTALLER_CONFIG_DIR=%~dp0build\pyinstaller"
set "TMP=%~dp0build\tmp"
set "TEMP=%~dp0build\tmp"
if not exist "%TMP%" mkdir "%TMP%"
if not exist "%DATA%" mkdir "%DATA%"

echo Installing what BOB needs...
if not exist "env\Scripts\python.exe" %PY% -m venv env
if errorlevel 1 goto failed
env\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt "pyinstaller>=6.17"
if errorlevel 1 goto failed
taskkill /im BOB.exe /f >nul 2>&1

echo Building BOB.exe, this takes a few minutes...
env\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name BOB --icon assets\bob.ico ^
  --add-data "assets;assets" ^
  --collect-all sherpa_onnx --collect-all comtypes --collect-all pycaw ^
  --exclude-module faster_whisper --exclude-module ctranslate2 --exclude-module torch --exclude-module scipy --exclude-module pandas --exclude-module matplotlib ^
  --collect-all customtkinter --hidden-import _cffi_backend --collect-submodules pynput --collect-submodules pystray ^
  start_bob.pyw
if errorlevel 1 goto failed

rem An older Bob kept his things in AppData. Copy them once, so nothing has to be set or downloaded again.
set "OLD=%LOCALAPPDATA%\BOB"
if exist "%DATA%\settings.json" goto check
for %%f in (settings.json tasks.json notes.txt) do if exist "%OLD%\%%f" copy /y "%OLD%\%%f" "%DATA%\" >nul
for %%d in (models player_profile player_profile_edge) do if exist "%OLD%\%%d" xcopy "%OLD%\%%d" "%DATA%\%%d" /e /i /y /q >nul

:check
echo Checking the new exe. The first time this also downloads his ears, about 210 MB...
start /wait "" "dist\BOB\BOB.exe" --selftest
if errorlevel 1 (
  type "%DATA%\bob.log"
  goto failed
)

powershell -NoProfile -Command "foreach ($p in ([Environment]::GetFolderPath('Desktop')+'\BOB.lnk'), ([Environment]::GetFolderPath('Programs')+'\Bob.lnk')) { $s=(New-Object -ComObject WScript.Shell).CreateShortcut($p); $s.TargetPath=(Resolve-Path 'dist\BOB\BOB.exe').Path; $s.Description='Bob, the voice assistant'; $s.Save() }"
echo.
echo Done. Bob is on your desktop and in the Start menu.
if /i not "%~1"=="auto" pause
exit /b 0

:failed
echo.
echo The build did not finish. Copy the text above and open an issue on GitHub.
if /i not "%~1"=="auto" pause
exit /b 1
