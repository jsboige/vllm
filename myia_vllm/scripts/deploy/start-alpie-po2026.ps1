<#
.SYNOPSIS
    Start the po-2026 seat model: Alpie Seed 9B Q4_K_M on llama.cpp (CUDA build b13526).

.DESCRIPTION
    Adopted 2026-12-26 on the user's answer to Q-P2026-10 (option (a)): seven-day trial,
    Mellum kept ready as the rollback. Measured 2026-12-23 (pass 6, PR #953):
    S1 33/40 against 20/40 for Mellum, 32/40 against 20/40 with four calls in flight,
    8/8 simple tool calls on both arms, 68.1 tok/s single stream against 163.9,
    context 4 x 8192 = 32768 tokens against 131072, card 7.4 GiB against 14.2 GiB.

    Rollback to Mellum (container preserved, stopped):
        docker stop po2026-mellum-awq      # already stopped during the trial
        # stop this server:  Stop-Process -Id (Get-Content <PidFile>)
        docker start po2026-mellum-awq

    Usage (loopback, no key):
        .\start-alpie-po2026.ps1
    Usage (LAN, bearer key required - same key value as mellum.env):
        .\start-alpie-po2026.ps1 -BindAddress 0.0.0.0 -ApiKeyFile C:\Production\vllm-po2026\alpie-seed\api-keys.txt

    The alias list keeps the two names the hub and the vigie already call
    (`po2026-mellum-awq`, `mellum-12b`) next to the true name (`alpie-seed-q4`), so the
    hub entry owned by po-2025 keeps routing without a change on their side. The key is
    read by llama-server from a file (--api-key-file), never from the command line:
    `ps` / Get-CimInstance print command lines.
#>
param(
    [string]$ServerDir = 'C:\Production\vllm-po2026\alpie-seed\llama-b13526-cuda',
    [string]$Gguf = 'C:\Production\vllm-po2026\alpie-seed\alpie_seed-text-q4_k_m.gguf',
    [int]$Port = 5027,
    [string]$BindAddress = '127.0.0.1',
    [string]$ApiKeyFile = '',
    [string]$Aliases = 'alpie-seed-q4,po2026-mellum-awq,mellum-12b',
    [int]$Ctx = 32768,
    [int]$Slots = 4,
    [int]$NGpuLayers = 99,
    # Thinking off by default, as in pass 6 (the bench and the service qualification
    # both sent chat_template_kwargs.enable_thinking=false). Without it the template
    # thinks first: 759 reasoning tokens and an empty content on a 200-token cap,
    # measured 2026-12-26 09:34Z. Pass '' to serve the template's own default.
    [string]$TemplateKwargs = '{"enable_thinking":false}',
    [string]$LogDir = 'C:\Production\vllm-po2026\alpie-seed\logs',
    [string]$PidFile = 'C:\Production\vllm-po2026\alpie-seed\llama-server.pid',
    [int]$ReadyTimeoutSeconds = 240
)

$ErrorActionPreference = 'Stop'
$UtcNow = { (Get-Date).ToUniversalTime().ToString('o') }

# --- preflight -------------------------------------------------------------
$exe = Join-Path $ServerDir 'llama-server.exe'
if (-not (Test-Path $exe)) { throw "llama-server.exe not found under $ServerDir" }
if (-not (Test-Path $Gguf)) { throw "GGUF not found: $Gguf" }

# SECURITY GUARD (same rule as start-mellum-po2026.ps1): an interface other than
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
    throw ("port $Port is already listening: " + ($owners -join ', ') + ". Stop it first (docker stop po2026-mellum-awq, or the previous llama-server).")
}

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$outLog = Join-Path $LogDir 'alpie-seed.out.log'
$errLog = Join-Path $LogDir 'alpie-seed.err.log'

# --- start -----------------------------------------------------------------
$serverArgs = @(
    '-m', $Gguf,
    '-ngl', "$NGpuLayers",
    '-c', "$Ctx",
    '-np', "$Slots",
    '--jinja',
    '--host', $BindAddress,
    '--port', "$Port",
    '-a', $Aliases
)
if ($ApiKeyFile) { $serverArgs += @('--api-key-file', $ApiKeyFile) }
# Through the environment, never on the command line: Start-Process strips the double
# quotes of a JSON argument (`{"enable_thinking":false}` arrives as `{enable_thinking:false}`
# and llama-server exits 1 - measured 2026-12-26 09:34Z). The child inherits the variable.
if ($TemplateKwargs) { $env:LLAMA_ARG_CHAT_TEMPLATE_KWARGS = $TemplateKwargs }

$proc = Start-Process -FilePath $exe -ArgumentList $serverArgs -WorkingDirectory $ServerDir `
    -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru
Set-Content -Path $PidFile -Value $proc.Id -Encoding ascii -NoNewline
Write-Output "started llama-server pid=$($proc.Id) at $(& $UtcNow)  host=$BindAddress port=$Port slots=$Slots ctx=$Ctx"

# --- readiness -------------------------------------------------------------
# Readiness is only trusted when THIS process is still alive and answers. The engine
# also has to report the expected number of slots in its own log.
$deadline = (Get-Date).AddSeconds($ReadyTimeoutSeconds)
$ready = $false
while ((Get-Date) -lt $deadline) {
    if ($proc.HasExited) {
        Write-Output "llama-server exited early (code $($proc.ExitCode)) - last log lines:"
        Get-Content $errLog -Tail 40 -ErrorAction SilentlyContinue
        exit 2
    }
    try {
        $h = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 3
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
    # Loopback without key: llama-server must be the listener we just started.
    $again = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -eq $proc.Id })
    if (-not $again) { Write-Output "WARN: pid $($proc.Id) is not the listener on port $Port"; exit 2 }
} else {
    # With a key on a non-loopback binding, the no-key control must be refused.
    try {
        $ctrl = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/v1/models" -TimeoutSec 5
        Write-Output "WARN no-key control returned HTTP $([int]$ctrl.StatusCode) - unexpected with a key configured"
    } catch {
        $code = $null
        if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
        Write-Output "no-key control: HTTP $code (expected 401)"
    }
}
Write-Output "READY http://$BindAddress`:$Port/v1  logs=$LogDir"
