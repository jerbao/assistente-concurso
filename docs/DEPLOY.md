# Deploy na EC2

A EC2 só precisa de **Docker + plugin Compose**. Não instala Python nem constrói nada: baixa as imagens prontas do GHCR.

## Uma vez, na EC2

```bash
mkdir -p ~/assistente-concurso && cd ~/assistente-concurso
nano .env      # copie de .env.example: OPENROUTER_API_KEY, PORTA_HTTP (se a 8080 estiver ocupada)
```

Se as imagens do GHCR estiverem privadas (padrão em repositório privado):

```bash
echo <TOKEN_COM_read:packages> | docker login ghcr.io -u <usuario-github> --password-stdin
```

Se estiverem públicas (repositório público, pacote com visibilidade pública), não precisa de login.

## Uma vez, no GitHub (Settings → Environments → `producao`)

| Tipo | Nome | Valor |
|---|---|---|
| Secret | `EC2_HOST` | IP ou DNS da EC2 |
| Secret | `EC2_USER` | usuário SSH (ex.: `ubuntu`, `ec2-user`) |
| Secret | `EC2_SSH_KEY` | chave privada dedicada ao deploy (conteúdo do `.pem`/chave) |
| Variable (opcional) | `EC2_PASTA` | pasta na EC2 (padrão `assistente-concurso`) |

No Security Group da EC2, libere a porta SSH (22) e a `PORTA_HTTP` escolhida.
Para a avaliação manual, adicione o secret `OPENROUTER_API_KEY` no repositório.

## O que acontece a cada push na `main`

1. CI roda (`ci.yml`).
2. `cd.yml` constrói e publica `backend` e `frontend` no GHCR (tags `latest` e SHA do commit).
3. Copia o `docker-compose.yml` para a EC2, executa `docker compose pull && up -d` com a tag do commit.
4. Smoke test em `http://127.0.0.1:<porta>/api/health`; falha o deploy se não responder.

## Operação

```bash
cd ~/assistente-concurso
docker compose ps
docker compose logs -f backend
docker compose pull && docker compose up -d      # atualizar manualmente
TAG=<sha-anterior> docker compose up -d          # rollback para um commit anterior
```

Dados (SQLite e Chroma) ficam no volume `dados` e sobrevivem a atualizações. Backup:

```bash
docker run --rm -v assistente-concurso_dados:/data -v "$PWD":/bak alpine tar czf /bak/dados.tgz -C /data .
```

> [!NOTE]
> O Chroma e o runtime de embeddings consomem memória. Em instâncias de 1 GB (t2/t3.micro) vale ativar swap; 2 GB é confortável.
