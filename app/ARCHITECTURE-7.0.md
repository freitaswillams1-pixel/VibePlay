# Arquitetura VibePlay 7.0

- Backend: FastAPI + SQLite (schema aditivo).
- Autenticação: token de sessão aleatório, hash SHA-256 do token no banco; senha derivada via PBKDF2-HMAC-SHA256.
- Conteúdo próprio: uploads em diretório configurável; estado `pending` até revisão administrativa; só `approved` aparece no feed.
- Feed: vídeos aprovados são servidos por endpoint dedicado; curtidas/comentários vinculados à conta.
- Comunidade: segue usando tabelas existentes de usuários, publicações, curtidas, comentários e follows.
- Lives: somente eventos agendados no banco; não há transporte WebRTC nesta release.
- Frontend: HTML/CSS/JS estático; Service Worker armazena somente shell e páginas estáticas, não API nem mídia.
- Player de terceiros: embeds `youtube-nocookie.com`; origem oficial e controles permanecem do YouTube.

## Fronteiras de segurança
- Chave administrativa somente em header `X-Admin-Key`; não a publique no frontend público.
- Credenciais de storage e provedores devem ficar em variáveis secretas do servidor.
- Não ative uploads sem storage persistente, backups e limites operacionais.
- SQLite local em serviço efêmero não serve como persistência de produção.

## LiveKit opcional
Quando as três variáveis `LIVEKIT_URL`, `LIVEKIT_API_KEY` e `LIVEKIT_API_SECRET` estão configuradas, o backend assina JWTs HS256 para uma sala específica. O token do criador permite publicar; o token de espectador define explicitamente `canPublish=false` e `canPublishData=false`. O segredo nunca é enviado ao navegador. Sem configuração, o agendamento continua disponível e o streaming real fica desativado.
