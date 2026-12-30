<#
.SYNOPSIS
    Bench instance of MiniCPM5-15B-A2.5B-JuskoDynamic Q3_K_M on po-2025's versioned 91-item bench v3c (pre-registration 8).

.DESCRIPTION
    Starts a SECOND llama-server instance (loopback only, no key) with one slot of 32768
    tokens - the shape of the MiniCPM5 llama.cpp passes of 06/12 (server log B-n2:
    n_slots = 1, n_ctx_slot = 32768) - so the trial service on :5027 is left untouched.
    Server arguments of 06/12 minus the drafter, plus --min-p 0 (NOTES of 06/12; the vendor card asks for it).
    After the seeds: the 40-task service pass (service_qual.py of the Alpie evaluation) on the same instance.
    Runs mech_bench_v3c_20261203.py through bench91_wrap_v3c.py (sha256 checked) under the
    bench's own profile sense_fleet for the given seeds, writes one JSONL per seed under
    -OutDir, then stops the instance it started and nothing else.

    Proof lines on stdout: started / ready / PROBE / DONE / SUMMARY / BENCH91-DONE / stopped.
    Compatible with powershell.exe 5.1 (no 7.x syntax).
#>
param(
    [string]$ServerDir = 'C:\Production\vllm-po2026\alpie-seed\llama-b13526-cuda',
    [string]$Gguf = 'D:\Dev\vllm\.tmp\models\minicpm5-jusko-q3km-c207\JuskoDynamic-MiniCPM5-15B-A2.5B-Q3_K_M.gguf',
    [int]$Port = 5031,
    [string]$Alias = 'minicpm5-jusko-q3km',
    [int]$Ctx = 32768,
    [int]$Slots = 1,
    [int]$NGpuLayers = 99,
    [string]$ReasoningFormat = 'deepseek',
    [string]$OutDir = 'D:\Dev\vllm\.tmp\minicpm5-jusko-q3km',
    [string]$BenchDir = 'D:\Dev\vllm\myia_vllm\scripts\testing\bench',
    [string]$Wrap = 'D:\Dev\vllm\myia_vllm\_iteration_log\alpie_seed_eval_po2026\scripts\bench91_wrap_v3c.py',
    [int[]]$Seeds = @(42, 43),
    [int]$MaxTokens = 8192,
    [int]$NiahMaxTokens = 4096,
    [int]$Workers = 4,
    [double]$BudgetMinutes = 75,
    [int]$ReadyTimeoutSeconds = 240
)

$ErrorActionPreference = 'Stop'
$UtcNow = { (Get-Date).ToUniversalTime().ToString('o') }
$exe = Join-Path $ServerDir 'llama-server.exe'
if (-not (Test-Path $exe)) { throw "llama-server.exe not found under $ServerDir" }
if (-not (Test-Path $Gguf)) { throw "GGUF not found: $Gguf" }
$ggufSha = (Get-FileHash -Algorithm SHA256 $Gguf).Hash.ToLower()
if ($ggufSha -ne 'b682f7d8e8a6278d38f17e5081cf6e9e3d63764d74b0bfcf76175153557e5cc7') { throw "GGUF sha256 mismatch: $ggufSha" }
if (-not (Test-Path $Wrap)) { throw "wrapper not found: $Wrap" }
if (-not (Test-Path (Join-Path $BenchDir 'mech_bench_v3c_20261203.py'))) { throw "bench v3c not found under $BenchDir" }
$holders = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
if ($holders) { throw "port $Port is already listening - stop it first" }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$outLog = Join-Path $OutDir 'bench91-server.out.log'
$errLog = Join-Path $OutDir 'bench91-server.err.log'
$argsList = @('-m', $Gguf, '-ngl', "$NGpuLayers", '-c', "$Ctx", '-np', "$Slots", '--jinja',
              '--host', '127.0.0.1', '--port', "$Port", '-a', $Alias,
              '--reasoning-format', $ReasoningFormat, '--min-p', '0')
$proc = $null
try {
    $proc = Start-Process -FilePath $exe -ArgumentList $argsList -WorkingDirectory $ServerDir `
        -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru
    Set-Content -Path (Join-Path $OutDir 'bench91-server.pid') -Value $proc.Id -Encoding ascii -NoNewline
    Write-Output ("started bench llama-server pid={0} at {1} port={2} slots={3} ctx={4} fmt={5}" -f $proc.Id, (& $UtcNow), $Port, $Slots, $Ctx, $ReasoningFormat)
    $deadline = (Get-Date).AddSeconds($ReadyTimeoutSeconds)
    $ready = $false
    while ((Get-Date) -lt $deadline) {
        if ($proc.HasExited) {
            Write-Output ("ARCH llama-server exited early code={0}" -f $proc.ExitCode)
            Get-Content $errLog -Tail 25 -ErrorAction SilentlyContinue
            exit 2
        }
        try {
            $h = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 3
            if ([int]$h.StatusCode -eq 200) { $ready = $true; break }
        } catch { }
        Start-Sleep -Seconds 3
    }
    if (-not $ready) {
        Write-Output 'NOT READY - last 25 log lines:'
        Get-Content $errLog -Tail 25 -ErrorAction SilentlyContinue
        exit 2
    }
    Write-Output ("ready at {0}; gpu used/free/util/temp: {1}" -f (& $UtcNow), ((& nvidia-smi --query-gpu=memory.used,memory.free,utilization.gpu,temperature.gpu --format=csv,noheader,nounits) -join ' '))

    $env:BENCH_HTTP_URL = "http://127.0.0.1:$Port/v1/chat/completions"
    Remove-Item Env:BENCH_API_KEY_ENV -ErrorAction SilentlyContinue

    # Smoke: one qa item; read back whether thinking came through (reasoning_chars) and content was clean.
    $smokeFile = Join-Path $OutDir 'smoke.jsonl'
    & python -I $Wrap $BenchDir --profile sense_fleet --served-name $Alias --out $smokeFile --sections qa --seed 42 --limit 1 *> (Join-Path $OutDir 'smoke.log')
    $smoke = @(Get-Content $smokeFile -ErrorAction SilentlyContinue | Where-Object { $_ -match '"section": "qa"' })
    foreach ($line in $smoke) { Write-Output ("PROBE " + $line.Substring(0, [Math]::Min(360, $line.Length))) }

    foreach ($seed in $Seeds) {
        $os = Get-CimInstance Win32_OperatingSystem
        $commit = [math]::Round(100 * ($os.TotalVirtualMemorySize - $os.FreeVirtualMemory) / $os.TotalVirtualMemorySize, 2)
        $ramGio = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
        if ($commit -ge 96 -or $ramGio -lt 1.5) {
            Write-Output ("HOST-GUARD commit_pct={0} ram_free_gio={1} -> stop before seed {2}" -f $commit, $ramGio, $seed)
            break
        }
        $outFile = Join-Path $OutDir ("bench91-s{0}.jsonl" -f $seed)
        $logFile = Join-Path $OutDir ("bench91-s{0}.log" -f $seed)
        $sw = [Diagnostics.Stopwatch]::StartNew()
        & python -I $Wrap $BenchDir --profile sense_fleet --served-name $Alias --out $outFile `
            --sections code,tools,fr,qa,niah --seed $seed --max-tokens $MaxTokens `
            --niah-max-tokens $NiahMaxTokens --workers $Workers --budget-minutes $BudgetMinutes *> $logFile
        $rc = $LASTEXITCODE
        Write-Output ("DONE seed={0} rc={1} wall_s={2}" -f $seed, $rc, [math]::Round($sw.Elapsed.TotalSeconds, 1))
        $summ = @(Get-Content $outFile -ErrorAction SilentlyContinue | Where-Object { $_ -match '"summary"' })
        foreach ($line in $summ) { Write-Output ("SUMMARY " + $line.Substring(0, [Math]::Min(400, $line.Length))) }
    }
    $svc = 'D:\Dev\vllm\myia_vllm\_iteration_log\alpie_seed_eval_po2026\scripts\service_qual.py'
    if ((Test-Path $svc) -and ($commit -lt 96) -and ($ramGio -ge 1.5)) {
        $sw2 = [Diagnostics.Stopwatch]::StartNew()
        Write-Output ("SERVICE url=http://127.0.0.1:{0} model={1} (service_qual.py appends /v1/chat/completions)" -f $Port, $Alias)
        & python -I $svc $Alias "http://127.0.0.1:$Port" $Alias --workers 4 *> (Join-Path $OutDir 'service_qual.log')
        Write-Output ("SERVICE rc={0} wall_s={1}" -f $LASTEXITCODE, [math]::Round($sw2.Elapsed.TotalSeconds, 1))
    } else {
        Write-Output ('SERVICE skipped (script absent or host guard read commit_pct={0} ram_free_gio={1})' -f $commit, $ramGio)
    }
    Write-Output ("BENCH91-DONE at {0}" -f (& $UtcNow))
}
finally {
    if ($proc -and -not $proc.HasExited) {
        Stop-Process -Id $proc.Id -Force
        try { $proc.WaitForExit(20000) | Out-Null } catch { }
        Write-Output ("stopped bench llama-server pid={0} at {1}; gpu used/free: {2}" -f $proc.Id, (& $UtcNow), ((& nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader,nounits) -join ' '))
    }
}
