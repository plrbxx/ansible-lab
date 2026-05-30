# Documentacao Do Ansible No Lab EVE-NG

Data: 2026-05-30

Ambiente documentado:

- Maquina host: `192.168.118.1`
- VMware Workstation Pro com rede NAT
- Gateway NAT do VMware: `192.168.118.2`
- EVE-NG executando o laboratorio de redes
- Windows Server com Active Directory
- Ubuntu Server com GLPI, Zabbix, Grafana, VS Code Server e Ansible
- Control node Ansible no lab: `172.19.0.4/27`
- MikroTik2 gerenciado por Ansible: `172.19.0.5/27`
- Gateway do MikroTik2 dentro do lab: `172.19.0.1`

## 1. Objetivo Desta Documentacao

Esta documentacao explica para que serve o Ansible, como ele e usado no
laboratorio e como ele esta acessando e configurando o MikroTik2.

O foco e deixar claro:

- O que e Ansible.
- Por que usar Ansible em redes e servidores.
- Como o projeto local esta organizado.
- Como o Ansible acessa o MikroTik2 via SSH.
- Quais permissoes foram preparadas no RouterOS.
- Como os playbooks funcionam.
- Como aplicar, validar e repetir uma configuracao.
- O que pode ou nao ser revertido automaticamente.
- Como fazer rollback seguro no lab.

## 2. O Que E Ansible

Ansible e uma ferramenta de automacao. Ela permite descrever o estado desejado
de servidores, firewalls, roteadores, switches, aplicacoes e servicos em
arquivos de texto, normalmente escritos em YAML.

Em vez de entrar manualmente em cada equipamento e digitar comandos, voce cria
um playbook e executa esse playbook a partir de um servidor de controle.

Exemplos de tarefas que podem ser automatizadas:

- Criar usuarios.
- Configurar enderecos IP.
- Ajustar rotas.
- Ativar ou desativar servicos.
- Aplicar regras de firewall.
- Instalar pacotes.
- Reiniciar servicos.
- Coletar informacoes de inventario.
- Padronizar configuracoes em varios dispositivos.
- Validar se um ambiente esta funcionando.

## 3. Por Que Usar Ansible No Nosso Lab

No laboratorio atual existem varios componentes:

- Host fisico ou maquina principal em `192.168.118.1`.
- VMware Workstation Pro fornecendo NAT via `192.168.118.2`.
- EVE-NG hospedando a topologia.
- Servidores Windows e Linux.
- Equipamentos de rede como FortiGate e MikroTik.
- Servicos de monitoramento e gestao como Zabbix, Grafana e GLPI.

Conforme o laboratorio cresce, configurar tudo manualmente passa a ter riscos:

- Esquecer um comando.
- Digitar um IP errado.
- Nao saber exatamente o que foi alterado.
- Dificultar a repeticao do mesmo procedimento em outro equipamento.
- Nao ter um historico claro de configuracoes.
- Nao saber se uma configuracao foi aplicada com sucesso.

Com Ansible, o procedimento fica documentado como codigo. O playbook mostra o
que sera feito, em qual host sera aplicado e qual resultado esperamos.

## 4. Conceitos Basicos Do Ansible

### 4.1 Control Node

Control node e a maquina onde o Ansible e executado.

No nosso caso, o control node esta no Ubuntu Server do laboratorio, onde tambem
existem servicos como VS Code Server, Zabbix, Grafana e outros componentes.

E a partir desse servidor que executamos comandos como:

```bash
.venv/bin/ansible --version
.venv/bin/ansible-inventory --graph
.venv/bin/ansible-playbook playbooks/check.yml
```

### 4.2 Managed Node

Managed node e o equipamento ou servidor gerenciado pelo Ansible.

No nosso exemplo, o MikroTik2 e um managed node. Ele nao precisa ter Ansible
instalado. O Ansible acessa o RouterOS remotamente via SSH.

### 4.3 Inventory

Inventory e o arquivo que lista os hosts gerenciados.

No projeto atual, o inventario principal e:

```text
inventory/hosts.yml
```

Trecho atual do inventario para o MikroTik2:

```yaml
all:
  children:
    mikrotiks:
      hosts:
        mikrotik2:
          ansible_host: 172.19.0.5
          ansible_user: ansible
```

Isso diz ao Ansible:

- Existe um host chamado `mikrotik2`.
- O IP real dele e `172.19.0.5`.
- O usuario usado para login e `ansible`.

### 4.4 Group Vars

Group vars sao variaveis aplicadas a um grupo de hosts.

No nosso projeto, as variaveis dos MikroTiks ficam em:

```text
group_vars/mikrotiks.yml
```

Conteudo atual:

```yaml
ansible_connection: ansible.netcommon.network_cli
ansible_network_os: community.routeros.routeros
ansible_network_cli_ssh_type: paramiko
ansible_ssh_common_args: "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"
```

Significado:

- `ansible_connection`: usa conexao de rede, nao shell Linux comum.
- `ansible_network_os`: informa que o equipamento e RouterOS.
- `ansible_network_cli_ssh_type`: usa Paramiko para SSH com senha.
- `ansible_ssh_common_args`: ignora host key checking no lab.

Observacao importante: desativar host key checking facilita testes em lab, mas
nao e a melhor pratica para producao.

### 4.5 Collections

Collections sao pacotes de modulos Ansible.

Neste projeto usamos, entre outras:

- `ansible.netcommon`
- `community.routeros`
- `fortinet.fortios`
- `community.general`

Para MikroTik, a principal collection usada e:

```text
community.routeros
```

O modulo usado nos playbooks atuais e:

```text
community.routeros.command
```

Ele envia comandos RouterOS pela sessao SSH.

### 4.6 Playbook

Playbook e um arquivo YAML com uma lista de tarefas.

Exemplo:

```yaml
- name: Consultar identidade do MikroTik RouterOS
  hosts: mikrotiks
  connection: ansible.netcommon.network_cli
  gather_facts: false
  tasks:
    - name: Ler identidade configurada
      community.routeros.command:
        commands:
          - /system identity print
```

Esse playbook acessa os MikroTiks do inventario e executa o comando:

```routeros
/system identity print
```

### 4.7 Idempotencia

Idempotencia significa que voce pode executar o mesmo playbook varias vezes e,
se a configuracao ja estiver correta, nada novo sera alterado.

Isso e muito importante para automacao.

No playbook `mikrotik2_internet.yml`, por exemplo, as tarefas verificam se algo
precisa mudar antes de alterar o RouterOS. A ultima execucao validada terminou
com:

```text
ok=9 changed=0 unreachable=0 failed=0
```

Isso indica que o playbook foi repetido e nao precisou alterar nada.

## 5. Estrutura Do Projeto Ansible

O projeto esta em:

```text
/home/pablo/ansible-lab
```

Arquivos e diretorios principais:

```text
ansible.cfg
inventory/hosts.yml
group_vars/mikrotiks.yml
group_vars/fortigates.yml
playbooks/check.yml
playbooks/mikrotik_identity.yml
playbooks/mikrotik2_internet.yml
playbooks/mikrotik2_firewall_basic.yml
requirements.yml
collections/
.venv/
docs/
```

### 5.1 ansible.cfg

Define configuracoes padrao do Ansible:

- Inventario padrao.
- Caminho das roles.
- Caminho das collections.
- Desativacao de retry files.
- Timeout.

Trecho importante:

```ini
[defaults]
inventory = inventory/hosts.yml
roles_path = roles
collections_path = collections
host_key_checking = False
```

### 5.2 .venv

O Ansible foi instalado em um ambiente Python isolado:

```text
.venv/
```

Assim nao depende da instalacao global do sistema operacional.

### 5.3 requirements.yml

Lista as collections necessarias.

Para instalar ou atualizar:

```bash
.venv/bin/ansible-galaxy collection install -r requirements.yml -p collections
```

## 6. Como Usar O Ansible No Lab

### 6.1 Entrar No Projeto

```bash
cd /home/pablo/ansible-lab
```

### 6.2 Ativar O Ambiente Virtual

```bash
source .venv/bin/activate
```

Tambem e possivel chamar o Ansible diretamente:

```bash
.venv/bin/ansible --version
```

### 6.3 Verificar A Versao

```bash
.venv/bin/ansible --version
```

No ambiente atual:

```text
ansible-core 2.21.0
```

### 6.4 Ver O Inventario

```bash
.venv/bin/ansible-inventory --graph
```

Resultado esperado:

```text
@all:
  |--@ungrouped:
  |  |--localhost
  |--@fortigates:
  |--@mikrotiks:
  |  |--mikrotik2
```

### 6.5 Validar Sintaxe De Um Playbook

Antes de aplicar qualquer configuracao:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --syntax-check
```

Se estiver correto, o Ansible mostra:

```text
playbook: playbooks/mikrotik2_internet.yml
```

### 6.6 Executar Um Playbook Com Senha Via Prompt

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-pass
```

O Ansible solicitara a senha do usuario `ansible` do RouterOS.

### 6.7 Executar Com Ansible Vault

O recomendado e guardar a senha no Vault, nao em texto puro.

Criar arquivo criptografado:

```bash
.venv/bin/ansible-vault create group_vars/mikrotiks/vault.yml
```

Conteudo dentro do Vault:

```yaml
ansible_password: "senha-do-routeros"
```

Executar com Vault:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-vault-pass
```

## 7. Como O Ansible Acessa O MikroTik2

O MikroTik2 esta no EVE-NG e foi preparado para aceitar SSH a partir do control
node Ansible.

### 7.1 Dados De Acesso

No inventario:

```yaml
mikrotik2:
  ansible_host: 172.19.0.5
  ansible_user: ansible
```

Nas variaveis do grupo `mikrotiks`:

```yaml
ansible_connection: ansible.netcommon.network_cli
ansible_network_os: community.routeros.routeros
ansible_network_cli_ssh_type: paramiko
```

O fluxo e:

```text
Ansible control node 172.19.0.4
        |
        | SSH porta 22
        v
MikroTik2 172.19.0.5
```

### 7.2 Por Que SSH

Neste lab usamos SSH porque:

- O RouterOS aceita comandos CLI via SSH.
- Nao precisa habilitar API do MikroTik.
- E simples para comecar.
- Funciona bem com `community.routeros.command`.

### 7.3 Paramiko

O ambiente usa:

```yaml
ansible_network_cli_ssh_type: paramiko
```

Motivo: o pacote `sshpass` nao esta instalado no servidor, mas o Python tem
Paramiko disponivel dentro do ambiente virtual. Assim o Ansible consegue fazer
login com senha.

## 8. Configuracao Basica Feita No MikroTik2

O MikroTik2 recebeu uma configuracao inicial para permitir gerenciamento por
Ansible.

### 8.1 Identidade

```routeros
/system identity set name=MK2-ANSIBLE
```

Isso facilita identificar o equipamento.

### 8.2 Interface

A interface de uplink foi renomeada para indicar conexao com o MikroTik
principal:

```routeros
/interface ethernet set [find default-name=ether1] name="ether1 - UPLINK-MK1"
```

### 8.3 IP De Gerenciamento

```routeros
/ip address add address=172.19.0.5/27 interface="ether1 - UPLINK-MK1" comment="MGMT Ansible"
```

Esse e o IP usado pelo Ansible.

### 8.4 Rota Default

```routeros
/ip route add dst-address=0.0.0.0/0 gateway=172.19.0.1
```

O gateway `172.19.0.1` e o caminho do MikroTik2 para sair pela rede do lab.

### 8.5 DNS

```routeros
/ip dns set servers=172.19.0.3,8.8.8.8 allow-remote-requests=no
```

O DNS `172.19.0.3` pode ser o DNS interno do laboratorio. O `8.8.8.8` fica como
resolucao publica.

## 9. Permissoes E Seguranca Do Acesso Ansible

### 9.1 Usuario Ansible

Foi criado um usuario especifico:

```routeros
/user add name=ansible group=full password="<senha-no-vault>"
```

Nao e recomendado documentar senha real em texto puro.

No lab o usuario esta no grupo `full` porque os playbooks fazem alteracoes de:

- IP.
- Rotas.
- DNS.
- Firewall.
- Servicos.

Em ambiente de producao, o ideal e estudar um grupo com permissoes minimas
necessarias.

### 9.2 SSH Restrito Ao Control Node

O SSH do MikroTik2 foi liberado na porta 22 apenas para o IP do control node:

```routeros
/ip service set ssh disabled=no port=22 address=172.19.0.4/32
```

Isso significa:

- O Ansible em `172.19.0.4` pode acessar.
- Outro host da rede nao deve conseguir abrir SSH no MikroTik2.

Se o control node mudar de IP, esta regra precisa ser atualizada.

### 9.3 Servicos Desativados

Servicos inseguros ou desnecessarios foram desativados:

```routeros
/ip service set telnet disabled=yes
/ip service set ftp disabled=yes
/ip service set www disabled=yes
/ip service set www-ssl disabled=yes
/ip service set api disabled=yes
/ip service set api-ssl disabled=yes
```

Motivo:

- Reduzir superficie de ataque.
- Evitar protocolos sem uso no lab.
- Forcar o gerenciamento via SSH controlado.

## 10. Playbook De Identidade

Arquivo:

```text
playbooks/mikrotik_identity.yml
```

Objetivo: testar se o Ansible consegue acessar o MikroTik e executar comando.

Execucao:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik_identity.yml --ask-pass
```

Esse playbook executa:

```routeros
/system identity print
```

Se funcionar, significa que:

- Inventario esta correto.
- SSH esta acessivel.
- Usuario e senha funcionam.
- Collection RouterOS esta funcionando.
- O Ansible esta usando `network_cli` corretamente.

## 11. Playbook De Internet Do MikroTik2

Arquivo:

```text
playbooks/mikrotik2_internet.yml
```

Objetivo: corrigir e validar a saida de internet do MikroTik2.

### 11.1 Problema Encontrado

Antes da correcao, o MikroTik2 tinha configuracoes antigas:

- IP `192.168.118.129/24` na interface de uplink.
- Rota default ativa via `192.168.118.2`.
- DHCP client recebendo informacoes da rede NAT do VMware.

Isso fazia o MikroTik2 alcancar `172.19.0.1`, mas nao sair para a internet.

Teste antes da correcao:

```text
ping 172.19.0.1 -> OK
ping 8.8.8.8    -> timeout
ping google.com -> timeout
```

### 11.2 O Que O Playbook Faz

O playbook:

- Desativa DHCP client no uplink para evitar rota default errada.
- Remove endereco antigo da rede `192.168.118.0/24`.
- Garante IP fixo `172.19.0.5/27`.
- Remove rota default antiga via `192.168.118.2`.
- Garante rota default via `172.19.0.1`.
- Remove rotas default duplicadas para o mesmo gateway.
- Configura DNS.
- Valida conectividade.

### 11.3 Variaveis Principais

```yaml
mikrotik2_uplink_interface: "ether1 - UPLINK-MK1"
mikrotik2_lab_address: "172.19.0.5/27"
mikrotik2_lab_gateway: "172.19.0.1"
mikrotik2_dns_servers: "172.19.0.3,8.8.8.8"
mikrotik2_stale_gateway: "192.168.118.2"
```

### 11.4 Como Executar

Com senha no prompt:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-pass
```

Com Vault:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-vault-pass
```

### 11.5 Resultado Validado

Depois da aplicacao, o MikroTik2 ficou com:

```text
IP: 172.19.0.5/27
Gateway: 172.19.0.1
DNS: 172.19.0.3,8.8.8.8
```

Validacao feita no proprio RouterOS:

```text
ping 172.19.0.1   -> 3/3 OK
ping 8.8.8.8      -> 3/3 OK
ping google.com   -> 3/3 OK
```

A ultima execucao terminou com:

```text
ok=9 changed=0 unreachable=0 failed=0
```

Isso mostra que o estado atual ja esta correto.

## 12. Playbook De Firewall Basico

Arquivo:

```text
playbooks/mikrotik2_firewall_basic.yml
```

Objetivo: aplicar um firewall basico de teste no MikroTik2.

### 12.1 Address Lists Criadas

```text
ANSIBLE-MGMT -> 172.19.0.4/32
ANSIBLE-LAB  -> 172.19.0.0/27
```

`ANSIBLE-MGMT` representa o control node Ansible.

`ANSIBLE-LAB` representa a rede do laboratorio.

### 12.2 Regras Input

O chain `input` protege o trafego destinado ao proprio MikroTik.

Regras planejadas:

- Aceitar conexoes `established`, `related` e `untracked`.
- Derrubar conexoes `invalid`.
- Permitir ICMP da rede do lab.
- Permitir SSH na porta 22 apenas a partir do control node.
- Derrubar o restante do trafego para o proprio MikroTik.

### 12.3 Regras Forward

O chain `forward` trata trafego que atravessa o roteador.

O playbook faz apenas higiene basica:

- Aceita conexoes `established`, `related` e `untracked`.
- Derruba conexoes `invalid`.

Ele nao aplica drop final em `forward`, para nao quebrar o laboratorio durante
os testes.

### 12.4 Como Executar

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_firewall_basic.yml --ask-pass
```

Ou com Vault:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_firewall_basic.yml --ask-vault-pass
```

### 12.5 Como As Regras Sao Identificadas

As regras gerenciadas possuem comentario com prefixo:

```text
ANSIBLE-MK2
```

Isso facilita localizar, revisar e remover apenas o que foi criado pelo Ansible.

## 13. Como Validar O MikroTik2

### 13.1 Validar Pelo Ansible

```bash
.venv/bin/ansible-playbook playbooks/mikrotik_identity.yml --ask-pass
```

### 13.2 Validar Internet

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-pass
```

No fim, o playbook mostra:

- Endereco IP.
- Rota default.
- Ping para `172.19.0.1`.
- Ping para `8.8.8.8`.
- Ping para `google.com`.

### 13.3 Validar Manualmente No RouterOS

No terminal do MikroTik2:

```routeros
/ip address print
/ip route print
/ip dns print
/ping 172.19.0.1 count=3
/ping 8.8.8.8 count=3
/ping google.com count=3
```

## 14. Podemos Reverter As Configuracoes?

Resposta curta: sim, mas o Ansible nao cria rollback automatico sozinho.

O Ansible aplica o estado desejado. Para reverter, precisamos de uma destas
opcoes:

- Snapshot do EVE-NG ou da VM.
- Backup/export do RouterOS antes da alteracao.
- Playbook de rollback.
- Comandos manuais de reversao.

### 14.1 O Que E Facil Reverter

Configuracoes criadas com comentario padronizado sao faceis de remover.

Exemplo:

```routeros
/ip route remove [find where comment="ANSIBLE-MK2 internet default route"]
```

Regras de firewall gerenciadas:

```routeros
/ip firewall filter remove [find where comment~"^ANSIBLE-MK2"]
/ip firewall address-list remove [find where comment~"^ANSIBLE-MK2"]
```

### 14.2 O Que Exige Cuidado

Algumas tarefas removeram configuracoes antigas:

- IP `192.168.118.129/24`.
- Rota default via `192.168.118.2`.
- DHCP client ativo no uplink.

Essas configuracoes podem ser recriadas, mas o Ansible nao "lembra" delas
automaticamente se nao houver backup.

Por isso, antes de mudancas maiores, faca backup.

### 14.3 Backup Recomendado Antes De Playbooks

No RouterOS:

```routeros
/export file=before-ansible
```

Ou exportar em texto:

```routeros
/export terse
```

Via Ansible:

```bash
.venv/bin/ansible mikrotik2 \
  -m community.routeros.command \
  -a '{"commands":["/export terse"]}' \
  --ask-pass
```

### 14.4 Rollback Manual Da Saida De Internet

Se for necessario voltar para a configuracao antiga, os comandos seriam parecidos
com estes:

```routeros
/ip route remove [find where comment="ANSIBLE-MK2 internet default route"]
/ip address add address=192.168.118.129/24 interface="ether1 - UPLINK-MK1"
/ip route add dst-address=0.0.0.0/0 gateway=192.168.118.2
```

Se existir DHCP client desativado:

```routeros
/ip dhcp-client enable [find where interface="ether1 - UPLINK-MK1"]
```

Observacao: voltar para a configuracao antiga pode trazer de volta o problema de
internet no MikroTik2. Use rollback apenas se esse for o objetivo.

### 14.5 Melhor Metodo De Reversao No Lab

Para laboratorio, o metodo mais seguro e:

1. Criar snapshot no EVE-NG ou backup/export do RouterOS.
2. Executar o playbook.
3. Validar.
4. Se algo der errado, voltar snapshot ou restaurar export.

## 15. Boas Praticas Para O Lab

### 15.1 Nunca Salvar Senhas Em Texto Puro

Evite colocar senhas em:

- `inventory/hosts.yml`
- `group_vars/mikrotiks.yml`
- README
- Documentacao

Use:

```bash
.venv/bin/ansible-vault create group_vars/mikrotiks/vault.yml
```

### 15.2 Sempre Rodar Syntax Check

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --syntax-check
```

### 15.3 Comecar Com Um Host

Antes de aplicar em varios equipamentos, teste em um unico host:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --limit mikrotik2 --ask-pass
```

### 15.4 Usar Comentarios Nos Objetos Criados

Comentarios como `ANSIBLE-MK2` ajudam a identificar o que foi criado por
automacao.

### 15.5 Validar Depois De Aplicar

Sempre validar:

- IP.
- Rota.
- DNS.
- Ping para gateway.
- Ping para internet.
- Resolucao de nome.

### 15.6 Cuidado Com Check Mode

O modulo `community.routeros.command` envia comandos CLI ao RouterOS. Nem sempre
o modo `--check` representa fielmente o que aconteceria.

Para RouterOS, prefira:

- Playbooks idempotentes.
- Backups antes de mudancas.
- Validacao depois de aplicar.

## 16. Troubleshooting

### 16.1 Permission Denied

Possiveis causas:

- Senha errada.
- Usuario `ansible` nao existe.
- SSH nao esta liberado para o IP do control node.
- O IP do control node mudou.

Verificar no MikroTik:

```routeros
/user print
/ip service print
```

### 16.2 Erro De Network OS

Mensagem parecida:

```text
Unable to automatically determine host network os
```

Verifique se existe:

```yaml
ansible_network_os: community.routeros.routeros
```

### 16.3 Erro De Temporary Directory

Mensagem parecida:

```text
Failed to create temporary directory
```

Isso indica que o Ansible tentou tratar o RouterOS como Linux comum.

Corrigir garantindo:

```yaml
connection: ansible.netcommon.network_cli
ansible_network_os: community.routeros.routeros
```

### 16.4 Ping Para Gateway Funciona, Internet Nao

Possiveis causas:

- Rota default errada.
- Gateway sem NAT.
- DHCP client criando rota indesejada.
- IP antigo concorrendo na interface.
- Firewall bloqueando saida.

No caso do MikroTik2, a causa era rota default antiga via `192.168.118.2`.

### 16.5 Ping Para 8.8.8.8 Funciona, Nome Nao Resolve

Problema de DNS.

Verificar:

```routeros
/ip dns print
```

Corrigir:

```routeros
/ip dns set servers=172.19.0.3,8.8.8.8
```

## 17. Fluxo Recomendado Para Novas Automacoes

1. Entender a configuracao manual desejada.
2. Testar os comandos manualmente em um equipamento de laboratorio.
3. Criar playbook pequeno.
4. Rodar `--syntax-check`.
5. Fazer backup/export do equipamento.
6. Executar com `--limit` em um unico host.
7. Validar o resultado.
8. Rodar novamente para confirmar `changed=0`.
9. Documentar o procedimento.
10. So depois expandir para outros hosts.

## 18. Resumo Do Estado Atual Do MikroTik2

Estado validado em 2026-05-30:

```text
Hostname RouterOS: MK2-ANSIBLE
Host no Ansible: mikrotik2
IP Ansible: 172.19.0.5/27
Control node permitido no SSH: 172.19.0.4/32
Interface uplink: ether1 - UPLINK-MK1
Gateway default: 172.19.0.1
DNS: 172.19.0.3,8.8.8.8
SSH: habilitado na porta 22
Telnet/FTP/WWW/API: desativados
Internet: validada com ping para 8.8.8.8 e google.com
```

## 19. Comandos Mais Usados

Entrar no projeto:

```bash
cd /home/pablo/ansible-lab
```

Ver versao:

```bash
.venv/bin/ansible --version
```

Ver inventario:

```bash
.venv/bin/ansible-inventory --graph
```

Validar sintaxe:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --syntax-check
```

Testar identidade:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik_identity.yml --ask-pass
```

Corrigir/validar internet:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-pass
```

Aplicar firewall basico:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_firewall_basic.yml --ask-pass
```

Executar usando Vault:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-vault-pass
```

## 20. Conclusao

O Ansible agora serve como ponto central de automacao do laboratorio. Ele permite
transformar configuracoes manuais do MikroTik, FortiGate e servidores em
arquivos versionaveis, repetiveis e auditaveis.

No caso do MikroTik2, o Ansible ja foi usado para:

- Registrar o host no inventario.
- Acessar o RouterOS via SSH.
- Corrigir a rota de internet.
- Configurar DNS.
- Validar conectividade.
- Preparar um playbook de firewall basico.

O proximo passo recomendado e sempre manter backups ou snapshots antes de
mudancas maiores e evoluir os playbooks aos poucos, mantendo cada alteracao
documentada e testada.
