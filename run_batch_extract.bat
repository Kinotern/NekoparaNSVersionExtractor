@echo off
setlocal
cd /d "%~dp0"
python "%~dp0batch_extract.py" %*
set EXIT_CODE=%ERRORLEVEL%
if not "%EXIT_CODE%"=="0" (
  echo.
  echo Extraction finished with errors. Check the logs folder for details.
)
endlocal & exit /b %EXIT_CODE%
