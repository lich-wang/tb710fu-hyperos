@echo off
rem TB710FU flash tool (Windows x64): double-click to run.
rem When the runtime (Python + edl) is not the one kit\bootstrap.txt names (first run, interrupted unpack, kit
rem upgrade) it is downloaded with curl, checked (sha256) and unpacked first; the environment check inside the
rem tool downloads everything else. No delayed expansion: the kit may live in a path with ! or parentheses.
chcp 65001 >nul
setlocal DisableDelayedExpansion
set "HERE=%~dp0"
set "KIT=%HERE%"
if not exist "%KIT%kit\kit.py" set "KIT=%HERE%..\"
set "PLAT=windows-x64"
set "RT=%KIT%runtime\%PLAT%"
set "PY=%RT%\python\python.exe"
set "STAMP=%RT%\.installed\runtime.json"
set "URL="
set "SHA="
if exist "%KIT%kit\bootstrap.txt" for /f "usebackq tokens=1-3" %%a in ("%KIT%kit\bootstrap.txt") do if "%%a"=="%PLAT%" (set "URL=%%b" & set "SHA=%%c")
if not defined URL if exist "%PY%" goto run
if not defined URL goto nourl
if not exist "%PY%" goto fetch
if not exist "%RT%\bin\aria2c.exe" goto fetch
if not exist "%RT%\bin\7zr.exe" goto fetch
findstr /c:"%SHA%" "%STAMP%" >nul 2>&1 || goto fetch
goto run

:fetch
if exist "%STAMP%" del "%STAMP%"
for %%U in ("%URL%") do set "NAME=%%~nxU"
if not exist "%KIT%downloads" mkdir "%KIT%downloads"
if not exist "%RT%" mkdir "%RT%"
set "F=%KIT%downloads\%NAME%"
call :hash
if /i "%GOT%"=="%SHA%" goto unpack
echo Downloading the runtime ...
curl.exe -fL -C - --retry 20 --retry-all-errors -o "%F%" "%URL%" || goto dlfail
call :hash
if /i not "%GOT%"=="%SHA%" goto badhash

:unpack
if exist "%RT%\python" rmdir /s /q "%RT%\python"
if exist "%RT%\bin" rmdir /s /q "%RT%\bin"
tar -xf "%F%" -C "%RT%" || goto unpackfail
if not exist "%RT%\.installed" mkdir "%RT%\.installed"
> "%STAMP%" echo {"sha256": "%SHA%", "url": "%URL%", "paths": ["python", "bin"]}

:run
"%PY%" -E -s -X utf8 "%KIT%kit\kit.py" %*
if errorlevel 1 pause
endlocal
exit /b

:hash
rem certutil's output goes through a file: for /f over a command with quoted arguments is parsed unreliably
set "GOT="
if not exist "%F%" exit /b
certutil -hashfile "%F%" SHA256 > "%F%.sha256" 2>nul || exit /b
for /f "usebackq skip=1 tokens=* delims=" %%h in ("%F%.sha256") do if not defined GOT set "GOT=%%h"
del "%F%.sha256"
if defined GOT set "GOT=%GOT: =%"
exit /b

:nourl
echo kit\bootstrap.txt has no runtime address: download the kit from the GitHub Release.
pause
exit /b 1
:dlfail
echo Download failed: check the network and run again.
pause
exit /b 1
:badhash
del "%F%"
echo Runtime sha256 mismatch, deleted. Run again.
pause
exit /b 1
:unpackfail
echo Unpack failed: running again unpacks once more.
pause
exit /b 1
