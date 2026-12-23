# Copyright: Hugo F. Gonzalez
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

"""A client for a FOSSCOCO installation's admin API (/api/admin/...).

The administrator signs in with a username and password, which sets a
session cookie; each request then carries it. Refusals come back as HTTP
errors with {"detail": "..."}, a sentence meant for an administrator: it is
what the module reports.
"""

from __future__ import annotations

import json
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError

from ansible.module_utils.basic import env_fallback
from ansible.module_utils.urls import Request


def api_argument_spec() -> dict:
    return dict(
        # Needed, but not "required": module_defaults (group/hugonz.fosscoco.api) or the
        # environment often give them, which linters can't see. Api() checks them.
        url=dict(type="str", fallback=(env_fallback, ["FOSSCOCO_URL"])),
        admin_username=dict(type="str", fallback=(env_fallback, ["FOSSCOCO_ADMIN_USERNAME"])),
        admin_password=dict(type="str", no_log=True, fallback=(env_fallback, ["FOSSCOCO_ADMIN_PASSWORD"])),
        validate_certs=dict(type="bool", default=True),
        timeout=dict(type="int", default=30),
    )


class ApiError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail


class Api:
    def __init__(self, module) -> None:
        self.module = module
        missing = [f"{o} (or {e})" for o, e in (("url", "FOSSCOCO_URL"), ("admin_username", "FOSSCOCO_ADMIN_USERNAME"),
                                                ("admin_password", "FOSSCOCO_ADMIN_PASSWORD"))
                   if not module.params[o]]
        if missing:
            module.fail_json(msg=f"Missing: {', '.join(missing)}.")
        self.base = module.params["url"].rstrip("/")
        self.request = Request(
            cookies=CookieJar(),
            validate_certs=module.params["validate_certs"],
            timeout=module.params["timeout"],
            headers={"Accept": "application/json"},
        )
        self.signed_in = False

    def call(self, method: str, path: str, body: object = None):
        """The response's JSON (None for 204); ApiError for a refusal."""
        data = None if body is None else json.dumps(body)
        headers = {} if body is None else {"Content-Type": "application/json"}
        try:
            response = self.request.open(method, self.base + path, data=data, headers=headers)
        except HTTPError as e:
            raise ApiError(e.code, _detail(e)) from None
        except URLError as e:
            self.module.fail_json(msg=f"Can't reach {self.base}: {e.reason}")
        text = response.read()
        return json.loads(text) if text else None

    def sign_in(self) -> None:
        try:
            self.call("POST", "/api/admin/login", {
                "username": self.module.params["admin_username"],
                "password": self.module.params["admin_password"],
            })
        except ApiError as e:
            if e.status == 404:
                self.module.fail_json(msg=f"{self.base} has no admin dashboard (no administrator yet), "
                                          "or isn't a FOSSCOCO installation.")
            self.module.fail_json(msg=f"Can't sign in as {self.module.params['admin_username']}: {e.detail}")
        self.signed_in = True

    def sign_out(self) -> None:
        if self.signed_in:
            try:
                self.call("POST", "/api/admin/logout")
            except ApiError:
                pass
            self.signed_in = False

    def fail_msg(self, msg: str, **extra) -> None:
        self.sign_out()
        self.module.fail_json(msg=msg, **extra)

    def fail(self, error: ApiError, doing: str, **extra) -> None:
        self.sign_out()
        self.module.fail_json(msg=f"{doing}: {error.detail}", status=error.status, **extra)

    def exit(self, **result) -> None:
        self.sign_out()
        self.module.exit_json(**result)


def _detail(error: HTTPError) -> str:
    try:
        detail = json.loads(error.read()).get("detail")
    except Exception:
        detail = None
    if isinstance(detail, list):   # a request the server couldn't read (validation)
        detail = "; ".join(str(d.get("msg", d)) for d in detail)
    return detail or f"HTTP {error.code} {error.reason}"
