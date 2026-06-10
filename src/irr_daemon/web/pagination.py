from typing import Any, Sequence


def paginated_response(items: Sequence[dict], total: int, limit: int, offset: int) -> dict:
    return {
        "items": list(items),
        "total": total,
        "limit": limit,
        "offset": offset,
    }