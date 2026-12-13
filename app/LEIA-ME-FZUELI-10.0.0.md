# Fzueli 11.1.0 — instruções de atualização

## GitHub pelo Android
1. Baixe e extraia o pacote de atualização no aparelho.
2. No repositório, substitua o ZIP de origem antigo por `Fzueli-source-11.1.0.zip` na raiz.
3. Substitua também o `render.yaml` da raiz pelo `render.yaml` deste pacote.
4. Faça commit na branch principal.

## Render
1. Abra o serviço existente `vibeplay-api` (o nome foi mantido para preservar a URL atual).
2. Confira se as variáveis de ambiente existentes continuam configuradas. Não apague nem recrie segredos.
3. Use Manual Deploy → Deploy latest commit.
4. Depois do deploy, abra `/api/health`; a resposta esperada informa `version: 11.1.0` e `service: fzueli-api`.
5. Abra o site no Android, atualize a página e teste o menu, VibeClips, filmes, séries, player e perfil.

## Atenção
- Não habilite uploads antes de configurar e testar Supabase e R2.
- O `render.yaml` mantém a variável `VIBEPLAY_ADMIN_KEY` por compatibilidade com o serviço atual. Não altere o nome da variável sem atualizar também o painel Environment.
- O cache PWA foi versionado como `fzueli-shell-v11-1-1`; feche e reabra o site se o navegador mostrar arquivos antigos.
- A nova marca e o domínio não foram registrados por esta atualização.
