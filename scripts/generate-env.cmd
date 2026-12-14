@echo off
setlocal EnableDelayedExpansion
rem Creates .env from .env.example. Refuses to overwrite.
rem Run from Command Prompt in the n8n-self-hosted folder:
rem   scripts\generate-env.cmd
cd /d "%~dp0.."

if exist ".env" (
  echo .env already exists. Not overwriting.
  exit /b 1
)
if not exist ".env.example" (
  echo .env.example was not found in %CD%
  exit /b 1
)

set "HEX=0123456789abcdef"
set "PG="
for /L %%N in (1,1,48) do (
  set /A IDX=!RANDOM! %% 16
  for %%I in (!IDX!) do set "PG=!PG!!HEX:~%%I,1!"
)
set "KEY="
for /L %%N in (1,1,64) do (
  set /A IDX=!RANDOM! %% 16
  for %%I in (!IDX!) do set "KEY=!KEY!!HEX:~%%I,1!"
)

set "OUT=%TEMP%\n8n-env-%RANDOM%%RANDOM%.tmp"
if exist "!OUT!" del /f /q "!OUT!"
for /f "usebackq delims=" %%L in (".env.example") do (
  set "LINE=%%L"
  if "!LINE:~0,18!"=="POSTGRES_PASSWORD=" (
    >>"!OUT!" <nul set /p "=POSTGRES_PASSWORD=!PG!"
  ) else if "!LINE:~0,19!"=="N8N_ENCRYPTION_KEY=" (
    >>"!OUT!" <nul set /p "=N8N_ENCRYPTION_KEY=!KEY!"
  ) else (
    >>"!OUT!" <nul set /p "=!LINE!"
  )
  >>"!OUT!" echo.
)

move /y "!OUT!" ".env" >nul
if errorlevel 1 (
  echo Could not write .env
  exit /b 1
)

echo .env created.
echo Save this key somewhere safe. Without it, stored credentials cannot be decrypted.
echo N8N_ENCRYPTION_KEY=!KEY!
exit /b 0
