# VibePlay 2.7 — Catálogo expandido e player integrado

## O que mudou
- Nova identidade visual de streaming escuro com destaque cinematográfico e capas originais para séries independentes.
- Player integrado com suporte a vídeo próprio, arquivos abertos e incorporação de vídeos oficiais do YouTube dentro da plataforma.
- Catálogo com temporadas/episódios para The Normal Mfer, Clover Chaos, Morevna, Pepper & Carrot e SideWays.
- Filmes abertos adicionais: Cosmos Laundromat: First Cycle, Glass Half e Hero.
- Catálogo permite episódios incorporados apenas em `youtube-nocookie.com/embed/` e `player.vimeo.com/video/`.
- Ao fechar o player, o iframe é descarregado para parar a reprodução.

## Importante sobre fontes e direitos
- The Normal Mfer: 10 episódios gratuitos no site oficial; esta versão inclui vídeos individuais que tiveram IDs verificados e a compilação oficial da temporada. O site informa copyright © Normal TV LLC; a VibePlay não baixa nem re-hospeda esses vídeos. A reprodução usa incorporação oficial do YouTube.
- Clover Chaos: site oficial lista 5 episódios publicados. A licença para redistribuição/re-hospedagem não foi localizada; por isso, os vídeos são incorporados a partir dos links oficiais publicados pelo próprio site, sem cópia local.
- Morevna: episódios 3.0.2 e 4.0.2; o projeto declara CC BY-SA 4.0. Vídeos incorporados do canal oficial.
- Pepper & Carrot: o site oficial lista episódios 3, 4, 5 e 6; esta versão inclui o episódio 6, com licença CC BY-SA 4.0 verificada e vídeo oficial localizado. Os episódios 3–5 ficam para próxima correção quando os IDs de reprodução direta puderem ser confirmados.
- mariposaHD não foi incluída: a página declara que não pode cobrar pelo conteúdo, incompatível com uma plataforma que poderá exibir anúncios no futuro.
- Lunatics! não foi incluída como série completa porque a página ainda não oferece temporada/episódios completos publicados.
- SideWays: foram incluídos os episódios 9 e 11 por players oficiais Vimeo, sob CC BY-SA; o episódio 10 foi excluído por restrição musical específica. Outros episódios ficam para inclusão após validação dos arquivos.
- Filmes Blender adicionais: Cosmos Laundromat CC BY-SA 3.0; Glass Half e Hero CC BY 4.0. Atribuição indicada nas sinopses/créditos do player.
- Reprodução de terceiros ocorre dentro da interface via iframe oficial do YouTube; não é hospedagem própria e pode ser bloqueada pelo titular/região/conexão.

## Limitações preservadas
- Perfil, favoritos, histórico, progresso e comentários continuam locais ao aparelho/navegador, sem sincronização entre contas.
- Comentários não são públicos.
- Não há rede de anúncios ativa.
- Render Free pode dormir; mídia remota depende do servidor de origem e da conexão do usuário.
- Não foi possível executar teste visual em navegador Android/Render nesta sessão. Foram feitos testes automatizados locais da API, catálogo, endpoints e sintaxe.

## Atualizar
1. Extraia este pacote.
2. Extraia `VibePlay-source.zip`.
3. Envie os arquivos e pastas extraídos para a raiz do GitHub (`main`), substituindo os anteriores.
4. Commit/push.
5. No Render: Manual Deploy → Deploy latest commit.
6. Confira `/api/health`; a versão deve ser `2.7.0`.

A URL pública permanece a mesma: https://vibeplay-api-q4ni.onrender.com
