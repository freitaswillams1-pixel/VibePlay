# VibePlay 3.0 — descoberta e personalização

## Melhorias incluídas
- Vibe Match: recomendações locais com base em gêneros e títulos salvos/assistidos.
- Avaliação local de gostei/não gostei; avaliações negativas removem o título das sugestões.
- Ordenação do catálogo por recentes, A–Z, quantidade de episódios e curtidas deste aparelho.
- Compartilhamento nativo de títulos quando o navegador oferece Web Share; alternativa de cópia quando disponível.
- Atalho `/` para focar a busca.
- Radar editorial para Sintonia, com link ao catálogo oficial da Netflix e aviso de que não está licenciada para reprodução na VibePlay.
- SQLite com chaves estrangeiras ativadas em cada conexão.
- API e health check identificam a versão 3.0.0.

## Limites importantes
- Perfil, histórico, lista, comentários e avaliações continuam locais ao navegador/aparelho. Não há autenticação de público nem sincronização entre dispositivos nesta versão.
- A comunidade pública (perfis online, seguir, vídeos de usuários, comentários públicos e lives) ainda não foi ativada. Isso exige autenticação, armazenamento persistente, moderação e controles de abuso.
- A central esportiva continua levando a canais oficiais; não garante partidas ao vivo nem retransmite sinais.
- Sintonia: a página oficial da Netflix confirma cinco temporadas. A série não foi adicionada ao catálogo reproduzível. Para hospedá-la ou transmiti-la, é necessário contrato escrito que cubra vídeo, áudio/músicas, território brasileiro, prazo, hospedagem, streaming, uso comercial, dublagem, legendas e artes. O link oficial é apenas uma referência externa.
- Render Free pode perder banco de dados e mídia no disco efêmero após reinício/deploy. Não há custo novo ou serviço pago adicionado.

## Verificações executadas
- `python -m py_compile server.py`
- `node --check` no JavaScript inline da página principal
- FastAPI TestClient: `/api/health` respondeu 200 e versão 3.0.0; `/api/catalog` respondeu 200 com 29 títulos e 39 episódios.
- Não foi realizado teste visual em navegador Android real nem teste remoto no Render.

## Publicação
Extraia o ZIP externo. Envie os arquivos e pastas do ZIP interno para a raiz do repositório GitHub, substituindo os anteriores. Faça commit na branch `main`; depois Render → Manual Deploy → Deploy latest commit. Mantenha `VIBEPLAY_ADMIN_KEY` configurada no Render. A URL pública do serviço permanece a mesma se o serviço atual for mantido.
