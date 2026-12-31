# hugonz.fosscoco

An Ansible collection to manage a [FOSSCOCO](https://github.com/hugonz/fosscoco)
installation (a self-hostable virtual office) through its admin API: its
accounts, its owned maps and its site-wide settings, from playbooks, with
check and diff modes.

## Modules

| Module | What it manages |
|---|---|
| `hugonz.fosscoco.account` | An account, found by its e-mail address: created with a display name, renamed, or deleted. |
| `hugonz.fosscoco.account_info` | The accounts, or those with an address or at a domain: their ids, names, addresses, sign-in methods, sessions and where they are. Changes nothing. |
| `hugonz.fosscoco.map` | An owned map at an address: its owners, invited addresses, who may enter, its floor plan; or deleted. |
| `hugonz.fosscoco.map_info` | The maps, or those with a name or whose name fits a pattern (`acme-*`): who is in each and, for owned maps, their owners, invited addresses, access and plan. Changes nothing. |
| `hugonz.fosscoco.configure_instance` | Any of the site-wide settings of the admin dashboard: the site's name, guests, people per map, who may create accounts and maps, the default floor plan, the theme, kept chat, cameras. |

Each module's documentation, with every option and its values:
`ansible-doc hugonz.fosscoco.<module>`.

## Requirements

- ansible-core 2.16 or later.
- A FOSSCOCO installation with an administrator (`python -m fosscoco.admin create <name>`
  on the server). The modules sign in as that administrator; every change is in
  the installation's admin log under its name.
- Accounts and owned maps need those features on in the installation; a module
  asked for something the installation doesn't have fails, saying so.

The modules run where Ansible runs (usually `delegate_to: localhost`) and
talk to the installation's HTTPS address. They need nothing beyond
ansible-core.

## Installing

From this repository:

```sh
ansible-galaxy collection install git+https://github.com/hugonz/ansible-collection-fosscoco.git
```

or in a `requirements.yml`:

```yaml
collections:
  - name: https://github.com/hugonz/ansible-collection-fosscoco.git
    type: git
    version: main
```

## Using it

```yaml
- name: Configure the office
  hosts: localhost
  gather_facts: false
  module_defaults:
    group/hugonz.fosscoco.api:   # the connection, once for every module
      url: https://office.example.com
      admin_username: admin
      admin_password: "{{ vault_fosscoco_admin_password }}"
  tasks:
    - name: Only signed-in people, accounts for our domain only
      hugonz.fosscoco.configure_instance:
        settings:
          site_name: Acme Office
          guests: false
          account_creation: domains
          allowed_account_domains: [acme.com]

    - name: Ana has an account
      hugonz.fosscoco.account:
        email: ana@acme.com
        display_name: Ana Pérez

    - name: The team's map, Ana owns it
      hugonz.fosscoco.map:
        name: acme-hq
        owners: [ana@acme.com]
        plan: hq
```

The connection options can also come from the environment:
`FOSSCOCO_URL`, `FOSSCOCO_ADMIN_USERNAME`, `FOSSCOCO_ADMIN_PASSWORD`.
Keep the password in Ansible Vault or the environment, never in a playbook.

## Developing

The repository is the collection, so `ansible-test` needs it checked out
under a path ending in `ansible_collections/hugonz/fosscoco`:

```sh
git clone https://github.com/hugonz/ansible-collection-fosscoco.git ansible_collections/hugonz/fosscoco
cd ansible_collections/hugonz/fosscoco
ansible-test sanity --venv --requirements
ansible-test units --venv --requirements
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [changelog](CHANGELOG.md).

## License

GNU General Public License v3.0 or later; see [LICENSE](LICENSE).
