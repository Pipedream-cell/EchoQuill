param([switch]$TextOnly, [string]$SkillsDir, [string]$Python = "python")
$ErrorActionPreference = "Stop"
$paramsForInstaller = @("-X", "utf8", (Join-Path $PSScriptRoot "install.py"))
if ($TextOnly) { $paramsForInstaller += "--text-only" }
if ($SkillsDir) { $paramsForInstaller += @("--skills-dir", $SkillsDir) }
& $Python @paramsForInstaller
exit $LASTEXITCODE
