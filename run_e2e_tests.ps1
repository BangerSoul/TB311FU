<#
.SYNOPSIS
    Top-Level PowerShell Execution Wrapper for Lenovo TB311FU E2E Test Suite.
.DESCRIPTION
    Discovers Python interpreter on host system, maps arguments, executes tests/e2e/run_tests.py,
    and returns standard exit codes:
      0: SUCCESS (All selected tests passed or were skipped with documented reasons)
      1: FAILURE (One or more tests failed or encountered errors)
      2: CONFIG_ERROR (Invalid arguments or Python interpreter not found)
.EXAMPLE
    powershell.exe -ExecutionPolicy Bypass -File .\run_e2e_tests.ps1 -All -Format summary
    powershell.exe -ExecutionPolicy Bypass -File .\run_e2e_tests.ps1 -Tier 1 -Format tap
    powershell.exe -ExecutionPolicy Bypass -File .\run_e2e_tests.ps1 -Feature 1 -Format verbose
#>

[CmdletBinding()]
param (
    [Parameter(Position=0)]
    [ValidateSet(1, 2, 3, 4)]
    [int]$Tier,

    [switch]$All,
    [ValidateRange(1, 10)][int]$Feature,
    [ValidateSet("summary", "tap", "json", "verbose")][string]$Format = "summary",
    [switch]$FailFast,
    [string]$Pattern,
    [string]$Report,
    [string]$Workspace = "",
    [string]$RomDir,
    [switch]$Strict
)

$ErrorActionPreference = "Continue"

# Resolve Workspace Path
if (-not $Workspace) {
    if ($PSScriptRoot) {
        $Workspace = $PSScriptRoot
    } else {
        $Workspace = (Get-Location).Path
    }
}

if ($RomDir -and -not (Test-Path $RomDir)) {
    Write-Host "[ERROR] Specified stock ROM directory does not exist: $RomDir" -ForegroundColor Red
    exit 2
}

# 1. Python Discovery Logic
$pythonExe = $null

# Check PATH commands (excluding WindowsApps alias stub)
$pyCmds = @("python.exe", "py.exe")
foreach ($cmd in $pyCmds) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue | Where-Object {
        $_.Source -notlike "*WindowsApps*"
    } | Select-Object -First 1
    if ($found) {
        $pythonExe = $found.Source
        break
    }
}

# Check standard installation locations if PATH did not resolve
if (-not $pythonExe) {
    $knownPaths = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python310\python.exe",
        "$env:ProgramFiles\Python312\python.exe",
        "$env:ProgramFiles\Python311\python.exe",
        "$env:ProgramFiles\Python310\python.exe",
        "C:\Python312\python.exe",
        "C:\Python311\python.exe"
    )
    foreach ($p in $knownPaths) {
        if (Test-Path $p) {
            $pythonExe = $p
            break
        }
    }
}

if (-not $pythonExe) {
    Write-Host "[ERROR] Python 3.10+ is required to execute the E2E Test Suite but was not found." -ForegroundColor Red
    Write-Host "[INFO]  To install Python 3.12 automatically via winget, execute:" -ForegroundColor Yellow
    Write-Host "        winget install Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements" -ForegroundColor Cyan
    exit 2
}

# 2. Build Python Execution Arguments
$runnerScript = Join-Path $Workspace "tests\e2e\run_tests.py"
if (-not (Test-Path $runnerScript)) {
    Write-Host "[ERROR] Test runner script not found at: $runnerScript" -ForegroundColor Red
    exit 2
}

$pyArgs = @($runnerScript, "--format", $Format, "--workspace", $Workspace)
if ($Tier) {
    $pyArgs += @("--tier", $Tier)
}
if ($All -or (-not $Tier -and -not $Feature)) {
    $pyArgs += @("--all")
}
if ($Feature) {
    $pyArgs += @("--feature", $Feature)
}
if ($FailFast) {
    $pyArgs += @("--failfast")
}
if ($Pattern) {
    $pyArgs += @("--pattern", $Pattern)
}
if ($Report) {
    $pyArgs += @("--report", $Report)
}
if ($RomDir) {
    $pyArgs += @("--rom-dir", $RomDir)
}
if ($Strict) {
    $pyArgs += @("--strict")
}

# 3. Execute Runner and Return Exit Code
& $pythonExe $pyArgs
exit $LASTEXITCODE
