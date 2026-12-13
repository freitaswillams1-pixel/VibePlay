# Fzueli 10.0.0 — experiência imersiva

A Fzueli 10.0.0 inicia a reformulação da plataforma com uma nova marca, linguagem cinematográfica e uma interface mais profunda e envolvente. A atualização parte do código 9.0.1 e preserva os fluxos existentes de catálogo, VibeClips, player, perfis, lista, histórico, comunidade, moderação e criadores.

## Antes de publicar
1. Leia `CHANGELOG-FZUELI-10.0.0.md` e `LEIA-ME-FZUELI-10.0.0.md`.
2. Faça upload de `Fzueli-source-10.0.0.zip` na raiz do repositório GitHub.
3. Atualize o `render.yaml` da raiz com o arquivo deste pacote. O nome do serviço Render e as variáveis antigas foram mantidos para preservar a implantação atual.
4. No Render, faça Manual Deploy → Deploy latest commit.
5. Confira `/api/health` e teste a navegação em celular antes de divulgar.

## Arquivos importantes
- `server.py`: API FastAPI, autenticação, comunidade, catálogo, moderação, uploads e player.
- `static/index.html`: interface principal, VibeClips e player.
- `static/art/fzueli-10-hero.svg`: arte vetorial original da nova identidade.
- `static/posters/fzueli-icon.svg`: ícone vetorial da PWA.
- `render.yaml`: configuração do serviço existente.
- `.env.example`: variáveis sem credenciais reais.

## Infraestrutura e limites
- Os limites beta de criadores permanecem: 500 MB por criador e 10 minutos por vídeo.
- Uploads continuam bloqueados por padrão até que R2 e moderação estejam realmente configurados.
- Esta atualização não cria nem valida credenciais de Supabase, Cloudflare R2 ou LiveKit.
- Não coloque chaves secretas no GitHub nem envie credenciais pelo chat.

A versão 10.0.0 é uma atualização de identidade e experiência. A publicação só deve ocorrer após os testes descritos no relatório.
