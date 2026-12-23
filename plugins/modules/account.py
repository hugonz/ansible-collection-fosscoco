#!/usr/bin/python
# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

DOCUMENTATION = r"""
module: account
short_description: An account on a FOSSCOCO installation
description:
  - Makes sure a person has an account, found by its e-mail address, with this display name; or that there is none.
  - Its person signs in with that address, by e-mail code, or with a Google account whose verified address it is.
  - Needs an installation with accounts (a sign-in method on).
version_added: 0.1.0
author:
  - Hugo F. Gonzalez (@hugonz)
extends_documentation_fragment:
  - hugonz.fosscoco.api
options:
  email:
    description:
      - The account's e-mail address. Case doesn't count.
    type: str
    required: true
  display_name:
    description:
      - The name shown for the account (up to 24 characters).
      - Required to create the account. When given for an existing one, it is renamed if it differs (seen in maps from
        their next join). When left out, an existing account keeps its name.
    type: str
  state:
    description:
      - V(absent) deletes the account for good, with its sessions and picture; the owned maps it owned stay, owned by
        the others.
    type: str
    choices: [present, absent]
    default: present
attributes:
  check_mode:
    description: Can run in check mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
"""

EXAMPLES = r"""
- name: Ana has an account
  hugonz.fosscoco.account:
    url: https://office.example.com
    admin_username: admin
    admin_password: "{{ admin_password }}"
    email: ana@example.com
    display_name: Ana Pérez

- name: Several accounts, the connection given once
  module_defaults:
    group/hugonz.fosscoco.api:
      url: https://office.example.com
      admin_username: admin
      admin_password: "{{ admin_password }}"
  block:
    - name: Owners have accounts
      hugonz.fosscoco.account:
        email: "{{ item.email }}"
        display_name: "{{ item.name }}"
      loop: "{{ owners }}"

- name: Bo's account is gone
  hugonz.fosscoco.account:
    email: bo@example.com
    state: absent
"""

RETURN = r"""
account:
  description: The account as it is now; empty when there is none.
  returned: always
  type: dict
  contains:
    id:
      description: The account's id.
      type: str
      sample: 3f2b9c1e0d4a
    display_name:
      description: Its display name.
      type: str
      sample: Ana Pérez
    emails:
      description: Its addresses (one per sign-in method that has one), lower case.
      type: list
      elements: str
      sample: [ana@example.com]
"""

from ansible.module_utils.basic import AnsibleModule

from ..module_utils.api import Api, ApiError, api_argument_spec


def view(account: dict | None) -> dict:
    if account is None:
        return {}
    emails = sorted({(i.get("email") or "").lower() for i in account.get("identities", []) if i.get("email")})
    return {"id": account["id"], "display_name": account["display_name"], "emails": emails}


def find(api: Api, email: str) -> dict | None:
    accounts = api.call("GET", "/api/admin/accounts")["accounts"]
    found = [a for a in accounts if email in view(a)["emails"]]
    if len(found) > 1:
        api.fail_msg(f"Several accounts have the address {email}: settle it in the dashboard.")
    return found[0] if found else None


def main() -> None:
    module = AnsibleModule(
        argument_spec=api_argument_spec() | dict(
            email=dict(type="str", required=True),
            display_name=dict(type="str"),
            state=dict(type="str", choices=["present", "absent"], default="present"),
        ),
        supports_check_mode=True,
    )
    email = module.params["email"].strip().lower()
    name = module.params["display_name"]
    name = name.strip() if name is not None else None
    state = module.params["state"]

    api = Api(module)
    api.sign_in()
    try:
        current = find(api, email)
    except ApiError as e:
        api.fail(e, "Can't list the accounts")
    before = view(current)

    if state == "absent":
        if current is None:
            api.exit(changed=False, account={}, diff={"before": {}, "after": {}})
        if not module.check_mode:
            try:
                api.call("DELETE", f"/api/admin/accounts/{current['id']}")
            except ApiError as e:
                api.fail(e, f"Can't delete the account of {email}")
        api.exit(changed=True, account={}, diff={"before": before, "after": {}})

    if current is None:
        if not name:
            api.fail_msg(f"{email} has no account yet: give display_name to create it.")
        after = {"id": None, "display_name": name, "emails": [email]}
        if not module.check_mode:
            try:
                made = api.call("POST", "/api/admin/accounts", {"email": email, "display_name": name})
            except ApiError as e:
                if e.status == 404:
                    e.detail = "this installation has no accounts (no sign-in method is on)"
                api.fail(e, f"Can't create an account for {email}")
            after = {"id": made["id"], "display_name": made["display_name"], "emails": [made["email"]]}
        api.exit(changed=True, account=after, diff={"before": {}, "after": after})

    if name is None or name == current["display_name"]:
        api.exit(changed=False, account=before, diff={"before": before, "after": before})
    after = before | {"display_name": name}
    if not module.check_mode:
        try:
            renamed = api.call("PATCH", f"/api/admin/accounts/{current['id']}", {"display_name": name})
        except ApiError as e:
            if e.status == 405:
                e.detail = "this installation's version can't rename accounts (update it)"
            api.fail(e, f"Can't rename the account of {email}")
        after = before | {"display_name": renamed["display_name"]}
    api.exit(changed=True, account=after, diff={"before": before, "after": after})


if __name__ == "__main__":
    main()
