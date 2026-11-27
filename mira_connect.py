"""Server-side client for the Mira hub."""
import json
import re
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class MiraConnect:
    def __init__(self, submit_url, status_template, token, encoding="json"):
        self._hub_origin = self._origin(submit_url)
        if self._origin(status_template) != self._hub_origin:
            raise ValueError("Endpoints must use the same hub origin")
        self.submit_url = submit_url
        self.status_template = status_template
        if encoding not in ("json", "form"):
            raise ValueError("Unknown encoding")
        self.encoding = encoding
        self.token = token
        self.opener = build_opener(_NoRedirect())

    @staticmethod
    def _origin(url):
        parts = urlsplit(url)
        if parts.scheme != "https" and not (
            parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1")
        ):
            raise ValueError("HTTPS required")
        if not parts.hostname or parts.username is not None or parts.password is not None:
            raise ValueError("Invalid hub URL")
        return parts.scheme, parts.hostname, parts.port if parts.port is not None else (443 if parts.scheme == "https" else 80)

    def _request(self, url, body=None):
        if self._origin(url) != self._hub_origin:
            raise ValueError("Endpoints must use the same hub origin")
        headers = {"Authorization": "Bearer " + self.token, "Accept": "application/json"}
        data = None
        if self.encoding == "form":
            fields = {} if body is None else {**body, "args": json.dumps(body["args"], allow_nan=False)}
            data = urlencode(fields).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        elif body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body, allow_nan=False).encode()
        with self.opener.open(Request(url, data=data, headers=headers), timeout=30) as response:
            return json.load(response)

    def submit(self, request_id, action, args):
        self._validate_id(request_id)
        if not isinstance(args, dict):
            raise ValueError("args must be an object")
        return self._request(self.submit_url, dict(request_id=request_id, action=action, args=args))

    def status(self, request_id):
        self._validate_id(request_id)
        return self._request(self.status_template.replace("{id}", request_id))

    @staticmethod
    def _validate_id(value):
        if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", value):
            raise ValueError("Invalid request ID")
