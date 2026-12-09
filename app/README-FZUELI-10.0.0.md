# Fzueli 10.0.0

Nova identidade e experiência imersiva da plataforma Fzueli, baseada no código-fonte 9.0.1 recebido.

## Execução local

```bash
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8000
```

Acesse `http://localhost:8000`. Para credenciais de Supabase, Cloudflare R2 e administração, use `.env.example` como referência e configure os segredos diretamente no painel do provedor. Não coloque chaves secretas no código nem em mensagens.

## Deploy existente

O `render.yaml` mantém o nome do serviço e as variáveis de ambiente antigas para não provocar uma alteração acidental da URL ou da configuração atual. O ZIP de origem deve ser atualizado no repositório conforme o fluxo manual já utilizado.

Consulte `CHANGELOG-FZUELI-10.0.0.md` e `CONFIGURACAO-UNICA-DEPLOY.md` antes da publicação.
