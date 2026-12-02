# Pasang updater otomatis: update_stats.py --loop jalan terus di latar belakang
# (tanpa jendela), mulai setiap kali login ke Windows, dan menyala lagi kalau berhenti.
#
# Hentikan sementara:  Stop-ScheduledTask -TaskName "Update Statistik Zombie"
# Hapus permanen:      Unregister-ScheduledTask -TaskName "Update Statistik Zombie" -Confirm:$false

$folder  = Split-Path -Parent $MyInvocation.MyCommand.Path
$python  = (Get-Command python).Source
$pythonw = Join-Path (Split-Path $python) "pythonw.exe"
if (-not (Test-Path $pythonw)) { $pythonw = $python }

$name = "Update Statistik Zombie"
if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
  Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
}

# Tambahkan " --push" di argumen kalau folder ini sudah terhubung ke GitHub
$action   = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$folder\update_stats.py`" --loop" -WorkingDirectory $folder
$triggers = @(
  (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME),
  # cadangan: tiap 15 menit dicek; kalau updater sudah jalan, yang baru langsung keluar
  (New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15))
)
$setting  = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries `
  -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers -Settings $setting `
  -Description "Updater statistik YouTube/TikTok/Instagram + leaderboard Saweria + episode, jalan terus" -Force | Out-Null

Start-ScheduledTask -TaskName $name
Write-Host "Updater terpasang dan sudah berjalan."
