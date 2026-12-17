# Creates a "vidgen" shortcut on the Desktop and in the Start menu (with the app icon).
# Run once per computer:  right-click > Run with PowerShell   (or: powershell -ExecutionPolicy Bypass -File make_shortcut.ps1)
# Then right-click the Desktop shortcut > Show more options > Pin to taskbar.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$shell = New-Object -ComObject WScript.Shell
$targets = @(
    [Environment]::GetFolderPath('Desktop'),
    (Join-Path ([Environment]::GetFolderPath('StartMenu')) 'Programs')
)
foreach ($dir in $targets) {
    $lnk = $shell.CreateShortcut((Join-Path $dir 'vidgen.lnk'))
    # cmd.exe as the target (not the .bat itself) so Windows allows pinning it to the taskbar
    $lnk.TargetPath = "$env:SystemRoot\System32\cmd.exe"
    $lnk.Arguments = "/c `"`"$here\start.bat`"`""
    $lnk.WorkingDirectory = $here
    $lnk.IconLocation = "$here\static\vidgen.ico,0"
    $lnk.WindowStyle = 7          # server console starts minimised
    $lnk.Description = 'vidgen studio'
    $lnk.Save()
    Write-Host "Created $dir\vidgen.lnk"
}
