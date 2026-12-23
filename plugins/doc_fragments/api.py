# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations


class ModuleDocFragment:
    DOCUMENTATION = r"""
options:
  url:
    description:
      - The installation's address, for example V(https://office.example.com).
      - If not set, the environment variable E(FOSSCOCO_URL) is used. One of them is needed.
    type: str
  admin_username:
    description:
      - An administrator of the installation (created with C(python -m fosscoco.admin create)).
      - If not set, the environment variable E(FOSSCOCO_ADMIN_USERNAME) is used. One of them is needed.
    type: str
  admin_password:
    description:
      - That administrator's password.
      - If not set, the environment variable E(FOSSCOCO_ADMIN_PASSWORD) is used. One of them is needed.
    type: str
  validate_certs:
    description:
      - Whether to check the installation's TLS certificate.
    type: bool
    default: true
  timeout:
    description:
      - Seconds to wait for each request.
    type: int
    default: 30
notes:
  - Every change is made as O(admin_username) and shows in the installation's admin log.
  - The module signs in once per task and signs out at the end.
  - Use C(module_defaults) with C(group/hugonz.fosscoco.api) to give the connection options once.
"""
