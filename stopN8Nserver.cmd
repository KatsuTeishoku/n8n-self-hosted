@echo off
setlocal
cd /d "%~dp0"

where docker >nul 2>&1
if errorlevel 1 (
  echo Docker was not found. Nothing to stop.
  goto done
)

echo Stopping n8n. Workflows and the database are kept.
docker compose down
if errorlevel 1 (
  echo Stop failed. Read the messages above.
  goto done
)

echo Stopped.
echo To start again, run startN8Nserver.cmd

:done
echo.
pause
endlocal
