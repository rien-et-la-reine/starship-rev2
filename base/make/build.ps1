# SPDX-License-Identifier: CC-BY-SA-4.0
# Rebuilds the rev.2 base from starship.kicad_pcb and saves the print files in the base folder.
# -Fold sets the typing fold, 34 to 57 degrees. Anything but 57 only adds a thumb tray pair and a leg with the fold in
# their names, and leaves the normal files alone.
param([double]$Fold = 57)
$ErrorActionPreference = 'Stop'
$make = $PSScriptRoot -replace '\\', '/'
$base = (Split-Path $PSScriptRoot) -replace '\\', '/'
$out = if ($Fold -eq 57) { "$base/out" } else { "$base/out/fold$Fold" }
$ending = if ($Fold -eq 57) { @() } else { @("_fold$Fold") }
$kicad = 'C:\Program Files\KiCad\10.0\bin\python.exe'
$freecad = 'C:\Program Files\FreeCAD 1.0\bin\python.exe'
function Invoke-Step($exe, $list) { & $exe @list; if ($LASTEXITCODE -ne 0) { throw "failed: $($list[0])" } }
Push-Location (Split-Path $base)
try {
  Invoke-Step $kicad @("$make/outlines.py", $out)
  $jobs = foreach ($s in 'L', 'R') {
    Get-ChildItem "$out/$s/m" -File | Where-Object { $_.Extension -in '.stl', '.brep' } | Remove-Item
    Invoke-Step $kicad @("$make/position.py", "$make/start", "$out/$s/m") | Out-Host
    Start-Job -Name $s -ArgumentList $freecad, "$make/parts.py", "$out/$s", $Fold -ScriptBlock {
      param($exe, $script, $dir, $fold)
      & $exe $script $dir 'm' '6.2' "$fold"
      if ($LASTEXITCODE -ne 0) { throw "parts.py failed for $dir" }
    }
  }
  $jobs | Wait-Job | Out-Null
  $jobs | Receive-Job -ErrorAction Stop
  $jobs | Remove-Job
  Invoke-Step $freecad (@("$make/print_files.py", $out, $base) + $ending)
} finally { Pop-Location }
