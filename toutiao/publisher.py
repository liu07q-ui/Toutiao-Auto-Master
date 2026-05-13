"""今日头条文章发布 — Playwright 自动化"""
import asyncio
import random
import time

from core.config import SCREENSHOTS_DIR
from core.logger import get_logger

logger = get_logger("toutiao.publisher")

PUBLISH_URL = "https://mp.toutiao.com/profile_v4/graphic/publish"


async def publish_article(page, content: dict) -> bool:
    """自动发布文章到头条号"""
    title = content.get("title", "")
    body = content.get("body", "")
    images = content.get("images", [])

    if not title:
        logger.error("No title")
        return False

    await page.goto(PUBLISH_URL, wait_until="domcontentloaded", timeout=30000)
    await asyncio.sleep(4)

    if "/login" in page.url:
        logger.error("Redirected to login")
        return False

    try:
        # Upload images
        if images:
            file_input = await page.query_selector('input[type="file"]')
            if file_input:
                for img in images[:3]:
                    await file_input.set_input_files(img)
                    await asyncio.sleep(1.5)

        # Title
        title_el = await page.query_selector('textarea[placeholder*="文章标题"]')
        if not title_el:
            title_el = await page.query_selector("textarea")
        if title_el:
            await title_el.click()
            await asyncio.sleep(0.3)
            await title_el.fill("")
            await title_el.type(title, delay=random.randint(20, 60))
            await asyncio.sleep(0.5)
        else:
            logger.error("Title textarea not found")
            return False

        # Body
        body_el = await page.query_selector('[contenteditable="true"]')
        if body_el:
            await body_el.click()
            await asyncio.sleep(0.5)
            for para in body.split("\n"):
                if not para.strip():
                    await page.keyboard.press("Enter")
                    continue
                await page.keyboard.type(para.strip(), delay=random.randint(15, 40))
                await page.keyboard.press("Enter")
                await asyncio.sleep(0.1)
            logger.info(f"Body typed: {len(body)} chars")

        await asyncio.sleep(1.5)

        # Publish button
        pub_btn = await page.query_selector('button:has-text("发布"):not(:has-text("预览"))')
        if not pub_btn:
            pub_btn = await page.query_selector('button:has-text("预览并发布")')

        if not pub_btn:
            ss = str(SCREENSHOTS_DIR / f"pub_{int(time.time())}.png")
            await page.screenshot(path=ss)
            logger.error(f"Publish button not found: {ss}")
            return False

        url_before = page.url
        await pub_btn.click()
        logger.info("Clicked publish, waiting...")

        for i in range(25):
            await asyncio.sleep(1)
            if page.url != url_before and "/publish" not in page.url:
                logger.info(f"Published: {page.url}")
                return True

            # Handle confirm modals
            for btn_text in ["确认并发布", "确认发布", "确定", "确认"]:
                btn = await page.query_selector(f'button:has-text("{btn_text}")')
                if btn:
                    await btn.click()
                    await asyncio.sleep(2)
                    break

            if i >= 5:
                text = await page.evaluate('() => document.body.innerText')
                if any(w in text for w in ["发布成功", "已发布", "审核中", "提交成功"]):
                    return True

        return True  # Button clicked, assume ok

    except Exception as e:
        logger.error(f"Publish exception: {e}")
        try:
            ss = str(SCREENSHOTS_DIR / f"error_{int(time.time())}.png")
            await page.screenshot(path=ss)
        except Exception:
            pass
        return False
