# VibePlay 9.0 — Atualização Imersiva

## Experiência e identidade
- Nova direção visual com cores mais vivas, profundidade, arte vetorial original, superfícies e botões renovados.
- Menu hambúrguer com altura máxima adaptada à tela, rolagem interna, suporte a safe-area e bloqueio de rolagem do fundo.
- Ajustes de apresentação para Android, telas pequenas e movimento reduzido.

## VibeClips
- Removido o feed pré-carregado por iframes/YouTube.
- Feed busca somente vídeos de criadores aprovados pela API VibePlay.
- Player HTML5 interno, autoplay silencioso ao entrar na área visível, pausa fora da tela, loop e controle de áudio.
- Curtir, comentar, compartilhar e seguir criador usando as rotas existentes.
- Estado vazio orienta o criador a enviar vídeos próprios; não inventa vídeos disponíveis.

## Criadores e armazenamento
- Uploads passam a exigir R2 configurado e habilitado; armazenamento temporário local não é tratado como mídia permanente.
- Limite de 500 MB por criador, até 500 MB por arquivo e até 10 minutos por vídeo.
- Duração validada no servidor com ffprobe; coluna de duração adicionada por migração aditiva.
- Painel mostra uso de espaço e duração dos envios.
- Todos os vídeos permanecem pendentes até aprovação da moderação.

## Cadastro
- Normalização de usuário, nome e e-mail no backend.
- Mensagens de validação mais claras e validação prévia do formulário no Android.
- Tratamento de duplicidade de usuário/e-mail.

## Dependências e limitações
- Supabase e R2 reais ainda dependem das credenciais configuradas no Render.
- `CREATOR_UPLOADS_ENABLED` permanece `false` por segurança até validar o bucket R2.
- O feed ficará vazio enquanto não houver vídeos aprovados no banco e mídia armazenada no R2.
- O deploy, cadastro no ambiente hospedado, upload real, streaming real e testes em Android precisam ser confirmados depois da publicação.
