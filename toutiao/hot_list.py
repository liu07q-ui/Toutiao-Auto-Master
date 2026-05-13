"""今日头条热榜抓取 — 纯 API，无浏览器依赖"""
import httpx
from core.logger import get_logger

logger = get_logger("toutiao.hot")

HOT_API = "https://www.toutiao.com/hot-event/hot-board/"


async def fetch_hot_list(limit: int = 20) -> list[dict]:
    """获取头条热榜，返回 [{title, url, hot_score, rank, query}]"""
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(HOT_API, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
                "Referer": "https://www.toutiao.com/",
            }, params={"origin": "toutiao_pc"})
            if resp.status_code != 200:
                logger.error(f"API returned {resp.status_code}")
                return []
            data = resp.json()
    except Exception as e:
        logger.error(f"Hot list fetch failed: {e}")
        return []

    items = []
    for idx, item in enumerate(data.get("data", [])[:limit]):
        title = (item.get("Title") or "").strip()
        if not title:
            continue
        items.append({
            "title": title,
            "url": item.get("Url", ""),
            "hot_score": item.get("HotValue", 0),
            "rank": idx + 1,
            "query": item.get("QueryWord", title),
        })

    logger.info(f"Fetched {len(items)} hot topics")
    return items
