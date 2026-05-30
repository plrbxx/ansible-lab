# Analise Inicial Do Servidor

Data da analise: 2026-05-30.

## Sistema

- Hostname: `wazuh-srv`
- SO: Ubuntu 24.04.4 LTS
- Kernel: 6.8.0-117-generic
- CPU: 2 vCPU
- Memoria: 3.8 GiB total, cerca de 1.8 GiB disponivel no momento da analise
- Swap: 2.9 GiB total
- Disco raiz: 14 GiB total, 11 GiB usados, 2.7 GiB livres

## Docker

Containers em execucao no momento da analise:

- `grafana` em `grafana/grafana:latest`, porta `3000`
- `zabbix-web` em `zabbix/zabbix-web-nginx-pgsql:latest`, porta `8080`
- `zabbix-server` em `zabbix/zabbix-server-pgsql:latest`, porta `10051`
- `zabbix-postgres` em `postgres:15`

O GLPI nao apareceu na listagem atual de containers do Docker, nem em execucao nem parado.
Tambem nao apareceu imagem Docker de GLPI na listagem local.

Portas TCP expostas no host:

- `22`: SSH
- `3000`: Grafana
- `8080`: Zabbix Web
- `10051`: Zabbix Server
- Portas locais do VS Code Server em `127.0.0.1`

## VS Code Server

O VS Code Server esta ativo no usuario `pablo`, em `/home/pablo/.vscode-server`.

## Observacoes

- O pacote `python3-venv` nao esta instalado no sistema.
- `sudo` solicita senha, entao a instalacao do Ansible foi feita localmente no projeto.
- O disco esta com 80% de uso; vale acompanhar antes de adicionar muitos containers, imagens ou backups locais.

## Ansible Instalado

- `ansible-core`: 2.21.0
- Colecoes instaladas no projeto:
  - `ansible.netcommon`: 8.5.2
  - `ansible.utils`: 6.0.2
  - `community.general`: 13.0.1
  - `community.routeros`: 3.20.0
  - `fortinet.fortios`: 2.5.1

Espaco usado pelo projeto apos a instalacao:

- `.venv`: 76 MB
- `collections`: 60 MB
