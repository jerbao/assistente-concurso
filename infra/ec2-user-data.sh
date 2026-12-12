#!/bin/bash
# Bootstrap da EC2 (Ubuntu 24.04). Cole em "Detalhes avançados > Dados do usuário" ao criar a instância.
# Roda uma vez, como root. Log em /var/log/bootstrap-assistente.log.
# NÃO coloque chaves aqui: o user-data fica legível nos metadados da instância.
set -euxo pipefail
exec > >(tee -a /var/log/bootstrap-assistente.log) 2>&1

USUARIO=ubuntu
PASTA=/home/$USUARIO/assistente-concurso
IMAGEM_BASE=ghcr.io/jerbao/assistente-concurso

# 1) Docker Engine + plugin Compose (repositório oficial)
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
systemctl enable --now docker
usermod -aG docker "$USUARIO"

# 2) Swap de 2 GB (rede de segurança contra falta de memória)
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# 3) Rotação dos logs dos containers (evita encher o disco)
cat > /etc/docker/daemon.json <<'JSON'
{ "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "3" } }
JSON
systemctl restart docker

# 4) Pasta do app e .env com tudo, menos a chave (preencher por SSH)
install -d -o "$USUARIO" -g "$USUARIO" "$PASTA"
cat > "$PASTA/.env" <<ENV
OPENROUTER_API_KEY=
MODELO=openrouter:google/gemma-4-26b-a4b-it
ARQUITETURA=agente
MAX_TOKENS_SAIDA=4096
PORTA_HTTP=80
IMAGEM_BASE=$IMAGEM_BASE
TAG=latest
ENV
chown "$USUARIO:$USUARIO" "$PASTA/.env"
chmod 600 "$PASTA/.env"

echo "Bootstrap concluído."
