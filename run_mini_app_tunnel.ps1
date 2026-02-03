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
    Write-Host "Создай venv и установи зависимости: python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt"
    exit 1
}

Write-Host "Запуск Django на порту 8000 в фоне..."
$job = Start-Job -ScriptBlock {
    Set-Location $using:projectRoot
    $env:PYTHONIOENCODING = "utf-8"
    $env:PYTHONUTF8 = "1"
    & $using:python manage.py runserver 8000
}
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "Запуск ngrok (порт 8000). HTTPS-ссылку укажи в @BotFather -> Menu Button."
Write-Host "Остановка: Ctrl+C. После этого сервер можно остановить: Stop-Job -Id $($job.Id); Remove-Job -Id $($job.Id)"
Write-Host ""

& ngrok http 8000
