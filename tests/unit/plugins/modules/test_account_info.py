# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

"""account_info's filter (an address or a domain) and what it returns for
each account, from the admin API's account list."""

from __future__ import annotations

import pytest

from ansible_collections.hugonz.fosscoco.plugins.modules import account_info as ai


def account(id_, name, *identities, sessions=(), online=()):
    return {
        "id": id_, "display_name": name, "created_at": 1766512800.0,
        "identities": [{"provider": p, "subject": "s", "email": e, "verified": v, "created_at": 1766512800.0}
                       for p, e, v in identities],
        "sessions": [{"created_at": 0, "last_seen": t, "expires_at": 0} for t in sessions],
        "online": [{"map_id": m, "room": r, "connected": True} for m, r in online],
    }


ACCOUNTS = [
    account("b2", "Ana", ("email", "Ana@Example.com", 1)),
    account("a1", "Ana G", ("google", "ana@example.com", 1), sessions=(1766512800.0, 1766600000.0),
            online=(("acme", "lobby"),)),
    account("c3", "Bo", ("email", "bo@example.com", 1), ("google", "bo@example.org", 1)),
    account("d4", "Cy", ("email", "cy@sub.example.com", 1)),
    account("e5", "Di", ("google", None, 0)),
]


def ids(text):
    return [a["id"] for a in ai.select(ACCOUNTS, text)]


def test_an_address_matches_every_account_that_has_it_case_ignored():
    assert ids("ANA@example.com") == ["a1", "b2"]       # both: told apart by id
    assert ids(" bo@example.org ") == ["c3"]
    assert ids("nobody@example.com") == []


@pytest.mark.parametrize("domain", ["example.com", "@example.com", "Example.COM"])
def test_a_domain_matches_its_addresses_not_its_subdomains(domain):
    assert ids(domain) == ["a1", "b2", "c3"]


def test_no_filter_is_every_account_even_without_an_address():
    assert ids(None) == ["e5", "a1", "b2", "c3", "d4"]


@pytest.mark.parametrize("text", ["", "  ", "@", "a@b@c", "@a@b"])
def test_a_filter_that_is_neither_is_refused(text):
    with pytest.raises(ValueError):
        ai.matcher(text)


def test_what_it_returns_of_an_account():
    [ana_g] = [a for a in ai.select(ACCOUNTS, "ana@example.com") if a["id"] == "a1"]
    assert ana_g == {
        "id": "a1", "display_name": "Ana G", "created_at": "2025-12-23T18:00:00+00:00",
        "emails": ["ana@example.com"],
        "sign_in_methods": [{"method": "google", "email": "ana@example.com", "verified": True,
                             "since": "2025-12-23T18:00:00+00:00"}],
        "sessions": 2, "last_seen": "2025-12-24T18:13:20+00:00",
        "online": [{"map": "acme", "room": "lobby"}],
    }
    assert "subject" not in str(ana_g)                  # Google's id for the person stays on the server
    [di] = ai.select(ACCOUNTS, None)[:1]
    assert (di["emails"], di["last_seen"], di["sign_in_methods"][0]["email"]) == ([], None, None)
