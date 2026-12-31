# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

"""An owned map as the modules show it (map, map_info), from the admin API's
detail of one (GET /api/admin/owned-maps/<name>)."""

from __future__ import annotations

API = "/api/admin/owned-maps"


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
