# VibePlay 2.8 — Player integrado e interface responsiva

## Destaques desta atualização
- Player incorporado com moldura e identidade visual VibePlay. Os vídeos YouTube/Vimeo continuam dentro do player oficial, com sua marca/controles obrigatórios preservados. Não é permitido cobrir ou falsificar a interface do provedor.
- Corrigido overflow horizontal e dimensionamento responsivo do catálogo; grade ocupa a largura disponível sem deixar faixa vazia causada por conteúdo transbordando.
- Capas atualizadas com artes promocionais oficiais/localizadas para The Normal Mfer, Clover Chaos, Morevna e Pepper & Carrot. As imagens são carregadas das fontes de origem; os créditos constam no catálogo. SideWays mantém arte genérica porque não foi encontrada uma imagem oficial reutilizável e identificável com segurança nesta busca.
- Melhorias de proporção do player em telas pequenas e grandes.

## Conteúdo e fontes conferidos
- Clover Chaos: site oficial lista cinco episódios publicados e três futuros; miniatura obtida de thumbnail do vídeo oficial do capítulo 1. Todos os direitos dos episódios permanecem com Clover Animations.
- The Normal Mfer: site oficial anuncia temporada completa com dez episódios gratuitos, mas declara copyright Normal TV LLC. VibePlay apenas incorpora o conteúdo oficial; não baixa nem re-hospeda.
- Morevna: cartaz do episódio 3 fornecido pelo projeto; licença CC BY-SA 4.0 declarada no site oficial.
- Pepper & Carrot: cartaz do episódio 6 localizado no Wikimedia Commons, CC BY-SA 4.0 e CC BY 4.0 conforme os elementos da imagem; atribuições no catálogo.
- SideWays: não alterada a situação de direitos/episódios já incluídos.

## Limitação importante do player
O player oficial do YouTube não pode ser ocultado ou ter sua marca/controles encobertos. A VibePlay controla o cabeçalho, a moldura, a sinopse, os episódios e a experiência ao redor. Para uma reprodução 100% própria, precisamos de arquivos licenciados para hospedagem ou URLs de mídia direta com permissão expressa.

## Testes e implantação
- Versão da API: 2.8.0.
- Python compilado e JavaScript extraído validado.
- Teste visual em Android/Render não executado nesta sessão.
- Substitua os arquivos da raiz do GitHub pelos arquivos extraídos do pacote e faça deploy manual no Render.
- Confirme `/api/health` com versão `2.8.0`.

Perfil, favoritos, histórico e comentários continuam locais ao navegador; comentários ainda não são públicos. Não há rede de anúncios ativa.
