@echo off
title SENTINEL RBIA Launcher
cd /d "%~dp0"

echo === SENTINEL RBIA — Starting Production Stack ===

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
echo SENTINEL RBIA is live:
echo   App:     http://localhost:3000
echo   API:     http://localhost:8000/docs
echo   Mailpit: http://localhost:8025
echo.

start http://localhost:3000
pause
