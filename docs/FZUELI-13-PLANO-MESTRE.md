# Fzueli 13.0.0 — plano mestre de produto e implementação

## Objetivo
Transformar a Fzueli em uma plataforma de entretenimento mobile-first, com identidade visual cinematográfica, navegação previsível, catálogo transparente, reprodução autorizada, VibeClips moderado e experiência de comunidade. A referência visual fornecida pelo proprietário é a terceira imagem anexada: cabeçalho horizontal, grande banner cinematográfico com arte de título, quatro hubs de categoria e navegação inferior adaptada ao celular.

## Quatro frentes de trabalho

### Frente 1 — Pesquisa, produto e descoberta
Referências pesquisadas:
- Disney+: hubs separados, recomendações personalizadas, destaque editorial, perfis mais visíveis e hub ao vivo/esportes.
- Netflix: continuar assistindo, Minha Netflix, listas, Top 10, novidades e informação do título acessível na descoberta.
- Prime Video: destinos claros para Home, Filmes, Séries, Esportes e TV ao vivo; identificação explícita do que está incluído e do que requer pagamento.
- Max: navegação por categorias, marcas, coleções temáticas e novidades.

Princípios para Fzueli:
1. Home cinematográfica e editorial, sem parecer um catálogo genérico.
2. Categorias independentes: VibeClips, Filmes, Séries e Esportes.
3. Cada título deve deixar claro onde assistir, idioma, tipo de acesso e status de direitos.
4. Retomar reprodução, Minha Lista, histórico e perfis precisam ser fáceis de encontrar.
5. Não exibir falsa disponibilidade, falsa transmissão ao vivo ou conteúdo sem fonte autorizada.

### Frente 2 — Design e experiência
- Desktop: header horizontal, hero de proporção panorâmica, cards de categoria em linha, fileiras de conteúdo com capas consistentes.
- Mobile: header compacto, hero otimizado, cards em grade 2x2, barra inferior fixa e páginas com rolagem própria.
- Título em destaque deve usar arte promocional oficial licenciada ou imagem fornecida pelo titular. Arte genérica deve ser identificada como arte editorial original e nunca apresentada como pôster oficial.
- Componentes: hero, category hub cards, rails, title card, detail view, player, watchlist, empty/loading/error states.
- Acessibilidade: foco visível, contraste, alvos de toque adequados, prefers-reduced-motion, texto alternativo e labels.

### Frente 3 — Arquitetura e funcionalidades
Já existem rotas de API para catálogo, episódios, autenticação, perfil, comunidade, likes, comentários, follows, denúncias, lista, progresso, moderação, painel de criador, vídeos e lives. A existência de uma rota não prova que esteja pronta em produção.
Prioridades:
1. Fonte única de verdade para versões, metadados e estados de direitos.
2. Catálogo com metadados completos e imagens autorizadas.
3. Navegação por URL testada em cada rota, back/forward e refresh.
4. Autenticação e persistência Supabase validadas com as roles corretas e políticas RLS específicas.
5. Player interno apenas para mídia própria/licenciada; provedores externos devem abrir sua página oficial.
6. Upload fechado até credenciais R2, CORS, validação de arquivos, quotas e moderação passarem nos testes.
7. Lives desligadas até serviço, credenciais, custos e direitos de transmissão estarem aprovados.

### Frente 4 — Qualidade, segurança e publicação
- Testes HTML/JS/Python no CI.
- Smoke tests das rotas Home, Clips, Filmes, Séries, Esportes e páginas de título.
- Teste de navegação via toque, refresh, back e forward em Android viewport.
- Verificação de cache e service worker.
- Teste API /api/health, /api/catalog e /api/system/readiness.
- Nenhuma publicação marcada como pronta só porque o deploy ficou LIVE; validar HTML servido, versão, assets e rotas.
- Não ativar uploads, lives, monetização ou catálogo de conteúdo de terceiros sem credenciais, orçamento e direitos correspondentes.

## Gaps e bloqueios conhecidos
- A regra CSS global .page-view.page-active{display:block!important} substitui o display grid dos cartões de categoria e do ribbon; esse conflito explica a pilha vertical observada no celular.
- A arte atual de Sintonia é sintonia-editorial.svg, uma ilustração original genérica, não o key art da série.
- A Netflix confirma que o key art oficial mostra Nando, Doni e Rita; isso não concede licença para reutilizar a imagem em um serviço comercial de terceiros. O material oficial precisa de autorização/licença ou arquivo fornecido pelo proprietário com direitos comprovados.
- TMDB exige atribuição para uso não comercial e licença comercial para projetos cujo propósito principal seja gerar receita; não tratar a API gratuita como autorização comercial.
- O backend contém endpoints de catálogo, comunidade, contas, criadores, moderação e lives; a prontidão de Supabase/RLS e R2 ainda precisa ser comprovada em produção.
- Cloudflare R2 tem franquia gratuita publicada, mas Cloudflare Stream é serviço pago por minutos armazenados e entregues; não prometer streaming de vídeo sem custo permanente.

## Critérios de aceite
- Cards de categoria aparecem em quatro colunas desktop e duas colunas mobile.
- Navegação inferior fica fixa no mobile e nunca cobre ações/conteúdo.
- Cada tab abre a seção correta, atualiza URL, funciona com voltar/avançar e refresh.
- Home tem hero panorâmico com arte cuja origem e permissão estão registradas.
- Cada título mostra disponibilidade, idioma, provedor e status de direitos.
- Testes automatizados e smoke tests passam antes do deploy.
- Funcionalidades bloqueadas por credenciais/licenças ficam explicitamente desativadas, não simuladas.
