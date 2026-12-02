$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$buildDirectory = Join-Path $repoRoot 'build'
$resultsDirectory = Join-Path $repoRoot 'results'
New-Item -ItemType Directory -Force -Path $buildDirectory,$resultsDirectory | Out-Null
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere)) { throw 'Install MSVC C++ Build Tools, or use cc as described in README.' }
$installation = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $installation) { throw 'MSVC C++ tools not found.' }
$developerCommand = Join-Path $installation 'Common7/Tools/VsDevCmd.bat'
$source = Join-Path $repoRoot 'src/baseline/md.c'
$exe = Join-Path $buildDirectory 'md_baseline.exe'
$object = Join-Path $buildDirectory 'md_baseline.obj'
$batch = Join-Path $buildDirectory 'compile_baseline.cmd'
$lines = @('@echo off', ('call "' + $developerCommand + '" -arch=x64 >nul'), 'if errorlevel 1 exit /b %errorlevel%', ('cl /nologo /O2 /TC /D_CRT_SECURE_NO_WARNINGS /Fe:"' + $exe + '" /Fo:"' + $object + '" "' + $source + '"'), 'exit /b %errorlevel%')
Set-Content -LiteralPath $batch -Value $lines -Encoding ascii
& cmd.exe /d /c $batch
if ($LASTEXITCODE -ne 0) { throw 'Compilation failed.' }
$outputPath = Join-Path $resultsDirectory 'baseline_stdout.txt'
Get-Content -LiteralPath (Join-Path $repoRoot 'examples/pilot/md.in') | & $exe | Set-Content -LiteralPath $outputPath -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw 'Baseline run failed.' }
Write-Output "Fresh baseline output: $outputPath"
