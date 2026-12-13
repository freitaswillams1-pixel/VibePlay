# Fzueli 11.1.0 — experiência instalável e navegação aprimorada

## Implementado
- Instalação da Fzueli como aplicativo quando o navegador oferece suporte ao fluxo PWA.
- Registro explícito do service worker e invalidação do cache anterior.
- Aviso acessível de perda e retorno de conexão, sem prometer reprodução offline de vídeos ou APIs.
- Busca global: ao pesquisar a partir de outra área, a plataforma abre o catálogo de filmes e preserva o termo digitado.
- Mantidos os limites de segurança: uploads continuam desativados até validação real do R2 e da moderação.

## Limitações conhecidas
- O cache offline disponibiliza apenas o shell da aplicação; catálogo dinâmico, autenticação e reprodução exigem conexão.
- Esta versão não libera beta público, upload de criadores ou transmissões ao vivo.
