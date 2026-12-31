<#
.SYNOPSIS
    Start the po-2026 seat second model: MiniCPM5-15B-A2.5B-JuskoDynamic Q3_K_M on llama.cpp (CUDA build b13526).

.DESCRIPTION
    Serves MiniCPM5 beside the Alpie Seed trial service (:5027, left untouched) so the hub can
    call it: promise of 30/12 21:26Z to po-2025:vllm (Plan Marshall, jsboige/vllm#1086: their H2/H8
    of 03/01 need MiniCPM5 callable by the hub before 02/01).

    Weights: `jackjusko/MiniCPM5-15B-A2.5B-JuskoDynamic-GGUF`, revision 0ad2eec8, file
    JuskoDynamic-MiniCPM5-15B-A2.5B-Q3_K_M.gguf, 6 299 670 560 bytes, sha256 b682f7d8...5cc7
    (pre-registration 8, played 29/12 on the 91-item bench with the same binary and arguments).
    Server arguments of that pass: `-ngl 99 --jinja --reasoning-format deepseek --min-p 0`,
    thinking ON (the model's template default; the Alpie trial on :5027 serves thinking OFF).
    No `--chat-template-kwargs` here: the bench profile `sense_fleet` ran thinking on.

    Usage (loopback, no key):
        .\start-minicpm5-po2026.ps1
    Usage (LAN, bearer key required - same key file as :5027, so the hub entry can reuse its key):
        .\start-minicpm5-po2026.ps1 -BindAddress 0.0.0.0 -ApiKeyFile C:\Production\vllm-po2026\alpie-seed\api-keys.txt

    Stop: Stop-Process -Id (Get-Content C:\Production\vllm-po2026\minicpm5-jusko\llama-server.pid)
    The weights stay under the repo scratch (D:\Dev\vllm\.tmp\models\minicpm5-jusko-q3km-c207):
    do not delete that directory while this server holds the file; it is re-downloadable (public,
    revision pinned) if a cleanup removes it once the server is stopped.
    The key is read by llama-server from a file (--api-key-file), never from the command line:
    `ps` / Get-CimInstance print command lines.
#>
param(
    [string]$ServerDir = 'C:\Production\vllm-po2026\alpie-seed\llama-b13526-cuda',
    [string]$Gguf = 'D:\Dev\vllm\.tmp\models\minicpm5-jusko-q3km-c207\JuskoDynamic-MiniCPM5-15B-A2.5B-Q3_K_M.gguf',
    [string]$Sha256 = 'b682f7d8e8a6278d38f17e5081cf6e9e3d63764d74b0bfcf76175153557e5cc7',
    [int]$Port = 5028,
    [string]$BindAddress = '127.0.0.1',
    [string]$ApiKeyFile = '',
    [string]$Aliases = 'minicpm5-jusko-q3km',
    [int]$Ctx = 32768,
    [int]$Slots = 2,
    [int]$NGpuLayers = 99,
    [string]$ReasoningFormat = 'deepseek',
    [string]$LogDir = 'C:\Production\vllm-po2026\minicpm5-jusko\logs',
    [string]$PidFile = 'C:\Production\vllm-po2026\minicpm5-jusko\llama-server.pid',
    [int]$ReadyTimeoutSeconds = 240
)

$ErrorActionPreference = 'Stop'
$UtcNow = { (Get-Date).ToUniversalTime().ToString('o') }

# --- preflight -------------------------------------------------------------
$exe = Join-Path $ServerDir 'llama-server.exe'
if (-not (Test-Path $exe)) { throw "llama-server.exe not found under $ServerDir" }
if (-not (Test-Path $Gguf)) { throw "GGUF not found: $Gguf" }
$ggufSha = (Get-FileHash -Algorithm SHA256 $Gguf).Hash.ToLower()
if ($ggufSha -ne $Sha256.ToLower()) { throw "GGUF sha256 mismatch: $ggufSha" }

# SECURITY GUARD (same rule as start-alpie-po2026.ps1): an interface other than
# loopback is only allowed with an API key. Never expose an unauthenticated model.
if ($BindAddress -ne '127.0.0.1') {
    if (-not $ApiKeyFile) { throw "BindAddress '$BindAddress' requires -ApiKeyFile - never expose an unauthenticated model." }
    if (-not (Test-Path $ApiKeyFile)) { throw "ApiKeyFile not found: $ApiKeyFile" }
    $keys = @(Get-Content $ApiKeyFile | Where-Object { $_.Trim() -and -not $_.Trim().StartsWith('#') })
    if ($keys.Count -lt 1) { throw "ApiKeyFile $ApiKeyFile carries no key line - never expose an unauthenticated model." }
} elseif ($ApiKeyFile -and -not (Test-Path $ApiKeyFile)) {
    throw "ApiKeyFile not found: $ApiKeyFile"
}

# A previous instance holding the port would make the new one fail to bind, and a naive
# readiness poll would then read THAT listener's /health and report success.
$holders = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
if ($holders) {
    $owners = @($holders | ForEach-Object {
            $p = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
            "{0} (pid {1})" -f $(if ($p) { $p.ProcessName } else { '?' }), $_.OwningProcess
        } | Sort-Object -Unique)
    throw ("port $Port is already listening: " + ($owners -join ', ') + ". Stop it first (previous llama-server of this service).")
}

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$outLog = Join-Path $LogDir 'minicpm5-jusko.out.log'
$errLog = Join-Path $LogDir 'minicpm5-jusko.err.log'

# --- start -----------------------------------------------------------------
$serverArgs = @(
    '-m', $Gguf,
    '-ngl', "$NGpuLayers",
    '-c', "$Ctx",
    '-np', "$Slots",
    '--jinja',
    '--reasoning-format', $ReasoningFormat,
    '--min-p', '0',
    '--host', $BindAddress,
    '--port', "$Port",
    '-a', $Aliases
)
if ($ApiKeyFile) { $serverArgs += @('--api-key-file', $ApiKeyFile) }

$proc = Start-Process -FilePath $exe -ArgumentList $serverArgs -WorkingDirectory $ServerDir `
    -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru
Set-Content -Path $PidFile -Value $proc.Id -Encoding ascii -NoNewline
Write-Output "started llama-server pid=$($proc.Id) at $(& $UtcNow)  host=$BindAddress port=$Port slots=$Slots ctx=$Ctx"

# --- readiness -------------------------------------------------------------
# Readiness is only trusted when THIS process is still alive and answers.
$deadline = (Get-Date).AddSeconds($ReadyTimeoutSeconds)
$ready = $false
while ((Get-Date) -lt $deadline) {
    if ($proc.HasExited) {
        Write-Output "llama-server exited early (code $($proc.ExitCode)) - last log lines:"
        Get-Content $errLog -Tail 40 -ErrorAction SilentlyContinue
        exit 2
    }
    try {
        # -UseBasicParsing: under powershell.exe 5.1 without it, Invoke-WebRequest throws
        # "La référence d'objet n'est pas définie..." (IE engine) and the loop never sees 200
        # - measured 2026-12-31 00:10-00:14Z on this script (server was up at +5.7 s).
        $h = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 3 -UseBasicParsing
        if ([int]$h.StatusCode -eq 200) { $ready = $true; break }
    } catch { }
    Start-Sleep -Seconds 3
}

if (-not $ready) {
    Write-Output 'NOT READY - last 40 log lines:'
    Get-Content $errLog -Tail 40 -ErrorAction SilentlyContinue
    exit 2
}

# --- prove which server answered, and with which names ---------------------
$headers = @{}
if ($ApiKeyFile) {
    $k = @(Get-Content $ApiKeyFile | Where-Object { $_.Trim() -and -not $_.Trim().StartsWith('#') })[0].Trim()
    $headers['Authorization'] = "Bearer $k"
}
$ids = @()
try {
    $m = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/v1/models" -Headers $headers -TimeoutSec 10
    $ids = @($m.data | ForEach-Object { $_.id })
} catch {
    Write-Output "WARN /v1/models failed: $($_.Exception.Message)"
}
Write-Output ("ready=$ready at $(& $UtcNow)  pid=$($proc.Id)  models=" + ($ids -join ','))

if (-not $ApiKeyFile) {
    $again = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -eq $proc.Id })
    if (-not $again) { Write-Output "WARN: pid $($proc.Id) is not the listener on port $Port"; exit 2 }
} else {
    try {
        $ctrl = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/v1/models" -TimeoutSec 5 -UseBasicParsing
        Write-Output "WARN no-key control returned HTTP $([int]$ctrl.StatusCode) - unexpected with a key configured"
    } catch {
        $code = $null
        if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
        Write-Output "no-key control: HTTP $code (expected 401)"
    }
}

# One tiny generation, to prove the server answers a chat completion (the hub's real call).
try {
    $body = '{"model":"' + $Aliases.Split(',')[0] + '","messages":[{"role":"user","content":"Reply with the single word OK."}],"max_tokens":16}'
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/v1/chat/completions" -Method Post -Headers $headers -ContentType 'application/json' -Body $body -TimeoutSec 120
    $ch = $r.choices[0]
    Write-Output ("probe: finish=" + $ch.finish_reason + " content_len=" + ([string]$ch.message.content).Length + " completion_tokens=" + $r.usage.completion_tokens)
} catch {
    Write-Output "WARN chat probe failed: $($_.Exception.Message)"
}
Write-Output "READY http://$BindAddress`:$Port/v1  logs=$LogDir"
