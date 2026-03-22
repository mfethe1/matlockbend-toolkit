# PowerShell script to safely add Docker, Dotnet, and Winget to the User PATH

$targets = @(
    @{ Name = "docker.exe"; CommonPaths = @("C:\Program Files\Docker\Docker\resources\bin") },
    @{ Name = "dotnet.exe"; CommonPaths = @("C:\Program Files\dotnet") },
    @{ Name = "winget.exe"; CommonPaths = @("$env:LOCALAPPDATA\Microsoft\WindowsApps") }
)

# Get current User PATH from Registry (to avoid session-only changes)
$regPath = "HKCU:\Environment"
$currentPath = (Get-ItemProperty -Path $regPath -Name Path).Path
$newPath = $currentPath

foreach ($target in $targets) {
    $found = $false
    
    # 1. Check if already in PATH
    if (Get-Command $target.Name -ErrorAction SilentlyContinue) {
        Write-Host "SUCCESS: $($target.Name) is already executable." -ForegroundColor Green
        continue
    }

    # 2. Search in common locations
    foreach ($path in $target.CommonPaths) {
        if (Test-Path "$path\$($target.Name)") {
            Write-Host "FOUND: $($target.Name) at $path" -ForegroundColor Cyan
            
            # Check if this specific path is already in the string (case insensitive)
            if ($newPath -split ";" | Where-Object { $_ -eq $path }) {
                Write-Host "  - Path is already registered but might require a restart." -ForegroundColor Yellow
            } else {
                $newPath = "$newPath;$path"
                $found = $true
                Write-Host "  - Queued to add to PATH." -ForegroundColor Cyan
            }
            break
        }
    }

    if (-not $found) {
        Write-Host "WARNING: Could not locate $($target.Name) in standard directories." -ForegroundColor Red
    }
}

# Apply changes if any
if ($newPath -ne $currentPath) {
    try {
        Set-ItemProperty -Path $regPath -Name Path -Value $newPath
        Write-Host "`nSuccessfully updated User PATH." -ForegroundColor Green
        Write-Host "Please restart your terminal (or VS Code) for changes to take effect." -ForegroundColor Yellow
        Write-Host "New PATH entries added:"
        $newPath.Replace($currentPath, "").Split(";") | Where-Object { $_ } | ForEach-Object { Write-Host " + $_" }
    } catch {
        Write-Host "ERROR: Failed to update Registry. Try running as Administrator." -ForegroundColor Red
        Write-Host $_.Exception.Message
    }
} else {
    Write-Host "`nNo changes were necessary." -ForegroundColor Green
}
