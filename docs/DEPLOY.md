# Deploy na EC2 (instância dedicada, temporária)

Desenho: **uma instância só para o projeto**, com Docker. A máquina não instala Python nem constrói imagens: baixa as prontas do GHCR (repositório público, sem login).

## 1. Criar a instância (console AWS)

| Item | Valor |
|---|---|
| AMI | Ubuntu Server 24.04 LTS |
| Tipo | `t3.medium` (2 vCPU, 4 GB) |
| Disco | 20 GB gp3 |
| Par de chaves | o seu (para o SSH de manutenção) |
| Security Group | 80 (HTTP) de qualquer lugar; 22 (SSH) de qualquer lugar **enquanto o CD usar SSH** |
| Dados do usuário | colar o conteúdo de [`infra/ec2-user-data.sh`](../infra/ec2-user-data.sh) |

Depois de criada, associe um **Elastic IP** (o endereço não muda se a máquina reiniciar).

O script instala Docker e o Compose, cria 2 GB de swap, limita os logs dos containers e cria `~/assistente-concurso/.env`. Acompanhe com `sudo tail -f /var/log/bootstrap-assistente.log`.

## 2. Chave do modelo (uma vez, por SSH)

```bash
ssh ubuntu@<ELASTIC_IP>
nano ~/assistente-concurso/.env     # preencher OPENROUTER_API_KEY
```

A chave fica só nesse arquivo (modo 600). Defina também um **limite de gasto** na conta do OpenRouter: o app é público e sem login.

## 3. Chave de deploy e secrets do GitHub

Crie uma chave SSH **só para o deploy**:

```bash
ssh-keygen -t ed25519 -f deploy_key -N "" -C "deploy-assistente"
ssh-copy-id -i deploy_key.pub ubuntu@<ELASTIC_IP>     # ou cole deploy_key.pub em ~/.ssh/authorized_keys
```

No GitHub: Settings → Environments → **producao** → adicionar:

| Tipo | Nome | Valor |
|---|---|---|
| Secret | `EC2_HOST` | o Elastic IP |
| Secret | `EC2_USER` | `ubuntu` |
| Secret | `EC2_SSH_KEY` | conteúdo de `deploy_key` (privada) |

Para a avaliação manual, adicione o secret de repositório `OPENROUTER_API_KEY`.

Se os pacotes do GHCR nascerem privados, abra cada um (perfil → Packages → Package settings) e mude a visibilidade para **Public**.

## 4. O que acontece a cada push na `main`

1. O CI roda (`ci.yml`): lint, testes, build das imagens, gitleaks.
2. O `cd.yml` publica `backend` e `frontend` no GHCR (tags `latest` e SHA do commit).
3. Copia o `docker-compose.yml` para a EC2 e roda `docker compose pull && up -d` com a tag do commit.
4. Smoke test em `http://127.0.0.1/api/health`; o deploy falha se não responder.

A aplicação fica em `http://<ELASTIC_IP>/`.

## 5. Operação

```bash
cd ~/assistente-concurso
docker compose ps
docker compose logs -f backend
TAG=<sha-anterior> docker compose up -d           # rollback para um commit anterior
```

Dados (SQLite e Chroma) ficam no volume `dados` e sobrevivem às atualizações. Backup:

```bash
docker run --rm -v assistente-concurso_dados:/data -v "$PWD":/bak alpine tar czf /bak/dados.tgz -C /data .
```

## 6. Encerramento (depois da apresentação)

1. Baixar o backup dos dados, se quiserem guardar.
2. Terminar a instância e **liberar o Elastic IP** (IP sem uso é cobrado).
3. Apagar a chave de deploy do GitHub (secret `EC2_SSH_KEY`) e revogar a chave da conta do OpenRouter.
