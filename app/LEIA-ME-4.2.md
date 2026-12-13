# VibePlay 4.2 — Johnny Test, Z Nation e curadoria

Esta versão parte da 4.1 e mantém os arquivos e recursos anteriores.

## Conteúdos adicionados

- **Johnny Test — Compilações oficiais em português:** dois vídeos publicados pelo canal verificado Johnny Test Português — WildBrain, incorporados pelo player oficial do YouTube. São compilações, não uma temporada completa. Os controles e a marca do YouTube permanecem visíveis.
- **Z Nation — Guia para assistir:** página de catálogo com arte e informações da série. O botão abre a página do JustWatch Brasil para consultar os serviços disponíveis. A série não é reproduzida dentro da VibePlay, pois a disponibilidade no Pluto TV/Plex não concede direito de incorporar ou retransmitir seus episódios.

## Limites importantes

- Não foram baixados nem hospedados episódios de Johnny Test ou Z Nation.
- A incorporação do YouTube depende das configurações do titular e pode deixar de funcionar.
- Z Nation é somente uma ficha editorial com link externo; não é um player interno.
- Nenhuma licença comercial ou de retransmissão foi adquirida.

## Atualização

1. Extraia `VibePlay_4.2_JohnnyTest_ZNation.zip`.
2. Extraia `VibePlay-source.zip`.
3. Envie o conteúdo da pasta extraída para a raiz do repositório GitHub, substituindo os arquivos correspondentes.
4. Faça commit na branch `main`.
5. No Render, execute **Manual Deploy → Deploy latest commit**.
6. Confira `/api/health` e confirme a versão `4.2.0`.

O pacote não faz deploy sozinho. Não apague nem substitua variáveis de ambiente já configuradas no Render.
