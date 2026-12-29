# Register the model-less vigie task for the current user. No elevation: a user-level task
# (InteractiveToken, LeastPrivilege) asks nothing and runs only while the user is logged on.
#
# Dry-run by default: prints the two production copies with their sha256, the launcher, the
# wrapper, the task XML and the task's current state, and writes nothing. -Apply copies and
# registers. -Remove unregisters (the copies, the state and the journal stay; -RemoveCopies
# removes the four generated files of bin\ by name).
#
# Stage 1 (default): the task only measures and journals -- nothing leaves the seat.
# Stage 2 (-Post): the task also writes its announcements on the workspace dashboard.
#
# Kept from register_hourly.ps1 and register_traffic_census.ps1 (same family of tasks):
#   - the task is given as XML: New-ScheduledTaskAction lost its Argument on this PS 5.1 host;
#   - -Force on re-registration: without it ResourceExists (0x800700b7) leaves the old action;
#   - the launcher is a GENERATED VBS (Run ..., 0, False): no window, but it never waits and
#     always exits 0 -- the task's LastTaskResult is not a health signal, the journal is;
#   - generated files live outside the tree (%LOCALAPPDATA%\vigie-po2026), never in the repo;
#   - encodings are handled in Python (UTF-8): `-I` makes the interpreter ignore PYTHON* variables.
#
# Usage (from the repository root)
#   powershell -NoProfile -File myia_vllm\scripts\monitoring\register_vigie_unattended.ps1          # dry-run
#   powershell -NoProfile -File myia_vllm\scripts\monitoring\register_vigie_unattended.ps1 -Apply    # stage 1
#   powershell -NoProfile -File myia_vllm\scripts\monitoring\register_vigie_unattended.ps1 -Apply -Post  # stage 2
#   powershell -NoProfile -File myia_vllm\scripts\monitoring\register_vigie_unattended.ps1 -Remove
#
# Register from COMMITTED sources: the copy a new one replaces is kept in bin\_previous under
# its sha256. Read the passes: python -I <runner> --state <state> --since 2026-12-29T19:00:00Z
param(
    [switch]$Apply,
    [switch]$Remove,
    [switch]$RemoveCopies,
    [switch]$Post,
    [string]$Name = 'vigie-po2026-unattended',
    [string]$Interval = 'PT15M',
    [string]$Start = '00:00',
    [string]$Python = '',
    [string]$ProbeArgs = '',
    [string]$RemindAfterH = '12',
    [int]$MaxPostsPerDay = 6
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = (Resolve-Path (Join-Path $here '..\..')).Path
$utf8 = New-Object System.Text.UTF8Encoding($false)
$utc = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
$seatDir = Join-Path $env:LOCALAPPDATA 'vigie-po2026'
$binDir = Join-Path $seatDir 'bin'
$prevDir = Join-Path $binDir '_previous'
$stateDir = Join-Path $seatDir 'state'
$logDir = Join-Path $seatDir 'log'
$runner = Join-Path $binDir 'vigie_po2026_unattended.py'
$probe = Join-Path $binDir 'vigie_po2026_probe.py'
$wrapper = Join-Path $binDir 'vigie_unattended_task.ps1'
$vbs = Join-Path $binDir 'vigie_unattended.launcher.vbs'
$state = Join-Path $stateDir 'vigie-unattended.json'
$log = Join-Path $logDir 'vigie.log'
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$generated = @($runner, $probe, $wrapper, $vbs)

function Sha256([string]$path) {
    if (Test-Path -LiteralPath $path -PathType Leaf) { return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLower() }
    return $null
}
function Show-File([string]$path) {
    $sha = Sha256 $path
    if ($sha) { '  {0}  {1}  {2} bytes' -f $path, $sha, (Get-Item -LiteralPath $path).Length }
    else { '  {0}  (absent)' -f $path }
}
function Copy-KeepingPrevious([string]$source, [string]$target) {
    $old = Sha256 $target
    $new = Sha256 $source
    if ($old -and $old -ne $new) {
        New-Item -ItemType Directory -Force $prevDir | Out-Null
        $kept = Join-Path $prevDir ('{0}.{1}' -f (Split-Path -Leaf $target), $old.Substring(0, 8))
        if (-not (Test-Path -LiteralPath $kept)) { Copy-Item -LiteralPath $target -Destination $kept }
        'previous copy kept: {0}' -f $kept
    }
    Copy-Item -LiteralPath $source -Destination $target -Force
    if ((Sha256 $target) -ne $new) { throw "copy of $source does not read back with the same sha256" }
    'copied: {0}  {1}' -f $target, $new
}

if ($Remove) {
    if (Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $Name -Confirm:$false
        "removed task $Name"
    } else { "task $Name was not registered" }
    if ($RemoveCopies) {
        foreach ($file in $generated) {
            if (Test-Path -LiteralPath $file -PathType Leaf) { Remove-Item -LiteralPath $file -Confirm:$false; "removed $file" }
        }
        'state and journal kept in {0}' -f $stateDir
    }
    return
}

if (-not $Python) { $Python = $env:VIGIE_PYTHON }
if (-not $Python) { $found = Get-Command python -ErrorAction SilentlyContinue; if ($found) { $Python = $found.Source } }
if (-not $Python) { throw 'no interpreter found: pass -Python <python.exe> (3.8 or later)' }
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "interpreter not found: $Python" }
$Python = (Resolve-Path -LiteralPath $Python).Path
$version = (& $Python -I -c "import sys; print('%d.%d.%d' % sys.version_info[:3])" | Out-String).Trim()
foreach ($source in @((Join-Path $root 'scripts\testing\vigie_po2026_unattended.py'), (Join-Path $root 'scripts\testing\vigie_po2026_probe.py'))) {
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "source not found: $source" }
}

$argLine = '-I "{0}" --state "{1}" --log "{2}" --remind-after-h {3} --max-posts-per-day {4}' -f $runner, $state, $log, $RemindAfterH, $MaxPostsPerDay
if ($Post) { $argLine += ' --post' }
if ($ProbeArgs) { $argLine += ' -- ' + $ProbeArgs }
$mode = if ($Post) { 'stage 2: journal + announcements on the dashboard' } else { 'stage 1: journal only, nothing leaves the seat' }
$wrapperContent = @"
# GENERATED by register_vigie_unattended.ps1 ($utc) -- do not edit, do not commit: re-run it with -Apply.
# One pass of the model-less vigie, $mode.
# The exit code goes nowhere (the VBS launcher does not wait): the journal and the log are the trace.
`$env:PYTHONUTF8 = '1'
& '$Python' $argLine
exit `$LASTEXITCODE
"@
$vbsContent = @"
' GENERATED by register_vigie_unattended.ps1 ($utc) -- do not edit, do not commit: re-run it with -Apply.
' Invisible launcher: no window, does not wait, always exits 0 (measured 08/10/2026 on nbaudit-hourly).
CreateObject("WScript.Shell").Run "powershell.exe -NoProfile -WindowStyle Hidden -File ""$wrapper""", 0, False
"@
$begin = (Get-Date).Date.Add([TimeSpan]::Parse($Start)).ToString('s')
$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>po-2026:vllm model-less vigie: one pass of vigie_po2026_unattended.py for the current user. $mode. Rollback: register_vigie_unattended.ps1 -Remove.</Description></RegistrationInfo>
  <Triggers>
    <TimeTrigger>
      <StartBoundary>$begin</StartBoundary>
      <Repetition><Interval>$Interval</Interval><StopAtDurationEnd>false</StopAtDurationEnd></Repetition>
      <Enabled>true</Enabled>
    </TimeTrigger>
  </Triggers>
  <Principals><Principal id="Author"><UserId>$user</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <ExecutionTimeLimit>PT45M</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec><Command>wscript.exe</Command><Arguments>"$vbs"</Arguments></Exec>
  </Actions>
</Task>
"@

# powershell.exe and wscript.exe read Windows line endings: CRLF whatever this script's are.
$wrapperContent = $wrapperContent -replace "`r?`n", "`r`n"
$vbsContent = $vbsContent -replace "`r?`n", "`r`n"

if (-not $Apply) {
    'DRY-RUN: nothing changed.'
    'mode: {0}' -f $mode
    $task = Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue
    if ($task) {
        $info = Get-ScheduledTaskInfo -TaskName $Name
        'task {0}: registered (State {1}, next run {2}) -- -Apply re-registers it' -f $Name, $task.State, $info.NextRunTime
    } else { 'task {0}: not registered' -f $Name }
    'python: {0} ({1})' -f $Python, $version
    'execution policy (effective): {0}' -f (Get-ExecutionPolicy)
    'user: {0}' -f $user
    'sources:'
    Show-File (Join-Path $root 'scripts\testing\vigie_po2026_unattended.py')
    Show-File (Join-Path $root 'scripts\testing\vigie_po2026_probe.py')
    'targets (what is there now):'
    $generated | ForEach-Object { Show-File $_ }
    'state: {0} (+ .jsonl journal, .probe.json, .lock)' -f $state
    'log: {0}' -f $log
    'wrapper to write ({0}):' -f $wrapper
    $wrapperContent
    'launcher to write ({0}):' -f $vbs
    $vbsContent
    'task to register ({0}, user {1}):' -f $Name, $user
    $xml
    return
}

New-Item -ItemType Directory -Force $binDir, $stateDir, $logDir | Out-Null
Copy-KeepingPrevious (Join-Path $root 'scripts\testing\vigie_po2026_unattended.py') $runner
Copy-KeepingPrevious (Join-Path $root 'scripts\testing\vigie_po2026_probe.py') $probe
[System.IO.File]::WriteAllText($wrapper, $wrapperContent, [System.Text.Encoding]::ASCII)
'wrapper written: {0}' -f $wrapper
[System.IO.File]::WriteAllText($vbs, $vbsContent, [System.Text.Encoding]::ASCII)
'launcher written: {0}' -f $vbs
# -Force: re-registration must UPDATE an existing task; without it Register-ScheduledTask fails
# with ResourceExists (0x800700b7) and silently leaves the old action in place (measured 16/11).
Register-ScheduledTask -TaskName $Name -Xml $xml -Force | Select-Object TaskName, State | Format-List | Out-String
$task = Get-ScheduledTask -TaskName $Name
$info = Get-ScheduledTaskInfo -TaskName $Name
'registered: {0}  State {1}  next run {2} (local time)' -f $Name, $task.State, $info.NextRunTime
'mode: {0}' -f $mode
'read the passes: {0} -I "{1}" --state "{2}" --since {3}' -f $Python, $runner, $state, $utc
