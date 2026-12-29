# The two gestures of the GPU 1 study that need an administrator, in ONE elevation (29 Dec 2026).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File gpu1_elevated.ps1 [-DryRun]
#
# 1. HWiNFO at logon with shared sensors, through the task "vllm-gpu1-hwinfo": the recorder then reads the 12 V of the
#    16-pin plug, the hot spot and the memory temperature of each card. Way back: -Remove.
# 2. Can the lost card come back WITHOUT a reboot? Restart the card, then its PCIe port (the port 1 of the root complex
#    carries GPU 1 only). To run just before a reboot, once every lane has handed over: the NVIDIA driver may freeze.
# Nothing else: no power cap, no clock lock, no BIOS setting. Windows PowerShell 5.1 syntax. ASCII only.
param([switch]$DryRun, [switch]$Remove, [string]$Bus = '2')

$root = 'D:\vllm\.tmp\gpu1'
$log = "$root\elevated_$([DateTime]::UtcNow.ToString('yyyyMMddTHHmm')).log"
$task = 'vllm-gpu1-hwinfo'
$exe = 'C:\Program Files\HWiNFO64\HWiNFO64.EXE'
$ini = 'C:\Program Files\HWiNFO64\HWiNFO64.INI'
New-Item -ItemType Directory -Force -Path $root | Out-Null

function Write-Log([string]$text) {
    $line = "[$([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'))] $text"
    [System.IO.File]::AppendAllText($log, $line + "`r`n")
    [Console]::WriteLine($line)      # never Write-Output: Read-Cards returns a value
}
function Read-Cards([string]$when) {
    $r = & nvidia-smi.exe --query-gpu=pci.bus_id,uuid,pcie.link.gen.current,pcie.link.width.current --format=csv,noheader 2>&1
    $r | Where-Object { "$_".Trim() } | ForEach-Object { Write-Log "${when}: $_" }
    return [bool]($r -match ('^00000000:{0:x2}:00' -f [int]$Bus))
}
function Invoke-Pnp([string[]]$words) {
    if ($DryRun) { Write-Log "DRY: pnputil $($words -join ' ')"; return }
    $r = & pnputil.exe $words 2>&1
    Write-Log "pnputil $($words -join ' ') -> $LASTEXITCODE : $(($r | Where-Object { "$_".Trim() }) -join ' / ')"
}

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Log "start, admin=$admin, DryRun=$DryRun"
if ($Remove) {
    if ($DryRun) { Write-Log "DRY: remove the task $task"; exit 0 }
    try { Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction Stop; Write-Log "task $task removed" } catch { Write-Log "FAIL $($_.Exception.Message)"; exit 2 }
    exit 0
}

# 1. HWiNFO: sensors only, shared memory on, no question at start
$want = "[Settings]`r`nTheme=1`r`nSensorsOnly=1`r`nSummaryOnly=0`r`nSensorsSM=1`r`nShowWelcomeAndProgress=0`r`nShowRegDialog=0`r`nOpenSensors=1`r`nOpenSystemSummary=0`r`nMinimalizeMainWnd=1`r`nMinimalizeSensors=1`r`nAutoUpdate=0`r`n"
try {
    $action = New-ScheduledTaskAction -Execute $exe
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
    $who = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest
    $set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 48)
    $def = New-ScheduledTask -Action $action -Trigger $trigger -Principal $who -Settings $set
    if ($DryRun) { Write-Log "DRY: write $ini ($($want.Length) characters, copy kept in $root) and register $task" }
    else {
        Copy-Item -LiteralPath $ini -Destination "$root\HWiNFO64.INI.before" -Force
        [System.IO.File]::WriteAllText($ini, $want)
        Register-ScheduledTask -TaskName $task -InputObject $def -Force -ErrorAction Stop | Out-Null
        Write-Log "task $task registered: $((Get-ScheduledTask -TaskName $task).State)"
    }
} catch { Write-Log "FAIL HWiNFO: $($_.Exception.Message)" }

# 2. The card, then its port
$card = Get-PnpDevice -Class Display | Where-Object { $_.InstanceId -like 'PCI\VEN_10DE*' -and
    (Get-PnpDeviceProperty -InstanceId $_.InstanceId -KeyName 'DEVPKEY_Device_BusNumber').Data -eq [int]$Bus }
if (-not $card) { Write-Log "FAIL no NVIDIA card at bus $Bus"; exit 2 }
$port = (Get-PnpDeviceProperty -InstanceId $card.InstanceId -KeyName 'DEVPKEY_Device_Parent').Data
$others = @(Get-PnpDevice -Class Display | Where-Object { $_.InstanceId -like 'PCI\VEN_10DE*' -and $_.InstanceId -ne $card.InstanceId -and
    (Get-PnpDeviceProperty -InstanceId $_.InstanceId -KeyName 'DEVPKEY_Device_Parent').Data -eq $port })
Write-Log "card $($card.InstanceId) status $($card.Status); port $port; other cards on this port: $($others.Count)"
if ($others.Count) { Write-Log 'FAIL this port carries another card'; exit 2 }
if (Read-Cards 'before') { Write-Log 'the card already answers: nothing to recover'; exit 0 }
Invoke-Pnp @('/restart-device', $card.InstanceId)
if (-not $DryRun) { Start-Sleep -Seconds 20 }
if (-not (Read-Cards 'after the card restart')) {
    Invoke-Pnp @('/disable-device', $card.InstanceId)
    Invoke-Pnp @('/restart-device', $port)
    Invoke-Pnp @('/scan-devices')
    Invoke-Pnp @('/enable-device', $card.InstanceId)
    if (-not $DryRun) { Start-Sleep -Seconds 30 }
    if (Read-Cards 'after the port restart') { Write-Log 'RECOVERED by the port restart' } else { Write-Log 'NOT RECOVERED without a reboot' }
} else { Write-Log 'RECOVERED by the card restart' }
Write-Log 'end'
exit 0
