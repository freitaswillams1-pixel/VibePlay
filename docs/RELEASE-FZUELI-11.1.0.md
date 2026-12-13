# Fzueli 11.1.0 — notas da versão

## Melhorias desta entrega
- Instalação da Fzueli como aplicativo (PWA), quando o navegador oferece suporte.
- Registro do service worker e atualização da chave de cache para substituir recursos antigos.
- Aviso acessível quando a conexão cai ou retorna.
- Busca global: iniciar uma pesquisa em qualquer área abre o catálogo e mantém o texto digitado.
- Preservação do modo de navegação por páginas independentes e dos dados existentes.

## Segurança e disponibilidade
- Uploads de criadores permanecem desativados até a conexão com Cloudflare R2 ser configurada e testada.
- A tela offline é apenas o shell da aplicação; catálogo, autenticação e reprodução de vídeos dependem de conexão.
- A publicação não abre o beta ao público nem ativa transmissões ao vivo.

## Validação
A versão só deve ser considerada publicada após o pipeline automatizado, o deploy Render e as verificações de saúde da aplicação concluírem com sucesso.
