# VibePlay 6.0 — Instalação

1. Faça backup do banco de dados e do código atual.
2. Substitua os arquivos do projeto pelos arquivos desta pasta `src/` no repositório, mantendo a estrutura: `server.py`, `requirements.txt`, `render.yaml`, `static/`, `media/` etc.
3. Preserve as variáveis de ambiente já configuradas no Render, especialmente chaves e credenciais.
4. Faça commit na branch `main`.
5. No Render, execute Manual Deploy → Deploy latest commit.
6. Verifique `/api/health` e depois teste no celular as rotas `?page=clips`, `?page=films`, `?page=series` e `?page=sports`.

O pacote não executa deploy automaticamente. Faça backup antes de substituir a versão em produção.

## Importante
O VibeClips mantém players oficiais YouTube e depende de permissões de incorporação. A página VibeNovelas contém conceitos editoriais, não episódios publicados.
