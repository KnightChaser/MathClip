[CmdletBinding()]
param(
    [string] $Uv = 'uv',
    [switch] $Offline
)

$ErrorActionPreference = 'Stop'
$uvCommand = Get-Command -Name $Uv -CommandType Application -ErrorAction SilentlyContinue
if (-not $uvCommand) {
    throw "uv was not found. Install it with 'winget install --id astral-sh.uv -e' and reopen PowerShell, or pass -Uv with the path to uv.exe."
}

function Invoke-BuildUv {
    param([string[]] $Arguments)

    & $uvCommand.Source @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "uv $($Arguments -join ' ') failed (exit code $LASTEXITCODE)."
    }
}

Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $syncArguments = @('sync', '--locked', '--python', '3.12', '--group', 'dev')
    $vendorArguments = @('run', '--no-sync', 'python', 'scripts/vendor.py')
    if ($Offline) {
        $syncArguments += '--offline'
        $vendorArguments += '--verify-only'
    }

    Invoke-BuildUv -Arguments $syncArguments
    Invoke-BuildUv -Arguments $vendorArguments
    Invoke-BuildUv -Arguments @('run', '--no-sync', 'pyinstaller', '--noconfirm', 'packaging/MathClip.spec')

    $exe = Get-Item -LiteralPath 'dist/MathClip.exe'
    Write-Output ''
    Write-Output "Executable: $($exe.FullName)"
    Write-Output "Size: $($exe.Length) bytes"

    foreach ($algorithm in 'SHA1', 'SHA256', 'SHA512') {
        $hash = (Get-FileHash -LiteralPath $exe.FullName -Algorithm $algorithm).Hash.ToLowerInvariant()
        $checksumPath = [IO.Path]::ChangeExtension($exe.FullName, $algorithm.ToLowerInvariant())
        "$hash  $($exe.Name)" | Set-Content -LiteralPath $checksumPath -Encoding ascii
        Write-Output "${algorithm}: $hash"
    }
} finally {
    Pop-Location
}
