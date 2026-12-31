#!/usr/bin/python
# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

DOCUMENTATION = r"""
module: account_info
short_description: Information about the accounts of a FOSSCOCO installation
description:
  - Lists the installation's accounts, or those with an address that matches O(filter); changes nothing.
  - Unlike M(hugonz.fosscoco.account), it can return several accounts with one address (made by different sign-in
    methods before the installation joined them), with their ids, to tell them apart.
  - An installation without accounts (no sign-in method on) has none to list.
version_added: 0.3.0
author:
  - Hugo F. Gonzalez (@hugonz)
extends_documentation_fragment:
  - hugonz.fosscoco.api
options:
  filter:
    description:
      - Only accounts with an address that matches it. Case doesn't count.
      - An address (V(ana@example.com)) matches that address.
      - A domain (V(example.com) or V(@example.com)) matches every address at that domain, not at its subdomains.
      - When left out, every account.
    type: str
attributes:
  check_mode:
    description: Can run in check mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: N/A
    details: It changes nothing.
"""

EXAMPLES = r"""
- name: The accounts at our domain
  hugonz.fosscoco.account_info:
    url: https://office.example.com
    admin_username: admin
    admin_password: "{{ admin_password }}"
    filter: example.com
  register: ours

- name: Their names
  ansible.builtin.debug:
    msg: "{{ ours.accounts | map(attribute='display_name') }}"

- name: Every account with Ana's address (several, if she made more than one)
  hugonz.fosscoco.account_info:
    filter: ana@example.com
  register: ana

- name: Only one may remain
  ansible.builtin.assert:
    that: ana.accounts | length <= 1
    fail_msg: "Several accounts: {{ ana.accounts | map(attribute='id') | join(', ') }}"
"""

RETURN = r"""
accounts:
  description: The accounts that match, by their first address, then by id. Empty when none does.
  returned: always
  type: list
  elements: dict
  contains:
    id:
      description: The account's id (the dashboard shows it too).
      type: str
      sample: 3f2b9c1e0d4a
    display_name:
      description: Its display name.
      type: str
      sample: Ana Pérez
    created_at:
      description: When it was made (UTC, ISO 8601).
      type: str
      sample: "2026-12-23T18:04:11+00:00"
    emails:
      description: Its addresses (one per sign-in method that has one), lower case.
      type: list
      elements: str
      sample: [ana@example.com]
    sign_in_methods:
      description: How it signs in, oldest first.
      type: list
      elements: dict
      contains:
        method:
          description: V(email) (a code sent to the address) or V(google).
          type: str
          sample: google
        email:
          description: The method's address, lower case; null when it has none.
          type: str
          sample: ana@example.com
        verified:
          description: Whether the address is proven (an e-mail code, or Google's verified address).
          type: bool
          sample: true
        since:
          description: When the method was added (UTC, ISO 8601).
          type: str
          sample: "2026-12-23T18:04:11+00:00"
    sessions:
      description: How many browsers are signed in to it.
      type: int
      sample: 2
    last_seen:
      description: The last time one of those browsers was seen (UTC, ISO 8601); null with no session.
      type: str
      sample: "2026-12-29T09:12:40+00:00"
    online:
      description: Where it is right now.
      type: list
      elements: dict
      contains:
        map:
          description: The map's address.
          type: str
          sample: acme
        room:
          description: The room it is in.
          type: str
          sample: lobby
"""

from datetime import datetime, timezone

from ansible.module_utils.basic import AnsibleModule

from ..module_utils.api import Api, ApiError, api_argument_spec


def matcher(text: str | None):
    """A test for one address, from the filter: an address matches itself, a
    domain (with or without "@") every address at it. None: every address."""
    if text is None:
        return lambda email: True
    text = text.strip().lower()
    local, at, domain = text.rpartition("@") if "@" in text else ("", "", text)
    if not domain or "@" in local:
        raise ValueError(f"Not an address or a domain: {text!r}.")
    if local:
        return lambda email: email == text
    return lambda email: email.rpartition("@")[2] == domain


def when(timestamp: float | None) -> str | None:
    return None if timestamp is None else datetime.fromtimestamp(timestamp, timezone.utc).isoformat(timespec="seconds")


def view(account: dict) -> dict:
    identities = account.get("identities", [])
    sessions = account.get("sessions", [])
    return {
        "id": account["id"],
        "display_name": account["display_name"],
        "created_at": when(account.get("created_at")),
        "emails": sorted({i["email"].lower() for i in identities if i.get("email")}),
        "sign_in_methods": [{
            "method": i["provider"],
            "email": i["email"].lower() if i.get("email") else None,
            "verified": bool(i.get("verified")),
            "since": when(i.get("created_at")),
        } for i in identities],
        "sessions": len(sessions),
        "last_seen": when(max((s["last_seen"] for s in sessions), default=None)),
        "online": [{"map": o["map_id"], "room": o["room"]} for o in account.get("online", [])],
    }


def select(accounts: list[dict], text: str | None) -> list[dict]:
    """The views of the accounts with an address that matches, in a stable order."""
    matches = matcher(text)
    found = [view(a) for a in accounts]
    found = [a for a in found if any(matches(e) for e in a["emails"])] if text is not None else found
    return sorted(found, key=lambda a: (a["emails"][:1], a["id"]))


def main() -> None:
    module = AnsibleModule(
        argument_spec=api_argument_spec() | dict(filter=dict(type="str")),
        supports_check_mode=True,
    )
    try:
        matcher(module.params["filter"])
    except ValueError as e:
        module.fail_json(msg=str(e))

    api = Api(module)
    api.sign_in()
    try:
        accounts = api.call("GET", "/api/admin/accounts")["accounts"]
    except ApiError as e:
        api.fail(e, "Can't list the accounts")
    api.exit(changed=False, accounts=select(accounts, module.params["filter"]))


if __name__ == "__main__":
    main()
