$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$py = Join-Path $repoRoot ".venv\Scripts\python.exe"
$pyinstaller = Join-Path $repoRoot ".venv\Scripts\pyinstaller.exe"

if (-not (Test-Path $pyinstaller)) {
    Write-Host "[+] PyInstaller kuruluyor (.[app,build])..." -ForegroundColor Cyan
    & $py -m pip install -e "$repoRoot[app,build]"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Push-Location $repoRoot
try {
    Write-Host "[+] dist\EkoOyun.exe derleniyor..." -ForegroundColor Cyan
    & $pyinstaller `
        --noconfirm `
        --clean `
        --onefile `
        --windowed `
        --name EkoOyun `
        --add-data "src\eko_oyun\desktop\ui.html;eko_oyun\desktop" `
        --add-data "src\eko_oyun\desktop\pixel_arena.js;eko_oyun\desktop" `
        --hidden-import webview `
        --hidden-import clr `
        --paths src `
        "src\eko_oyun\desktop\__main__.py"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    $exePath = Join-Path $repoRoot "dist\EkoOyun.exe"
    if (Test-Path $exePath) {
        $mb = [math]::Round((Get-Item $exePath).Length / 1MB, 2)
        Write-Host "[v] Hazir: $exePath ($mb MB)" -ForegroundColor Green
    } else {
        throw "dist\EkoOyun.exe olusturulamadi."
    }
}
finally {
    Pop-Location
}
