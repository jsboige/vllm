# Failover guard of Muse on GPUs 0 and 1 (written 30 Dec 2026, at the user's request).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File muse_failover_guard.ps1 [-DryRun] [-Arm] [-Disarm] [-Force] [-SelfTest [-Post]] [-Simulate <signal>[:dry]] [-Status]
#
# One pass per run. The scheduled task vllm-muse15-failover runs it every minute and at logon through
# muse_failover_guard.vbs (no window). Files, in D:\vllm\.tmp\muse15-guard\ :
#   ARMED          the guard watches prod on GPUs 0 and 1 (written by -Arm; removed by a failover or -Disarm)
#   GPU1_LOST      the last failover, with its time and cause: Muse is on GPUs 0 and 2 and the guard keeps it there
#   state.json     what the passes remember ; guard.log, one line per change and every 15 min
#   last_pass.txt  the last verdict, to read at a glance ; selftest_*.txt
# Request files (the next pass takes and deletes them): SIMULATE (<signal> or <signal>:dry), SELFTEST (empty, or "post").
#
# Armed, a pass fails over to the pair on GPUs 0 and 2 (serve_muse_pair_wsl.sh, cards by UUID) when:
#   lost      GPU 1's UUID is absent from nvidia-smi, or nvidia-smi reports a lost card (28 and 29 Dec);
#             nvidia-smi answering nothing counts from the second pass
#   fatal     a WHEA event that is not a corrected error names the port of GPU 1 or the card
#   errors    3 corrected PCIe errors or more on the port of GPU 1 in 60 min (28 Dec: 3 in 5 min, 74 min before the
#             first loss; the second loss had none before it; 3-27 Dec had none); 1 or 2: one WARN an hour
#   restarts  the prod container started 3 times or more in 30 min (a restart of Docker itself does not count)
#   dead      :5002 has not answered 200 for 12 min
#   While the fallback card (GPU 2) has 2048 MiB or more in use (a job of the CoursIA lane), fatal, errors,
#   restarts and dead are NOT acted on: the pair could not land, and stopping prod would only add an outage.
#   Only lost goes through: prod does not survive the loss of GPU 1, and a later pass relaunches the pair once
#   the card is free.
# The failover stops the watchdog and telemetry containers, then the prod container; starts the pair by
# serve_muse_pair_wsl.sh through Ubuntu (the engine of Docker Desktop reached from WSL, with the cards passed by
# /dev/dxg: the NVIDIA hook, which fails while a card is lost, is not in the way); writes GPU1_LOST, removes ARMED
# and posts [ERROR][MUSE-FAILOVER] on `global` and on the workspace `vllm`. A reboot of the host is never decided here.
#
# Not armed, with GPU1_LOST (pair mode): a pass relaunches the pair when :5002 is mute, the pair container does not
# run and 3 min have passed (at logon after a reboot, or after a fall of the pair); after 15 min mute with the
# container up. Not armed without GPU1_LOST: nothing (a model switch, a rollback: the guard stays out of the way).
#
# Back on GPUs 0 and 1: muse_back_on_01.sh --apply, then this script -Arm. It refuses unless GPU 1 is on the bus,
# the prod container runs, the pair does not and :5002 answers 200 (-Force to pass).
# Exit: 0 nothing to do, or done ; 1 a signal under a threshold ; 2 failover tried and :5002 still mute, or refused ;
#       3 another pass is running ; 4 the pass itself failed. Windows PowerShell 5.1 syntax. ASCII only.
param(
    [switch]$DryRun,
    [switch]$Arm,
    [switch]$Disarm,
    [switch]$Force,
    [switch]$SelfTest,
    [switch]$Post,
    [string]$Simulate = '',
    [switch]$Status
)

$ErrorActionPreference = 'Continue'
$here = 'D:\vllm\myia_vllm\_iteration_log\muse_glimmer_15_eval\scripts'
$root = 'D:\vllm\.tmp\muse15-guard'
$wslScripts = '/mnt/d/vllm/myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts'
$gpu1 = 'GPU-c6b0177a-aa40-b1af-11fe-67084c48189c'
$gpu2 = 'GPU-b2d7d542-280b-79f8-2d92-56e57409784d'   # the fallback card (CoursIA's)
$gpu2BusyMiB = 2048                                 # from this much in use, the pair could not land on it
$prod = 'myia_vllm-medium-muse-glimmer-15'
$side = @('myia_vllm-watchdog-muse-glimmer-15', 'myia_vllm-wedge-telemetry-muse15')
$ours = @($prod) + $side
$pair = 'myia-vllm-muse15-secours'
$wsl = 'C:\Windows\System32\wsl.exe'
$docker = 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
$curl = 'C:\Windows\System32\curl.exe'
$smiExe = 'C:\Windows\System32\nvidia-smi.exe'
$py = 'C:\Python314\python.exe'
$node = 'C:\Program Files\nodejs\node.exe'
$cli = 'D:\roo-extensions\mcps\internal\servers\roo-state-manager\scripts\rsm-dashboard-append.mjs'
$machine = $env:COMPUTERNAME.ToLowerInvariant()
$utf8 = New-Object System.Text.UTF8Encoding($false)
$inv = [Globalization.CultureInfo]::InvariantCulture
$logPath = "$root\guard.log"
$statePath = "$root\state.json"
$armedPath = "$root\ARMED"
$lostPath = "$root\GPU1_LOST"
$lockPath = "$root\guard.lock"
$rxPort = '0x0+:(?:0x)?0*1:(?:0x)?0*1(?![0-9a-f])'   # root port 00:01.1, French or English form
$rxDev = '0x0+:(?:0x)?0*2:(?:0x)?0+(?![0-9a-f])'      # the card itself, 02:00.0 (Windows writes it 0x0:0x2:0x0)
$armExit = 0
$lockHeld = $false

New-Item -ItemType Directory -Force -Path $root | Out-Null

function Stamp { [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ') }
function ToDate([string]$s) {
    if (-not $s) { return $null }
    try { return [DateTime]::Parse($s, $inv, [Globalization.DateTimeStyles]::RoundtripKind) } catch { return $null }
}
function OneLine([string]$s, [int]$max) {
    $s = (($s -replace "`r", '') -replace "`n", ' / ').Trim()
    if ($s.Length -gt $max) { $s = $s.Substring($s.Length - $max) }
    return $s
}
function Write-Log([string]$text) {
    $line = "[$(Stamp)] $text"
    try {
        if ((Test-Path $logPath) -and ((Get-Item $logPath).Length -gt 2MB)) {
            Move-Item -Force $logPath ("$root\guard." + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmss') + '.log') -ErrorAction SilentlyContinue
        }
        [System.IO.File]::AppendAllText($logPath, $line + "`r`n", $utf8)
    } catch { }
    Write-Host $line
}

# Runs a program with a timeout: returns Code (-9 = killed at the timeout, -1 = not started), Out, Err, Secs.
function Run([string]$exe, [string]$argLine, [int]$timeoutSec) {
    $o = [pscustomobject]@{ Code = -1; Out = ''; Err = ''; Secs = -1 }
    $p = New-Object System.Diagnostics.Process
    $p.StartInfo.FileName = $exe
    $p.StartInfo.Arguments = $argLine
    $p.StartInfo.UseShellExecute = $false
    $p.StartInfo.RedirectStandardOutput = $true
    $p.StartInfo.RedirectStandardError = $true
    $p.StartInfo.CreateNoWindow = $true
    $sw = [Diagnostics.Stopwatch]::StartNew()
    try { [void]$p.Start() } catch { $o.Err = $_.Exception.Message; return $o }
    $ot = $p.StandardOutput.ReadToEndAsync()
    $et = $p.StandardError.ReadToEndAsync()
    $killed = -not $p.WaitForExit($timeoutSec * 1000)
    if ($killed) { try { $p.Kill() } catch { }; [void]$p.WaitForExit(5000) }
    try { $o.Out = $ot.Result; $o.Err = $et.Result } catch { }
    $o.Code = $p.ExitCode
    if ($killed) { $o.Code = -9 }
    $o.Secs = [int]$sw.Elapsed.TotalSeconds
    $p.Dispose()
    return $o
}

function Get-Health {
    $r = Run $curl '-s -o NUL -w %{http_code} --max-time 5 http://127.0.0.1:5002/health' 15
    $c = ("$($r.Out)").Trim()
    if ($c -notmatch '^\d{3}$') { $c = '000' }
    return $c
}
function Get-Smi {
    $r = Run $smiExe '--query-gpu=uuid --format=csv,noheader' 45
    $lines = @()
    foreach ($l in ($r.Out -split "`n")) { $l = $l.Trim(); if ($l) { $lines += $l } }
    return [pscustomobject]@{ Code = $r.Code; Lines = $lines; Text = (($r.Out + ' ' + $r.Err).Trim()) }
}
function Get-Gpu2Used {
    # MiB in use on the fallback card, by UUID ; -1 when the card cannot be read (absent, driver mute)
    $r = Run $smiExe ('--query-gpu=memory.used --format=csv,noheader,nounits --id=' + $gpu2) 45
    $t = ("$($r.Out)").Trim()
    if (($r.Code -ne 0) -or ($t -notmatch '^\d+$')) { return -1 }
    return [int]$t
}
function Get-Running {
    # running containers of Docker Desktop, "name|ports"
    $r = Run $docker 'ps --format "{{.Names}}|{{.Ports}}"' 40
    $rows = @()
    foreach ($l in ($r.Out -split "`n")) { $l = $l.Trim(); if ($l) { $rows += $l } }
    return [pscustomobject]@{ Code = $r.Code; Rows = $rows }
}
function Get-Inspect([string]$name) {
    $r = Run $docker ('inspect -f "{{.State.Status}}|{{.State.StartedAt}}|{{.RestartCount}}" ' + $name) 40
    $p = @("$($r.Out)".Trim() -split '\|')
    if (($r.Code -ne 0) -or ($p.Count -lt 2)) { return [pscustomobject]@{ Exists = $false; State = 'absent'; StartedAt = ''; Restarts = '' } }
    return [pscustomobject]@{ Exists = $true; State = $p[0]; StartedAt = $p[1]; Restarts = $p[2] }
}
function Get-Whea([DateTime]$sinceUtc) {
    # WHEA-Logger events since a time that name the root port of GPU 1 or the card
    $list = @()
    $failed = $false
    try {
        $ev = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-WHEA-Logger'; StartTime = $sinceUtc.ToLocalTime() } -ErrorAction Stop)
        foreach ($e in $ev) {
            $m = [string]$e.Message
            if (-not $m) { $m = $e.ToXml() }
            if (($m -match $rxPort) -or ($m -match $rxDev)) { $list += [pscustomobject]@{ Time = $e.TimeCreated.ToUniversalTime().ToString('HH:mm:ss'); Id = $e.Id } }
        }
    }
    catch {
        if ("$($_.FullyQualifiedErrorId)" -notmatch 'NoMatchingEventsFound') { $failed = $true }
    }
    return [pscustomobject]@{ Events = $list; Failed = $failed }
}
function Get-NamesUbuntu {
    # names of the running containers seen from Ubuntu (the engine of Docker Desktop through WSL integration)
    $r = Run $wsl '-d Ubuntu --exec docker ps --format "{{.Names}}"' 150
    $names = @()
    foreach ($l in ($r.Out -split "`n")) { $l = $l.Trim(); if ($l) { $names += $l } }
    return [pscustomobject]@{ Code = $r.Code; Names = $names }
}

# Posts on `global` or `workspace:<name>` (stable id, a re-post with the same id changes nothing). $true when the store answers ok.
function Post([string]$board, [string]$id, [string]$text) {
    if (-not (Test-Path $node) -or -not (Test-Path $cli)) { return $false }
    $file = 'msg_' + ($id -replace '[^A-Za-z0-9._-]', '_') + '.txt'
    $full = "$root\$file"
    try { [System.IO.File]::WriteAllText($full, $text, $utf8) } catch { return $false }
    # the full path: under the scheduled task the child's working directory is C:\Windows\system32
    # (measured 30 Dec 15:33Z: Push-Location did not carry over to node). The script checks the basename only.
    $r = Run $node ('"' + $cli + '" --machine ' + $machine + ' --dashboard ' + $board + ' --message-id ' + $id + ' --author-workspace vllm --content-file "' + $full + '"') 150
    Remove-Item -Force $full -ErrorAction SilentlyContinue
    $ok = (($r.Code -eq 0) -and ("$($r.Out)" -match '"ok"\s*:\s*true'))
    if (-not $ok) { Write-Log ("post " + $board + " failed, exit " + $r.Code + ": " + (OneLine ("$($r.Out) $($r.Err)") 300)) }
    return $ok
}
function Post-Alert([string]$id, [string]$text) {
    $a = Post 'global' $id $text
    Start-Sleep -Seconds 1
    $b = Post 'workspace:vllm' $id $text
    if (-not ($a -and $b)) {
        try { [System.IO.File]::WriteAllText("$root\ALERT_PENDING", ($id + "`n" + $text), $utf8) } catch { }
    }
    return ($a -and $b)
}

function Enter-Lock {
    for ($i = 0; $i -lt 2; $i++) {
        try {
            $fs = [System.IO.File]::Open($lockPath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::Read)
            $b = $utf8.GetBytes([string]$PID)
            $fs.Write($b, 0, $b.Length)
            $fs.Close()
            return $true
        }
        catch {
            $old = 0
            try { $old = [int]("$((Get-Content -Raw $lockPath))".Trim()) } catch { $old = 0 }
            $age = 999.0
            try { $age = ((Get-Date).ToUniversalTime() - (Get-Item $lockPath).LastWriteTimeUtc).TotalMinutes } catch { }
            $alive = $false
            if ($old -gt 0) { $alive = [bool](Get-Process -Id $old -ErrorAction SilentlyContinue) }
            if (($age -gt 45) -or (-not $alive)) {
                Remove-Item -Force $lockPath -ErrorAction SilentlyContinue
                Write-Log "stale lock removed (pid $old, age $([int]$age) min)"
                continue
            }
            return $false
        }
    }
    return $false
}

function Read-State {
    $s = [pscustomobject][ordered]@{
        last_pass = ''; mute_since = ''; blind = 0; started_at = ''; wd_started_at = ''; starts = @()
        warn_errors = ''; warn_other = ''; last_rescue = ''; last_heartbeat = ''; sig = ''
    }
    if (Test-Path $statePath) {
        try {
            $j = Get-Content -Raw -Encoding UTF8 $statePath | ConvertFrom-Json
            foreach ($k in @('last_pass', 'mute_since', 'started_at', 'wd_started_at', 'warn_errors', 'warn_other', 'last_rescue', 'last_heartbeat', 'sig')) {
                $v = $j.PSObject.Properties[$k]
                if ($null -ne $v) { $s.$k = [string]$v.Value }
            }
            $v = $j.PSObject.Properties['blind']
            if ($null -ne $v) { $s.blind = [int]$v.Value }
            $v = $j.PSObject.Properties['starts']
            if ($null -ne $v) { $s.starts = @($v.Value | ForEach-Object { "$_" } | Where-Object { $_ }) }
        }
        catch { }
    }
    return $s
}
function Write-State($s) {
    try { [System.IO.File]::WriteAllText($statePath, ($s | ConvertTo-Json -Compress), $utf8) } catch { }
}

# The pair on GPUs 0 and 2: the four lines of postboot_muse_check.ps1 -Pair, without its wait for docker.exe.
function Start-Pair([string]$tag) {
    foreach ($try in 1..2) {
        $r = Run $wsl ('-d Ubuntu --exec bash "' + $wslScripts + '/serve_muse_pair_wsl.sh" --stop') 120
        Write-Log "$tag pair stop, try $try : exit $($r.Code), $(OneLine "$($r.Out) $($r.Err)" 200)"
        Start-Sleep -Seconds 20
        Write-Log "$tag pair launch, try $try (the model loads: about 2 min)"
        $r = Run $wsl ('-d Ubuntu --exec env MUSE_GQA_ATTN=1 bash "' + $wslScripts + '/serve_muse_pair_wsl.sh"') 2100
        Write-Log "$tag pair launch, try $try : exit $($r.Code) in $($r.Secs) s, $(OneLine "$($r.Out) $($r.Err)" 300)"
        $h = Get-Health
        Write-Log "$tag health after try $try : $h"
        if ($h -eq '200') { return $true }
    }
    return $false
}

function Invoke-Failover([string]$reason, [string]$tag) {
    $t0 = [DateTime]::UtcNow
    Write-Log "$tag FAILOVER: $reason"
    # the watchdog first: it must not restart prod during the switch
    $r = Run $docker ('stop -t 15 ' + ($side -join ' ')) 90
    Write-Log "$tag stop sidecars : exit $($r.Code) in $($r.Secs) s"
    $r = Run $docker ('stop -t 15 ' + $prod) 90
    Write-Log "$tag stop prod : exit $($r.Code) in $($r.Secs) s"
    $held = $false
    foreach ($c in ($prod + $side)) {
        $i = Get-Inspect $c
        if ($i.State -eq 'running') {
            $r2 = Run $docker ('kill ' + $c) 40
            Write-Log "$tag $c was still running : kill exit $($r2.Code)"
            $i = Get-Inspect $c
        }
        if ($i.State -eq 'running') { $held = $true }
    }
    if ($held) { Write-Log "$tag WARN a prod container still runs: port 5002 may not be free for the pair" }
    Remove-Item -Force $armedPath -ErrorAction SilentlyContinue
    try { [System.IO.File]::WriteAllText($lostPath, "$(Stamp) [$tag] $reason", $utf8) } catch { }
    $up = Start-Pair $tag
    $h = Get-Health
    $mins = [int]([DateTime]::UtcNow - $t0).TotalMinutes
    # the alert goes out before the gates: they take about 4 min, the news is that :5002 is back
    $id = 'vllm-muse15-failover-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmss')
    if ($tag -eq 'DRILL') {
        $head = "[INFO][MUSE-FAILOVER] ${machine}:vllm : EXERCICE du garde de bascule de Muse (aucune panne). Signal joue : $reason."
    }
    else {
        $head = "[ERROR][MUSE-FAILOVER] ${machine}:vllm : Muse est passee sur les GPUs 0 et 2 (conteneur de secours). Cause : $reason."
    }
    $text = $head + "`r`n" +
        "- Bascule faite par le garde a $($t0.ToString('HH:mm'))Z, en $mins min ; :5002 repond $h.`r`n" +
        "- GPU 1 est laissee hors service : ne rien lancer dessus. Un redemarrage de l'hote l'a fait revenir deux fois (28 et 29/12) ; il se decide avec CoursIA, jamais par le garde.`r`n" +
        "- La carte 2 (pretee par CoursIA) est occupee par Muse jusqu'au retour sur les GPUs 0 et 1.`r`n" +
        "- Retour (5 min de coupure, apres annonce) : muse_back_on_01.sh --apply, puis muse_failover_guard.ps1 -Arm.`r`n" +
        "- Journal : D:\vllm\.tmp\muse15-guard\guard.log"
    $posted = Post-Alert $id $text
    Write-Log "$tag alert posted $posted at $($mins) min, health $h"
    $gates = 'not run'
    if ($up) {
        $g = Run $py ('-I "' + $here + '\prod_gates_muse.py" --container ' + $pair + ' --out "' + $root + '\gates_failover.json"') 600
        $gates = "exit $($g.Code) (metrics, log, sidecars and shm fail by design on the pair)"
        Write-Log "$tag gates $gates"
    }
    Write-Log "$tag done in $mins min : health $h, gates $gates"
    if ($up) { return 0 }
    return 2
}

function Invoke-SelfTest([bool]$doPost) {
    $stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmss')
    $lines = @("selftest $stamp" + "Z (UTC), user $env:USERNAME, computer $env:COMPUTERNAME, pid $PID, session $([System.Diagnostics.Process]::GetCurrentProcess().SessionId), PowerShell $($PSVersionTable.PSVersion)")
    $ok = $true
    $r = Run $smiExe '-L' 45
    $lines += "nvidia-smi -L : exit $($r.Code) in $($r.Secs) s"
    foreach ($l in ($r.Out -split "`n")) { $l = $l.Trim(); if ($l) { $lines += "  $l" } }
    if (($r.Code -ne 0) -or ("$($r.Out)" -notmatch [regex]::Escape($gpu1))) { $ok = $false; $lines += '  GPU 1 NOT SEEN' }
    $g2 = Get-Gpu2Used
    $lines += "GPU 2 memory used (the fallback card) : $g2 MiB (a failover waits while it has $gpu2BusyMiB MiB or more)"
    $h = Get-Health
    $lines += "health : $h"
    if ($h -ne '200') { $ok = $false }
    $run = Get-Running
    $lines += "docker ps : exit $($run.Code), $(@($run.Rows).Count) running containers (Docker Desktop's engine, the same from WSL)"
    foreach ($l in $run.Rows) { if ($l -match 'muse|vllm|myia_vllm') { $lines += "  $l" } }
    if ($run.Code -ne 0) { $ok = $false }
    $i = Get-Inspect $prod
    $lines += "inspect $prod : exists $($i.Exists), state $($i.State)"
    $r = Run $wsl '-d Ubuntu --exec /bin/true' 180
    $lines += "wsl Ubuntu : exit $($r.Code) in $($r.Secs) s"
    if ($r.Code -ne 0) { $ok = $false }
    $ub = Get-NamesUbuntu
    $lines += "docker ps from Ubuntu : exit $($ub.Code), $(@($ub.Names).Count) running containers"
    foreach ($n in $ub.Names) { if ($n -match 'muse|vllm|myia_vllm') { $lines += "  $n" } }
    if ($ub.Code -ne 0) { $ok = $false }
    $r = Run $wsl '-d Ubuntu --exec docker images --format "{{.Repository}}:{{.Tag}}"' 150
    $lines += "docker images, Ubuntu : exit $($r.Code)"
    foreach ($l in ($r.Out -split "`n")) { $l = $l.Trim(); if ($l -match 'muse') { $lines += "  $l" } }
    $w = Get-Whea ([DateTime]::UtcNow.AddDays(-1))
    $lines += "WHEA events of the last 24 h naming the port of GPU 1 : $(@($w.Events).Count), query failed $($w.Failed)"
    $r = Run $node ('"' + $cli + '" --help') 60
    $lines += "dashboard cli : exit $($r.Code) in $($r.Secs) s"
    if ($r.Code -ne 0) { $ok = $false }
    if ($doPost) {
        $text = "[INFO][MUSE-FAILOVER] ${machine}:vllm : essai du canal d'alerte du garde de bascule de Muse (aucune panne, rien a faire). Un [ERROR][MUSE-FAILOVER] sur ce tableau et sur le tableau vllm dira que Muse est passee sur les GPUs 0 et 2."
        $a = Post 'workspace:vllm' "vllm-muse15-failover-selftest-$stamp" $text
        Start-Sleep -Seconds 1
        $b = Post 'global' "vllm-muse15-failover-selftest-$stamp" $text
        $lines += "post workspace:vllm : $a ; post global : $b"
        if (-not ($a -and $b)) { $ok = $false }
    }
    try { [System.IO.File]::WriteAllLines("$root\selftest_$stamp.txt", [string[]]$lines, $utf8) } catch { $ok = $false }
    foreach ($l in $lines) { Write-Host $l }
    if ($ok) { exit 0 }
    exit 1
}

if ($SelfTest) { Invoke-SelfTest ([bool]$Post) }

if ($Status) {
    Write-Host ("armed : " + (Test-Path $armedPath) + " ; GPU1_LOST : " + (Test-Path $lostPath) + " ; lock : " + (Test-Path $lockPath))
    foreach ($f in @($armedPath, $lostPath, "$root\ALERT_PENDING", $statePath)) { if (Test-Path $f) { Write-Host ("--- " + $f); Get-Content $f | ForEach-Object { Write-Host $_ } } }
    if (Test-Path "$root\last_pass.txt") { Write-Host '--- last_pass.txt'; Get-Content "$root\last_pass.txt" | ForEach-Object { Write-Host $_ } }
    if (Test-Path $logPath) { Write-Host '--- guard.log (last 25 lines)'; Get-Content $logPath -Tail 25 | ForEach-Object { Write-Host $_ } }
    exit 0
}
if ($Disarm) {
    if (Test-Path $armedPath) { Remove-Item -Force $armedPath -ErrorAction SilentlyContinue; Write-Log 'DISARMED by hand' } else { Write-Log 'DISARM: was not armed' }
    exit 0
}

if ($Arm) {
    if (-not (Enter-Lock)) { Write-Host 'another pass is running: -Arm refused'; exit 3 }
    $lockHeld = $true
    try {
        $why = @()
        $s = Get-Smi
        if ($s.Code -ne 0) { $why += "nvidia-smi does not answer (exit $($s.Code))" }
        elseif (@($s.Lines | Where-Object { $_ -match [regex]::Escape($gpu1) }).Count -eq 0) { $why += 'GPU 1 is not on the bus' }
        $i = Get-Inspect $prod
        if (-not $i.Exists) { $why += "the prod container $prod does not exist" }
        elseif ($i.State -ne 'running') { $why += "the prod container is $($i.State)" }
        $run = Get-Running
        if (@($run.Rows | Where-Object { ($_ -split '\|')[0] -eq $pair }).Count -gt 0) { $why += 'the fallback pair is running' }
        $h = Get-Health
        if ($h -ne '200') { $why += "health is $h" }
        if (($why.Count -gt 0) -and (-not $Force)) { Write-Log ('ARM REFUSED: ' + ($why -join ' ; ')); $armExit = 2 }
        elseif ($DryRun) {
            $forced = ''
            if ($why.Count -gt 0) { $forced = ' (forced past: ' + ($why -join ' ; ') + ')' }
            Write-Log ('DRY: would arm' + $forced)
            $armExit = 0
        }
        else {
            try { [System.IO.File]::WriteAllText($armedPath, "$(Stamp) armed by $env:USERNAME", $utf8) } catch { Write-Log "ARM FAILED: $($_.Exception.Message)"; $armExit = 4; exit $armExit }
            Remove-Item -Force $lostPath -ErrorAction SilentlyContinue
            $st = Read-State
            $st.mute_since = ''; $st.blind = 0; $st.started_at = ''; $st.wd_started_at = ''; $st.starts = @(); $st.sig = ''
            Write-State $st
            Write-Log 'ARMED: prod on GPUs 0 and 1 is watched (lost, fatal, 3 errors in 60 min, 3 restarts in 30 min, 12 min mute)'
            $armExit = 0
        }
    }
    finally { if ($lockHeld) { Remove-Item -Force $lockPath -ErrorAction SilentlyContinue } }
    exit $armExit
}

if (-not (Enter-Lock)) { Write-Host 'another pass is running'; exit 3 }
$lockHeld = $true
$exitCode = 0
try {
    $now = [DateTime]::UtcNow
    $boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime()

    # request files
    if (-not $DryRun) {
        if (Test-Path "$root\SELFTEST") {
            $t = "$(Get-Content -Raw "$root\SELFTEST")".Trim()
            Remove-Item -Force "$root\SELFTEST" -ErrorAction SilentlyContinue
            Invoke-SelfTest ($t -match 'post')
        }
        if (Test-Path "$root\SIMULATE") {
            $t = "$(Get-Content -Raw "$root\SIMULATE")".Trim()
            Remove-Item -Force "$root\SIMULATE" -ErrorAction SilentlyContinue
            if ($Simulate -eq '') { $Simulate = $t }
            Write-Log "simulation asked by request file: $Simulate"
        }
    }

    $sim = ''
    $simDry = $false
    if ($Simulate -ne '') {
        $parts = $Simulate.Split(':')
        $sim = $parts[0].Trim().ToLowerInvariant()
        if (($parts.Count -gt 1) -and ($parts[1].Trim() -eq 'dry')) { $simDry = $true; $DryRun = $true }
        if (@('lost', 'fatal', 'errors', 'restarts', 'dead') -notcontains $sim) { Write-Log "unknown simulation '$Simulate'"; exit 4 }
    }
    $tag = 'FAILOVER'
    if ($sim -ne '') { $tag = 'DRILL' }
    $armed = Test-Path $armedPath
    $lostMark = Test-Path $lostPath
    $act = $armed -or ($sim -ne '')
    $drillNote = ''
    if ($simDry) { $drillNote = ' (dry drill)' }

    $state = Read-State
    $lastPass = ToDate $state.last_pass
    if ($lastPass -and ($lastPass -lt $boot)) {
        Write-Log "boot detected ($($boot.ToString('yyyy-MM-ddTHH:mm:ssZ'))): counters reset"
        $state.mute_since = ''; $state.blind = 0; $state.started_at = ''; $state.wd_started_at = ''; $state.starts = @()
    }

    # a failed alert is posted again
    if (Test-Path "$root\ALERT_PENDING") {
        $lines = @(Get-Content "$root\ALERT_PENDING" -Encoding UTF8)
        if ($lines.Count -ge 2) {
            $id = $lines[0]
            $text = ($lines[1..($lines.Count - 1)] -join "`n")
            if (Post-Alert $id $text) { Remove-Item -Force "$root\ALERT_PENDING" -ErrorAction SilentlyContinue; Write-Log "alert $id posted" }
        }
        else { Remove-Item -Force "$root\ALERT_PENDING" -ErrorAction SilentlyContinue }
    }

    # probes
    $smi = Get-Smi
    $health = Get-Health
    $prodI = Get-Inspect $prod
    $run = Get-Running
    $pairRunning = $false
    $foreign = @()
    if ($run.Code -eq 0) {
        $pairRunning = (@($run.Rows | Where-Object { ($_ -split '\|')[0] -eq $pair }).Count -gt 0)
        $foreign = @($run.Rows | Where-Object {
            $n = ($_ -split '\|')[0]
            ((($n -like 'myia_vllm-*') -and ($ours -notcontains $n)) -or (($_ -match ':5002->') -and ($n -ne $prod) -and ($n -ne $pair)))
        })
    }
    $whea = Get-Whea $now.AddMinutes(-60)
    $err60 = @($whea.Events | Where-Object { $_.Id -eq 17 }).Count
    $fatalN = @($whea.Events | Where-Object { $_.Id -ne 17 }).Count
    $lastErr = ''
    if ($err60 -gt 0) { $lastErr = (@($whea.Events | Where-Object { $_.Id -eq 17 })[-1]).Time }

    # lost
    $lost = $false
    $lostKind = ''
    if ($smi.Text -match 'is lost|Unable to determine') { $lost = $true; $lostKind = 'nvidia-smi signale une carte perdue' }
    elseif (@($smi.Lines | Where-Object { $_ -match [regex]::Escape($gpu1) }).Count -eq 0) {
        $state.blind = [int]$state.blind + 1
        if ($smi.Lines.Count -gt 0) { $lost = $true; $lostKind = 'GPU 1 absente de nvidia-smi' }
        elseif ([int]$state.blind -ge 2) { $lost = $true; $lostKind = 'nvidia-smi sans reponse pendant ' + $state.blind + ' passes' }
    }
    else { $state.blind = 0 }

    # restarts of the prod container in 30 min
    $keep = @()
    foreach ($x in $state.starts) { $d = ToDate $x; if ($d -and (($now - $d).TotalMinutes -le 30)) { $keep += $x } }
    $state.starts = $keep
    if (-not $prodI.Exists) { $state.started_at = ''; $state.wd_started_at = '' }
    elseif ($prodI.StartedAt) {
        if (-not $state.started_at) { $state.started_at = $prodI.StartedAt; $state.wd_started_at = (Get-Inspect $side[0]).StartedAt }
        elseif ($prodI.StartedAt -ne $state.started_at) {
            $wd = Get-Inspect $side[0]
            $a = ToDate $state.wd_started_at
            $b = ToDate $wd.StartedAt
            $dockerWide = ($a -and $b -and ($b -ne $a) -and ([Math]::Abs(($b - $a).TotalSeconds) -lt 120))
            if ($dockerWide) { Write-Log 'Docker restarted (prod and watchdog started together): not counted' }
            else { $state.starts = @($state.starts) + @($now.ToString('o')); Write-Log "prod container restarted ($($prodI.StartedAt)) : $(@($state.starts).Count) in 30 min" }
            $state.started_at = $prodI.StartedAt
            $state.wd_started_at = $wd.StartedAt
        }
    }
    $restarts30 = @($state.starts).Count

    # mute
    if ($health -eq '200') { $state.mute_since = '' }
    elseif (-not $state.mute_since) { $state.mute_since = $now.ToString('o') }
    $muteMin = 0
    $m = ToDate $state.mute_since
    if ($m) { $muteMin = [int]($now - $m).TotalMinutes }
    $gpu2Used = Get-Gpu2Used

    $gpu1Seen = @($smi.Lines | Where-Object { $_ -match [regex]::Escape($gpu1) }).Count -gt 0
    $mode = 'none'
    if ($pairRunning) { $mode = 'pair' }
    elseif ($prodI.State -eq 'running') { $mode = 'prod' }
    if ($foreign.Count -gt 0) { $mode = 'foreign' }
    $verdict = 'nothing to do'
    $warnNow = $false

    if ($act) {
        # ---- armed: decide ----
        $why = ''
        if ($lost) { $why = $lostKind }
        elseif ($fatalN -gt 0) { $why = "$fatalN erreur(s) materielle(s) WHEA non corrigee(s) sur le port de GPU 1 en 60 min" }
        elseif ($err60 -ge 3) { $why = "$err60 erreurs PCIe corrigees sur le port de GPU 1 en 60 min (seuil 3)" }
        elseif ($restarts30 -ge 3) { $why = "$restarts30 demarrages du conteneur de prod en 30 min" }
        elseif ($muteMin -ge 12) { $why = ":5002 sans reponse 200 depuis $muteMin min" }
        if ($sim -ne '') {
            $real = $why
            $why = "signal '$sim'"
            if ($real -ne '') { $why = "signal '$sim' (et un signal reel : $real)" }
        }
        $blocked = ''
        # a lost card goes through even when docker.exe is mute: the pair starts from WSL
        if (($run.Code -ne 0) -and (-not $lost)) { $blocked = "docker.exe does not answer (exit $($run.Code)) and the card is on the bus" }
        elseif ($foreign.Count -gt 0) { $blocked = 'another profile runs (' + ((@($foreign | ForEach-Object { ($_ -split '\|')[0] })) -join ', ') + '): the guard stays out' }
        elseif ($pairRunning -and ($sim -eq '')) { $blocked = 'the fallback pair runs while armed: back on GPUs 0 and 1, then -Arm again' }
        # a failover that cannot land is never started: while the fallback card is taken, only the loss of GPU 1 goes
        # through (prod does not survive it, and a later pass relaunches the pair once the card is free)
        if (($blocked -eq '') -and ($why -ne '') -and ($gpu2Used -ge $gpu2BusyMiB) -and (-not ($lost -or ($sim -eq 'lost')))) {
            $blocked = "the fallback card (GPU 2) is taken, $gpu2Used MiB in use : the pair could not land"
        }

        if (($why -ne '') -and ($blocked -eq '')) {
            $verdict = 'FAILOVER: ' + $why
            if ($DryRun) {
                Write-Log "DRY: would fail over to GPUs 0 and 2 : $why$drillNote"
                Write-Log ("DRY: would stop " + ($ours -join ', ') + ', start the pair through Ubuntu, write GPU1_LOST, remove ARMED, post the alert')
                $exitCode = 1
            }
            else { $exitCode = Invoke-Failover $why $tag }
        }
        else {
            if ($err60 -gt 0) { $verdict = "$err60 corrected error(s) in 60 min, last at ${lastErr}Z : under the threshold (3)" ; $warnNow = $true; $exitCode = 1 }
            if ($restarts30 -gt 0) { $verdict = "$restarts30 restart(s) of prod in 30 min : under the threshold (3)"; $exitCode = 1 }
            if ($muteMin -gt 0) { $verdict = ":5002 mute for $muteMin min : under the threshold (12)" }
            if ($state.blind -gt 0) { $verdict = 'nvidia-smi answers nothing (' + $state.blind + ' pass(es))' }
            if ($blocked -ne '') { $verdict = 'armed but idle: ' + $blocked; if ($why -ne '') { $verdict += " (not acted on: $why)" }; $warnNow = $true; $exitCode = 1 }
            elseif ($sim -ne '') { $verdict = "no signal to act on ($why)" }
            # one WARN an hour while an error under the threshold, or a blocked guard, is seen
            $w = ToDate $state.warn_other
            $hourAgo = (-not $w) -or (($now - $w).TotalMinutes -ge 60)
            if ($warnNow -and $hourAgo -and (-not $DryRun)) {
                $id = 'vllm-muse15-failover-warn-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmss')
                $text = "[WARN][MUSE-FAILOVER] ${machine}:vllm : garde de Muse (GPUs 0 et 1) : $verdict. Rien n'a ete change. Journal : D:\vllm\.tmp\muse15-guard\guard.log"
                [void](Post 'workspace:vllm' $id $text)
                $state.warn_other = $now.ToString('o')
                Write-Log "WARN posted: $verdict"
            }
        }
    }
    elseif ($lostMark) {
        # ---- pair mode: keep :5002 served by the pair ----
        if ($health -eq '200') { $verdict = 'pair mode: :5002 answers' }
        elseif ($foreign.Count -gt 0) { $verdict = 'pair mode: another profile runs, the guard stays out' }
        elseif ($run.Code -eq 0 -and $prodI.State -eq 'running' -and $muteMin -lt 15) {
            # a return to GPUs 0 and 1 loads its model in about 5 min; past 15 min mute the container is what holds the port
            $verdict = 'pair mode: the prod container runs (return in progress, or -Arm forgotten)'
        }
        elseif ($muteMin -lt 3) { $verdict = "pair mode: :5002 mute for $muteMin min, waiting" }
        else {
            $ub = Get-NamesUbuntu
            $ubPair = ($ub.Code -eq 0) -and (@($ub.Names | Where-Object { $_ -eq $pair }).Count -gt 0)
            $lr = ToDate $state.last_rescue
            $canRescue = ((-not $lr) -or (($now - $lr).TotalMinutes -ge 10))
            if (($ub.Code -ne 0) -and ($run.Code -ne 0)) { $verdict = "pair mode: :5002 mute for $muteMin min and neither Docker answers" }
            elseif ($ubPair -and ($muteMin -lt 15)) { $verdict = "pair mode: the pair container runs, :5002 mute for $muteMin min (restart at 15 min)" }
            elseif (-not $canRescue) { $verdict = "pair mode: :5002 mute for $muteMin min, last relaunch less than 10 min ago" }
            elseif ($DryRun) { $verdict = "DRY: would relaunch the pair (:5002 mute for $muteMin min, container up $ubPair)" }
            else {
                $state.last_rescue = $now.ToString('o')
                Write-Log "RESCUE: :5002 mute for $muteMin min, pair container up $ubPair : relaunch"
                if ($run.Code -eq 0 -and $prodI.State -eq 'running') {
                    # a failover that could not stop prod, or a prod started by hand over the pair
                    [void](Run $docker ('stop -t 15 ' + ($side -join ' ')) 90)
                    [void](Run $docker ('stop -t 15 ' + $prod) 90)
                    Write-Log "RESCUE: prod containers stopped (they ran with :5002 mute for $muteMin min)"
                }
                $up = Start-Pair 'RESCUE'
                $h = Get-Health
                $id = 'vllm-muse15-failover-rescue-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmss')
                $text = "[WARN][MUSE-FAILOVER] ${machine}:vllm : le garde a relance Muse sur les GPUs 0 et 2 (:5002 etait muet depuis $muteMin min). :5002 repond $h. Journal : D:\vllm\.tmp\muse15-guard\guard.log"
                [void](Post 'workspace:vllm' $id $text)
                $verdict = "RESCUE done: health $h"
                if ($h -ne '200') { $exitCode = 2 } else { $exitCode = 0 }
            }
        }
    }
    else {
        $verdict = 'not armed: nothing watched'
    }

    # what the next pass and the cycle read
    $g1 = 'absent'
    if ($gpu1Seen) { $g1 = 'present' }
    if ($smi.Code -ne 0) { $g1 = 'error' }
    $stampNow = Stamp
    $summary = "$stampNow armed=$([int]$armed) mode=$mode gpu1=$g1 health=$health mute_min=$muteMin errors60=$err60 fatal=$fatalN restarts30=$restarts30 pair=$([int]$pairRunning) prod=$($prodI.State) docker=$($run.Code) gpu2=$gpu2Used : $verdict"
    if (-not $DryRun) { try { [System.IO.File]::WriteAllText("$root\last_pass.txt", $summary + "`r`n", $utf8) } catch { } }
    $sig = "$armed|$mode|$g1|$($health -eq '200')|$([int]($err60 -gt 0))|$($foreign.Count -gt 0)|$([int]($restarts30 -gt 0))|$lostMark|$([int]($gpu2Used -ge $gpu2BusyMiB))"
    $hb = ToDate $state.last_heartbeat
    $logIt = ($sig -ne $state.sig) -or (-not $hb) -or (($now - $hb).TotalMinutes -ge 15)
    if ($logIt) {
        Write-Log "pass : $summary$drillNote"
        $state.last_heartbeat = $now.ToString('o')
        $state.sig = $sig
    }
    if (-not $DryRun) { $state.last_pass = $now.ToString('o'); Write-State $state }
}
catch {
    Write-Log "PASS FAILED: $($_.Exception.Message) (line $($_.InvocationInfo.ScriptLineNumber))"
    Write-Host ($_ | Format-List -Force | Out-String)
    $exitCode = 4
}
finally {
    if ($lockHeld) { Remove-Item -Force $lockPath -ErrorAction SilentlyContinue }
}
exit $exitCode
