# VibePlay 5.1 — Navegação simplificada

Esta atualização reorganiza a navegação sem remover as áreas existentes.

## O que mudou
- Um botão de três traços no cabeçalho abre o menu completo da VibePlay.
- O menu reúne Início, VibeClips, Filmes, Séries, Esportes, Anime e animações, Produções e destaques, Descobrir, Minha lista e histórico, Comunidade, Configurações e Meu perfil.
- A barra inferior do celular contém somente VibeClips, Filmes, Séries e Esportes.
- O menu fecha ao escolher uma aba, tocar fora dele ou pressionar Escape.

## Atualizar no GitHub e Render
1. Faça backup do repositório e do banco de dados.
2. Extraia este pacote e depois extraia `VibePlay-source.zip`.
3. Envie o conteúdo da pasta `src` para a raiz do repositório GitHub, mantendo as pastas.
4. Faça commit na branch `main`.
5. No Render, selecione **Manual Deploy → Deploy latest commit**.
6. Verifique `/api/health`; a versão esperada é `5.1.0`.

Não apague variáveis de ambiente existentes. O pacote não publica nem faz deploy automaticamente.

## Limites conhecidos
- Filmes e Séries ainda levam à mesma seção de catálogo, que contém os títulos disponíveis.
- Os vídeos VibeClips existentes continuam sendo reproduzidos pelo player oficial incorporado; não foram baixados nem re-hospedados.
- Não foi feito teste visual no Android nem no serviço Render publicado.
