@echo off
setlocal
py -3 -c "import sys; sys.exit(sys.version_info < (3,9))" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "import sys; sys.exit(sys.version_info < (3,9))" >nul 2>&1
if not errorlevel 1 goto python
echo [CHECK] Install Python 3.9+ from https://www.python.org/downloads/windows/ and reopen terminal.
where git
where gcc
where clang
exit /b 2
:launcher
py -3 "%~dp0check.py" %*
exit /b %errorlevel%
:python
python "%~dp0check.py" %*
exit /b %errorlevel%
