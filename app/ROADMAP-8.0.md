# VibePlay — inventário de funcionalidades e roadmap

## Já presentes na base 7.x e preservadas na 8.0
- Catálogo de filmes, séries, episódios e categorias.
- Player interno com fontes de vídeo aceitas, faixas de áudio e legendas.
- Contas, login, perfis, alteração de senha, exportação e exclusão de conta.
- Lista pessoal e progresso de reprodução sincronizados.
- Feed comunitário, publicações, comentários, curtidas, seguidores e denúncias.
- Estúdio do Criador, envio de vídeos, fila de moderação, canais e estatísticas básicas.
- Agenda de lives e emissão de tokens LiveKit quando o serviço estiver configurado.
- Painel administrativo, moderação e indicadores básicos.
- PWA instalável e cache de páginas estáticas.
- Cloudflare R2 no backend para armazenamento de vídeos de criadores, condicionado às credenciais.

## Novidades implementadas na 8.0
- Suporte opcional a Supabase PostgreSQL no backend e criação automática do esquema.
- Script seguro de migração de dados SQLite para destino PostgreSQL vazio.
- Diagnóstico de prontidão e conexão de banco.
- Registro de direitos e licenças, com bloqueio de publicação sem autorização de streaming verificada.
- Notificações sociais para seguir, curtir e comentar, com central na comunidade.
- Cabeçalhos de segurança e correção de preflight CORS para PUT.

## Próximas implementações prioritárias
1. **Infraestrutura e confiabilidade:** confirmar Supabase e R2 reais; backups automáticos, restauração testada, logs estruturados, alertas e monitoramento.
2. **Contas e segurança:** verificação de e-mail, recuperação de senha, sessões revogáveis por dispositivo, autenticação em dois fatores opcional, bloqueio de usuários e controles de privacidade.
3. **Experiência de streaming:** busca completa, filtros avançados, continuar assistindo, perfis infantis/controle parental, favoritos por perfil, qualidade adaptativa e player acessível.
4. **Criadores:** upload retomável, processamento de vídeo em fila, thumbnails automáticas, legendas, painel de audiência, rascunhos, agendamento de publicação e contestação de moderação.
5. **Comunidade:** feed seguindo/descoberta, notificações em tempo real, respostas encadeadas, menções, mensagens privadas com controles antiabuso, bloqueio e silenciamento.
6. **Lives:** chat moderado, denúncia durante live, controles de anfitrião/moderador, gravação opcional e replay, limites de espectadores e proteção contra abuso.
7. **Descoberta:** recomendações explicáveis, coleções, listas públicas, ranking por categoria e busca de criadores.
8. **Monetização futura:** assinaturas, gorjetas, divisão de receita e anúncios somente após revisão jurídica, pagamentos seguros, termos, política de reembolso e autorização comercial de cada conteúdo.
9. **Operação:** painel de suporte, trilha de auditoria, papéis administrativos, exportação LGPD, política de retenção e moderação com recurso.
10. **Aplicativo móvel:** PWA mais robusta, notificações push, acessibilidade, testes Android em aparelhos reais e publicação em lojas quando houver orçamento.

## Dependências externas
- Supabase: banco PostgreSQL, Auth opcional futuro, backups e políticas de acesso.
- Cloudflare R2: mídia permanente; domínio/CDN e custos/limites devem ser avaliados antes de abrir uploads ao público.
- Render: execução da API; plano gratuito pode suspender serviço e não oferece disco persistente padrão.
- LiveKit: transmissão em tempo real; disponibilidade e limites dependem do plano.
- Serviço de e-mail: verificação e redefinição de senha.
- Provedor de pagamentos: monetização futura.

## Critério de conclusão
Uma função só será marcada como concluída depois de teste funcional real no ambiente hospedado, incluindo permissões, erros, fluxo Android e comportamento quando o serviço externo estiver indisponível.
