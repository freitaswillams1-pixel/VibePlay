# Configuração única de implantação — Fzueli 11.0.0

Este guia descreve a configuração do serviço no Render. Ele não substitui os testes reais dos provedores e não contém chaves secretas.

## 1. Código e Blueprint

- Repositório: `freitaswillams1-pixel/VibePlay`
- Branch de reconstrução validada: `rebuild/fzueli-clean`
- Blueprint principal: `render.yaml` na raiz do repositório.
- Blueprint espelhado: `app/render.yaml`.
- Arquivo-fonte: `Fzueli-source-11.0.0-novo.zip`.

O build instala FFmpeg/FFprobe, extrai o pacote para `app/`, aplica os ajustes versionados em `scripts/apply-source-patches.py` e instala `app/requirements.txt`. O mesmo patch é aplicado pelo CI antes dos testes, para que a validação e a implantação usem o mesmo código. O servidor inicia com Uvicorn na porta fornecida pelo Render.

**Não mescle a branch de reconstrução em `main` nem altere o serviço de produção sem revisar a implantação e aprovar essa etapa.**

## 2. Variáveis do Render

Configure os valores secretos em **Render → serviço → Environment**. Não coloque senhas, tokens ou connection strings no GitHub, no código ou em mensagens.

| Variável | Origem / finalidade |
|---|---|
| `VIBEPLAY_ADMIN_KEY` | Chave forte do painel administrativo. O Blueprint usa `generateValue`; mantenha-a privada. |
| `SUPABASE_DB_URL` | Connection string PostgreSQL do projeto Supabase. Use a opção de pooler recomendada pelo Supabase para aplicações hospedadas e mantenha SSL conforme indicado pelo painel. |
| `R2_ACCOUNT_ID` | Identificador da conta Cloudflare que contém o bucket. |
| `R2_ACCESS_KEY_ID` | Access Key criada para o R2. |
| `R2_SECRET_ACCESS_KEY` | Secret correspondente à chave R2. |
| `R2_BUCKET_NAME` | Nome exato do bucket R2; o padrão do Blueprint é `vibeplay-media-beta`. |
| `R2_PUBLIC_BASE_URL` | Opcional. Domínio público configurado para leitura dos objetos; vazio usa URLs assinadas temporárias. |
| `R2_ENDPOINT_URL` | Opcional quando `R2_ACCOUNT_ID` está definido. |
| `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | Opcionais; necessários apenas para transmissão ao vivo. |

O Blueprint mantém `CREATOR_UPLOADS_ENABLED=false`. Não habilite uploads até que o bucket e as credenciais R2 tenham sido configurados e a conexão tenha sido testada.

## 3. Banco de dados

Sem `SUPABASE_DB_URL`, a aplicação usa SQLite local. O disco de uma instância gratuita pode ser efêmero; portanto, SQLite local não deve ser tratado como armazenamento persistente de contas, publicações ou progresso de usuários em produção.

Antes de abrir o beta, configure e valide o PostgreSQL do Supabase no Render. Não envie a connection string para o repositório.

## 4. Uploads e moderação

Os limites configurados inicialmente são:

- Até 500 MB por criador.
- Até 500 MB de armazenamento por criador.
- Até 10 minutos por vídeo.
- Até 3 envios pendentes simultâneos.
- Até 20 vídeos registrados por criador.

Os envios ficam com status `pending` e não entram no feed público até aprovação administrativa. A leitura e a publicação de comentários também exigem que o vídeo esteja aprovado. Mantenha o recurso desativado até concluir os testes do R2 e da fila de moderação.

## 5. Verificação depois da implantação

Depois de um deploy aprovado, valide:

1. `/api/health` — versão, banco, armazenamento e recursos.
2. `/api/system/readiness` — conexão real com banco e R2 e configuração de uploads.
3. Cadastro, login, sessão e feed da comunidade.
4. Catálogo, navegação, manifesto PWA e reprodução.
5. Envio de vídeo de teste, estado pendente, aprovação e reprodução após aprovação.

O teste automatizado do GitHub Actions usa banco SQLite temporário e não comprova acesso real ao Supabase, ao Cloudflare R2, ao LiveKit ou ao Render.

## 6. Estado de segurança

- Não habilite uploads antes de confirmar R2.
- Não publique credenciais em commits.
- Não use conteúdo sem direitos de distribuição, streaming, música, dublagem, legendas e uso comercial aplicáveis.
- Preserve a branch `main` até que a versão reconstruída seja revisada e a implantação de produção seja autorizada.
