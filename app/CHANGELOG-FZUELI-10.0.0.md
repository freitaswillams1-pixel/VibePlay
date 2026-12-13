# Fzueli 10.0.0 — primeira reformulação de marca e experiência

## Implementado nesta etapa
- Nova identidade pública Fzueli no site e nos metadados da PWA.
- Nova marca vetorial Fzueli para o ícone do aplicativo.
- Hero principal redesenhado com linguagem cinematográfica, profundidade, luz, órbitas e tipografia expressiva.
- Sistema visual atualizado para menus, cartões, catálogo, player, navegação móvel e painéis.
- Barra de progresso de leitura e cabeçalho com estado de rolagem.
- Transições discretas e respeito à preferência de movimento reduzido do sistema.
- Cache do service worker atualizado para evitar misturar arquivos antigos com a nova identidade.
- Metadados de API e endpoints de saúde/readiness atualizados para 10.0.0.
- Rota explícita `/static` adicionada para servir capas e ícones usados pela interface/PWA.

## Preservado
- Rotas e APIs existentes.
- Catálogo, dados, perfis locais, lista, histórico, player, legendas, áudio, VibeClips, moderação e recursos de criador.
- Variáveis de ambiente e nome do serviço Render para não provocar troca involuntária do serviço/URL.

## Atenção antes da publicação
- Esta é a primeira etapa da reformulação visual; não significa que Supabase, R2, LiveKit ou uploads estejam configurados ou validados em produção.
- A versão deve ser testada no ambiente de prévia e no Render antes de substituir a implantação atual.
- O backend ainda usa nomes históricos de algumas variáveis de ambiente, mantidos intencionalmente para compatibilidade.
