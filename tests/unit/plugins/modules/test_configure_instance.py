# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

"""What configure_instance compares with the installation's settings must be
what the installation keeps, or every run would report a change."""

from __future__ import annotations

from ansible_collections.hugonz.fosscoco.plugins.modules import configure_instance as ci


def test_text_is_one_line_as_the_server_keeps_it():
    assert ci.one_line("  Escola \n  Aberta ") == "Escola Aberta"
    assert ci.one_line("") == ""


def test_domains_are_lower_case_without_at_or_repeats_in_order():
    assert ci.domains(["@Escola.edu.br", "outra.org", "escola.edu.br"]) == ["escola.edu.br", "outra.org"]
    assert ci.domains(["a.com, b.org; c.net"]) == ["a.com", "b.org", "c.net"]
    assert ci.domains([]) == []


def test_every_setting_documented_has_a_section():
    assert set(ci.SETTINGS) == set(ci.SETTINGS_SPEC)
    assert set(ci.SETTINGS.values()) == set(ci.SECTIONS)


def test_each_section_reads_back_what_it_writes():
    views = {
        "site": {"name": "Acme", "description": "Hi"},
        "guests": {"allowed": False},
        "map_limit": {"max_people": None},
        "account_creation": {"mode": "domains", "domains": ["acme.com"]},
        "map_creation": {"value": "owned"},
        "plans": {"default": "hq"},
        "themes": {"active": "original"},
        "chat": {"policy": "owner", "keep": 100},
        "cameras": {"full_quality": "ops"},
    }
    for section, view in views.items():
        spec = ci.SECTIONS[section]
        settings = spec["read"](view)
        assert all(ci.SETTINGS[name] == section for name in settings), section
        assert spec["body"](settings), section
    assert ci.SECTIONS["map_limit"]["read"]({"max_people": None}) == {"max_people_per_map": 0}
    assert ci.SECTIONS["map_limit"]["body"]({"max_people_per_map": 0}) == {"max_people": None}
