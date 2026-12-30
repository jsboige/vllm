' Runs muse_failover_guard.ps1 with no console window (task vllm-muse15-failover, every minute and at logon).
' 0 = hidden window, True = wait for it: the task instance lives as long as the pass does.
CreateObject("WScript.Shell").Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -File D:\vllm\myia_vllm\_iteration_log\muse_glimmer_15_eval\scripts\muse_failover_guard.ps1", 0, True
