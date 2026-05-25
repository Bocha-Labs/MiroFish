"""
博查 Web Search 服务封装
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import requests

from ..config import Config
from ..utils.logger import get_logger

logger = get_logger("mirofish.bocha")


class BochaSearchError(Exception):
    """博查搜索异常，携带 HTTP 状态码用于 API 层映射。"""

    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class BochaWebSearchService:
    """博查 Web Search API 封装。"""

    ALLOWED_FRESHNESS = {"noLimit", "oneDay", "oneWeek", "oneMonth", "oneYear"}
    MAX_RETRIES_ON_429 = 3
    REQUEST_TIMEOUT = 30

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
        timeout: int = REQUEST_TIMEOUT,
    ) -> None:
        self.api_key = api_key or Config.BOCHA_API_KEY
        self.api_url = api_url or Config.BOCHA_API_URL
        self.timeout = timeout

    def search(self, params: Dict[str, Any], api_key_override: Optional[str] = None) -> Dict[str, Any]:
        """调用博查搜索并返回标准化结果。"""
        query = (params.get("query") or "").strip()
        if not query:
            raise BochaSearchError("query is required", status_code=400)

        count = int(params.get("count", 10))
        if count < 1 or count > 50:
            raise BochaSearchError("count must be between 1 and 50", status_code=400)

        freshness = params.get("freshness") or "noLimit"
        if freshness not in self.ALLOWED_FRESHNESS:
            raise BochaSearchError("freshness is invalid", status_code=400)

        api_key = (api_key_override or "").strip() or self.api_key
        if not api_key:
            raise BochaSearchError("BOCHA_API_KEY is missing", status_code=401)

        payload = {
            "query": query,
            "summary": True,
            "freshness": freshness,
            "count": count,
        }

        include = (params.get("include") or "").strip()
        exclude = (params.get("exclude") or "").strip()
        if include:
            payload["include"] = include
        if exclude:
            payload["exclude"] = exclude

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        logger.info("Bocha search request started: query=%s, count=%s, freshness=%s", query, count, freshness)

        response = self._post_with_retry(headers=headers, payload=payload)
        body = self._safe_json(response)

        if response.status_code != 200:
            raise self._build_error(response.status_code, body)

        data = body.get("data") or {}
        web_pages = (data.get("webPages") or {}).get("value") or []
        normalized_results = [self._normalize_result(item) for item in web_pages]
        log_id = body.get("log_id")

        logger.info(
            "Bocha search completed: query=%s, results=%s, log_id=%s",
            query,
            len(normalized_results),
            log_id,
        )
        logger.debug("Bocha raw response log_id=%s", log_id)

        return {
            "log_id": log_id,
            "query": ((data.get("queryContext") or {}).get("originalQuery")) or query,
            "total_estimated_matches": (data.get("webPages") or {}).get("totalEstimatedMatches"),
            "results": normalized_results,
        }

    def _post_with_retry(self, headers: Dict[str, str], payload: Dict[str, Any]) -> requests.Response:
        for attempt in range(self.MAX_RETRIES_ON_429 + 1):
            try:
                response = requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout,
                )
            except requests.RequestException as exc:
                logger.exception("Bocha request failed before response")
                raise BochaSearchError(f"Bocha API request failed: {exc}", status_code=500) from exc

            if response.status_code != 429 or attempt >= self.MAX_RETRIES_ON_429:
                return response

            wait_seconds = 2 ** attempt
            logger.warning("Bocha rate limited, retrying in %s seconds", wait_seconds)
            time.sleep(wait_seconds)

        return response

    @staticmethod
    def _safe_json(response: requests.Response) -> Dict[str, Any]:
        try:
            data = response.json()
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    @staticmethod
    def _normalize_result(item: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "name": item.get("name"),
            "url": item.get("url"),
            "displayUrl": item.get("displayUrl"),
            "snippet": item.get("snippet"),
            "summary": item.get("summary"),
            "siteName": item.get("siteName"),
            "siteIcon": item.get("siteIcon"),
            "dateLastCrawled": item.get("dateLastCrawled"),
            "language": item.get("language"),
        }

    @staticmethod
    def _build_error(status_code: int, body: Dict[str, Any]) -> BochaSearchError:
        message = body.get("msg") or f"HTTP {status_code}"
        if status_code == 400:
            return BochaSearchError(f"Bocha API error: {message}", status_code=400)
        if status_code == 401:
            return BochaSearchError("Bocha API error: API Key invalid or missing", status_code=401)
        if status_code == 403:
            return BochaSearchError("Bocha API error: account balance is insufficient", status_code=403)
        if status_code == 429:
            return BochaSearchError("Bocha API error: rate limit exceeded after retries", status_code=429)
        if status_code >= 500:
            return BochaSearchError("Bocha API error: upstream service exception", status_code=500)
        return BochaSearchError(f"Bocha API error: {message}", status_code=status_code)
