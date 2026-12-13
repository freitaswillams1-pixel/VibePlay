# VibePlay 9.0.1 — Correções de compatibilidade

- Corrigida a execução de operações SQL em lote (`executemany`) na camada PostgreSQL, usada ao salvar a lista de favoritos/watchlist.
- Atualizada a identificação da API para `9.0.1`.
- Atualizado o `render.yaml` para extrair o arquivo `VibePlay-source-9.0.1.zip`, evitando divergência entre o nome do pacote e o esperado no build.
- Nenhuma credencial ou configuração real de Supabase/R2 foi adicionada ao pacote.
