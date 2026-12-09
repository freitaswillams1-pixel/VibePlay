VibePlay 6.1 — Feed Imersivo

Principais mudanças:
- Capa inicial com mosaico de artes já existentes no catálogo, combinadas com o design cinematográfico da VibePlay.
- VibeClips em tela inteira, com rolagem vertical e encaixe por vídeo.
- Reprodução automática sem som quando o vídeo entra em foco; o comportamento depende das permissões do navegador e das regras de incorporação do YouTube.
- Ações sobrepostas ao vídeo: curtir, comentar (abre o vídeo oficial para usar os comentários do YouTube) e compartilhar.
- Player oficial do YouTube permanece visível, incluindo identidade e controles originais.

Importante: curtidas continuam salvas localmente neste aparelho. Comentários não são publicados pela VibePlay; o botão encaminha ao vídeo oficial. Vídeos de terceiros continuam hospedados nos canais de origem.

Deploy: extrair VibePlay-source.zip na pasta do serviço, instalar requirements.txt e iniciar com `uvicorn server:app --host 0.0.0.0 --port $PORT` na raiz extraída.
