@echo off
setlocal EnableExtensions
cd /d "%~dp0"

rem ---------------------------------------------------------------------
rem  Starts the game with a real Python interpreter.
rem  The "python" in Windows\WindowsApps is only a Microsoft Store alias and
rem  is skipped on purpose, otherwise it would open the Store instead.
rem ---------------------------------------------------------------------

set "LAUNCH="

rem 1) the usual conda locations
if exist "%USERPROFILE%\anaconda3\pythonw.exe" set "LAUNCH=%USERPROFILE%\anaconda3\pythonw.exe"
if not defined LAUNCH if exist "%USERPROFILE%\miniconda3\pythonw.exe" set "LAUNCH=%USERPROFILE%\miniconda3\pythonw.exe"
if not defined LAUNCH if exist "C:\ProgramData\Anaconda3\pythonw.exe" set "LAUNCH=C:\ProgramData\Anaconda3\pythonw.exe"
if not defined LAUNCH if exist "C:\ProgramData\miniconda3\pythonw.exe" set "LAUNCH=C:\ProgramData\miniconda3\pythonw.exe"

rem 2) a per-user python.org installation
for %%v in (314 313 312 311 310) do (
  if not defined LAUNCH if exist "%LOCALAPPDATA%\Programs\Python\Python%%v\pythonw.exe" set "LAUNCH=%LOCALAPPDATA%\Programs\Python\Python%%v\pythonw.exe"
)

rem 3) a machine-wide python.org installation
for %%v in (314 313 312 311 310) do (
  if not defined LAUNCH if exist "C:\Python%%v\pythonw.exe" set "LAUNCH=C:\Python%%v\pythonw.exe"
)

rem 4) finally ask PATH, but ignore the Store alias
if not defined LAUNCH (
  for /f "delims=" %%i in ('where python 2^>nul') do (
    echo %%i | findstr /i "WindowsApps" >nul
    if errorlevel 1 if not defined LAUNCH set "LAUNCH=%%i"
  )
)

if not defined LAUNCH goto :nopython

rem the game needs tkinter, which every normal CPython/conda build ships
"%LAUNCH%" -c "import tkinter" >nul 2>&1
if errorlevel 1 goto :nopython

start "" "%LAUNCH%" "src\main.py" %*
exit /b 0

:nopython
echo.
echo   Python 3 with tkinter was not found on this computer.
echo.
echo   1. Install Python 3 from  https://www.python.org/downloads/
echo   2. Tick "Add python.exe to PATH" during the installation.
echo   3. Double-click this file again.
echo.
pause
exit /b 1
