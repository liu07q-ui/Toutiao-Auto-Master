"""今日头条文章抓取 — HTTP + Playwright 浏览器回退"""
import asyncio
import re
import json
import httpx
from bs4 import BeautifulSoup

from core.logger import get_logger

logger = get_logger("toutiao.scraper")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"


async def fetch_article(url: str) -> dict | None:
    """
    抓取头条文章正文
    返回: {title, body, images, publish_time, author, source_url}
    反爬严重时返回 None，需用 fetch_article_via_browser
    """
    headers = {
        "User-Agent": UA,
        "Referer": "https://www.toutiao.com/",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }

    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            html = resp.text
            soup = BeautifulSoup(html, "lxml")
    except Exception as e:
        logger.error(f"Fetch failed: {e}")
        return None

    result = {
        "title": "",
        "body": "",
        "images": [],
        "publish_time": "",
        "author": "",
        "source_url": str(resp.url),
    }

    # Method 1: RENDER_DATA
    for script in soup.find_all("script"):
        text = script.string or ""
        if "RENDER_DATA" in text:
            match = re.search(r'RENDER_DATA\s*[=:]\s*(\{.*?\});\s*\n', text, re.DOTALL)
            if match:
                try:
                    data = json.loads(match.group(1))
                    extracted = _extract_render_data(data)
                    if extracted:
                        result.update(extracted)
                        if result["title"] and result["body"]:
                            logger.info(f"Scraped: {result['title'][:40]}...")
                            return result
                except (json.JSONDecodeError, KeyError):
                    pass

    # Method 2: Meta / ld+json
    ld = soup.find("script", type="application/ld+json")
    if ld and ld.string:
        try:
            ld_data = json.loads(ld.string)
            result["title"] = result["title"] or ld_data.get("headline", "")
            result["body"] = result["body"] or ld_data.get("articleBody", "")
            result["publish_time"] = result["publish_time"] or ld_data.get("datePublished", "")
        except json.JSONDecodeError:
            pass

    # Method 3: HTML semantics
    if not result["title"]:
        og_title = soup.find("meta", property="og:title")
        if og_title:
            result["title"] = og_title.get("content", "")
        if not result["title"]:
            h1 = soup.find("h1") or soup.find("title")
            if h1:
                result["title"] = h1.get_text(strip=True)

    if not result["body"]:
        for sel in ["article", '[class*="article-content"]', '[class*="content"]', '[class*="detail"]', ".article"]:
            container = soup.select_one(sel)
            if container:
                for tag in container.find_all(["script", "style", "nav", "footer"]):
                    tag.decompose()
                text = container.get_text(separator="\n", strip=True)
                if len(text) > 100:
                    result["body"] = text
                    break

    if not result["body"]:
        paragraphs = soup.find_all("p")
        lines = [p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 10]
        if lines:
            result["body"] = "\n".join(lines)

    # Images
    if not result["images"]:
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or img.get("data-original") or ""
            if src and src.startswith("http") and not any(s in src for s in ["avatar", "icon", "logo", "qr", "1x1", "beacon"]):
                result["images"].append(src)

    # Author / time
    if not result["author"]:
        author_tag = soup.select_one('[class*="author"], [class*="name"], [class*="username"]')
        if author_tag:
            result["author"] = author_tag.get_text(strip=True)

    if not result["publish_time"]:
        time_tag = soup.select_one('[class*="time"], [class*="date"], time, [datetime]')
        if time_tag:
            result["publish_time"] = time_tag.get("datetime") or time_tag.get_text(strip=True)

    logger.info(f"Scraped: title={result['title'][:40]}... body={len(result['body'])} chars, images={len(result['images'])}")
    return result if result["title"] else None


def _extract_render_data(data: dict) -> dict | None:
    """从 __RENDER_DATA__ JSON 中提取文章数据"""
    try:
        def deep_get(d, keys, depth=5):
            if depth == 0:
                return None
            if isinstance(d, dict):
                for k in keys:
                    if k in d:
                        return d[k]
                for v in d.values():
                    r = deep_get(v, keys, depth-1)
                    if r:
                        return r
            elif isinstance(d, list):
                for item in d[:10]:
                    r = deep_get(item, keys, depth-1)
                    if r:
                        return r
            return None

        article = data.get("articleInfo") or data.get("content") or data
        title = deep_get(article, ["title", "Title"]) or ""
        content = deep_get(article, ["content", "text", "richtext", "Content"]) or ""

        if content and isinstance(content, str) and "<" in content:
            soup = BeautifulSoup(content, "lxml")
            content = soup.get_text(separator="\n", strip=True)

        return {"title": str(title), "body": str(content)} if title else None
    except Exception:
        return None


async def fetch_article_via_browser(page, url: str) -> dict | None:
    """用 Playwright 浏览器渲染后抓取"""
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=25000)
        await asyncio.sleep(2)

        result = await page.evaluate("""() => {
            const getText = (sel) => {
                const el = document.querySelector(sel);
                return el ? el.textContent.trim() : '';
            };
            const title = getText('h1') || getText('[class*="title"]') || document.title;

            const bodySelectors = [
                'article', '[class*="article-content"]', '[class*="content"]',
                '[class*="detail"]', '.article'
            ];
            let bodyEl = null;
            for (const sel of bodySelectors) {
                bodyEl = document.querySelector(sel);
                if (bodyEl) break;
            }
            if (!bodyEl) {
                bodyEl = document.createElement('div');
                document.querySelectorAll('p').forEach(p => {
                    if (p.textContent.trim().length > 10) {
                        bodyEl.appendChild(p.cloneNode(true));
                    }
                });
            }
            const body = bodyEl ? bodyEl.textContent.trim() : '';

            const images = [];
            document.querySelectorAll('img').forEach(img => {
                const src = img.src || img.getAttribute('data-src') || '';
                if (src && src.startsWith('http') && !src.includes('avatar') && !src.includes('icon'))
                    images.push(src);
            });

            const author = getText('[class*="author"]') || getText('[class*="name"]');
            const time = getText('[class*="time"]') || getText('time');
            return { title, body, images: images.slice(0, 10), author, publish_time: time };
        }""")

        if result and result.get("title") and result.get("body"):
            result["source_url"] = page.url
            logger.info(f"Browser scraped: {result['title'][:40]}... ({len(result['body'])} chars)")
            return result
    except Exception as e:
        logger.error(f"Browser scrape failed: {e}")
    return None
