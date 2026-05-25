"""
博查 Web Search API 路由
"""

import traceback

from flask import jsonify, request

from . import bocha_bp
from ..services.bocha_search import BochaSearchError, BochaWebSearchService
from ..utils.locale import t
from ..utils.logger import get_logger

logger = get_logger("mirofish.api.bocha")


@bocha_bp.route("/search", methods=["POST"])
def bocha_search():
    """执行博查 Web Search，并返回标准化网页结果。"""
    try:
        data = request.get_json() or {}
        query = (data.get("query") or "").strip()
        if not query:
            return jsonify({
                "success": False,
                "error": t("api.bochaQueryRequired")
            }), 400

        service = BochaWebSearchService()
        result = service.search(
            {
                "query": query,
                "freshness": data.get("freshness"),
                "count": data.get("count", 10),
                "include": data.get("include"),
                "exclude": data.get("exclude"),
            },
            api_key_override=data.get("api_key"),
        )

        return jsonify({
            "success": True,
            "data": result
        })
    except BochaSearchError as exc:
        logger.warning("Bocha search failed: status=%s, error=%s", exc.status_code, exc.message)
        error_key = {
            400: "api.bochaBadRequest",
            401: "api.bochaUnauthorized",
            403: "api.bochaForbidden",
            429: "api.bochaRateLimited",
            500: "api.bochaUpstreamError",
        }.get(exc.status_code)

        return jsonify({
            "success": False,
            "error": t(error_key) if error_key else exc.message
        }), exc.status_code
    except Exception as exc:
        logger.exception("Unexpected bocha search error")
        return jsonify({
            "success": False,
            "error": t("api.bochaUpstreamError"),
            "detail": str(exc) if request.args.get("debug") == "1" else None,
            "traceback": traceback.format_exc() if request.args.get("debug") == "1" else None,
        }), 500
