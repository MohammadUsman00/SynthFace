# SynthFace — one command: API + static UI on http://127.0.0.1:8000/
Set-Location $PSScriptRoot
$env:SYNTHFACE_PROJECT_ROOT = $PSScriptRoot
$env:SYNTHFACE_USE_MEMORY = "1"
$env:SYNTHFACE_INLINE = "1"
$env:SYNTHFACE_SERVE_STATIC = "1"
python run.py
