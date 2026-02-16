# Микросервисная архитектура: запуск Web и Bot отдельными процессами
# Web — Django (порт 8000)
# Bot — Telegram-бот
# Оба читают .env и общие данные (db.sqlite3, signups_next.json и т.д.)

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
Set-Location $projectRoot

$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
chcp 65001 | Out-Null

$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "Создайте venv: python -m venv .venv"
    Write-Host "Установите зависимости: .\.venv\Scripts\pip install -r requirements.txt"
    exit 1
}

# Остановить старые процессы на порту 8000
foreach ($line in (netstat -ano 2>$null)) {
    if ($line -match ':8000\s+.*LISTENING\s+(\d+)$') {
        Stop-Process -Id $Matches[1] -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "=== Микросервисы ===" -ForegroundColor Cyan
Write-Host ""

# Сервис 1: Web (Django)
$webJob = Start-Job -Name "web" -ScriptBlock {
    Set-Location $using:projectRoot
    $env:PYTHONIOENCODING = "utf-8"
    $env:PYTHONUTF8 = "1"
    & $using:python manage.py runserver 8000
}
Write-Host "[Web]   Django запущен (порт 8000) — Job ID: $($webJob.Id)" -ForegroundColor Green

Start-Sleep -Seconds 2

# Сервис 2: Bot
$botJob = Start-Job -Name "bot" -ScriptBlock {
    Set-Location $using:projectRoot
    $env:PYTHONIOENCODING = "utf-8"
    $env:PYTHONUTF8 = "1"
    & $using:python -u bot.py
}
Write-Host "[Bot]   Telegram-бот запущен — Job ID: $($botJob.Id)" -ForegroundColor Green

Write-Host ""
Write-Host "Сайт: http://127.0.0.1:8000/" -ForegroundColor Yellow
Write-Host 'Остановка: Stop-Job web,bot; Remove-Job web,bot' -ForegroundColor Gray
Write-Host ""
Write-Host "Логи Web: Receive-Job -Name web -Keep" -ForegroundColor Gray
Write-Host "Логи Bot: Receive-Job -Name bot -Keep" -ForegroundColor Gray
