$ErrorActionPreference = 'Stop'
$backendDir = (Resolve-Path (Join-Path $PSScriptRoot '../backend')).Path
$adminDir = Join-Path $env:LOCALAPPDATA 'LINK/admin'
New-Item -ItemType Directory -Path $adminDir -Force | Out-Null
$loginUrl = 'http://127.0.0.1:5101/admin/login'
function Test-Console {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $loginUrl -TimeoutSec 2
        return ($response.StatusCode -eq 200 -and $response.Content.Contains('name="csrf"') -and $response.Content.Contains('/admin/style.css'))
    } catch { return $false }
}
if (-not (Test-Console)) {
    $runtime = Join-Path $adminDir 'runtime/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $runtime)) { $runtime = (Get-Command python).Source }
    Start-Process -FilePath $runtime -ArgumentList @('platform_admin.py','serve','--local-demo') -WorkingDirectory $backendDir -WindowStyle Hidden -RedirectStandardError (Join-Path $adminDir 'server.err.log') -RedirectStandardOutput (Join-Path $adminDir 'server.out.log')
    for ($i=0; $i -lt 15 -and -not (Test-Console); $i++) { Start-Sleep -Milliseconds 350 }
    if (-not (Test-Console)) { throw "Could not start LINK admin. See $adminDir/server.err.log" }
}
Write-Host 'Local admin account: demo'
Start-Process $loginUrl
