import httpx

from app.core.config import settings


class OneCError(Exception):
    pass


class OneCNotConfigured(OneCError):
    pass


class OneCClient:
    def __init__(self) -> None:
        self.base_url = settings.onec_base_url.rstrip("/")
        self.auth = (settings.onec_username, settings.onec_password) if settings.onec_username else None

    @property
    def configured(self) -> bool:
        return bool(self.base_url)

    async def get_json(self, path: str) -> dict | list:
        return await self._request("GET", path)

    async def post_json(self, path: str, payload: dict) -> dict | list:
        return await self._request("POST", path, payload)

    async def _request(self, method: str, path: str, payload: dict | None = None) -> dict | list:
        if not self.configured:
            raise OneCNotConfigured("1C base URL is empty")
        url = path if path.startswith("http") else f"{self.base_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.request(method, url, json=payload, auth=self.auth)
        except httpx.HTTPError as exc:
            raise OneCError("1C request failed") from exc
        if response.status_code >= 400:
            raise OneCError(f"1C returned HTTP {response.status_code}")
        try:
            body = response.json()
        except ValueError as exc:
            raise OneCError("1C response is not JSON") from exc
        if not isinstance(body, (dict, list)):
            raise OneCError("1C response has an unexpected shape")
        return body
