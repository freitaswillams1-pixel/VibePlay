# VibePlay 7.0 — Plataforma de criadores

## O que mudou
- VibeClips com embaralhamento aleatório Fisher–Yates a cada visita à aba.
- Links textuais dos vídeos do YouTube ocultos na interface imersiva; o player oficial permanece visível e com seus controles.
- Dois canais adicionais de novelas de frutas/IA incorporados por seus players oficiais. O conteúdo permanece hospedado pelos respectivos canais.
- Estúdio do Criador com painel, envio de vídeos, histórico de envios e agendamento de lives.
- Vídeos enviados ficam privados até aprovação manual no painel administrativo.
- Feed público de vídeos aprovados, curtidas e comentários autenticados, páginas de canal e feed de criadores seguidos.
- Páginas preliminares de Termos de Uso e Privacidade.
- PWA com shell estático em cache para acesso básico offline.
- Exportação de dados, troca de senha e exclusão de conta pela API.

## Como testar localmente
1. Python 3.11+ recomendado.
2. `pip install -r requirements.txt`
3. Copie `.env.example` para `.env` e defina `VIBEPLAY_ADMIN_KEY`.
4. Para testar o envio local: `CREATOR_UPLOADS_ENABLED=true` e `CREATOR_MEDIA_DIR=./creator_media`.
5. Execute `uvicorn server:app --reload`.
6. Abra `/`, `/comunidade.html`, `/criador.html`, `/ao-vivo.html` e `/admin.html`.

**Atenção:** habilitar uploads localmente é apenas para teste. Antes de produção, configure armazenamento persistente/objeto, banco persistente, backups, verificação de e-mail, recuperação de senha, antivírus/varredura de mídia, rate limits, moderação operacional e política de retenção.

## Render
O `render.yaml` desta pasta mantém uploads desativados. No Render Free, o sistema de arquivos é efêmero e não há disco persistente; não habilite uploads nesse plano. O SQLite local também pode ser perdido após reinício, spin-down ou deploy. Consulte a documentação oficial: https://render.com/docs/free e https://render.com/docs/disks.

O `render.yaml` existente no repositório GitHub pode usar um fluxo de extração do `VibePlay-source.zip`. Preserve esse arquivo de raiz do repositório se ele for o que o serviço já utiliza. Substitua apenas o ZIP interno de código pelo novo `VibePlay-source.zip`, faça commit na branch `main` e então execute o deploy no Render.

## Limitações conhecidas da versão 7.0
- A plataforma agenda lives, mas **não transmite câmera/microfone ainda**. Um provedor WebRTC (por exemplo, LiveKit) e credenciais secretas no servidor ainda precisam ser integrados e testados.
- Uploads públicos são desativados por padrão; requerem storage persistente configurado.
- Não há e-mail de verificação, recuperação automática de senha, pagamentos, assinaturas ou monetização.
- A moderação de vídeo é manual e básica; não há detecção automática de conteúdo ilegal ou violação de direitos.
- O documento de privacidade e os termos são modelos preliminares, não parecer jurídico.
- O feed pode incorporar vídeos bloqueados por região/idade ou por configuração do titular. A VibePlay não baixa nem re-hospeda vídeos de terceiros.
- PWA offline cobre páginas e recursos estáticos; não disponibiliza streaming offline.

### Transmissão ao vivo opcional com LiveKit
1. Crie/configure um projeto LiveKit (verifique os limites e eventual cobrança antes de ativar).
2. Defina no ambiente do servidor `LIVEKIT_URL` (`wss://...`), `LIVEKIT_API_KEY` e `LIVEKIT_API_SECRET`.
3. Nunca coloque `LIVEKIT_API_SECRET` no HTML, JavaScript público, GitHub ou no celular do usuário.
4. O servidor gera JWTs curtos. O criador recebe permissão de publicar; espectadores recebem permissões explícitas `canPublish=false` e `canPublishData=false`.
5. Sem essas três variáveis, a transmissão permanece desabilitada; a agenda de lives continua funcionando.
