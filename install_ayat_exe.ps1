<#
.SYNOPSIS
    Installs AYAT OS (AYAT.exe) into %LOCALAPPDATA%\Programs\AYAT with Desktop,
    Start Menu, and Startup shortcuts plus Windows Installed Apps registration.
#>
$ErrorActionPreference = "Stop"

$RepoRoot   = Split-Path -Parent $MyInvocation.MyCommand.Path
$DistDir    = Join-Path $RepoRoot "dist\AYAT"
$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\AYAT"

if (-not (Test-Path (Join-Path $DistDir "AYAT.exe"))) {
    throw "AYAT.exe not found at $DistDir. Build it with PyInstaller first."
}

# Sync latest web static assets into dist\AYAT\_internal\dashboard\static as well
$StaticSrc = Join-Path $RepoRoot "dashboard\static"
$StaticDst = Join-Path $DistDir "_internal\dashboard\static"
if (Test-Path $StaticSrc) {
    New-Item -ItemType Directory -Force -Path $StaticDst | Out-Null
    Copy-Item -Path (Join-Path $StaticSrc "*") -Destination $StaticDst -Recurse -Force
}

# Ensure dist\AYAT also has runtime .env and config
if (Test-Path (Join-Path $RepoRoot ".env")) {
    Copy-Item -Path (Join-Path $RepoRoot ".env") -Destination (Join-Path $DistDir ".env") -Force
}
if (Test-Path (Join-Path $RepoRoot "config")) {
    Copy-Item -Path (Join-Path $RepoRoot "config") -Destination (Join-Path $DistDir "config") -Recurse -Force
}

# Stop any running AYAT.exe from InstallDir before updating files
Get-Process -Name "AYAT" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 400

# Create/populate InstallDir
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Write-Host "Installing AYAT.exe to $InstallDir ..."
robocopy $DistDir $InstallDir /E /NFL /NDL /NJH /NJS /NC /NS /NP | Out-Null
if ($LASTEXITCODE -ge 8) {
    throw "robocopy failed copying dist\AYAT (exit code $LASTEXITCODE)"
}

foreach ($dirName in @("actions", "agents", "config", "data", "locales", "models", "plugins", "skills", "templates", "assets")) {
    $src = Join-Path $RepoRoot $dirName
    $dst = Join-Path $InstallDir $dirName
    if (Test-Path $src) {
        robocopy $src $dst /E /NFL /NDL /NJH /NJS /NC /NS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) {
            throw "robocopy failed copying $dirName (exit code $LASTEXITCODE)"
        }
    }
}

if (Test-Path (Join-Path $RepoRoot ".env")) {
    Copy-Item -Path (Join-Path $RepoRoot ".env") -Destination (Join-Path $InstallDir ".env") -Force
}

$ExePath = Join-Path $InstallDir "AYAT.exe"
if (-not (Test-Path $ExePath)) {
    throw "Installation failed: $ExePath missing."
}

# Create Windows shortcuts
$WshShell = New-Object -ComObject WScript.Shell
$DesktopLink   = Join-Path ([Environment]::GetFolderPath("Desktop")) "AYAT.lnk"
$StartMenuLink = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\AYAT.lnk"
$StartupLink   = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup\AYAT.lnk"

foreach ($linkPath in @($DesktopLink, $StartMenuLink, $StartupLink)) {
    $shortcut = $WshShell.CreateShortcut($linkPath)
    $shortcut.TargetPath = $ExePath
    $shortcut.WorkingDirectory = $InstallDir
    $shortcut.Arguments = ""
    $shortcut.Description = "AYAT Personal AI Operating System"
    $shortcut.IconLocation = "$ExePath,0"
    $shortcut.Save()
}

# Register in HKCU Uninstall (Windows Installed Apps)
$RegPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\AYAT"
New-Item -Path $RegPath -Force | Out-Null
Set-ItemProperty -Path $RegPath -Name "DisplayName" -Value "AYAT Personal AI OS"
Set-ItemProperty -Path $RegPath -Name "DisplayVersion" -Value "1.0.0"
Set-ItemProperty -Path $RegPath -Name "Publisher" -Value "Tarik (Private Personal OS)"
Set-ItemProperty -Path $RegPath -Name "InstallLocation" -Value $InstallDir
Set-ItemProperty -Path $RegPath -Name "DisplayIcon" -Value $ExePath
Set-ItemProperty -Path $RegPath -Name "UninstallString" -Value "powershell.exe -NoProfile -Command `"Get-Process AYAT -ErrorAction SilentlyContinue | Stop-Process -Force; Remove-Item -Recurse -Force '$InstallDir'; Remove-Item -Force '$DesktopLink','$StartMenuLink','$StartupLink' -ErrorAction SilentlyContinue; Remove-Item -Path '$RegPath' -Force`""
Set-ItemProperty -Path $RegPath -Name "NoModify" -Value 1 -Type DWord
Set-ItemProperty -Path $RegPath -Name "NoRepair" -Value 1 -Type DWord

Write-Host "AYAT_INSTALL_SUCCESS"
Write-Host "EXE=$ExePath"
Write-Host "DESKTOP=$DesktopLink"
Write-Host "STARTMENU=$StartMenuLink"
Write-Host "STARTUP=$StartupLink"
