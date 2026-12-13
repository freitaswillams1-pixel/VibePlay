# VibePlay 4.1 — atualização de animações e interface

Esta atualização parte da VibePlay 4.0 e preserva suas contas, comunidade, moderação, favoritos sincronizados e progresso.

## Novos conteúdos

- **Descobertas de Kaia — Temporada 1**: dois episódios oficiais em português, incorporados do canal da produção.
- **Peppa Pig em Português — Episódios oficiais**: dois episódios completos em português brasileiro, incorporados do canal oficial.
- **Anime Sato**: novo atalho editorial para o canal oficial da Sato Company, que informa publicar animes e live-actions licenciados, com conteúdos dublados e legendados em português. O atalho abre o canal oficial; não finge que todo o catálogo está disponível dentro do player VibePlay.

Os vídeos do YouTube continuam sob controle de seus titulares e são exibidos pelo player oficial. A VibePlay não os baixa, não remove marcas e não afirma possuir licença para re-hospedagem. Se um titular desativar a incorporação ou retirar um vídeo, o episódio poderá deixar de funcionar.

## Design

- Fundo com gradientes sutis e profundidade visual.
- Cards com cantos mais suaves, bordas refinadas e movimento discreto.
- Botões e filtros com estados de interação mais claros.
- Área de anime com destaque para fonte oficial.
- Ajustes de espaçamento e layout para telas pequenas, respeitando preferência de movimento reduzido.

## Filmes modernos em português

A pesquisa desta rodada não encontrou longas-metragens modernos que, ao mesmo tempo, tenham áudio em português e autorização pública clara para incorporação ou hospedagem pela VibePlay. Por isso, não foram incluídos títulos comerciais protegidos apenas porque estão disponíveis em outros streamings. A próxima expansão de filmes deve priorizar contato direto com produtoras/distribuidoras ou licenças abertas que cubram áudio, música, arte e streaming.

## Atualização

1. Extraia `VibePlay_4.1_Animacoes_Interface.zip`.
2. Extraia `VibePlay-source.zip`.
3. Envie o conteúdo da pasta extraída para a raiz do repositório GitHub, substituindo os arquivos correspondentes.
4. Faça commit na branch `main`.
5. No Render, execute **Manual Deploy → Deploy latest commit** no serviço já existente.
6. Confirme `https://vibeplay-api-q4ni.onrender.com/api/health` e verifique se a versão é `4.1.0`.

O deploy não é feito por este pacote. Antes de abrir a comunidade ao público, continue considerando a limitação de persistência do disco no Render Free descrita no guia da 4.0.
