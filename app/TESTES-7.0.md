# Relatório de testes 7.0

## Verificações executadas localmente
- `python -m py_compile server.py`: aprovado.
- `node --check` nos scripts inline das páginas: aprovado após a última revisão (reexecutar no empacotamento final).
- TestClient: `/api/health` 200 e versão 7.0.0; catálogo 200 com 33 títulos.
- Páginas `/`, `/criador.html`, `/ao-vivo.html`, `/termos.html`, `/privacidade.html`, `/manifest.webmanifest` e `/sw.js`: HTTP 200.
- Registro sem aceite dos termos: HTTP 400; com aceite: HTTP 200.
- Dashboard de criador autenticado: HTTP 200.
- Upload com flag desligada: HTTP 503 (comportamento intencional).
- Agendamento de live: HTTP 200; evento aparece em `/api/lives`.
- Teste isolado com `CREATOR_UPLOADS_ENABLED=true`: arquivo MP4 de teste com assinatura inicial aceita, entra como `pending`, não aparece no feed, é aprovado pelo admin, aparece no feed, recebe curtida/comentário e é servido pelo endpoint de reprodução.
- Fila administrativa de vídeos: HTTP 200.

## Não testado
- Navegador real em Android/iOS/desktop, reprodução real de todos os embeds e permissões de autoplay.
- Deploy no GitHub/Render; não houve commit nem deploy nesta etapa.
- Câmera/microfone e transmissão ao vivo real (não implementada).
- Carga concorrente, pen-test, varredura antivírus e recuperação de backups.
- LiveKit simulado com credenciais de teste: token de host assinado e validado com `canPublish=true`; token de espectador com `canPublish=false` e `canPublishData=false`; encerramento do evento validado. Não foi feita conexão com um servidor LiveKit real.
