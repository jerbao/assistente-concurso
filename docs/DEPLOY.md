# Deploy no Kubernetes

Desenho: o CI publica as imagens no GHCR (público, o cluster baixa sem credencial) e troca os
digests num repositório GitOps separado, de onde o ArgoCD aplica no cluster. Nenhum acesso ao
cluster sai do GitHub.

```mermaid
flowchart LR
    P[push na main] --> CI[ci.yml: lint, testes, imagens, gitleaks]
    P --> CD[cd.yml: publica no GHCR]
    CD --> M[commit do digest no repositório de manifestos]
    M --> A[ArgoCD]
    A --> K[namespace assistente-concurso]
    U[navegador] --> F[frontend nginx] --> B[backend FastAPI]
```

## O que roda no cluster

| Recurso | O quê |
|---|---|
| `Deployment/frontend` + `Service/frontend:80` | nginx com a SPA; repassa `/api/` para o backend, como no compose |
| `Deployment/backend` + `Service/backend:8000` | FastAPI, 1 réplica, `strategy: Recreate` |
| `PersistentVolumeClaim/dados` (5Gi) | SQLite e Chroma em `/data`; sobrevive a cada deploy |
| `NetworkPolicy` | só o frontend fala com o backend; o backend sai só para a internet (sem rede local nem cluster) |
| `Secret/assistente-concurso` | as variáveis do environment `producao` do GitHub, seladas pelo CD |

O backend roda uma réplica só porque SQLite e Chroma não aceitam dois processos escrevendo no mesmo
arquivo. Sem o Secret o pod sobe e o `/api/health` responde; só as chamadas ao modelo falham.

## Configuração (environment `producao` do GitHub)

O environment é a única fonte da configuração do app. A cada deploy o CD lê os valores, sela com o
certificado público do cluster (o `sealed-secrets/cert.pem` do repositório de manifestos) e grava o
`SealedSecret` lá. O backend reinicia sozinho quando algum valor muda. Para aplicar uma mudança sem
push, rode o CD à mão (Actions → CD → Run workflow).

| Tipo | Nome | Obrigatório |
|---|---|---|
| Secret | `MANIFESTOS_REPO` (`dono/repositorio` dos manifestos) | sim |
| Secret | `MANIFESTOS_DEPLOY_KEY` (chave SSH com escrita só nesse repositório) | sim |
| Secret | `OPENROUTER_API_KEY` | sim |
| Secret | `OPENAI_API_KEY`, `TAVILY_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | não |
| Variable | `MODELO`, `MODELO_EMBEDDING`, `ARQUITETURA`, `BUSCA_WEB`, `MAX_TOKENS_SAIDA`, `LANGFUSE_BASE_URL` | não |

Valor vazio fica de fora e o backend usa o padrão do código. A avaliação manual (`avaliacao.yml`)
usa a mesma `OPENROUTER_API_KEY`.

Defina um **limite de gasto** na conta do OpenRouter: o app é público e sem login.

## O que acontece a cada push na `main`

1. O CI roda (`ci.yml`): lint, testes, build das imagens, gitleaks.
2. O `cd.yml` publica `backend` e `frontend` no GHCR (tags `latest` e SHA do commit).
3. Troca as linhas `digest:` em `assistente-concurso/kustomization.yaml` do repositório de
   manifestos e faz o commit lá.
4. O ArgoCD aplica; o pod novo só recebe tráfego depois que `/health` responde.

Rollback: `git revert` do commit `chore(assistente-concurso): image …` no repositório de manifestos.

## Limites conhecidos

- A extração de edital é síncrona e pode levar minutos. Um proxy na frente com timeout menor (a
  Cloudflare corta em 100 s) devolve erro antes de ela terminar.
- O `limit_req` do nginx (10 req/s em `/api/`) conta pelo IP de quem conecta nele. Atrás de um
  proxy reverso, é um limite só, somado entre todos os usuários.

## Operação

```bash
kubectl -n assistente-concurso get pods
kubectl -n assistente-concurso logs deploy/backend -f
kubectl -n assistente-concurso exec deploy/backend -- tar czf - -C /data . > dados.tgz   # backup
```

## Rodar local com as imagens publicadas

```bash
cp .env.example .env        # preencha OPENROUTER_API_KEY
docker compose pull && docker compose up -d
```
