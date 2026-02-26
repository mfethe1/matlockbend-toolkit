import base64
import datetime
import json
import os
from typing import Dict, Optional

import requests


def _load_simple_env(path: str) -> None:
    """Minimal .env loader (KEY=VALUE per line). Does not override existing env vars."""
    try:
        if not os.path.exists(path):
            return
        with open(path, "r") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception:
        # Never fail client init due to dotenv issues.
        return


class SchwabClient:
    """Minimal Schwab OAuth client.

    Supports:
      - generating the OAuth authorize URL
      - exchanging an authorization code for tokens
      - refreshing access tokens via refresh_token

    Token file format (JSON):
      {
        "access_token": "...",
        "refresh_token": "...",
        "expires_in": 1800,
        "token_type": "Bearer",
        "scope": "...",
        "issued_at": "2026-02-12T18:20:00",
        "expires_at": "2026-02-12T18:50:00"
      }

    Environment:
      - SCHWAB_API_KEY (client_id)
      - SCHWAB_APP_SECRET (client_secret)
      - SCHWAB_REDIRECT_URI (default https://127.0.0.1)
    """

    AUTH_BASE = "https://api.schwabapi.com/v1/oauth"
    TOKEN_URL = "https://api.schwabapi.com/v1/oauth/token"

    def __init__(
        self,
        api_key: Optional[str] = None,
        app_secret: Optional[str] = None,
        redirect_uri: Optional[str] = None,
        token_path: Optional[str] = None,
        timeout_s: int = 20,
    ):
        # Load local .env (common on this stack) without overriding existing env.
        _load_simple_env(os.path.join(os.path.dirname(__file__), ".env"))
        _load_simple_env(os.path.expanduser("~/.openclaw/trading.env"))

        self.api_key = api_key or os.getenv("SCHWAB_API_KEY")
        self.app_secret = app_secret or os.getenv("SCHWAB_APP_SECRET")
        self.redirect_uri = redirect_uri or os.getenv("SCHWAB_REDIRECT_URI") or "https://127.0.0.1"
        
        if token_path is None:
            token_path = os.path.join(os.path.dirname(__file__), "schwab_token.json")
        self.token_path = os.path.expanduser(token_path)
        
        self.timeout_s = timeout_s
        self.token: Optional[Dict] = None

    def _basic_auth_header(self) -> Dict[str, str]:
        if not self.api_key or not self.app_secret:
            raise ValueError("SCHWAB_API_KEY and SCHWAB_APP_SECRET must be set")
        creds = f"{self.api_key}:{self.app_secret}".encode()
        encoded = base64.b64encode(creds).decode()
        return {"Authorization": f"Basic {encoded}"}

    def load_token(self) -> bool:
        if os.path.exists(self.token_path):
            with open(self.token_path, "r") as f:
                self.token = json.load(f)
            return True
        return False

    def save_token(self, token: Dict) -> None:
        issued_at = datetime.datetime.now()
        expires_in = token.get("expires_in")
        if expires_in is not None:
            try:
                expires_in = int(expires_in)
                token["issued_at"] = issued_at.isoformat()
                token["expires_at"] = (issued_at + datetime.timedelta(seconds=expires_in)).isoformat()
            except (TypeError, ValueError):
                pass

        self.token = token
        os.makedirs(os.path.dirname(self.token_path) or ".", exist_ok=True)
        with open(self.token_path, "w") as f:
            json.dump(token, f, indent=2)

    def auth_url(self) -> str:
        if not self.api_key:
            raise ValueError("SCHWAB_API_KEY must be set")
        return f"{self.AUTH_BASE}/authorize?client_id={self.api_key}&redirect_uri={self.redirect_uri}"

    def exchange_code_for_token(self, authorization_code: str) -> Dict:
        headers = {
            **self._basic_auth_header(),
            "Content-Type": "application/x-www-form-urlencoded",
        }
        payload = {
            "grant_type": "authorization_code",
            "code": authorization_code,
            "redirect_uri": self.redirect_uri,
        }
        resp = requests.post(self.TOKEN_URL, headers=headers, data=payload, timeout=self.timeout_s)
        resp.raise_for_status()
        token = resp.json()
        self.save_token(token)
        return token

    def refresh_access_token(self) -> Dict:
        if not self.token and not self.load_token():
            raise FileNotFoundError(
                f"No token file found at {self.token_path}. Run init/exchange flow first."
            )

        refresh_token = (self.token or {}).get("refresh_token")
        if not refresh_token:
            raise ValueError("Token file missing refresh_token; need full restart auth.")

        headers = {
            **self._basic_auth_header(),
            "Content-Type": "application/x-www-form-urlencoded",
        }
        payload = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
        try:
            resp = requests.post(self.TOKEN_URL, headers=headers, data=payload, timeout=self.timeout_s)
            resp.raise_for_status()
        except requests.exceptions.HTTPError as e:
            # Critical failure logging
            print(f"CRITICAL: Schwab token refresh failed: {e}")
            if resp.content:
                print(f"Server response: {resp.text}")
            raise

        token = resp.json()

        # Some providers rotate refresh tokens; preserve old if absent.
        if "refresh_token" not in token:
            token["refresh_token"] = refresh_token

        self.save_token(token)
        return token

    def access_header(self) -> Dict[str, str]:
        if not self.token and not self.load_token():
            raise FileNotFoundError(f"No token file found at {self.token_path}")
        access_token = (self.token or {}).get("access_token")
        if not access_token:
            raise ValueError("Token missing access_token")
        return {"Authorization": f"Bearer {access_token}"}

    def token_is_expired(self, skew_seconds: int = 60) -> bool:
        if not self.token and not self.load_token():
            return True
        expires_at = (self.token or {}).get("expires_at")
        if not expires_at:
            return False  # unknown
        try:
            exp = datetime.datetime.fromisoformat(expires_at)
        except ValueError:
            return False
        return datetime.datetime.now() >= (exp - datetime.timedelta(seconds=skew_seconds))


def _extract_auth_code_from_redirect(redirected_url: str) -> str:
    # Schwab returns code=...@ in the URL; keep trailing @ per community examples.
    if "code=" not in redirected_url:
        raise ValueError("Redirect URL missing code=")
    code_part = redirected_url.split("code=", 1)[1]
    code = code_part.split("&", 1)[0]
    return code


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Schwab OAuth helper")
    parser.add_argument("--token-path", default=None)
    parser.add_argument("--init", action="store_true", help="Print Schwab authorize URL")
    parser.add_argument(
        "--exchange-redirect-url",
        help="Paste the full redirect URL containing ?code=... to exchange for tokens",
    )
    parser.add_argument(
        "--exchange-code",
        help="Provide the raw authorization code (if you already extracted it)",
    )
    parser.add_argument("--refresh", action="store_true", help="Refresh access token")

    args = parser.parse_args()

    client = SchwabClient(token_path=args.token_path)

    if args.init:
        print(client.auth_url())
        raise SystemExit(0)

    if args.exchange_redirect_url:
        code = _extract_auth_code_from_redirect(args.exchange_redirect_url)
        token = client.exchange_code_for_token(code)
        print(json.dumps({"status": "exchanged", "expires_at": token.get("expires_at")}, indent=2))
        raise SystemExit(0)

    if args.exchange_code:
        token = client.exchange_code_for_token(args.exchange_code)
        print(json.dumps({"status": "exchanged", "expires_at": token.get("expires_at")}, indent=2))
        raise SystemExit(0)

    if args.refresh:
        token = client.refresh_access_token()
        print(json.dumps({"status": "refreshed", "expires_at": token.get("expires_at")}, indent=2))
        raise SystemExit(0)

    # Default: just report token presence
    has_token = client.load_token()
    print(
        json.dumps(
            {
                "token_path": client.token_path,
                "has_token": has_token,
                "expired": client.token_is_expired() if has_token else True,
            },
            indent=2,
        )
    )
