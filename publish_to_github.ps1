# ============================================================
# Выложить проект на GitHub — один скрипт
# Запуск: правый клик -> "Выполнить с PowerShell" или:
#   powershell -ExecutionPolicy Bypass -File publish_to_github.ps1
# ============================================================

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
Set-Location $projectRoot

Write-Host ""
Write-Host "=== Публикация на GitHub ===" -ForegroundColor Cyan
Write-Host ""

# Проверяем, что это git-репозиторий
if (-not (Test-Path ".git")) {
    Write-Host "Инициализация Git..." -ForegroundColor Yellow
    git init
    git config user.name "jedemdasseine"
    git config user.email "jedemdasseine@users.noreply.github.com"
}

# Удалённый репозиторий
$remoteUrl = "https://github.com/jedemdasseine/telegram-tag-bot.git"
$remoteExists = git remote 2>$null | Select-String "origin"
if (-not $remoteExists) {
    Write-Host "Добавляю remote origin..." -ForegroundColor Yellow
    git remote add origin $remoteUrl
}

# Ветка main
git branch -M main 2>$null

# Есть ли коммиты
$hasCommits = $null -ne (git rev-parse HEAD 2>$null)
if (-not $hasCommits) {
    Write-Host "Первый коммит..." -ForegroundColor Yellow
    git add -A
    git commit -m "Initial commit: Telegram bot + Django app for football team selection"
} else {
    # Есть ли незакоммиченные изменения
    $status = git status --porcelain 2>$null
    if ($status) {
        Write-Host "Добавляю изменения и коммит..." -ForegroundColor Yellow
        git add -A
        git commit -m "Update project"
    }
}

Write-Host "Отправка на GitHub (origin main)..." -ForegroundColor Green
Write-Host ""

$pushOutput = git push -u origin main 2>&1
$pushOk = $LASTEXITCODE -eq 0
if (-not $pushOk) {
    Write-Host $pushOutput
}

if (-not $pushOk) {
    Write-Host ""
    Write-Host "--- Нужна авторизация GitHub ---" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Вариант 1 (проще всего):" -ForegroundColor White
    Write-Host "  1. Создайте репозиторий на GitHub: https://github.com/new"
    Write-Host "     Имя: telegram-tag-bot (пустой, без README)"
    Write-Host "  2. Установите GitHub CLI: winget install GitHub.cli"
    Write-Host "  3. Закройте и откройте терминал заново"
    Write-Host "  4. Выполните: gh auth login"
    Write-Host "     Выберите: GitHub.com -> HTTPS -> Login with a web browser"
    Write-Host "  5. Снова запустите этот скрипт: .\publish_to_github.ps1"
    Write-Host ""
    Write-Host "Вариант 2 (токен):" -ForegroundColor White
    Write-Host "  1. GitHub -> Settings -> Developer settings -> Personal access tokens"
    Write-Host "  2. Create token (права repo)"
    Write-Host "  3. В терминале: git push -u origin main"
    Write-Host "  4. Логин: jedemdasseine, пароль: вставьте токен"
    Write-Host ""
    exit 1
}

Write-Host ""
Write-Host "Готово. Проект: https://github.com/jedemdasseine/telegram-tag-bot" -ForegroundColor Green
Write-Host ""
