"""Server-side client for a Mira sink."""
import json
import re
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class MiraConnect:
    def __init__(self, submit_url, status_template, token):
        self.submit_url = submit_url
        self.status_template = status_template
        self.token = token
        self.opener = build_opener(_NoRedirect())

    def _request(self, url, body=None):
        parts = urlsplit(url)
        if parts.scheme != "https" and not (
            parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1")
        ):
            raise ValueError("HTTPS required")
        headers = {"Authorization": "Bearer " + self.token, "Accept": "application/json"}
        data = None
        if body is not None:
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
