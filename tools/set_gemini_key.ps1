# Stores your Gemini API key as a Windows user environment variable (GEMINI_API_KEY).
# The key is typed hidden, never echoed, and never written to any file in this repo.
# Run:  powershell -ExecutionPolicy Bypass -File tools\set_gemini_key.ps1
$secure = Read-Host -AsSecureString "Paste your Gemini API key (input hidden), then press Enter"
$key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
if ($key -notmatch '^[A-Za-z0-9_.\-]{30,}$') { Write-Host "That does not look like an API key. Nothing saved." -ForegroundColor Red; exit 1 }
[Environment]::SetEnvironmentVariable('GEMINI_API_KEY', $key, 'User')
Write-Host ("Saved GEMINI_API_KEY (ends with ...{0}). Open a NEW terminal to use it." -f $key.Substring($key.Length - 4)) -ForegroundColor Green
