# VibePlay 4.0 — grande atualização

A VibePlay 4.0 reúne a evolução planejada para as versões 3.1 a 4.0 em um único pacote, preservando o catálogo e os recursos anteriores.

## Novidades implementadas

### Streaming e experiência
- Player HTML5 preservado, suporte HLS.js quando a origem oferece HLS.
- Atalhos de avanço/retrocesso de 10 segundos.
- Seletor de qualidade para níveis HLS quando a fonte fornece variantes; em arquivos MP4 comuns, a qualidade continua sendo definida pela origem.
- Velocidade, faixas de áudio e legendas continuam disponíveis quando cadastradas.
- Retomada de reprodução local e sincronização de progresso para contas autenticadas.
- Continuação automática do próximo episódio quando habilitada nas preferências locais.

### Contas e sincronização
- Cadastro com nome de usuário, nome de exibição, e-mail e senha (mínimo 10 caracteres).
- Login por usuário ou e-mail, sessão com token e expiração em 30 dias, logout.
- Senhas armazenadas com PBKDF2-HMAC-SHA256 e salt individual; nunca são armazenadas em texto puro.
- Perfil público com bio, contagem de seguidores e publicações.
- Favoritos e progresso de reprodução com endpoints de sincronização entre dispositivos.
- O frontend principal sincroniza favoritos e progresso quando existe uma sessão válida no navegador.

### Comunidade
- Nova página ` /comunidade.html `, acessível pelo menu principal e navegação móvel.
- Feed de publicações de texto, curtidas, comentários, seguir/deixar de seguir criadores.
- Denúncias de publicações/comentários.
- Validação de tamanho dos textos e autenticação obrigatória para ações comunitárias.

### Administração e moderação
- Painel administrativo com consulta de denúncias, resolução de denúncias e ocultação de publicações.
- Estatísticas básicas de contas, publicações, comentários, denúncias, títulos e episódios.
- Endpoints administrativos continuam protegidos por `VIBEPLAY_ADMIN_KEY`.

### Migração e compatibilidade
- Migração SQLite aditiva: tabelas novas são criadas sem apagar títulos ou episódios anteriores.
- `GET /api/health` identifica a versão `4.0.0` e informa recursos ativos e limites.
- Catálogo preservado: 29 títulos e 39 episódios na base de origem testada.

## Recursos preparados, mas deliberadamente não ativados

- Upload público de vídeos por usuários.
- Lives/transmissões ao vivo.
- Monetização/anúncios.
- Recuperação de senha e verificação de e-mail.

Esses recursos exigem infraestrutura de mídia persistente, proteção contra abuso, moderação, políticas de conteúdo e, para monetização, direitos e requisitos comerciais. Não serão simulados por botões sem função.

## Limitações importantes antes de publicar

1. **Render Free:** o disco local é efêmero. SQLite, contas, sessões, publicações, favoritos sincronizados e progresso podem ser perdidos após reinícios/deploys. Não usar como produção com dados reais até configurar armazenamento persistente confiável.
2. **Sem HTTPS próprio:** use a URL HTTPS do Render; não transmita credenciais em HTTP.
3. **E-mail:** o cadastro não envia confirmação de e-mail nesta versão. Endereços são validados sintaticamente, não verificados.
4. **Proteção adicional:** antes de abrir a comunidade ao público, implementar verificação de e-mail, limitação de tentativas/login, fluxo de recuperação de senha, política de privacidade/termos e revisão de segurança independente.
5. **Player:** qualidade manual só aparece para HLS com variantes disponíveis. YouTube/Vimeo mantêm os controles e regras dos respectivos players oficiais.
6. **Direitos autorais:** só cadastrar ou hospedar conteúdo com direitos adequados para território, prazo, hospedagem, streaming, uso comercial, áudio, legendas e artes.
7. **Lives e vídeo de usuários:** não estão habilitados. Não existe upload público nem ingestão de live nesta versão.

## Testar localmente

```bash
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8000
```

Abra `http://localhost:8000` e depois `http://localhost:8000/comunidade.html`.

## Configuração

- `VIBEPLAY_ADMIN_KEY`: chave longa e secreta para endpoints administrativos.
- `MAX_UPLOAD_MB`: limite para uploads feitos pelo administrador, padrão 500 MB.
- `DATABASE_PATH`: caminho do SQLite, padrão `vibeplay.db`.
- `CORS_ORIGINS`: origens autorizadas; a aplicação servida pelo mesmo domínio não depende de CORS cross-origin.

## Publicação pelo pacote

1. Extraia o ZIP externo.
2. Extraia `VibePlay-source.zip`.
3. Envie o conteúdo interno (arquivos e pastas) para a raiz do repositório GitHub, substituindo a versão anterior.
4. Faça commit na branch `main`.
5. No Render, use Manual Deploy → Deploy latest commit.
6. Preserve o mesmo serviço para manter a URL pública.
7. Antes de aceitar usuários reais, resolva a persistência do banco de dados. Não conte com disco efêmero.

A VibePlay 4.0 não foi publicada automaticamente no GitHub/Render. O ZIP é o pacote de atualização.
