# Kim Konusuyor? arayuzu icin otomatik baslatmayi acar / kapatir.
#   otomatik.ps1          -> Windows acilisinda arka planda baslat + simdi baslat + tarayicida ac
#   otomatik.ps1 -Kaldir  -> otomatik baslatmayi kaldir + calisan arayuzu durdur
param([switch]$Kaldir)

$url = 'http://127.0.0.1:7860'
$vbs = Join-Path $PSScriptRoot 'arka_plan.vbs'
$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Kim Konusuyor arayuzu.lnk'

function Get-AppProcessId {
    $c = Get-NetTCPConnection -LocalPort 7860 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($c) { return $c.OwningProcess }
    return $null
}

if ($Kaldir) {
    if (Test-Path $lnk) { Remove-Item $lnk -Force; Write-Host ' Otomatik baslatma kaldirildi.' }
    else { Write-Host ' Otomatik baslatma zaten kapaliydi.' }
    $appPid = Get-AppProcessId
    if ($appPid) {
        $p = Get-CimInstance Win32_Process -Filter "ProcessId=$appPid"
        if ($p.CommandLine -like '*app.py*') { Stop-Process -Id $appPid -Force; Write-Host ' Calisan arayuz durduruldu.' }
    }
    exit 0
}

# Windows acilisinda calisacak kisayol
$sh = New-Object -ComObject WScript.Shell
$s = $sh.CreateShortcut($lnk)
$s.TargetPath = Join-Path $env:WINDIR 'System32\wscript.exe'
$s.Arguments = '"' + $vbs + '"'
$s.WorkingDirectory = $PSScriptRoot
$s.Description = 'Kim Konusuyor? konusmaci tanima arayuzu'
$s.Save()
Write-Host ' Otomatik baslatma acildi: bilgisayar her acildiginda arayuz arka planda baslayacak.'

# Simdi de baslat (zaten calisiyorsa dokunma)
if (-not (Get-AppProcessId)) {
    Write-Host ' Arayuz baslatiliyor, model yukleniyor (10-20 sn)...'
    Start-Process -FilePath (Join-Path $env:WINDIR 'System32\wscript.exe') -ArgumentList ('"' + $vbs + '"')
    $ok = $false
    for ($i = 0; $i -lt 90; $i++) {
        Start-Sleep -Seconds 1
        if (Get-AppProcessId) { $ok = $true; break }
    }
    if (-not $ok) {
        Write-Host ' Arayuz 90 sn icinde baslamadi. Hata kaydi: kod\arayuz.log'
        exit 1
    }
}
Write-Host " Arayuz hazir: $url"
Start-Process $url
