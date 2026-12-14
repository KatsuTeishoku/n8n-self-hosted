@echo off
setlocal
cd /d "%~dp0"

where docker >nul 2>&1
if errorlevel 1 (
  echo Docker was not found. Install Docker Desktop and start it, then run this again.
  goto done
)

docker info >nul 2>&1
if errorlevel 1 (
  echo Docker Desktop is not running. Start it, wait until it says Running, then run this again.
  goto done
)

if not exist ".env" (
  echo .env is missing. In this folder run:
  echo   scripts\generate-env.cmd
  echo Save the encryption key it prints, then run startN8Nserver.cmd again.
  goto done
)

echo Starting n8n...
docker compose up -d
if errorlevel 1 (
  echo Start failed. Read the messages above.
  goto done
)

echo.
echo n8n is starting. When the services are healthy, open:
echo   https://localhost:8443
echo Accept the certificate warning, then sign in.
echo.
docker compose ps

:done
echo.
pause
endlocal
