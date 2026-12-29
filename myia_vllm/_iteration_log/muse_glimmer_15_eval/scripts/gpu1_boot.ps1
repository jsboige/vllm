# At logon after a reboot of ai-01 while GPU 1 is under study (29 Dec 2026, see GPU1_LOSS_20261228.md).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File gpu1_boot.ps1 [-Arm] [-DryRun]
#
# -Arm writes the RunOnce entry and stops there. At logon the script:
# 1. arms itself again for the next reboot, as long as D:\vllm\.tmp\gpu1\STOP does not exist;
# 2. starts the recorder at once (gpu1_campaign.py record): the card is watched from its first minutes;
# 3. puts Muse back on the two healthy cards (postboot_muse_check.ps1 -Pair);
# 4. starts the campaign on GPU 1 alone (gpu1_campaign.py run --repeat: until a loss or the STOP file). It refuses when the card does not answer.
# Everything runs without elevation. To end the study: create the STOP file. Windows PowerShell 5.1 syntax. ASCII only.
param([switch]$Arm, [switch]$DryRun)

$here = 'D:\vllm\myia_vllm\_iteration_log\muse_glimmer_15_eval\scripts'
$root = 'D:\vllm\.tmp\gpu1'
$py = 'C:\Users\MYIA\miniconda3\envs\llmcompressor\python.exe'
$key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\RunOnce'
$cmd = 'cmd.exe /c start "" /min powershell.exe -NoProfile -ExecutionPolicy Bypass -File ' + "$here\gpu1_boot.ps1"
New-Item -ItemType Directory -Force -Path $root | Out-Null
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmm')

function Write-Log([string]$text) {
    $line = "[$([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'))] $text"
    [System.IO.File]::AppendAllText("$root\boot_$stamp.log", $line + "`r`n")
    Write-Output $line
}

if (Test-Path "$root\STOP") { Write-Log 'STOP file present: nothing armed, nothing started'; exit 0 }
if (-not $DryRun) {
    Set-ItemProperty -Path $key -Name 'vllm-gpu1-boot' -Value $cmd
    # the campaign entry replaces the plain "-Pair" entry of the same day: two of them would start Muse twice
    Remove-ItemProperty -Path $key -Name 'vllm-postboot-pair' -ErrorAction SilentlyContinue
}
Write-Log "armed for the next logon: $cmd"
if ($Arm) { exit 0 }

$rec = "-W ignore -X utf8 `"$here\gpu1_campaign.py`" record"
$run = "-W ignore -X utf8 `"$here\gpu1_campaign.py`" run --repeat"
if ($DryRun) { Write-Log "DRY: $py $rec"; Write-Log 'DRY: postboot_muse_check.ps1 -Pair'; Write-Log "DRY: $py $run"; exit 0 }

$p = Start-Process -FilePath $py -ArgumentList $rec -WindowStyle Hidden -PassThru -RedirectStandardOutput "$root\record_$stamp.log" -RedirectStandardError "$root\record_$stamp.err"
Write-Log "recorder pid $($p.Id)"
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$here\postboot_muse_check.ps1" -Pair | ForEach-Object { Write-Log "muse: $_" }
Write-Log "muse exit=$LASTEXITCODE"
$p = Start-Process -FilePath $py -ArgumentList $run -WindowStyle Hidden -PassThru -RedirectStandardOutput "$root\campaign_$stamp.log" -RedirectStandardError "$root\campaign_$stamp.err"
Write-Log "campaign pid $($p.Id), log $root\campaign_$stamp.log"
exit 0
