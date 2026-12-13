# VibePlay 2.9 — Central de Esportes

## O que entrou
- Nova aba **Esportes** no menu superior e na navegação móvel.
- Central com links para as transmissões oficiais da CazéTV e do Canal GOAT, além do portal da CBF.
- Aviso explícito de que a grade varia conforme os direitos de cada competição e partida.
- Layout responsivo para celular e desktop.

## Importante sobre transmissões
A VibePlay não retransmite canais pagos, não extrai streams e não contorna bloqueios geográficos ou assinaturas. Os links levam aos canais oficiais. Uma partida específica só poderá ser incorporada ao player da VibePlay quando o detentor dos direitos disponibilizar o vídeo e permitir incorporação. A marca e os controles do player oficial permanecem visíveis quando exigidos pela plataforma.

Canais conferidos:
- CazéTV: https://www.youtube.com/@CazeTV/live
- Canal GOAT: https://www.youtube.com/@canalgoatbr/live
- CBF: https://www.cbf.com.br/

## Testes desta alteração
- Verificação de sintaxe Python (`py_compile`).
- Verificação de sintaxe JavaScript inline (`node --check`).
- Teste local de inicialização da API e endpoints de saúde/catálogo.
- Não foi feito teste visual em celular real nem teste de transmissão ao vivo; disponibilidade depende da programação e dos direitos no momento do jogo.

## Implantação
Envie os arquivos e pastas do ZIP interno para a raiz do repositório GitHub, substituindo os anteriores. Faça commit na branch `main` e depois Render → Manual Deploy → Deploy latest commit. O endereço público permanece o mesmo.
