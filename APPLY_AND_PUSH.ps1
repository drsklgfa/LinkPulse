param(
    [string]$RepoPath = "."
)

$ErrorActionPreference = "Stop"
$RepoPath = (Resolve-Path $RepoPath).Path
$FilesPath = Join-Path $PSScriptRoot "files"

Write-Host "Aplicando correção em: $RepoPath"
Copy-Item (Join-Path $FilesPath "*") $RepoPath -Recurse -Force
Copy-Item (Join-Path $FilesPath ".gitignore") (Join-Path $RepoPath ".gitignore") -Force
Copy-Item (Join-Path $FilesPath ".github\*") (Join-Path $RepoPath ".github") -Recurse -Force

Set-Location $RepoPath

# Remove arquivos de diagnóstico que foram enviados sem querer.
git rm -r --cached --ignore-unmatch github-actions-errors github-actions-logs-latest | Out-Null
git rm --cached --ignore-unmatch linkpulse-actions-errors.zip APPLY_PATCH.txt linkpulse-erros-mais-recentes.txt ultimo-erro.txt | Out-Null

Remove-Item "github-actions-errors" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "github-actions-logs-latest" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item "linkpulse-actions-errors*.zip" -Force -ErrorAction SilentlyContinue
Remove-Item "linkpulse-erros-*.txt" -Force -ErrorAction SilentlyContinue
Remove-Item "ultimo-erro.txt" -Force -ErrorAction SilentlyContinue
Remove-Item "APPLY_PATCH.txt" -Force -ErrorAction SilentlyContinue

git add .
git status

Write-Host ""
Write-Host "Correção aplicada. Para enviar:" -ForegroundColor Green
Write-Host 'git commit -m "fix: finalize CI and GitHub Pages deployment"'
Write-Host 'git push origin main'
