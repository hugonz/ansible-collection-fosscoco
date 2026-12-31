#!/usr/bin/python
# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

DOCUMENTATION = r"""
module: map_info
short_description: Information about the maps of a FOSSCOCO installation
description:
  - Lists the installation's maps, owned or not, or those whose name matches O(filter); changes nothing.
  - For an owned map, also what M(hugonz.fosscoco.map) manages; its owners, invited addresses, who may enter and
    its floor plan.
version_added: 0.3.0
author:
  - Hugo F. Gonzalez (@hugonz)
extends_documentation_fragment:
  - hugonz.fosscoco.api
options:
  filter:
    description:
      - Only maps whose name (the part of its address after the installation's) matches it. Case counts, as in the
        installation, where V(FCI) and V(fci) are two maps.
      - A name (V(acme-hq)) matches that map.
      - A pattern, with V(*) for any characters and V(?) for one (V(acme-*)), matches every map whose name fits it.
      - When left out, every map.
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
- name: Our team's maps
  hugonz.fosscoco.map_info:
    url: https://office.example.com
    admin_username: admin
    admin_password: "{{ admin_password }}"
    filter: acme-*
  register: ours

- name: Who owns each
  ansible.builtin.debug:
    msg: "{{ item.name }}: {{ item.owners | join(', ') }}"
  loop: "{{ ours.maps | selectattr('owned') }}"
  loop_control:
    label: "{{ item.name }}"

- name: Is anyone in acme-hq?
  hugonz.fosscoco.map_info:
    filter: acme-hq
  register: hq
"""

RETURN = r"""
maps:
  description: The maps that match, by name. Empty when none does.
  returned: always
  type: list
  elements: dict
  contains:
    name:
      description: Its address, the part after the installation's.
      type: str
      sample: acme-hq
    owned:
      description: Whether it is an owned map (one that M(hugonz.fosscoco.map) manages); the others are made by
        whoever opens their address, and are deleted some time after they empty.
      type: bool
      sample: true
    created_at:
      description: When it was made (UTC, ISO 8601).
      type: str
      sample: "2026-12-23T18:04:11+00:00"
    empty_since:
      description: Since when nobody is in it (UTC, ISO 8601); null while someone is.
      type: str
      sample: null
    rooms:
      description: How many rooms it has.
      type: int
      sample: 9
    people:
      description: Who is in it now.
      type: list
      elements: dict
      contains:
        name:
          description: Their display name.
          type: str
          sample: Ana Pérez
        room:
          description: The room they are in.
          type: str
          sample: lobby
        guest:
          description: Whether they came as a guest (just a name, no account).
          type: bool
          sample: false
        op:
          description: Whether they are one of the map's ops (an owned map's owners).
          type: bool
          sample: true
    owners:
      description: An owned map's owners, each by their first address, lower case, sorted; empty for the others.
      type: list
      elements: str
      sample: [ana@acme.example]
    invitees:
      description: An owned map's invited addresses, lower case, sorted; empty for the others.
      type: list
      elements: str
      sample: [bo@acme.example]
    access:
      description: An owned map's who may enter (V(owners), V(open) or V(members)), as M(hugonz.fosscoco.map) sets
        it; null for the others.
      type: str
      sample: members
    open:
      description: Whether anyone with the link may enter now; true for maps that are not owned.
      type: bool
      sample: false
    plan:
      description: An owned map's floor plan; null for the others.
      type: str
      sample: hq
"""

import re
from datetime import datetime, timezone
from fnmatch import fnmatchcase

from ansible.module_utils.basic import AnsibleModule

from ..module_utils.api import Api, ApiError, api_argument_spec
from ..module_utils.owned_maps import API, view as owned_view

# A map's name: letters, digits, - and _, up to 64 (the installation's rule); a pattern adds * and ?.
PATTERN = re.compile(r"[A-Za-z0-9_*?-]{1,64}")


def matcher(text: str | None):
    """A test for one map name, from the filter: a name matches itself, a
    pattern (* and ?) every name that fits it. None: every name."""
    if text is None:
        return lambda name: True
    text = text.strip()
    if not PATTERN.fullmatch(text):
        raise ValueError(f"Not a map name or a pattern of one (letters, digits, -, _, * and ?): {text!r}.")
    return lambda name: fnmatchcase(name, text)


def when(timestamp: float | None) -> str | None:
    return None if timestamp is None else datetime.fromtimestamp(timestamp, timezone.utc).isoformat(timespec="seconds")


def view(listed: dict, owned: dict | None) -> dict:
    """One map from the admin API's list, with its owned map's detail if it has one."""
    extra = owned_view(owned) if owned else {}
    return {
        "name": listed["id"],
        "owned": bool(listed.get("owned")),
        "created_at": when(listed.get("created_at")),
        "empty_since": when(listed.get("empty_since")),
        "rooms": listed.get("rooms", 0),
        "people": [{"name": p["name"], "room": p["room"], "guest": not p.get("account_id"), "op": bool(p.get("op"))}
                   for p in listed.get("people", [])],
        "owners": extra.get("owners", []),
        "invitees": extra.get("invitees", []),
        "access": extra.get("access"),
        "open": extra.get("open", True),
        "plan": extra.get("plan"),
    }


def matching(maps: list[dict], text: str | None) -> list[dict]:
    """The listed maps whose name matches, by name."""
    matches = matcher(text)
    return sorted((m for m in maps if matches(m["id"])), key=lambda m: m["id"])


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
        listed = matching(api.call("GET", "/api/admin/maps")["maps"], module.params["filter"])
    except ApiError as e:
        api.fail(e, "Can't list the maps")
    result = []
    for m in listed:
        detail = None
        if m.get("owned"):
            try:
                detail = api.call("GET", f"{API}/{m['id']}")
            except ApiError as e:
                if e.status != 404:   # deleted since it was listed: shown as it was listed
                    api.fail(e, f"Can't read /{m['id']}")
        result.append(view(m, detail))
    api.exit(changed=False, maps=result)


if __name__ == "__main__":
    main()
