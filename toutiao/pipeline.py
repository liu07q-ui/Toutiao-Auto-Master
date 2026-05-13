"""头条 AI 内容流水线 — 热榜 → 找文章 → AI 评测 → 仿写"""
import asyncio
import json
import os
import re
import uuid

import httpx
from bs4 import BeautifulSoup

from core.logger import get_logger
from toutiao.hot_list import fetch_hot_list
from toutiao.scraper import fetch_article, fetch_article_via_browser
from toutiao.img_utils import process_image
from ai.deepseek import chat_json, chat as deepseek_chat

logger = get_logger("toutiao.pipeline")

# ── AI Prompts ──
EVAL_SYSTEM = """你是顶级内容运营专家。阅读一篇今日头条热门文章，分析它为什么火、是否值得仿写。

评测维度:
1. 传播机制: 争议/共鸣/猎奇/实用/情感/信息差
2. 目标人群: 谁会看？谁会转发？
3. 文章风格: 新闻体/故事体/测评体/清单体/图文流
4. 仿写价值: 0-100
5. 风格特点: 句式特点、收尾方式、互动引导方式

输出JSON:
{"viral_score": 0-100, "core_driver": "...", "target_audience": "...", "content_style": "...", "stylistic_notes": "...", "rewrite_value": 0-100, "key_insight": "..."}"""

REWRITE_SYSTEM = """你是专业内容创作者。根据一篇原文，仿写一篇全新的文章。

核心要求:
1. 严格模仿原文的句式节奏和语气
2. 严格模仿原文的收尾方式——原文怎么结束你就怎么结束
3. 核心信息点和话题可以保留，但用全新的叙事结构、案例、语言表达
4. 标题要有同样的抓眼力度但完全不同措辞
5. 正文长度与原文相当（±20%）
6. 不要出现"据报导"、"据了解"、"原文"等套话
7. 像真人作者写的，不像AI

原文风格参考: {stylistic_notes}

输出JSON:
{"title": "仿写标题", "body": "仿写正文..."}"""


async def run_pipeline(limit: int = 10, min_score: int = 70, headless: bool = False) -> dict:
    """
    全自动流水线:
    1. 抓热榜 → 2. 浏览器找真实文章 → 3. 抓原文 → 4. AI 评测 → 5. AI 仿写
    """
    result = {
        "scanned": 0, "found": 0, "scraped": 0,
        "evaluated": 0, "rewritten": 0, "skipped": 0,
        "articles": [],
    }

    logger.info("=" * 50)
    logger.info("Pipeline started")

    # ── 1. 热榜 ──
    hot_items = await fetch_hot_list(limit)
    result["scanned"] = len(hot_items)
    if not hot_items:
        logger.error("No hot items found")
        return result

    # ── 2. 找真实文章 ──
    articles = await _find_real_articles(hot_items[:15], headless)
    result["found"] = len(articles)
    logger.info(f"Hot: {len(hot_items)}, Articles: {len(articles)}")

    # ── 3-4. 抓取 + 评测 ──
    evaluated = []
    for i, art in enumerate(articles):
        try:
            full = await _scrape_article(art, headless)
            if not full or not full.get("body", "").strip():
                result["skipped"] += 1
                continue
            result["scraped"] += 1

            analysis = await _evaluate_article(full)
            if not analysis:
                result["skipped"] += 1
                continue
            result["evaluated"] += 1

            score = analysis.get("viral_score", 0)
            full["analysis"] = analysis

            if score >= min_score:
                evaluated.append(full)
                logger.info(f"  [{i+1}] ✅ {score}分 — {full['title'][:40]}")
            else:
                result["skipped"] += 1
                logger.info(f"  [{i+1}] ⏭ {score}分 — {full['title'][:40]}")

        except Exception as e:
            logger.error(f"Error [{i}]: {e}")
            result["skipped"] += 1

        await asyncio.sleep(1.5)

    evaluated.sort(key=lambda x: x["analysis"].get("viral_score", 0), reverse=True)
    to_rewrite = evaluated[:5]

    # ── 5. 仿写 ──
    for article in to_rewrite:
        try:
            rewritten = await _rewrite_article(article)
            if not rewritten:
                continue
            result["rewritten"] += 1

            result["articles"].append({
                "original_title": article["title"],
                "rewritten_title": rewritten.get("title", ""),
                "rewritten_body": rewritten.get("body", ""),
                "score": article["analysis"].get("viral_score", 0),
                "style": article["analysis"].get("content_style", ""),
                "core_driver": article["analysis"].get("core_driver", ""),
                "key_insight": article["analysis"].get("key_insight", ""),
                "original_images": article.get("images", []),
            })
            await asyncio.sleep(2)
        except Exception as e:
            logger.error(f"Rewrite error: {e}")

    logger.info(f"Pipeline done: {result['rewritten']} rewritten")
    return result


# ── Internals ──

async def _find_real_articles(items: list[dict], headless: bool) -> list[dict]:
    """用 Playwright 从话题页找真实文章链接"""
    from playwright.async_api import async_playwright

    real = []
    pw = await async_playwright().start()
    browser = await pw.chromium.launch(headless=headless)

    try:
        for item in items[:15]:
            page = await browser.new_page()
            try:
                url = item.get("url", "")
                if url:
                    await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                    await asyncio.sleep(2)

                    links = await page.evaluate("""() => {
                        const r = [];
                        document.querySelectorAll('a[href*="/article/"], a[href*="/group/"], a[href*="/a/"]').forEach(a => {
                            if (a.href.includes('toutiao.com') && !a.href.includes('trending')) {
                                const t = a.textContent.trim();
                                if (t && t.length > 5) r.push({url: a.href, title: t});
                            }
                        });
                        return r.slice(0, 3);
                    }""")
                    for link in links:
                        real.append({
                            "title": link["title"],
                            "url": link["url"],
                            "hot_score": item.get("hot_score", 0),
                        })
            except Exception as e:
                logger.warning(f"Find articles failed for '{item['title'][:30]}': {e}")
            finally:
                await page.close()
            await asyncio.sleep(0.5)
    finally:
        await browser.close()
        await pw.stop()

    seen = set()
    unique = []
    for a in real:
        if a["url"] not in seen:
            seen.add(a["url"])
            unique.append(a)
    return unique


async def _scrape_article(item: dict, headless: bool) -> dict | None:
    """抓取文章（HTTP + 浏览器回退）"""
    url = item.get("url", "")
    if not url:
        return None

    article = await fetch_article(url)
    if not article or not article.get("body", "").strip():
        from playwright.async_api import async_playwright
        pw = await async_playwright().start()
        browser = await pw.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            article = await fetch_article_via_browser(page, url)
        finally:
            await page.close()
            await browser.close()
            await pw.stop()

    if article:
        article["hot_score"] = item.get("hot_score", 0)
    return article


async def _evaluate_article(article: dict) -> dict | None:
    """AI 评测原文"""
    body = article.get("body", "")
    body_summary = body[:2500] if len(body) > 2500 else body

    prompt = f"""分析这篇热门文章的仿写价值:

标题: {article.get('title', '')}
正文:
{body_summary}

请用中文回答，JSON格式。"""

    messages = [
        {"role": "system", "content": EVAL_SYSTEM},
        {"role": "user", "content": prompt},
    ]
    return await chat_json(messages, temperature=0.5)


async def _rewrite_article(article: dict) -> dict | None:
    """AI 仿写"""
    analysis = article.get("analysis", {})
    stylistic = analysis.get("stylistic_notes", "模仿原文的句式和语气")

    prompt = f"""根据以下原文，仿写一篇风格相同的新文章。

原文标题: {article.get('title', '')}
原文正文:
{article.get('body', '')[:3500]}

请严格模仿原文的句式、语气、结尾方式。输出JSON。"""

    messages = [
        {"role": "system", "content": REWRITE_SYSTEM.format(stylistic_notes=stylistic)},
        {"role": "user", "content": prompt},
    ]

    text = await deepseek_chat(messages, temperature=0.75, max_tokens=4000, response_format="json_object")
    if not text:
        return None

    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text[:-3]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        depth = 0
        start = -1
        for i, ch in enumerate(text):
            if ch == '{':
                if depth == 0:
                    start = i
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0 and start >= 0:
                    try:
                        return json.loads(text[start:i+1])
                    except json.JSONDecodeError:
                        continue
        logger.error(f"Failed to parse: {text[:200]}")
        return None
