LinkPulse v1.0.2 — CI + GitHub Pages fix

Correções:
- Remove o último erro UP037 do Ruff em tests/conftest.py.
- Atualiza o workflow Pages para checkout@v6 e configure-pages@v6 (Node 24).
- Publica a demo interativa de app/static em https://drsklgfa.github.io/LinkPulse/.
- Cria 404.html e valida os arquivos estáticos antes do deploy.
- Corrige badges e URL da demo no README.
- Impede que logs locais dos Actions sejam commitados novamente.
- Limpa os arquivos de diagnóstico que foram enviados ao repositório por engano.

Uso recomendado:
1. Extraia este ZIP.
2. No PowerShell, execute:
   powershell -ExecutionPolicy Bypass -File ".\APPLY_AND_PUSH.ps1" -RepoPath "CAMINHO_DA_PASTA_DO_PROJETO"
3. Execute os dois comandos mostrados pelo script para commit e push.

O GitHub Pages precisa estar configurado em:
Settings > Pages > Build and deployment > Source > GitHub Actions
