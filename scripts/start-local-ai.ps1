# Run from any working directory. Model files stay under the project root.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$folder = Join-Path $root '.local-ai'
$binary = Join-Path $folder 'ollama\ollama.exe'
if (!(Test-Path -LiteralPath $binary)) {
    $binary = (Get-Command ollama.exe -ErrorAction Stop).Source
}
$env:OLLAMA_HOST = '127.0.0.1:11437'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_MODELS = Join-Path $folder 'models'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
& $binary serve
