# Simple test script
Write-Host "Test 1: Starting..."
Start-Sleep -Seconds 1
Write-Host "Test 2: Still running..."

$projectRoot = (Get-Location).Path
Write-Host "Project directory: $projectRoot"

if (Test-Path "requirements.txt") {
    Write-Host "requirements.txt found"
    $count = (Get-Content "requirements.txt").Count
    Write-Host "Line count: $count"
}
else {
    Write-Host "requirements.txt NOT found!"
}

Write-Host "Test complete. Press Enter to exit..."
Read-Host
