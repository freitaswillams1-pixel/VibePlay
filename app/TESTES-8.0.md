# Testes VibePlay 8.0

## Verificações executadas localmente
- `python -m py_compile server.py scripts/migrate_sqlite_to_supabase.py`: aprovado.
- FastAPI TestClient: `/api/health`, `/api/system/readiness`, `/api/catalog`, `/`, `/criador.html`, `/comunidade.html`, `/ao-vivo.html`, `/admin.html`, `/termos.html`, `/privacidade.html`, `/manifest.webmanifest` e `/sw.js`: HTTP 200.
- Cabeçalhos HTTP: `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`, `Permissions-Policy` e `Cross-Origin-Opener-Policy` presentes.
- Fluxo de cadastro e autenticação com duas contas de teste: aprovado.
- Feed comunitário: publicação, curtida, comentário e seguir: aprovado.
- Notificações: criação, listagem, marcação individual/em lote e contador: aprovado.
- Direitos: criação de rascunho, tentativa de publicação bloqueada sem direitos, registro verificado e publicação autorizada: aprovado.
- Sintaxe JavaScript inline de todas as páginas HTML: `node --check` aprovado.
- Testes realizados com SQLite local; nenhuma conta ou senha real foi usada.

## Ainda não testado em serviços reais
- Conexão PostgreSQL do Supabase e migração de dados de produção.
- Upload, leitura, URL assinada e exclusão de objetos no bucket R2 real.
- Deploy Render real, comportamento em suspensão/reinício e limites do plano.
- LiveKit real com câmera/microfone e espectador Android.
- Carga concorrente, segurança externa, LGPD e revisão jurídica.

**Importante:** suporte implementado no código não equivale a integração validada. Consulte `/api/health` e `/api/system/readiness` depois de configurar os serviços.
