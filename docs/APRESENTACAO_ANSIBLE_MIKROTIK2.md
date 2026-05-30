# Estudos De Ansible No Lab EVE-NG

## Slide 1 - Tema

Estudos de Ansible no lab EVE-NG

Exemplo pratico: MikroTik2 gerenciado por playbooks.

Ambiente:

- Host: `192.168.118.1`
- VMware NAT: `192.168.118.2`
- Control node Ansible: `172.19.0.4`
- MikroTik2: `172.19.0.5`
- Gateway do lab: `172.19.0.1`

---

## Slide 2 - Objetivo Do Estudo

Entender como o Ansible ajuda a transformar configuracoes manuais em processos
repetiveis, auditaveis e documentados.

No estudo atual usamos Ansible para:

- Acessar o MikroTik2 via SSH.
- Corrigir a rota de internet.
- Configurar DNS.
- Preparar firewall basico.
- Validar conectividade.
- Documentar comandos e playbooks.

---

## Slide 3 - O Que E Ansible

Ansible e uma ferramenta de automacao.

Ele permite descrever o estado desejado de servidores, roteadores, firewalls e
aplicacoes usando arquivos YAML chamados playbooks.

Com Ansible, em vez de digitar comandos manualmente em cada equipamento, criamos
um procedimento versionavel e executavel.

---

## Slide 4 - Por Que Usar No Nosso Lab

O laboratorio possui varios componentes:

- Windows Server com Active Directory.
- Ubuntu Server com GLPI, Zabbix, Grafana e VS Code Server.
- EVE-NG com equipamentos de rede.
- MikroTik e FortiGate para estudos de redes e seguranca.

Com Ansible conseguimos padronizar alteracoes e repetir configuracoes com menos
risco de erro.

---

## Slide 5 - Topologia Usada No Exemplo

Fluxo principal:

```text
Host 192.168.118.1
        |
VMware NAT 192.168.118.2
        |
EVE-NG
        |
MikroTik principal 172.19.0.1
        |
Rede do lab 172.19.0.0/27
        |
Ansible 172.19.0.4  --->  MikroTik2 172.19.0.5
```

O Ansible acessa o MikroTik2 por SSH na porta 22.

---

## Slide 6 - Estrutura Do Projeto

Arquivos principais:

```text
ansible.cfg
inventory/hosts.yml
group_vars/mikrotiks.yml
playbooks/mikrotik_identity.yml
playbooks/mikrotik2_internet.yml
playbooks/mikrotik2_firewall_basic.yml
docs/
```

O projeto fica em:

```text
/home/pablo/ansible-lab
```

---

## Slide 7 - Inventario Do MikroTik2

O host `mikrotik2` esta declarado em `inventory/hosts.yml`:

```yaml
mikrotik2:
  ansible_host: 172.19.0.5
  ansible_user: ansible
```

Isso diz ao Ansible:

- Nome logico: `mikrotik2`.
- IP real: `172.19.0.5`.
- Usuario de acesso: `ansible`.

---

## Slide 8 - Conexao RouterOS

As variaveis do grupo ficam em `group_vars/mikrotiks.yml`:

```yaml
ansible_connection: ansible.netcommon.network_cli
ansible_network_os: community.routeros.routeros
ansible_network_cli_ssh_type: paramiko
```

O Ansible usa a collection `community.routeros` para enviar comandos RouterOS
pela sessao SSH.

---

## Slide 9 - Permissoes No MikroTik2

Configuracoes preparadas no RouterOS:

```routeros
/user add name=ansible group=full password="<senha-no-vault>"
/ip service set ssh disabled=no port=22 address=172.19.0.4/32
```

O SSH foi limitado ao control node `172.19.0.4/32`.

Servicos desnecessarios foram desativados:

```routeros
/ip service set telnet disabled=yes
/ip service set ftp disabled=yes
/ip service set www disabled=yes
/ip service set api disabled=yes
```

---

## Slide 10 - Primeiro Teste

Playbook:

```text
playbooks/mikrotik_identity.yml
```

Comando executado no RouterOS:

```routeros
/system identity print
```

Execucao:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik_identity.yml --ask-pass
```

Esse teste confirma acesso, usuario, senha, SSH e collection RouterOS.

---

## Slide 11 - Problema Encontrado

O MikroTik2 nao tinha internet.

Sintoma:

```text
ping 172.19.0.1 -> OK
ping 8.8.8.8    -> timeout
ping google.com -> timeout
```

Causa encontrada:

- IP antigo `192.168.118.129/24`.
- Rota default antiga via `192.168.118.2`.
- DHCP client interferindo no uplink.

---

## Slide 12 - Playbook De Internet

Playbook:

```text
playbooks/mikrotik2_internet.yml
```

Ele garante:

- DHCP client desativado no uplink.
- IP correto `172.19.0.5/27`.
- Rota default via `172.19.0.1`.
- DNS `172.19.0.3,8.8.8.8`.
- Remocao de rotas duplicadas.
- Validacao com ping.

---

## Slide 13 - Resultado Da Correcao

Estado final validado:

```text
IP: 172.19.0.5/27
Gateway: 172.19.0.1
DNS: 172.19.0.3,8.8.8.8
```

Validacao:

```text
ping 172.19.0.1   -> 3/3 OK
ping 8.8.8.8      -> 3/3 OK
ping google.com   -> 3/3 OK
```

Segunda execucao:

```text
ok=9 changed=0 failed=0
```

---

## Slide 14 - Firewall Basico

Playbook:

```text
playbooks/mikrotik2_firewall_basic.yml
```

Regras principais no chain `input`:

- Aceitar conexoes estabelecidas.
- Derrubar conexoes invalidas.
- Permitir ICMP da rede do lab.
- Permitir SSH apenas de `172.19.0.4/32`.
- Derrubar o restante para o proprio MikroTik.

As regras usam comentario com prefixo `ANSIBLE-MK2`.

---

## Slide 15 - Reversao E Seguranca

Ansible nao cria rollback automatico sozinho.

Formas recomendadas de reversao:

- Snapshot no EVE-NG.
- Export do RouterOS antes da mudanca.
- Playbook de rollback.
- Remocao manual por comentario.

Exemplo:

```routeros
/ip firewall filter remove [find where comment~"^ANSIBLE-MK2"]
/ip route remove [find where comment="ANSIBLE-MK2 internet default route"]
```

---

## Slide 16 - Comandos Do Dia A Dia

```bash
cd /home/pablo/ansible-lab
.venv/bin/ansible --version
.venv/bin/ansible-inventory --graph
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --syntax-check
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-pass
.venv/bin/ansible-playbook playbooks/mikrotik2_firewall_basic.yml --ask-pass
```

Para senhas, usar Ansible Vault:

```bash
.venv/bin/ansible-vault create group_vars/mikrotiks/vault.yml
```

---

## Slide 17 - Conclusao

O estudo mostrou que o Ansible pode ser usado como base de automacao do lab.

Com ele conseguimos:

- Documentar a configuracao como codigo.
- Repetir procedimentos.
- Validar resultados.
- Reduzir erro manual.
- Preparar o caminho para automatizar outros ativos, como FortiGate e servidores.

Proximo passo: criar playbooks por funcao e manter backups antes de mudancas
maiores.
