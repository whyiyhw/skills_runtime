"""HTTP-based registry client (GET /skills, GET /skills/<name>)."""

import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from skills_runtime.installer.registry_client import RegistryClient, RegistryEntry


class HttpRegistryClient(RegistryClient):
    """Registry client for a simple HTTP JSON API: GET base_url/skills, GET base_url/skills/<name>."""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def list_skills(self) -> list[RegistryEntry]:
        try:
            req = Request(f"{self.base_url}/skills", method="GET")
            with urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
        except (HTTPError, URLError, json.JSONDecodeError) as e:
            return []
        return self._parse_list(data)

    def search(self, query: str) -> list[RegistryEntry]:
        all_skills = self.list_skills()
        q = query.lower()
        return [s for s in all_skills if q in s.name.lower() or q in (s.description or "").lower()]

    def get(self, name: str, version: str | None = None) -> RegistryEntry | None:
        try:
            path = f"{self.base_url}/skills/{name}"
            if version:
                path += f"?version={version}"
            req = Request(path, method="GET")
            with urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
        except (HTTPError, URLError, json.JSONDecodeError):
            return None
        return self._parse_one(data)

    def _parse_list(self, data: object) -> list[RegistryEntry]:
        if not isinstance(data, list):
            return []
        result = []
        for item in data:
            if isinstance(item, dict):
                entry = self._parse_one(item)
                if entry:
                    result.append(entry)
        return result

    def _parse_one(self, data: object) -> RegistryEntry | None:
        if not isinstance(data, dict):
            return None
        name = data.get("name") if isinstance(data.get("name"), str) else None
        install_url = data.get("install_url") or data.get("url")
        if not name or not isinstance(install_url, str):
            return None
        version = str(data.get("version", "0.0.0")) if data.get("version") is not None else "0.0.0"
        description = str(data.get("description", "")) if data.get("description") is not None else ""
        return RegistryEntry(
            name=name,
            version=version,
            description=description,
            install_url=install_url,
        )
