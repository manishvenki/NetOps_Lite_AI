<#
.SYNOPSIS
    NetOps Lite AI — Local & Docker Launcher Script (Windows PowerShell)
.DESCRIPTION
    Starts the FastAPI backend (port 8000) and React/Vite frontend (port 5173)
    against local MongoDB, or launches the full Docker Compose stack with -Docker.
.EXAMPLE
    .\run.ps1
    .\run.ps1 -Seed
    .\run.ps1 -HashEmbeddings -Seed
    .\run.ps1 -Docker
#>
param(
    [switch]$Docker,
    [switch]$Seed,
    [switch]$HashEmbeddings,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"

Write-Host ""
Write-Host "======================================================" -ForegroundColor DarkRed
Write-Host "   NetOps Lite AI - Incident Intelligence Platform" -ForegroundColor Red
Write-Host "======================================================" -ForegroundColor DarkRed
Write-Host ""

# 1. Ensure .env exists
$EnvFile = Join-Path $RootDir ".env"
$EnvExample = Join-Path $RootDir ".env.example"
if (-not (Test-Path $EnvFile) -and (Test-Path $EnvExample)) {
    Copy-Item $EnvExample $EnvFile
    Write-Host "[INFO] Created .env from .env.example" -ForegroundColor Yellow
}

# 2. Docker Mode
if ($Docker) {
    Write-Host "[INFO] Launching full stack via Docker Compose..." -ForegroundColor Cyan
    Push-Location $RootDir
    try {
        docker compose up --build -d
        if ($Seed) {
            Write-Host "[INFO] Seeding database inside backend container..." -ForegroundColor Cyan
            docker compose exec backend python -m app.seed
        }
        Write-Host ""
        Write-Host "[READY] Web UI   : http://localhost:3000" -ForegroundColor Green
        Write-Host "[READY] API Docs : http://localhost:8000/api/docs" -ForegroundColor Green
        if (-not $NoBrowser) { Start-Process "http://localhost:3000" }
    } finally {
        Pop-Location
    }
    exit 0
}

# 3. Local Mode — Verify MongoDB on 127.0.0.1:27017
$mongoUp = Test-NetConnection -ComputerName 127.0.0.1 -Port 27017 -InformationLevel Quiet -WarningAction SilentlyContinue
if (-not $mongoUp) {
    Write-Host "[WARN] MongoDB does not appear to be listening on 127.0.0.1:27017." -ForegroundColor Yellow
    Write-Host "       Start the MongoDB service or run '.\run.ps1 -Docker' to use containerized MongoDB." -ForegroundColor Yellow
} else {
    Write-Host "[OK]   MongoDB detected on 127.0.0.1:27017" -ForegroundColor Green
}

# 4. Ensure Backend Python Virtualenv
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$VenvUvicorn = Join-Path $BackendDir ".venv\Scripts\uvicorn.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "[INFO] Creating backend Python virtual environment..." -ForegroundColor Cyan
    $SysPython = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $SysPython) {
        $Candidate = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"
        if (Test-Path $Candidate) { $SysPython = $Candidate }
    }
    if (-not $SysPython) {
        throw "Python 3.12+ not found. Please install Python 3.12 and re-run."
    }
    Push-Location $BackendDir
    & $SysPython -m venv .venv
    & $VenvPython -m pip install --upgrade pip
    & (Join-Path $BackendDir ".venv\Scripts\pip.exe") install --prefer-binary torch --index-url https://download.pytorch.org/whl/cpu
    & (Join-Path $BackendDir ".venv\Scripts\pip.exe") install --prefer-binary -r requirements.txt
    Pop-Location
}
Write-Host "[OK]   Backend Python venv ready" -ForegroundColor Green

# 5. Ensure Frontend node_modules
if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[INFO] Installing frontend npm dependencies..." -ForegroundColor Cyan
    Push-Location $FrontendDir
    npm install
    Pop-Location
}
Write-Host "[OK]   Frontend dependencies ready" -ForegroundColor Green

# 6. Optional Embedding Override / Database Seed
$EmbedPrefix = ""
if ($HashEmbeddings) {
    $env:EMBEDDING_PROVIDER = "hash_fallback"
    $EmbedPrefix = "`$env:EMBEDDING_PROVIDER='hash_fallback'; "
    Write-Host "[INFO] Using fast offline hash_fallback embeddings" -ForegroundColor Yellow
} else {
    $env:HF_HUB_DISABLE_XET = "1"
    $EmbedPrefix = "`$env:HF_HUB_DISABLE_XET='1'; "
}

if ($Seed) {
    Write-Host "[INFO] Running idempotent database & RAG seed..." -ForegroundColor Cyan
    Push-Location $BackendDir
    & $VenvPython -m app.seed
    Pop-Location
}

# 7. Launch Backend and Frontend in dedicated terminal windows
Write-Host "[INFO] Starting FastAPI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$BackendCmd = "Set-Location '$BackendDir'; $EmbedPrefix& '$VenvUvicorn' app.main:app --host 127.0.0.1 --port 8000 --reload"
$BackendProc = Start-Process powershell -ArgumentList "-NoExit", "-Command", $BackendCmd -PassThru

Write-Host "[INFO] Starting React Frontend on http://127.0.0.1:5173 ..." -ForegroundColor Cyan
$FrontendCmd = "Set-Location '$FrontendDir'; npm run dev -- --host 127.0.0.1 --port 5173"
$FrontendProc = Start-Process powershell -ArgumentList "-NoExit", "-Command", $FrontendCmd -PassThru

# 8. Wait for Backend Health Check
Write-Host "[INFO] Waiting for backend health endpoint..." -ForegroundColor DarkGray
$healthy = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 2
        if ($resp.status) {
            $healthy = $true
            Write-Host "[OK]   Backend status: $($resp.status) (MongoDB: $($resp.dependencies.mongodb), LLM: $($resp.dependencies.llm_provider))" -ForegroundColor Green
            break
        }
    } catch { }
}
if (-not $healthy) {
    Write-Host "[WARN] Backend is still starting up; check the Backend PowerShell window for logs." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "======================================================" -ForegroundColor DarkRed
Write-Host "  NetOps Lite AI is running!" -ForegroundColor Green
Write-Host "  Frontend UI : http://127.0.0.1:5173" -ForegroundColor White
Write-Host "  Backend API : http://127.0.0.1:8000/api/health" -ForegroundColor White
Write-Host "  OpenAPI Docs: http://127.0.0.1:8000/api/docs" -ForegroundColor White
Write-Host ""
Write-Host "  Seeded Demo Accounts (run '.\run.ps1 -Seed' if fresh DB):" -ForegroundColor Gray
Write-Host "    Admin   : admin@netopslite.ai          / AdminPassword123!" -ForegroundColor Gray
Write-Host "    Support : marcus.support@netopslite.ai / SupportPassword123!" -ForegroundColor Gray
Write-Host "    Employee: employee@netopslite.ai       / EmployeePassword123!" -ForegroundColor Gray
Write-Host "======================================================" -ForegroundColor DarkRed
Write-Host "  PIDs -> Backend: $($BackendProc.Id) | Frontend: $($FrontendProc.Id)" -ForegroundColor DarkGray
Write-Host ""

if (-not $NoBrowser) {
    Start-Process "http://127.0.0.1:5173"
}
