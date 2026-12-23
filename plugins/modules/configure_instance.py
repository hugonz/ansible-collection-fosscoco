#!/usr/bin/python
# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

DOCUMENTATION = r"""
module: configure_instance
short_description: A FOSSCOCO installation's site-wide settings
description:
  - Sets any of the site-wide settings an administrator can change in the admin dashboard, through its admin API.
  - Give only the settings to set; the others are left as they are. Each is read first and changed only if it differs.
  - Some settings exist only where their optional feature is in the installation and on. Setting one the installation
    doesn't have fails, saying so.
  - A setting fixed by the server's configuration (its C(FOSSCOCO_*) environment variable) can't be changed here; asking
    for its current value is fine, asking for another fails, naming the variable.
  - Settings that only the server's configuration holds (secrets, addresses, the sign-in methods) aren't here.
version_added: 0.2.0
author:
  - Hugo F. Gonzalez (@hugonz)
extends_documentation_fragment:
  - hugonz.fosscoco.api
options:
  settings:
    description:
      - The settings to set, by name. Any number of them, in any combination.
    type: dict
    required: true
    suboptions:
      site_name:
        description:
          - The site's own name, up to 40 characters, one line. Shown under the logo on the start screen, in page
            titles (C(Acme Office · FOSSCOCO)) and as the installed app's name.
          - V("") removes it (the product's name alone).
          - Dashboard, B(Site) tab.
        type: str
      site_description:
        description:
          - One line under the name on the start screen, up to 120 characters. V("") removes it.
          - Dashboard, B(Site) tab.
        type: str
      guests:
        description:
          - Whether people may join maps with just a name, without signing in.
          - V(false) stops new guests from joining; guests already in a map stay until they leave.
          - Only on installations with accounts (without them, guests are the only way in). Fixed by
            C(FOSSCOCO_GUESTS) when that is set.
          - Dashboard, B(Guests) tab.
        type: bool
      max_people_per_map:
        description:
          - The most people in one map at a time, from V(1) to V(10000); V(0) for no limit. A full map takes nobody new;
            owned maps have no limit.
          - Fixed by C(FOSSCOCO_MAX_PEOPLE_PER_MAP) when that is set.
          - Dashboard, B(Maps) tab.
        type: int
      account_creation:
        description:
          - Who may create an account, the first time they sign in. Existing accounts always sign in, and administrators
            can always add one.
          - V(open), anyone with an address they prove (an e-mail code, or Google's verified address).
          - V(domains), only addresses at one of O(settings.allowed_account_domains).
          - V(invited), only addresses invited to an owned map (needs owned maps).
          - V(closed), nobody (administrators add accounts).
          - Only on installations with accounts. Fixed by C(FOSSCOCO_ACCOUNT_CREATION) when that is set.
          - Dashboard, B(Accounts) tab.
        type: str
        choices: [open, domains, invited, closed]
      allowed_account_domains:
        description:
          - The allowed account domains, for O(settings.account_creation=domains), for example V(acme.com). The whole
            domain after the C(@) must match (V(acme.com) doesn't allow C(sales.acme.com)); case and a leading C(@)
            don't count.
          - The whole list, in place of the current one. Needed, not empty, while account creation is V(domains).
          - Fixed by C(FOSSCOCO_ACCOUNT_DOMAINS) when that is set.
          - Dashboard, B(Accounts) tab, B(Allowed account domains).
        type: list
        elements: str
      map_creation:
        description:
          - Who may create a map by opening a new address.
          - V(anyone), guests too. V(accounts), only people signed in. V(owned), nobody (only administrators create
            maps, as owned maps; an address with no map leads to the start page).
          - Only with owned maps (the C(map_owners) feature, with accounts). Fixed by C(FOSSCOCO_MAP_CREATION) when that is set.
          - Dashboard, B(Owned maps) tab.
        type: str
        choices: [anyone, accounts, owned]
      default_plan:
        description:
          - The floor plan new maps get, by its id. Built in, V(office), V(hq), V(campus) and V(classroom) (where the
            installation's version has them); with floor plan uploads, also those uploaded or deployed.
          - Existing maps keep theirs.
          - Dashboard, B(Floor plans) tab.
        type: str
      theme:
        description:
          - The look of every page, by its id. Built in, V(original) (the look with no theme), V(charcoal-blue),
            V(navy-orange), V(teal-desktop),
            V(aubergine-orange), V(bliss-blue) and V(high-contrast) (where the installation's version has them); with
            uploads, also those uploaded or deployed.
          - Only where themes are in the installation's image.
          - Dashboard, B(Theme) tab.
        type: str
      chat_policy:
        description:
          - Which rooms' chat is kept (its last O(settings.chat_keep) messages, for everyone who comes in) or off.
          - V(owner), owned maps' owners choose for each room (off, not kept, or kept); every other map's chat isn't kept.
          - V(all), every room's chat is kept. V(none), no chat is kept. V(off), no text chat at all.
          - Nothing is kept that the policy doesn't keep, so a change that keeps less deletes those messages at once.
          - Only with kept chat (the C(chat_history) feature, with accounts).
          - Dashboard, B(Chat) tab.
        type: str
        choices: [owner, all, none, "off"]
      chat_keep:
        description:
          - How many messages each kept room keeps, from V(10) to V(1000); the oldest go beyond it. Lowering it deletes
            those beyond the new number at once.
          - Only with kept chat (the C(chat_history) feature, with accounts).
          - Dashboard, B(Chat) tab.
        type: int
      camera_full_quality:
        description:
          - Who sends their camera in full quality (the others send a lighter version).
          - V(everyone), or V(ops), only a map's ops (its owners, on owned maps).
          - Only with cameras (the C(cameras) feature, with room audio).
          - Dashboard, B(Cameras) tab.
        type: str
        choices: [everyone, ops]
attributes:
  check_mode:
    description: Can run in check mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
"""

EXAMPLES = r"""
- name: A school's settings
  hugonz.fosscoco.configure_instance:
    url: https://school.example.com
    admin_username: admin
    admin_password: "{{ admin_password }}"
    settings:
      site_name: Escola Aberta
      site_description: Aulas ao vivo, todos os dias
      guests: false
      account_creation: domains
      allowed_account_domains: [escola.edu.br]
      map_creation: owned
      default_plan: classroom
      chat_policy: owner
      chat_keep: 200

- name: No limit on people per map, the connection from module_defaults
  module_defaults:
    group/hugonz.fosscoco.api:
      url: https://office.example.com
      admin_username: admin
      admin_password: "{{ admin_password }}"
  hugonz.fosscoco.configure_instance:
    settings:
      max_people_per_map: 0
"""

RETURN = r"""
settings:
  description:
    - Every setting this installation has, as it is now (in check mode, as it would be). Those it doesn't have are left
      out.
  returned: always
  type: dict
  sample:
    site_name: Escola Aberta
    site_description: ""
    guests: false
    max_people_per_map: 0
    account_creation: domains
    allowed_account_domains: [escola.edu.br]
    map_creation: owned
    default_plan: classroom
    theme: charcoal-blue
    chat_policy: owner
    chat_keep: 200
changed_settings:
  description: The names of the settings changed (or that would be, in check mode).
  returned: always
  type: list
  elements: str
  sample: [guests, default_plan]
"""

import re

from ansible.module_utils.basic import AnsibleModule

from ..module_utils.api import Api, ApiError, api_argument_spec

# Each part of the admin API that holds settings: its path, what needs it
# (for "this installation has no ..."), how its view reads as settings, how
# settings make the body of its PUT, and its settings' environment variables.
SECTIONS = {
    "site": dict(
        path="/api/admin/site", needs="the site's name (update the installation)",
        read=lambda v: {"site_name": v["name"], "site_description": v["description"]},
        body=lambda s: {"name": s["site_name"], "description": s["site_description"]},
        fixed={}),
    "guests": dict(
        path="/api/admin/guests", needs="a guests setting",
        read=lambda v: {"guests": v["allowed"]},
        body=lambda s: {"allowed": s["guests"]},
        fixed={"guests": "FOSSCOCO_GUESTS"}),
    "map_limit": dict(
        path="/api/admin/map-limit", needs="a limit on people per map (update the installation)",
        read=lambda v: {"max_people_per_map": v["max_people"] or 0},
        body=lambda s: {"max_people": s["max_people_per_map"] or None},
        fixed={"max_people_per_map": "FOSSCOCO_MAX_PEOPLE_PER_MAP"}),
    "account_creation": dict(
        path="/api/admin/account-creation", needs="accounts",
        read=lambda v: {"account_creation": v["mode"], "allowed_account_domains": list(v["domains"])},
        body=lambda s: {"mode": s["account_creation"], "domains": s["allowed_account_domains"]},
        fixed={"account_creation": "FOSSCOCO_ACCOUNT_CREATION", "allowed_account_domains": "FOSSCOCO_ACCOUNT_DOMAINS"}),
    "map_creation": dict(
        path="/api/admin/owned-maps/creation", needs="owned maps (the map_owners feature, with accounts)",
        read=lambda v: {"map_creation": v["value"]},
        body=lambda s: {"value": s["map_creation"]},
        fixed={"map_creation": "FOSSCOCO_MAP_CREATION"}),
    "plans": dict(
        path="/api/admin/plans", needs="a choice of floor plans (update the installation)",
        read=lambda v: {"default_plan": v["default"]},
        body=lambda s: {"default": s["default_plan"]},
        fixed={}),
    "themes": dict(
        path="/api/admin/themes", needs="themes",
        read=lambda v: {"theme": v["active"]},
        body=lambda s: {"id": s["theme"]},
        fixed={}),
    "chat": dict(
        path="/api/admin/chat", needs="kept chat (the chat_history feature, with accounts)",
        read=lambda v: {"chat_policy": v["policy"], "chat_keep": v["keep"]},
        body=lambda s: {"policy": s["chat_policy"], "keep": s["chat_keep"]},
        fixed={}),
    "cameras": dict(
        path="/api/admin/cameras", needs="cameras (the cameras feature, with room audio)",
        read=lambda v: {"camera_full_quality": v["full_quality"]},
        body=lambda s: {"full_quality": s["camera_full_quality"]},
        fixed={}),
}
SETTINGS = {
    "site_name": "site", "site_description": "site", "guests": "guests", "max_people_per_map": "map_limit",
    "account_creation": "account_creation", "allowed_account_domains": "account_creation",
    "map_creation": "map_creation", "default_plan": "plans", "theme": "themes",
    "chat_policy": "chat", "chat_keep": "chat", "camera_full_quality": "cameras",
}
SETTINGS_SPEC = dict(
    site_name=dict(type="str"),
    site_description=dict(type="str"),
    guests=dict(type="bool"),
    max_people_per_map=dict(type="int"),
    account_creation=dict(type="str", choices=["open", "domains", "invited", "closed"]),
    allowed_account_domains=dict(type="list", elements="str"),
    map_creation=dict(type="str", choices=["anyone", "accounts", "owned"]),
    default_plan=dict(type="str"),
    theme=dict(type="str"),
    chat_policy=dict(type="str", choices=["owner", "all", "none", "off"]),
    chat_keep=dict(type="int"),
    camera_full_quality=dict(type="str", choices=["everyone", "ops"]),
)


def one_line(text: str) -> str:
    return " ".join(text.split())   # what the server keeps


def domains(listed: list[str]) -> list[str]:
    """As the server keeps them: lower case, no @, no repeats, in order."""
    found: list[str] = []
    for item in listed:
        for d in re.split(r"[\s,;]+", item):
            d = d.strip().lower().lstrip("@")
            if d and d not in found:
                found.append(d)
    return found


def wanted(module) -> dict:
    """The settings asked for, as the server would keep them."""
    asked = {k: v for k, v in (module.params["settings"] or {}).items() if v is not None}
    if "site_name" in asked:
        asked["site_name"] = one_line(asked["site_name"])
    if "site_description" in asked:
        asked["site_description"] = one_line(asked["site_description"])
    if "allowed_account_domains" in asked:
        asked["allowed_account_domains"] = domains(asked["allowed_account_domains"])
    return asked


def check(api: Api, asked: dict, views: dict, current: dict) -> None:
    """Refuse here what the server would refuse, so check mode says it too."""
    checks = [
        ("site_name", lambda v: len(v) <= 40, "The site's name can have up to 40 characters."),
        ("site_description", lambda v: len(v) <= 120, "The site's description can have up to 120 characters."),
        ("max_people_per_map", lambda v: 0 <= v <= 10000,
         "max_people_per_map: a whole number from 1 to 10000, or 0 for no limit."),
        ("chat_keep", lambda v: 10 <= v <= 1000, "chat_keep: a whole number from 10 to 1000."),
        ("allowed_account_domains",
         lambda v: all(re.fullmatch(r"(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", d) for d in v),
         "allowed_account_domains: names like acme.com."),
    ]
    for name, ok, msg in checks:
        if name in asked and not ok(asked[name]):
            api.fail_msg(msg)
    if "default_plan" in asked:
        ids = [p["id"] for p in views["plans"]["plans"]]
        if asked["default_plan"] not in ids:
            api.fail_msg(f"default_plan: no floor plan {asked['default_plan']!r} here; there are {', '.join(ids)}.")
    if "theme" in asked:
        ids = [t["id"] for t in views["themes"]["themes"]]
        if asked["theme"] not in ids:
            api.fail_msg(f"theme: no theme {asked['theme']!r} here; there are {', '.join(ids)}.")
    after = current | asked
    if "account_creation" in current and after["account_creation"] == "domains" and not after["allowed_account_domains"]:
        api.fail_msg("account_creation domains needs allowed_account_domains: list at least one.")
    for name, value in asked.items():
        section = SETTINGS[name]
        variable = SECTIONS[section]["fixed"].get(name)
        if not variable or value == current[name]:
            continue
        view = views[section]
        fixed = view.get("domains_fixed") if name == "allowed_account_domains" else view.get("fixed")
        if fixed == "accounts_off":
            api.fail_msg(f"{name}: this installation has no accounts, so guests are the only way in.")
        if fixed:
            api.fail_msg(f"{name} is set by {variable} in the server's configuration: change it there.")


def main() -> None:
    module = AnsibleModule(
        argument_spec=api_argument_spec() | dict(
            settings=dict(type="dict", required=True, options=SETTINGS_SPEC),
        ),
        supports_check_mode=True,
    )
    asked = wanted(module)

    api = Api(module)
    api.sign_in()
    views: dict = {}
    for section, spec in SECTIONS.items():
        try:
            views[section] = api.call("GET", spec["path"])
        except ApiError as e:
            if e.status != 404:
                api.fail(e, f"Can't read {spec['path']}")
    current: dict = {}
    for section, view in views.items():
        current |= SECTIONS[section]["read"](view)

    for name in asked:
        if SETTINGS[name] not in views:
            api.fail_msg(f"{name}: this installation has no {SECTIONS[SETTINGS[name]]['needs']}.")
    check(api, asked, views, current)

    changed = [name for name, value in asked.items() if value != current[name]]
    after = current | {name: asked[name] for name in changed}
    for section in dict.fromkeys(SETTINGS[name] for name in changed):
        if module.check_mode:
            continue
        spec = SECTIONS[section]
        try:
            api.call("PUT", spec["path"], spec["body"](after))
            after |= spec["read"](api.call("GET", spec["path"]))   # as the server keeps it
        except ApiError as e:
            api.fail(e, f"Can't set {', '.join(n for n in changed if SETTINGS[n] == section)}")

    before_diff = {name: current[name] for name in asked}
    after_diff = {name: after[name] for name in asked}
    api.exit(changed=bool(changed), settings=after, changed_settings=changed,
             diff={"before": before_diff, "after": after_diff})


if __name__ == "__main__":
    main()
