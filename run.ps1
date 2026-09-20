# ============================================================
# run.ps1 — единая точка входа для разработчика
# Личный проект. Всё работает локально.
# Использование: .\run.ps1   или   .\run.ps1 1
# ============================================================

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
Set-Location $projectRoot

$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
chcp 65001 | Out-Null

$python = Join-Path $projectRoot ".venv\Scripts\python.exe"

function Test-Venv {
    if (-not (Test-Path $python)) {
        Write-Host "Создайте venv: python -m venv .venv" -ForegroundColor Red
        Write-Host "Установите: .\.venv\Scripts\pip install -r requirements.txt" -ForegroundColor Red
        return $false
    }
    return $true
}

function Stop-Port8000 {
    foreach ($line in (netstat -ano 2>$null)) {
        if ($line -match ':8000\s+.*LISTENING\s+(\d+)$') {
            Stop-Process -Id $Matches[1] -Force -ErrorAction SilentlyContinue
        }
    }
}

function Stop-ProjectPythonProcessByPattern {
    param([string]$Pattern)
    $escapedRoot = [regex]::Escape($projectRoot)
    $procs = Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe'" -ErrorAction SilentlyContinue
    foreach ($p in $procs) {
        $cmd = $p.CommandLine
        if (-not $cmd) { continue }
        if ($cmd -match $escapedRoot -and $cmd -match $Pattern) {
            Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
        }
    }
}

function Show-Menu {
    Write-Host ""
    Write-Host "=== run.ps1 — Telegram Tag Bot ===" -ForegroundColor Cyan
    Write-Host "   Разработка и тестирование. Всё локально." -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "  [Запуск]" -ForegroundColor Yellow
    Write-Host "    1. Бот (с автоперезапуском)"
    Write-Host "    2. Django (сайт :8000)"
    Write-Host "    3. Django + Бот"
    Write-Host "    4. Django + ngrok (Mini App)"
    Write-Host ""
    Write-Host "  [Django — данные и проверка]" -ForegroundColor Yellow
    Write-Host "    5.  check           — проверка настроек"
    Write-Host "    6.  migrate          — миграции БД"
    Write-Host "    7.  assess_skills   — пересчёт навыков по матчам"
    Write-Host "    8.  sync_player_goals — синхронизация голов"
    Write-Host "    9.  generate_teams  — генерация составов"
    Write-Host "   10.  load_players    — загрузка игроков из JSON"
    Write-Host "   11.  create_admin_user — админ admin/admin"
    Write-Host "   12.  shell           — Django shell"
    Write-Host "   13.  fill_random_lineup YYYY-MM-DD — случайные составы на дату"
    Write-Host "   14.  GitHub — публикация (push)"
    Write-Host ""
    Write-Host "  0. Выход"
    Write-Host ""
}

function Action-Bot {
    if (-not (Test-Venv)) { return }
    Write-Host "Бот (Ctrl+C — остановка). При падении — перезапуск через 5 сек." -ForegroundColor Cyan
    Write-Host ""
    Stop-ProjectPythonProcessByPattern "bot\.py"
    Start-Sleep -Seconds 1
    while ($true) {
        & $python -u bot.py
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Перезапуск через 5 сек..." -ForegroundColor Yellow
            Start-Sleep -Seconds 5
        } else { break }
    }
}

function Action-Django {
    if (-not (Test-Venv)) { return }
    Stop-Port8000
    Write-Host "Django: http://127.0.0.1:8000/ (Ctrl+C — остановка)" -ForegroundColor Green
    Write-Host ""
    & $python manage.py runserver 8000
}

function Action-Microservices {
    if (-not (Test-Venv)) { return }
    Stop-Port8000
    Stop-ProjectPythonProcessByPattern "bot\.py"
    Stop-ProjectPythonProcessByPattern "manage\.py\s+runserver"
    Start-Sleep -Seconds 1
    Write-Host "=== Django + Бот ===" -ForegroundColor Cyan
    Write-Host ""
    $webJob = Start-Job -Name "web" -ScriptBlock {
        Set-Location $using:projectRoot
        $env:PYTHONIOENCODING = "utf-8"; $env:PYTHONUTF8 = "1"
        & $using:python manage.py runserver 8000
    }
    Write-Host "[Web] Django :8000 — Job $($webJob.Id)" -ForegroundColor Green
    Start-Sleep -Seconds 2
    $botJob = Start-Job -Name "bot" -ScriptBlock {
        Set-Location $using:projectRoot
        $env:PYTHONIOENCODING = "utf-8"; $env:PYTHONUTF8 = "1"
        & $using:python -u bot.py
    }
    Write-Host "[Bot] Telegram — Job $($botJob.Id)" -ForegroundColor Green
    Write-Host ""
    Write-Host "Сайт: http://127.0.0.1:8000/" -ForegroundColor Yellow
    Write-Host "Остановка: Stop-Job web,bot; Remove-Job web,bot" -ForegroundColor Gray
    Write-Host ""
}

function Action-Tunnel {
    if (-not (Test-Venv)) { return }
    Stop-Port8000
    Write-Host "Django + ngrok (URL для BotFather -> Menu Button)" -ForegroundColor Cyan
    $null = Start-Job -ScriptBlock {
        Set-Location $using:projectRoot
        $env:PYTHONIOENCODING = "utf-8"; $env:PYTHONUTF8 = "1"
        & $using:python manage.py runserver 8000
    }
    Start-Sleep -Seconds 3
    & ngrok http 8000
}

function Action-GitHub {
    Write-Host "=== Публикация на GitHub ===" -ForegroundColor Cyan
    if (-not (Test-Path ".git")) {
        git init
        git config user.name "jedemdasseine"
        git config user.email "jedemdasseine@users.noreply.github.com"
    }
    $remoteUrl = "https://github.com/jedemdasseine/telegram-tag-bot.git"
    if (-not (git remote 2>$null | Select-String "origin")) { git remote add origin $remoteUrl }
    git branch -M main 2>$null
    $hasCommits = $null -ne (git rev-parse HEAD 2>$null)
    if (-not $hasCommits) {
        git add -A; git commit -m "Initial commit"
    } elseif (git status --porcelain 2>$null) {
        git add -A; git commit -m "Update project"
    }
    git push -u origin main 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Для push: gh auth login или Personal Access Token" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "Готово." -ForegroundColor Green
}

function Invoke-DjangoCommand {
    param([string]$cmd, [string[]]$args = @())
    if (-not (Test-Venv)) { return }
    Write-Host "manage.py $cmd $($args -join ' ')" -ForegroundColor Cyan
    & $python manage.py $cmd @args
}

# --- Main ---
$choice = $args[0]
if (-not $choice) {
    Show-Menu
    $choice = Read-Host "Выбор"
}

switch ($choice) {
    "1"  { Action-Bot }
    "2"  { Action-Django }
    "3"  { Action-Microservices }
    "4"  { Action-Tunnel }
    "5"  { Invoke-DjangoCommand "check" }
    "6"  { Invoke-DjangoCommand "migrate" }
    "7"  { Invoke-DjangoCommand "assess_skills" }
    "8"  { Invoke-DjangoCommand "sync_player_goals" }
    "9"  { Invoke-DjangoCommand "generate_teams" }
    "10" { Invoke-DjangoCommand "load_players" }
    "11" { Invoke-DjangoCommand "create_admin_user" }
    "12" { Invoke-DjangoCommand "shell" }
    "13" {
        $date = $args[1]
        if (-not $date) { $date = Read-Host "Дата (YYYY-MM-DD)" }
        if ($date) { Invoke-DjangoCommand "fill_random_lineup" $date } else { Write-Host "Укажите дату." -ForegroundColor Red }
    }
    "14" { Action-GitHub }
    "0"  { Write-Host "Выход." -ForegroundColor DarkGray }
    default {
        Write-Host "Неверный выбор. .\run.ps1 — меню." -ForegroundColor Red
        exit 1
    }
}
