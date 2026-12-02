$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$buildDirectory = Join-Path $repoRoot 'build'
New-Item -ItemType Directory -Force -Path $buildDirectory | Out-Null
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
$installation = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $installation) { throw 'MSVC C++ tools not found.' }
$dev = Join-Path $installation 'Common7/Tools/VsDevCmd.bat'
$exe = Join-Path $buildDirectory 'md_export.exe'
$obj = Join-Path $buildDirectory 'md_export.obj'
$source = Join-Path $repoRoot 'src/md_export.c'
$batch = Join-Path $buildDirectory 'compile_export.cmd'
Set-Content -LiteralPath $batch -Encoding ascii -Value @('@echo off',('call "'+$dev+'" -arch=x64 >nul'),'if errorlevel 1 exit /b %errorlevel%',('cl /nologo /O2 /TC /D_CRT_SECURE_NO_WARNINGS /Fe:"'+$exe+'" /Fo:"'+$obj+'" "'+$source+'"'),'exit /b %errorlevel%')
& cmd.exe /d /c $batch
if ($LASTEXITCODE -ne 0) { throw 'Exporter compilation failed.' }
Write-Output $exe
