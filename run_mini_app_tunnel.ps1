# Шаг 1: туннель для Telegram Mini App
# Запускает Django в фоне и ngrok — получишь HTTPS-ссылку для BotFather (Menu Button).
#
# Перед первым запуском:
#   1. Зарегистрируйся: https://dashboard.ngrok.com/signup
#   2. Скопируй authtoken: https://dashboard.ngrok.com/get-started/your-authtoken
#   3. В терминале выполни: ngrok config add-authtoken <твой_токен>
#
# Использование: открой новый терминал (чтобы ngrok был в PATH после установки), затем:
#   .\run_mini_app_tunnel.ps1

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
Set-Location $projectRoot

# Кодировка для кириллицы
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
chcp 65001 | Out-Null

$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "Create venv: python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt"
    exit 1
}

Write-Host "Starting Django on port 8000..."
$job = Start-Job -ScriptBlock {
    Set-Location $using:projectRoot
    $env:PYTHONIOENCODING = "utf-8"
    $env:PYTHONUTF8 = "1"
    & $using:python manage.py runserver 8000
}
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "Starting ngrok (port 8000). Set HTTPS URL in @BotFather -> Menu Button."
Write-Host "Stop: Ctrl+C."
Write-Host ""

& ngrok http 8000
