$WshShell = New-Object -ComObject WScript.Shell
$StartupPath = [System.IO.Path]::Combine($env:APPDATA, "Microsoft\Windows\Start Menu\Programs\Startup\GuvenlikKamerasi.lnk")
$Shortcut = $WshShell.CreateShortcut($StartupPath)
$Shortcut.TargetPath = "wscript.exe"
$Shortcut.Arguments = """$PSScriptRoot\launch.vbs"""
$Shortcut.WorkingDirectory = "$PSScriptRoot"
$Shortcut.Save()
Write-Host "Startup shortcut created successfully pointing to launch.vbs at: $StartupPath"
