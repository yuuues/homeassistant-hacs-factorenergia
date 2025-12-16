"""Async client for Factor Energia customer services."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)


BASE_URL = "https://customerservices.factorenergia.com"


class FactorEnergiaError(Exception):
    """Base exception."""


class FactorEnergiaAuthError(FactorEnergiaError):
    """Authentication failed."""


class FactorEnergiaApi:
    """Minimal API wrapper."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        username: str,
        password: str,
        marca: str,
        recaptcha_token: str | None = None,
    ) -> None:
        self._session = session
        self._username = username
        self._password = password
        self._marca = marca
        self._recaptcha_token = recaptcha_token
        self._token: str | None = None
        self._token_lock = asyncio.Lock()

    async def ensure_authenticated(self) -> None:
        """Authenticate if token missing."""

        if self._token:
            return
        async with self._token_lock:
            if self._token:
                return
            await self._async_login()

    async def _async_login(self) -> None:
        payload = {
            "username": self._username,
            "password": self._password,
            "marca": self._marca,
            "recaptcha_form": "form_login",
        }
        if self._recaptcha_token:
            payload["recaptcha_token"] = self._recaptcha_token

        url = f"{BASE_URL}/web/login"
        _LOGGER.debug("Logging in to Factor Energia at %s", url)
        async with self._session.post(url, json=payload) as resp:
            data = await resp.json(content_type=None)
            if resp.status not in (200, 201):
                raise FactorEnergiaAuthError(f"Login failed: HTTP {resp.status} {data}")
            token = data.get("token") or data.get("Token") or data.get("access_token")
            if not token:
                raise FactorEnergiaAuthError("Login failed: token not found in response")
            self._token = token

    async def _request(self, method: str, path: str, *, json: Any | None = None, params: dict[str, Any] | None = None) -> Any:
        headers = {}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        url = f"{BASE_URL}{path}"
        _LOGGER.debug("Request %s %s", method, url)
        async with self._session.request(method, url, json=json, params=params, headers=headers) as resp:
            data = await resp.json(content_type=None)
            if resp.status == 401:
                raise FactorEnergiaAuthError("Unauthorized")
            if resp.status >= 400:
                raise FactorEnergiaError(f"Request failed: HTTP {resp.status} {data}")
            status = data.get("status")
            if status and status.lower() != "ok":
                raise FactorEnergiaError(f"API error: {data}")
            return data.get("results", data)

    async def async_get_cups(self) -> list[dict[str, Any]]:
        await self.ensure_authenticated()
        return await self._request("GET", "/web/cups")

    async def async_get_invoices(self, cups: str, nif: str, limit: int = 10, group_by_year: int = 0) -> list[dict[str, Any]]:
        await self.ensure_authenticated()
        payload = {"CUPS": cups, "nif": nif}
        params = {"limit": limit, "group_by_year": group_by_year}
        return await self._request("POST", "/web/facturas", json=payload, params=params)

    async def async_download_invoice(self, pdf_name: str) -> bytes:
        await self.ensure_authenticated()
        url = f"{BASE_URL}/web/facturas/download/{pdf_name}"
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        async with self._session.get(url, headers=headers) as resp:
            if resp.status == 401:
                raise FactorEnergiaAuthError("Unauthorized")
            if resp.status >= 400:
                raise FactorEnergiaError(f"Download failed: HTTP {resp.status}")
            return await resp.read()