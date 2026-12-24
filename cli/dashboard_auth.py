import json
import sys
import secrets
import os
import re
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def origin():
    value = os.getenv("DASHBOARD_URL", "http://127.0.0.1:3000").rstrip("/")
    url = urlsplit(value)
    if (not url.hostname or url.username is not None or url.path or url.query or url.fragment
            or (url.scheme != "https" and (url.scheme != "http" or url.hostname not in ("127.0.0.1", "localhost", "::1")))):
        raise ValueError("DASHBOARD_URL must be an HTTPS origin (HTTP is supported on loopback only)")
    return value


def request_json(url, path, *, method="GET", payload=None, token=None, filters=None):
    target = url + "/api/v1/" + path
    if filters:
        target += "?" + urlencode(filters)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request(target, data=data, method=method, headers=headers)
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        return json.load(response)


def state_file(scope):
    profile = os.getenv("DASHBOARD_PROFILE", scope)
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", profile):
        raise ValueError("DASHBOARD_PROFILE must use letters, digits, underscores or hyphens")
    if os.name == "nt":
        base = Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "yonay-dashboard" / (profile + ".json")


def native_store(required=False):
    # Select only a native OS backend, never a third-party plaintext fallback.
    try:
        if sys.platform == "darwin":
            from keyring.backends.macOS import Keyring
        elif os.name == "nt":
            from keyring.backends.Windows import WinVaultKeyring as Keyring
        elif os.getenv("DBUS_SESSION_BUS_ADDRESS"):
            from keyring.backends.SecretService import Keyring
        else:
            raise ImportError
        if Keyring.priority > 0:
            return Keyring()
    except (ImportError, RuntimeError):
        pass
    if required or os.name == "nt":
        raise ValueError("Unlock your OS credential store and install keyring")
    return None


def vault_call(method, key, *args):
    try:
        return getattr(native_store(required=True), method)("dashboard-cli", key, *args)
    except Exception:
        raise ValueError("OS credential store unavailable. Unlock it and retry") from None


def check_path(path):
    if path.parent.is_symlink() or path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("Use a regular CLI profile in a private directory")
    if os.name != "nt":
        for item in (path.parent, path):
            if item.exists() and (item.stat().st_uid != os.getuid() or item.stat().st_mode & 0o077):
                raise ValueError("Protect the CLI credential with file mode 0600 and directory mode 0700")


def read_state(path, url):
    check_path(path)
    if path.exists():
        metadata = json.loads(path.read_text(encoding="utf-8"))
        if "vault" in metadata:
            raw = vault_call("get_password", metadata["vault"])
            if not raw:
                raise ValueError("Profile is missing from OS credential storage")
            data = json.loads(raw)
        else:
            data = metadata
        if data.get("origin") != url:
            raise ValueError("This profile belongs to another dashboard. Select another DASHBOARD_PROFILE")
        return data
    return {"origin": url}


def save_state(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    check_path(path)
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    key = previous.get("vault")
    if key or native_store():
        key = key or secrets.token_hex(24)
        vault_call("set_password", key, json.dumps(data))
        data = {"vault": key}
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
        pending = Path(output.name)
        try:
            json.dump(data, output)
            output.close()
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)


def credential(state, scope):
    grant = state.get("grant", {})
    if not grant.get("token") or grant["expires"] <= time.time():
        raise ValueError("Run auth start, approve the code in Dashboard Settings, then run auth finish")
    if grant["scope"] != scope:
        raise ValueError("Set DASHBOARD_SCOPE to the scope approved for this profile")
    return grant["token"]


def auth_command(action, url, path, scope, name):
    state = read_state(path, url)
    if action == "start":
        if not name:
            raise ValueError("Provide a recognizable agent name with --name")
        result = request_json(url, "cli/pair/start", method="POST", payload={"name": name, "scope": scope})
        state["pending"] = {"device_code": result["device_code"], "expires": time.time() + result["expires_in"],
                            "interval": result["interval"], "scope": scope}
        save_state(path, state)
        return {"code": result["code"], "approve_at": url + "/?connect-cli=1", "expires_in": result["expires_in"],
                "scope": scope, "next": "After browser approval, run auth finish in this same CLI profile."}
    if action == "finish":
        connection = state.get("pending", {})
        if connection.get("expires", 0) <= time.time() or connection.get("scope") != scope:
            raise ValueError("No pending connection for this profile and scope. Run auth start")
        try:
            result = request_json(url, "cli/pair/exchange", method="POST", payload={"device_code": connection["device_code"]})
        except HTTPError as error:
            if error.code != 429:
                raise
            delay = int(connection["interval"])
            raise ValueError(f"Wait {delay} seconds and run auth finish again") from None
        if result["status"] == "pending":
            return {"status": "pending", "next": "Approve the code in the browser, then run auth finish again."}
        if result.get("status") != "connected" or result.get("scope") != scope:
            raise ValueError("Approval scope mismatch")
        state.pop("pending")
        state["grant"] = {key: result[key] for key in ("token", "scope", "expires")}
        save_state(path, state)
        return {"status": "connected", "scope": result["scope"], "expires": result["expires"]}
    if action == "status":
        return request_json(url, "session", token=credential(state, scope))
    if action == "forget":
        if path.exists():
            metadata = json.loads(path.read_text(encoding="utf-8"))
            if "vault" in metadata:
                vault_call("delete_password", metadata["vault"])
        path.unlink(missing_ok=True)
        return {"status": "forgotten", "next": "Use Dashboard Settings to revoke server access."}
    raise ValueError("Use auth start, finish, status or forget")
