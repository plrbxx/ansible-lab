# Ansible Lab

Control node Ansible para automacao futura de FortiGate e MikroTik.

## Ambiente

- Ansible fica isolado em `.venv/`.
- Colecoes ficam em `collections/`.
- Inventario principal: `inventory/hosts.yml`.
- Exemplos de hosts: `inventory/hosts.example.yml`.

## Documentacao

- PDF do estudo: `docs/ANSIBLE_LAB_MIKROTIK.pdf`
- Apresentacao HTML: `docs/apresentacao_ansible_mikrotik2.html`
- Fonte da apresentacao: `docs/APRESENTACAO_ANSIBLE_MIKROTIK2.md`
- Dashboard Grafana do AD via Zabbix: `docs/grafana_ad_zabbix_dashboard.json`

## Uso rapido

```bash
source .venv/bin/activate
ansible --version
ansible-inventory --graph
ansible-playbook playbooks/check.yml
```

Para instalar ou atualizar as colecoes:

```bash
.venv/bin/ansible-galaxy collection install -r requirements.yml -p collections
```

## Segredos

Nao salve senhas ou tokens em texto puro. Use Ansible Vault:

```bash
mkdir -p group_vars/fortigates group_vars/mikrotiks
.venv/bin/ansible-vault create group_vars/fortigates/vault.yml
.venv/bin/ansible-vault create group_vars/mikrotiks/vault.yml
```

Variaveis esperadas:

- FortiGate: `fortios_access_token`
- MikroTik via SSH: `ansible_password`

## Primeiros testes

Depois de adicionar hosts reais ao inventario:

```bash
.venv/bin/ansible-playbook playbooks/fortigate_status.yml --ask-vault-pass
.venv/bin/ansible-playbook playbooks/mikrotik_identity.yml --ask-vault-pass
```

Para aplicar o firewall basico de teste no MikroTik2:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_firewall_basic.yml --ask-pass
```

Para corrigir/validar a saida de internet do MikroTik2:

```bash
.venv/bin/ansible-playbook playbooks/mikrotik2_internet.yml --ask-pass
```

Ou salve `ansible_password` com Ansible Vault em `group_vars/mikrotiks/vault.yml`
e execute com `--ask-vault-pass`.
