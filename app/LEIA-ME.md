# VibePlay 3.0 — pacote de atualização

1. Extraia o ZIP externo.
2. Dentro dele, extraia `VibePlay-source.zip`.
3. Envie os arquivos e pastas do ZIP interno para a raiz do repositório GitHub (`main`), substituindo os anteriores.
4. Faça commit das alterações.
5. No Render, abra o serviço `vibeplay-api` e escolha **Manual Deploy → Deploy latest commit**.
6. Após o deploy, abra `https://vibeplay-api-q4ni.onrender.com/api/health` e confirme `version: 3.0.0`.
7. Abra a URL normal da VibePlay; o endereço não muda se você mantiver o mesmo serviço Render.

Mantenha `VIBEPLAY_ADMIN_KEY` configurada no Render. Não publique essa chave no GitHub.

## Sintonia
A página da Netflix confirma cinco temporadas. Nesta versão ela aparece somente no Radar da Curadoria, com link para a página oficial. Não foi adicionada como episódio reproduzível porque não há licença de streaming/hospedagem confirmada para a VibePlay.

## Avisos
- Não há custo novo adicionado.
- Perfil, favoritos, histórico, comentários e avaliações permanecem locais ao aparelho.
- O Render Free pode perder banco e mídia salvos em disco local após reinício/deploy.
- Os testes automatizados locais passaram; não foi feito teste visual em Android real nem teste remoto no Render.
