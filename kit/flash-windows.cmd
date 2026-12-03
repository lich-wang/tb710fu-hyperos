@echo off
rem TB710FU flash tool (Windows x64): double-click to run.
rem First run downloads the runtime (Python + edl) with curl (address and sha256 in kit\bootstrap.txt);
rem everything else is downloaded by the environment check inside the tool.
chcp 65001 >nul
setlocal EnableDelayedExpansion
set "HERE=%~dp0"
if exist "%HERE%kit\kit.py" (set "KIT=%HERE%") else (for %%I in ("%HERE%..") do set "KIT=%%~fI\")
set "PLAT=windows-x64"
set "RT=%KIT%runtime\%PLAT%"
set "PY=%RT%\python\python.exe"
if not exist "%PY%" (
  set "URL="
  for /f "usebackq tokens=1-4" %%a in ("%KIT%kit\bootstrap.txt") do if "%%a"=="%PLAT%" (set "URL=%%b" & set "SHA=%%c" & set "BYTES=%%d")
  if not defined URL (echo kit\bootstrap.txt has no runtime address: download the kit from the GitHub Release. & pause & exit /b 1)
  for %%F in ("!URL!") do set "NAME=%%~nxF"
  if not exist "%KIT%downloads" mkdir "%KIT%downloads"
  if not exist "%RT%" mkdir "%RT%"
  set "F=%KIT%downloads\!NAME!"
  echo First run: downloading the runtime ...
  curl.exe -fL -C - --retry 20 --retry-all-errors -o "!F!" "!URL!" || (echo Download failed: check the network and run again. & pause & exit /b 1)
  set "GOT="
  for /f "skip=1 tokens=* delims=" %%h in ('certutil -hashfile "!F!" SHA256') do if not defined GOT set "GOT=%%h"
  set "GOT=!GOT: =!"
  if /i not "!GOT!"=="!SHA!" (del "!F!" & echo Runtime sha256 mismatch, deleted. Run again. & pause & exit /b 1)
  tar -xf "!F!" -C "%RT%" || (echo Unpack failed & pause & exit /b 1)
  if not exist "%RT%\.installed" mkdir "%RT%\.installed"
  > "%RT%\.installed\runtime.json" echo {"sha256": "!SHA!", "url": "!URL!"}
)
"%PY%" -E -s -X utf8 "%KIT%kit\kit.py" %*
if errorlevel 1 pause
endlocal
