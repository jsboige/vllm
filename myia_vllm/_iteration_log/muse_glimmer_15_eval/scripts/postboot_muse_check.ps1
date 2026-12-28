# One-shot check after a reboot of ai-01 (written for the reboot of 2026-12-28 22:58Z).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File postboot_muse_check.ps1 [-DryRun]
#
# 1. waits for Docker (started by the Windows logon, which is automatic on this host);
# 2. reads the cards: if one is lost, serves Muse on GPU 0 alone (serve_muse_single_card_wsl.sh,
#    without KV tier), because no "--gpus" container can start while a card is lost;
# 3. otherwise waits for the prod container to answer 200, starting it if it is stopped
#    ("docker start", never "compose up"), then runs the 9 gates.
#
# It starts containers only; it stops and deletes nothing, except the exited fallback container of
# the same name, which its launcher replaces. Windows PowerShell 5.1 syntax. ASCII only.
param([switch]$DryRun, [string]$OutDir = 'D:\vllm\.tmp\postboot')

$prod = 'myia_vllm-medium-muse-glimmer-15'
$here = 'D:\vllm\myia_vllm\_iteration_log\muse_glimmer_15_eval\scripts'
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$log = "$OutDir\postboot_$([DateTime]::UtcNow.ToString('yyyyMMddTHHmm')).log"

function Write-Log([string]$text) {
    $line = "[$([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'))] $text"
    [System.IO.File]::AppendAllText($log, $line + "`r`n")
    Write-Output $line
}
function Get-Health {
    [string](& curl.exe -s -o NUL -w '%{http_code}' --max-time 5 'http://127.0.0.1:5002/health')
}

Write-Log "start, DryRun=$DryRun, boot $((Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))"

# Ubuntu carries the bind mounts of the prod container: start it before anything else.
& wsl.exe -d Ubuntu --exec /bin/true
Write-Log "wsl Ubuntu exit=$LASTEXITCODE"

$deadline = [DateTime]::UtcNow.AddMinutes(20)
do {
    $server = & docker.exe info --format '{{.ServerVersion}}' 2>$null
    $up = ($LASTEXITCODE -eq 0) -and $server
    if (-not $up) { Start-Sleep -Seconds 10 }
} until ($up -or [DateTime]::UtcNow -gt $deadline)
if (-not $up) { Write-Log 'FAIL docker not ready after 20 min'; exit 2 }
Write-Log "docker ready ($server)"

$smi = (& nvidia-smi.exe --query-gpu=index,pci.bus_id,memory.used --format=csv,noheader 2>&1 | ForEach-Object { "$_" })
$smi | Where-Object { $_.Trim() } | ForEach-Object { Write-Log "nvidia-smi: $_" }
$lost = [bool]($smi -match 'is lost|Unable to determine')
$cards = @($smi | Where-Object { $_ -match '^\d+, ' }).Count
Write-Log "cards=$cards lost=$lost"

if ($lost) {
    Write-Log 'a card is still lost: Muse goes on GPU 0 alone'
    if ((Get-Health) -eq '200') { Write-Log 'port 5002 already answers 200: nothing to start'; exit 1 }
    if ($DryRun) { Write-Log 'DRY: would run serve_muse_single_card_wsl.sh with KV_GB=0'; exit 1 }
    & wsl.exe -d Ubuntu --exec env KV_GB=0 bash /mnt/d/vllm/myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/serve_muse_single_card_wsl.sh 2>&1 | ForEach-Object { Write-Log "secours: $_" }
    Write-Log "health=$(Get-Health)"
    exit 1
}
if ($cards -lt 3) { Write-Log "WARN $cards card(s) instead of 3, none reported lost: the indexes may have shifted, check which cards the prod uses" }

$deadline = [DateTime]::UtcNow.AddMinutes(20)
$starts = 0
do {
    $health = Get-Health
    if ($health -eq '200') { break }
    $state = & docker.exe inspect -f '{{.State.Status}}' $prod 2>$null
    if ($state -ne 'running' -and $state -ne 'restarting') {
        if ($DryRun) { Write-Log "DRY: would docker start $prod (state=$state)"; exit 0 }
        $starts++
        $answer = (& docker.exe start $prod 2>&1 | ForEach-Object { "$_" }) -join ' '
        Write-Log "docker start #$starts (state was $state): $answer"
    }
    Start-Sleep -Seconds 20
} until ([DateTime]::UtcNow -gt $deadline)
Write-Log "health=$health container=$(& docker.exe inspect -f '{{.State.Status}} StartedAt={{.State.StartedAt}}' $prod 2>$null)"
if ($health -ne '200') { Write-Log 'FAIL prod not healthy after 20 min'; exit 2 }
if ($DryRun) { Write-Log 'DRY: would run the 9 gates'; exit 0 }

& python.exe -I "$here\prod_gates_muse.py" --out "$OutDir\gates.json" 2>&1 | ForEach-Object { Write-Log "gates: $_" }
Write-Log "gates exit=$LASTEXITCODE"
exit $LASTEXITCODE
