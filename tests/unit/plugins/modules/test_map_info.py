# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

"""map_info's filter (a name or a pattern of names) and what it returns for
each map, from the admin API's map list and owned maps' details."""

from __future__ import annotations

import pytest

from ansible_collections.hugonz.fosscoco.plugins.modules import map_info as mi


def listed(id_, owned=False, people=()):
    return {"id": id_, "created_at": 1766512800.0, "empty_since": None if people else 1766600000.0,
            "rooms": 9, "owned": owned,
            "people": [{"id": "u1", "name": n, "room": r, "seat": 0, "account_id": a, "op": op}
                       for n, r, a, op in people]}


MAPS = [listed(n) for n in ("acme-hq", "acme-lab", "FCI", "fci", "acme_x", "beta")]


def names(text):
    return [m["id"] for m in mi.matching(MAPS, text)]


def test_a_name_matches_that_map_case_counting():
    assert names("FCI") == ["FCI"]
    assert names("fci") == ["fci"]
    assert names(" beta ") == ["beta"]
    assert names("nowhere") == []


def test_a_pattern_matches_every_name_that_fits():
    assert names("acme-*") == ["acme-hq", "acme-lab"]
    assert names("acme?*") == ["acme-hq", "acme-lab", "acme_x"]
    assert names("?CI") == ["FCI"]


def test_no_filter_is_every_map_by_name():
    assert names(None) == ["FCI", "acme-hq", "acme-lab", "acme_x", "beta", "fci"]


@pytest.mark.parametrize("text", ["", "  ", "acme/hq", "a b", "acme.hq", "[abc]", "x" * 65])
def test_a_filter_that_is_neither_is_refused(text):
    with pytest.raises(ValueError):
        mi.matcher(text)


def test_an_owned_map_shows_what_the_map_module_manages():
    m = listed("acme-hq", owned=True, people=[("Ana", "lobby", "a1", True), ("Gus", "cafe", None, False)])
    detail = {"id": "acme-hq", "owners": [{"id": "a1", "display_name": "Ana", "emails": ["ana@acme.example"]}],
              "members": ["cy@acme.example", "bo@acme.example"], "plan": "hq",
              "access": {"forced": "members", "owners_choice": "open", "open": False, "members": 2}}
    assert mi.view(m, detail) == {
        "name": "acme-hq", "owned": True, "created_at": "2025-12-23T18:00:00+00:00", "empty_since": None,
        "rooms": 9,
        "people": [{"name": "Ana", "room": "lobby", "guest": False, "op": True},
                   {"name": "Gus", "room": "cafe", "guest": True, "op": False}],
        "owners": ["ana@acme.example"], "invitees": ["bo@acme.example", "cy@acme.example"],
        "access": "members", "open": False, "plan": "hq",
    }


def test_a_map_that_isnt_owned_has_no_owners_and_is_open():
    v = mi.view(listed("beta"), None)
    assert (v["owned"], v["owners"], v["invitees"], v["access"], v["open"], v["plan"]) == (False, [], [], None, True, None)
    assert (v["people"], v["empty_since"]) == ([], "2025-12-24T18:13:20+00:00")
