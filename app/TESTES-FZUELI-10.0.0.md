# Testes locais — Fzueli 10.0.0

## Verificações executadas nesta preparação
- [x] Integridade do ZIP original 9.0.1 confirmada antes da edição.
- [x] Python `server.py` compilado sem erro de sintaxe.
- [x] HTML principal analisado pelo parser.
- [x] JavaScript inline verificado com `node --check` quando Node está disponível.
- [x] Manifesto PWA validado como JSON e ícone novo encontrado.
- [x] Rota `/static` adicionada após teste revelar que capas/ícone retornavam 404 no caminho antigo.
- [x] Smoke test HTTP: `/`, `/manifest.webmanifest`, `/static/posters/fzueli-icon.svg`, `/static/posters/morevna.svg`, `/art/fzueli-10-hero.svg` e `/sw.js` responderam 200.
- [x] `/api/health` e `/api/system/readiness` responderam 200 e informaram a versão 10.0.0.
- [x] `/api/catalog` respondeu 200 e retornou 33 títulos no banco temporário de teste.
- [x] Versão da API e endpoints de saúde/readiness alinhados em 10.0.0.
- [x] Referências do service worker atualizadas para o cache Fzueli 10.

## Ainda precisa ser testado após publicar
- [ ] Inicialização do serviço no Render.
- [ ] `/api/health` e `/api/system/readiness` no serviço real.
- [ ] Catálogo, busca, navegação entre páginas e menu no Android.
- [ ] Reprodução de vídeo, áudio, legendas e retomada de progresso.
- [ ] PWA instalada: ícone, atualização do cache e abertura standalone.
- [ ] Supabase, R2 e LiveKit reais, caso estejam configurados.

O readiness local retornou `ready_for_public_beta: false`, como esperado sem credenciais reais de Supabase/R2 e sem ativação de uploads. O banco criado durante o smoke test foi removido e não entra no pacote.

**Importante:** teste local de sintaxe não equivale a teste de implantação. Supabase, R2, LiveKit e o serviço Render não foram acessados nesta preparação.
