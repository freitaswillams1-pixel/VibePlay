# Fzueli — prompts de execução por frente (release 13.0)

Estes prompts definem tarefas executáveis e critérios de aceite. Devem ser usados como contratos de trabalho, não como autorização para inventar dados, direitos, credenciais ou testes.

## Prompt 1 — Pesquisa e produto
"Atue como pesquisador sênior de produto para streaming. Compare Netflix, Disney+, Prime Video e Max usando documentação oficial recente. Extraia padrões de navegação, descoberta, personalização, continuidade, páginas de título, perfis, esportes/ao vivo e transparência de acesso. Converta em requisitos próprios da Fzueli, priorizados por impacto e custo. Separe recursos já existentes no repositório, recursos parcialmente implementados, recursos ausentes e recursos bloqueados por licença/infraestrutura. Não copie marca, textos, layouts proprietários nem presuma direito de exibir conteúdo."

## Prompt 2 — Design e experiência
"Atue como diretor de design de produto. Implemente uma interface cinematográfica e responsiva para a Fzueli usando a terceira imagem de referência do proprietário. Desktop: cabeçalho horizontal, hero panorâmico, quatro hubs de categoria lado a lado e rails de conteúdo. Mobile: header compacto, cards 2x2, navegação inferior fixa, áreas de toque adequadas e safe-area. Preserve identidade original Fzueli. Não use arte de terceiros sem licença. Cada artwork deve ter source, permission_status e attribution. Corrija conflitos de CSS em que regras genéricas de display sobrescrevam grid/flex de componentes ativos."

## Prompt 3 — Engenharia e funcionalidades
"Atue como arquiteto full-stack. Audite o FastAPI, Supabase, R2, Render e service worker. Para cada recurso, verifique frontend, API, banco, autorização, testes, logs e comportamento em produção. Corrija navegação por URL, catálogo, detalhes de título, watchlist, progresso, autenticação, moderação e player. Mantenha uploads fechados até R2 credentials, CORS, quotas, scan/validation e fluxo de aprovação serem testados. Não habilite lives sem LiveKit configurado, custos aprovados e fonte autorizada. Nunca use links de reprodução de terceiros como se fossem direitos de hospedagem."

## Prompt 4 — QA, segurança e release
"Atue como engenheiro de QA/SRE. Construa testes de regressão para todas as páginas, estados de carregamento/erro/vazio, links, back/forward, refresh, responsividade, service worker, API health, readiness, RLS e moderação. Faça teste de conteúdo servido após deploy e confira versão/ETag/markers. Um deploy LIVE não equivale a release aprovada. Bloqueie deploy quando qualquer teste crítico falhar; gere relatório com evidência e rollback plan."

## Ordem de execução
1. Corrigir regressões visuais e navegação.
2. Garantir home e hubs com comportamento responsivo.
3. Completar metadados e proveniência do catálogo.
4. Validar Supabase/RLS e autenticação.
5. Validar R2 e uploads moderados.
6. Consolidar player e direitos.
7. Só depois considerar lives, anúncios e beta mais amplo.
