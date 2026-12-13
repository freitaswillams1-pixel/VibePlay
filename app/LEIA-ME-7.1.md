# VibePlay 7.1 — armazenamento de vídeos de criadores

Esta versão parte integralmente da VibePlay 7.0. Não remove catálogo, contas, comunidade, páginas, PWA, moderação ou agenda de lives.

## Implementado nesta atualização
- Integração do armazenamento de vídeos de criadores com Cloudflare R2 (API S3).
- Uploads enviados diretamente do backend para o bucket `vibeplay-media-beta`, sem depender de disco persistente no Render.
- Reprodução por URL assinada temporária (1 hora), ou por domínio público configurado em `R2_PUBLIC_BASE_URL`.
- Verificação da existência do objeto antes de aprovar um vídeo.
- Exclusão de objetos no R2 ao excluir vídeos pendentes ou contas.
- Endpoint `/api/health` informa versão, provedor de mídia e se R2 está configurado.
- Credenciais permanecem exclusivamente em variáveis secretas do servidor.

## Configuração no Render
Depois de atualizar o repositório e o deploy:
1. Abra o serviço `vibeplay-api` no Render.
2. Em Environment, preencha `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` e mantenha `R2_BUCKET_NAME=vibeplay-media-beta`.
3. `R2_PUBLIC_BASE_URL` é opcional. Se não houver domínio público configurado, a API gera URLs assinadas privadas.
4. Somente depois de preencher e salvar as credenciais, altere `CREATOR_UPLOADS_ENABLED` para `true`.
5. Faça um novo deploy e consulte `/api/health`. O retorno deve mostrar `storage.r2_configured=true` e `storage.provider=cloudflare-r2`.

Não coloque chaves R2 no ZIP, no HTML, no JavaScript, em commits do GitHub ou em mensagens públicas. Se uma chave já tiver sido publicada, revogue-a e gere outra no Cloudflare.

## Supabase: estado desta versão
A VibePlay 7.1 ainda usa SQLite para contas, catálogo, comunidade e metadados. O projeto Supabase `vibeplay-beta` existe, mas a migração do banco para Supabase PostgreSQL ainda não foi aplicada. Não configure uma variável `DATABASE_URL` esperando que esta versão passe a usar Supabase: isso ainda não está implementado. A migração exige adaptar e validar o esquema e os dados existentes antes de trocar o banco, para não perder contas ou conteúdo. O próximo passo de infraestrutura será essa migração.

## Limitações mantidas
- Lives podem ser agendadas; transmissão real depende de LiveKit configurado.
- A moderação continua manual.
- Sem R2 configurado, mantenha uploads desativados no Render Free. O disco local do plano gratuito é efêmero.
- Esta versão não foi implantada nem testada no serviço Render real; valide `/api/health` após o deploy.
