# VibePlay 8.0 — Guia de atualização e infraestrutura

## O que muda
A 8.0 prepara a plataforma para sair do SQLite de desenvolvimento e usar PostgreSQL gerenciado no Supabase. Também acrescenta notificações sociais e controle administrativo de direitos autorais. A aplicação continua compatível com SQLite quando `SUPABASE_DB_URL` estiver vazio.

## 1. Atualizar o GitHub
1. Baixe o ZIP completo de distribuição.
2. Extraia o conteúdo e atualize os arquivos do repositório `freitaswillams1-pixel/VibePlay` pela branch principal.
3. Preserve os arquivos de configuração que não foram substituídos intencionalmente; confira principalmente `render.yaml`.
4. Faça o commit e aguarde o deploy do Render.

## 2. Conectar Supabase ao Render
1. No Supabase, abra o projeto `vibeplay-beta` e localize a connection string PostgreSQL.
2. Prefira a opção Session Pooler quando a conexão direta não estiver disponível no ambiente de hospedagem. Use SSL conforme indicado pelo Supabase.
3. No Render, abra o serviço `vibeplay-api` → Environment.
4. Crie `SUPABASE_DB_URL` e cole a connection string completa como Secret.
5. Não coloque a senha no ZIP, no GitHub, no HTML ou em mensagens.
6. Salve e faça novo deploy. A inicialização cria as tabelas necessárias.
7. Abra `/api/health`: `database.provider` deve ser `supabase-postgres`. Abra `/api/system/readiness` e confirme `database_connection_ok=true`.

### Dados já existentes
O código não copia dados automaticamente. Se for necessário migrar dados de um arquivo SQLite, faça primeiro um backup e use `scripts/migrate_sqlite_to_supabase.py`. O script só executa se as tabelas de destino estiverem vazias; ele não apaga nem substitui registros do Supabase. Ele migra metadados, contas e interações, mas não copia os arquivos de vídeo: a mídia deve estar no R2 ou no diretório de mídia correto. Se a instância antiga do Render tiver dados SQLite que não estejam no arquivo `vibeplay.db` do pacote, esses dados precisam ser exportados separadamente antes de trocar o banco.

## 3. Cloudflare R2
No Render → Environment, configure como Secrets:
- `R2_ACCOUNT_ID`
- `R2_ACCESS_KEY_ID`
- `R2_SECRET_ACCESS_KEY`
- `R2_BUCKET_NAME=vibeplay-media-beta`
- `R2_PUBLIC_BASE_URL` somente se um domínio público estiver configurado; caso contrário deixe vazio para URLs assinadas.

Depois de confirmar `storage.r2_configured=true` em `/api/health`, altere `CREATOR_UPLOADS_ENABLED=true` e faça novo deploy. Faça upload de um vídeo de teste, aguarde aprovação e confirme reprodução e exclusão. Nunca coloque as chaves R2 no GitHub.

## 4. Lives
O agendamento funciona sem provedor externo. Para transmissão real, configure `LIVEKIT_URL`, `LIVEKIT_API_KEY` e `LIVEKIT_API_SECRET` como Secrets no Render. Depois teste uma live privada com um criador e um espectador antes de divulgar.

## 5. Direitos autorais
No painel `/admin.html`, crie o título como rascunho, registre a licença, a fonte HTTPS, os territórios e as permissões de streaming, uso comercial, música, dublagem, legendas e artes. Só marque como verificado depois de conferir documentos e validade. A publicação passa a exigir registro verificado e streaming autorizado. Uma licença de vídeo não presume direitos sobre música, dublagem, legendas ou arte.

## 6. Segurança
- Gere uma chave forte para `VIBEPLAY_ADMIN_KEY`.
- Use somente HTTPS.
- Restrinja o acesso ao painel administrativo.
- Faça backups do Supabase e verifique a restauração periodicamente.
- Não habilite uploads antes de confirmar R2.
- Não use conteúdo de terceiros sem direitos de hospedagem/streaming e, quando aplicável, uso comercial e direitos territoriais.

## Limites conhecidos da 8.0
A conexão real depende da configuração no Render. O script de migração precisa ser executado em ambiente com acesso ao arquivo SQLite e ao Supabase. Verificação de e-mail, redefinição de senha, monetização, pagamentos, anúncios, chat de live, gravação de lives, recomendação personalizada avançada, moderação automatizada e transcodificação distribuída continuam no roadmap.
