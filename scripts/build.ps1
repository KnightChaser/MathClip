param([string] $Uv = 'uv')
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    & $Uv sync --locked
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $Uv run --no-sync python scripts/vendor.py --verify-only
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $Uv run --no-sync pyinstaller --noconfirm packaging/MathClip.spec
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
