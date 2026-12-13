# VibePlay 9.0.1 — Guia de atualização

## Atualização
1. Faça backup da versão atual no GitHub.
2. Envie o arquivo `VibePlay-source-9.0.1.zip` para a raiz do repositório.
3. Substitua o `render.yaml` da raiz pelo `render.yaml` incluído neste pacote. Ele extrai o ZIP em `app/` e instala o `ffmpeg` necessário à validação de duração.
4. Faça commit dos dois arquivos e aguarde o deploy do Render.
5. Confirme `/api/health` e `/api/system/readiness`.

## Infraestrutura obrigatória para vídeos próprios
No Render, configure `SUPABASE_DB_URL` com a connection string PostgreSQL do Supabase e estes Secrets:
- `R2_ACCOUNT_ID`
- `R2_ACCESS_KEY_ID`
- `R2_SECRET_ACCESS_KEY`
- `R2_BUCKET_NAME=vibeplay-media-beta`
- `R2_PUBLIC_BASE_URL` apenas se o bucket tiver domínio público configurado

Depois de confirmar `r2_connection_ok=true` em `/api/system/readiness`, habilite `CREATOR_UPLOADS_ENABLED=true` no Render e faça novo deploy. Não publique credenciais no GitHub ou no chat.

## Limites beta
- 500 MB de armazenamento total por criador.
- 500 MB por arquivo como limite técnico.
- 10 minutos por vídeo.
- Até 3 vídeos pendentes de moderação por criador.
- Até 20 registros de vídeo por criador.
- Todo vídeo fica privado até aprovação.

## Verificação
- Cadastro: `/comunidade.html`, criar conta com usuário de 3–24 caracteres, e-mail válido, senha de 10+ caracteres e aceite dos termos.
- Menu: abrir os três traços em tela pequena e rolar até o fim do painel.
- VibeClips: `/?page=clips`; deve mostrar apenas vídeos aprovados hospedados pela VibePlay. Sem vídeos aprovados, aparece um estado vazio com link para o Estúdio.
- Criador: `/criador.html`; conferir uso do espaço e limite de duração.
- Saúde: `/api/health` deve indicar `version=9.0.0`; readiness deve indicar Supabase e R2 configurados antes do beta com upload.

## Importante
O pacote não contém vídeos virais de terceiros nem credenciais. Só envie material próprio ou com autorização expressa de hospedagem, streaming e uso comercial quando aplicável. Autoplay com som pode ser bloqueado pelo navegador Android; o feed começa silencioso e o usuário ativa o som no controle.
