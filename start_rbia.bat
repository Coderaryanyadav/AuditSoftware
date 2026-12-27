@echo off
title PRAMAAN Launcher
cd /d "%~dp0"

echo === PRAMAAN — Starting Production Stack ===

if not exist .env (
  copy .env.example .env >nul
  echo [OK] Created .env from .env.example
)

docker info >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Docker Desktop is not running. Please start Docker Desktop and re-run.
  pause
  exit /b 1
)

docker compose --profile dev up --build -d
if errorlevel 1 (
  echo [ERROR] docker compose failed.
  pause
  exit /b 1
)

echo.
echo PRAMAAN is live:
echo   App:     http://localhost:3000
echo   API:     http://localhost:8000/docs (dev only)
echo   Mailpit: http://localhost:8025 (dev profile only)
echo.

start http://localhost:3000
pause
