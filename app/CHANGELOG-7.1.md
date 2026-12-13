# VibePlay 7.1

- Adicionado Cloudflare R2 para armazenamento persistente de vídeos enviados por criadores.
- Adicionados links de reprodução assinados e suporte opcional a domínio público R2.
- Adicionadas verificações de objeto e exclusão remota no ciclo de vida dos vídeos.
- Adicionadas variáveis de ambiente e configuração Blueprint para R2.
- Atualizado health check para identificar a versão e o armazenamento configurado.
- Mantido SQLite nesta etapa; migração para Supabase PostgreSQL documentada como etapa seguinte, sem alegar integração ainda inexistente.
