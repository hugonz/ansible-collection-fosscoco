#!/usr/bin/python
# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

DOCUMENTATION = r"""
module: map
short_description: An owned map on a FOSSCOCO installation
description:
  - Makes sure an owned map exists at an address, with these owners, invited people, floor plan and rule for who may
    enter; or that there is none.
  - An owned map never expires, and its ops are its owners while they are on it, signed in.
  - Needs an installation with accounts (a sign-in method on), and a version whose admin API takes invited people and
    floor plans.
version_added: 0.1.0
author:
  - Hugo F. Gonzalez (@hugonz)
extends_documentation_fragment:
  - hugonz.fosscoco.api
options:
  name:
    description:
      - The map's address, the part after the installation's address (V(acme-hq) for V(https://office.example.com/acme-hq)).
      - Letters, digits, V(-) and V(_), up to 64; not a reserved word.
      - Another map (not owned) at this address makes the module fail; delete it in the dashboard first.
    type: str
    required: true
    aliases: [address]
  owners:
    description:
      - E-mail addresses of the owners' accounts, which must exist already (M(hugonz.fosscoco.account)).
      - Required to create the map (at least one).
      - Added to the owners the map has, unless O(purge_owners) is set.
    type: list
    elements: str
  purge_owners:
    description:
      - Make O(owners) the whole list of owners, removing any other.
    type: bool
    default: false
  invitees:
    description:
      - E-mail addresses of people invited to the map, who may enter it when it is members only. An address needs no
        account yet; its first sign-in lets it in (if the installation lets new accounts be made).
      - Added to the addresses the map has (its owners may add more in the app), unless O(purge_invitees) is set.
    type: list
    elements: str
    aliases: [members]
  purge_invitees:
    description:
      - Make O(invitees) the whole list, removing any other address, also those the owners added.
    type: bool
    default: false
  access:
    description:
      - Who may enter. V(owners) lets the owners choose in the app (open to anyone with the link, or members only);
        V(open) is always open; V(members) is always only the owners and the invited addresses.
      - Left as it is when not given; a new map starts with V(owners), and its owners' choice starts open.
      - Nobody already in the map is put out by a change.
    type: str
    choices: [owners, open, members]
  plan:
    description:
      - The floor plan's id, for example V(hq) (Headquarters), V(office) or V(campus) (University), or an uploaded one.
      - A new map without it gets the installation's default plan; an existing one keeps its plan.
      - Changing it takes everyone in the map to the lobby. Room names and topics stay with the rooms the new plan has
        too.
    type: str
  state:
    description:
      - V(absent) deletes the map for good, with its room names and topics, and disconnects anyone in it.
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
- name: Acme's office, members only
  hugonz.fosscoco.map:
    url: https://office.example.com
    admin_username: admin
    admin_password: "{{ admin_password }}"
    name: acme-hq
    plan: hq
    owners:
      - ana@acme.example
    invitees:
      - bo@acme.example
      - cy@acme.example
    access: members

- name: Exactly these owners and invited people, whatever was added in the app
  hugonz.fosscoco.map:
    name: acme-hq
    owners: [ana@acme.example, dee@acme.example]
    purge_owners: true
    invitees: "{{ staff }}"
    purge_invitees: true

- name: The map is gone
  hugonz.fosscoco.map:
    name: acme-hq
    state: absent
"""

RETURN = r"""
map:
  description: The map as it is now (in check mode, as it would be); empty when there is none.
  returned: always
  type: dict
  contains:
    name:
      description: Its address.
      type: str
      sample: acme-hq
    owners:
      description: Each owner's first address, lower case, sorted.
      type: list
      elements: str
      sample: [ana@acme.example]
    invitees:
      description: The invited addresses, lower case, sorted.
      type: list
      elements: str
      sample: [bo@acme.example, cy@acme.example]
    access:
      description: Who may enter (V(owners), V(open) or V(members)).
      type: str
      sample: members
    open:
      description: Whether anyone with the link may enter now (the owners' choice, or O(access)).
      type: bool
      sample: false
    plan:
      description: Its floor plan's id.
      type: str
      sample: hq
"""

import re

from ansible.module_utils.basic import AnsibleModule

from ..module_utils.api import Api, ApiError, api_argument_spec

SPLIT = re.compile(r"[\s,;]+")
API = "/api/admin/owned-maps"


def addresses(values: list[str] | None) -> list[str]:
    """Lower case, without repeats, in order; one entry may hold several ("a@x, b@y")."""
    out: list[str] = []
    for part in (p.lower() for v in values or [] for p in SPLIT.split(v) if p):
        if part not in out:
            out.append(part)
    return out


def view(detail: dict | None) -> dict:
    if detail is None:
        return {}
    forced = detail["access"]["forced"]
    return {
        "name": detail["id"],
        "owners": sorted(o["emails"][0] for o in detail["owners"] if o["emails"]),
        "invitees": sorted(detail["members"]),
        "access": forced or "owners",
        "open": detail["access"]["open"],
        "plan": detail["plan"],
    }


def owner_matches(owner: dict, email: str) -> bool:
    return email in (e.lower() for e in owner["emails"])


def main() -> None:
    module = AnsibleModule(
        argument_spec=api_argument_spec() | dict(
            name=dict(type="str", required=True, aliases=["address"]),
            owners=dict(type="list", elements="str"),
            purge_owners=dict(type="bool", default=False),
            invitees=dict(type="list", elements="str", aliases=["members"]),
            purge_invitees=dict(type="bool", default=False),
            access=dict(type="str", choices=["owners", "open", "members"]),
            plan=dict(type="str"),
            state=dict(type="str", choices=["present", "absent"], default="present"),
        ),
        supports_check_mode=True,
    )
    p = module.params
    name = p["name"].strip()
    owners = addresses(p["owners"])
    invitees = addresses(p["invitees"])

    api = Api(module)
    api.sign_in()
    try:
        current = api.call("GET", f"{API}/{name}")
    except ApiError as e:
        if e.status != 404:
            api.fail(e, f"Can't read /{name}")
        current = None
        try:
            api.call("GET", API)   # 404 here too: the installation has no owned maps at all
        except ApiError as e2:
            if e2.status == 404:
                api.fail_msg("This installation has no owned maps (they need accounts: a sign-in method on).")
            api.fail(e2, "Can't list the owned maps")
    if current is not None and "members" not in current:
        api.fail_msg("This installation's version can't report invited people or floor plans (update it).")
    before = view(current)

    if p["state"] == "absent":
        if current is not None and not module.check_mode:
            try:
                api.call("DELETE", f"{API}/{name}")
            except ApiError as e:
                api.fail(e, f"Can't delete /{name}")
        api.exit(changed=current is not None, map={}, diff={"before": before, "after": {}})

    if current is None:
        if not owners:
            api.fail_msg(f"/{name} doesn't exist yet: give at least one owner to create it.")
        after = {"name": name, "owners": sorted(owners), "invitees": sorted(invitees),
                 "access": p["access"] or "owners", "open": p["access"] != "members", "plan": p["plan"]}
        if not module.check_mode:
            body = {"id": name, "owners": owners}
            if p["plan"] is not None:
                body["plan"] = p["plan"]
            try:
                api.call("POST", API, body)
            except ApiError as e:
                api.fail(e, f"Can't create /{name}")
            change = {}
            if invitees:
                change["members"] = invitees
            if p["access"] not in (None, "owners"):
                change["access"] = p["access"]
            try:
                after = view(api.call("PATCH", f"{API}/{name}", change) if change else api.call("GET", f"{API}/{name}"))
            except ApiError as e:
                api.fail(e, f"Created /{name}, but can't set who may enter it")
        api.exit(changed=True, map=after, diff={"before": {}, "after": after})

    # It exists: only what differs goes in one request (the server refuses all of it or does all of it).
    change: dict = {}
    after = dict(before)
    have = current["owners"]
    missing = [e for e in owners if not any(owner_matches(o, e) for o in have)]
    kept = [o for o in have if not p["purge_owners"] or any(owner_matches(o, e) for e in owners)]
    if missing or len(kept) != len(have):
        if p["purge_owners"] and not owners:
            api.fail_msg("An owned map needs at least one owner: purge_owners with no owners would leave none.")
        wanted = [o["emails"][0] for o in kept if o["emails"]] + missing
        change["owners"] = wanted
        after["owners"] = sorted({w.lower() for w in wanted})
    wanted_invitees = invitees if p["purge_invitees"] else sorted(set(current["members"]) | set(invitees))
    if p["invitees"] is not None or p["purge_invitees"]:
        if sorted(wanted_invitees) != sorted(current["members"]):
            change["members"] = sorted(wanted_invitees)
            after["invitees"] = sorted(wanted_invitees)
    if p["access"] is not None and p["access"] != before["access"]:
        change["access"] = p["access"]
        after["access"] = p["access"]
        if p["access"] != "owners":
            after["open"] = p["access"] == "open"
    if p["plan"] is not None and p["plan"] != before["plan"]:
        change["plan"] = p["plan"]
        after["plan"] = p["plan"]

    if not change:
        api.exit(changed=False, map=before, diff={"before": before, "after": before})
    if not module.check_mode:
        try:
            after = view(api.call("PATCH", f"{API}/{name}", change))
        except ApiError as e:
            api.fail(e, f"Can't change /{name}", change=change)
    api.exit(changed=True, map=after, diff={"before": before, "after": after})


if __name__ == "__main__":
    main()
