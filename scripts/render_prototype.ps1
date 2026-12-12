param(
    [string]$VmdExe,
    [switch]$Final,
    [ValidatePattern('\A[A-Za-z0-9][A-Za-z0-9_-]*\z')]
    [string]$RunLabel = 'full'
)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
if (-not $VmdExe) {
    $courseRoot = [System.IO.Path]::GetFullPath((Join-Path $repoRoot '../../..'))
    $VmdExe = Join-Path $courseRoot 'hw7/csci596-as07/csci596-as07/tools/vmd/program files/University of Illinois/VMD/vmd.exe'
}
if (-not (Test-Path -LiteralPath $VmdExe)) { throw 'Pass -VmdExe with the installed VMD executable path.' }
$vmdHome = Split-Path -Parent $VmdExe
$renderName = if ($Final) { 'final_sampling_tradeoff_v1' } else { 'prototype' }
$renderRoot = Join-Path $repoRoot "renders/$renderName"
if ($PSBoundParameters.ContainsKey('RunLabel') -and -not $Final) {
    throw '-RunLabel requires -Final.'
}
if ($Final -and $RunLabel -cne 'full') {
    $renderRoot = Join-Path $renderRoot $RunLabel
}
$meta = Get-Content -LiteralPath (Join-Path $renderRoot 'animation.json') -Raw | ConvertFrom-Json
if ($Final) {
    $preparedLabel = if ($null -ne $meta.run_label) { $meta.run_label } else { 'full' }
    if ($preparedLabel -cne $RunLabel) { throw 'Prepared animation run label does not match -RunLabel.' }
}
$env:VMDDIR = $vmdHome
$env:TCL_LIBRARY = Join-Path $vmdHome 'scripts/tcl8.5'
$env:TK_LIBRARY = Join-Path $vmdHome 'scripts/tk8.5'
$env:VMDFORCECPUCOUNT = '4'
$env:MDTS_RENDER = $renderRoot
$env:MDTS_COLOR_MAX = ([double]$meta.color_range[1]).ToString([System.Globalization.CultureInfo]::InvariantCulture)
$scriptFile = Join-Path $PSScriptRoot 'render_prototype.tcl'
$stdout = Join-Path $renderRoot 'vmd.stdout.log'
$stderr = Join-Path $renderRoot 'vmd.stderr.log'
$process = Start-Process -FilePath $VmdExe -ArgumentList ('-dispdev text -size 400 400 -e "'+$scriptFile+'"') -WorkingDirectory $vmdHome -WindowStyle Hidden -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
$process.WaitForExit()
Get-Content -LiteralPath $stdout -Tail 8
if ($process.ExitCode -ne 0 -or -not (Select-String -LiteralPath $stdout -SimpleMatch 'MDTS_RENDER_SUCCESS' -Quiet)) {
    Get-Content -LiteralPath $stderr -Tail 20
    throw 'VMD render failed; inspect logs.'
}
