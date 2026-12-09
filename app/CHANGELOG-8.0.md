# VibePlay 8.0 — Grande atualização

## Implementado nesta versão
- Camada de banco com suporte opcional a Supabase PostgreSQL por `SUPABASE_DB_URL`, mantendo SQLite para desenvolvimento local.
- Compatibilidade SQL para as consultas existentes e criação do esquema PostgreSQL na inicialização.
- Script de migração SQLite → Supabase que recusa sobrescrever tabelas com dados no destino.
- Verificação de estado da infraestrutura em `/api/system/readiness` e identificação do banco em `/api/health`.
- Registro administrativo de licenças e direitos por título, incluindo streaming, uso comercial, territórios, validade, música, dublagem, legendas e arte.
- Bloqueio de publicação de novos títulos até existir registro de direitos verificado e autorização de streaming válida.
- Central de notificações para novos seguidores, curtidas e comentários na comunidade e em vídeos de criadores.
- Interface de notificações na página da comunidade, com marcação individual e em lote como lida.
- Cabeçalhos HTTP básicos de segurança e correção do CORS para permitir PUT/OPTIONS.
- Atualização da versão exibida, cache PWA e painel administrativo.

## Mantido
- Catálogo, player interno, faixas de áudio/legendas, contas, perfis, feed social, lista e progresso sincronizados, moderação, painel de criadores, uploads R2, agendamento de lives e LiveKit opcional.

## Não alegar como concluído
- Conexão real ao Supabase, migração de dados de produção, uploads reais no R2 e lives reais só estarão confirmados depois de configurar credenciais e executar testes nos serviços hospedados.
- Verificação de e-mail, recuperação de senha, monetização, pagamentos, anúncios, chat de live e transcodificação em escala permanecem pendentes.
