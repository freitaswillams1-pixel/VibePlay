# VibePlay 5.0 — VibeClips

Esta versão transforma a página inicial em uma experiência de entretenimento híbrida, preservando o catálogo de filmes e séries, o player, as contas, a comunidade e os recursos anteriores.

## Novidade
- Aba/seção **VibeClips** para humor, dublagens e cultura viral.
- Dois vídeos de Belmiro Memes incorporados pelo player oficial do YouTube.
- Descoberta de criadores brasileiros: Guto TV, COMÉDIA SERTÃO Shorts e Belmiro Memes.
- Links para os canais originais e avisos transparentes de direitos e origem.

## Importante sobre os vídeos
Os vídeos são incorporados a partir do YouTube e não foram baixados nem hospedados pela VibePlay. A incorporação não equivale a uma licença para re-hospedar, editar, monetizar ou distribuir comercialmente os vídeos. Para isso, será necessário obter autorização por escrito dos titulares e verificar também direitos de imagem, áudio e música.

## O que ainda não está ativado
O envio de vídeos curtos por usuários permanece planejado, mas desativado. Antes de abrir uploads precisamos de armazenamento persistente, moderação, limites de tamanho/duração, análise de conteúdo, denúncias, remoção e proteção contra abuso.

## Atualização
1. Faça backup do repositório e do banco de dados antes de substituir arquivos.
2. Extraia `VibePlay_5.0_VibeClips.zip`.
3. Extraia `VibePlay-source.zip`.
4. Envie o conteúdo da pasta `src` para a raiz do repositório GitHub, mantendo a estrutura de pastas.
5. Faça commit na branch `main`.
6. No Render, use **Manual Deploy → Deploy latest commit**.
7. Verifique `/api/health` e confirme a versão `5.0.0`.

Não remova nem substitua variáveis de ambiente existentes no Render. O pacote não faz deploy automaticamente. Não foi testado visualmente no serviço publicado nem em aparelho Android.
