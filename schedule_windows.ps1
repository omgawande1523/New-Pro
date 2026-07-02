# Run this PowerShell script as Administrator to register the daily task in Windows Task Scheduler.

$taskName = "InstagramDailyAIPost"
$scriptPath = Join-Path -Path $PSScriptRoot -ChildPath "run_automation.bat"

# Verify that the batch script exists
if (-not (Test-Path $scriptPath)) {
    Write-Error "Could not find run_automation.bat in the same directory."
    exit 1
}

Write-Host "Registering Daily Scheduled Task: $taskName"
Write-Host "Target script: $scriptPath"

# Define task action (running the batch script via cmd)
$action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$scriptPath`""

# Define daily trigger (e.g., daily at 9:00 AM)
$trigger = New-ScheduledTaskTrigger -Daily -At 9:00am

# Define settings (run immediately if missed, don't stop on battery, etc.)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# Register the scheduled task
try {
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Description "Daily automation to post AI news on Instagram (@ai_prabodha_svpcet)" -Force
    Write-Host "Successfully registered scheduled task '$taskName'!"
    Write-Host "It is scheduled to run every day at 9:00 AM."
    Write-Host "You can open Windows Task Scheduler to inspect, edit, or test-run it manually."
} catch {
    Write-Error "Failed to register scheduled task. Ensure you are running this PowerShell session as Administrator.`nError: $_"
}
