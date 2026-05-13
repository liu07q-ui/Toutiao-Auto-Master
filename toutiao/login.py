"""今日头条二维码登录"""
import asyncio
import time
from pathlib import Path

from core.config import SCREENSHOTS_DIR
from core.logger import get_logger

logger = get_logger("toutiao.login")

LOGIN_URL = "https://mp.toutiao.com/profile_v4/graphic/publish"


async def login_with_qr() -> dict | None:
    """
    二维码登录头条号，返回 cookies 和 user_agent。
    在 headless=false 模式下运行，用户可以扫码。
    """
    from playwright.async_api import async_playwright

    pw = await async_playwright().start()
    browser = await pw.chromium.launch(headless=False)
    context = await browser.new_context(
        viewport={"width": 1440, "height": 900},
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
        locale="zh-CN",
    )
    page = await context.new_page()

    logger.info("Opening Toutiao login page...")
    await page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=30000)
    await asyncio.sleep(3)

    # 截图
    qr_path = str(SCREENSHOTS_DIR / f"toutiao_qr_{int(time.time())}.png")
    await page.screenshot(path=qr_path, full_page=False)
    logger.info(f"QR screenshot saved: {qr_path}")
    print(f"\n📱 请用今日头条 App 扫描二维码（截图已保存: {qr_path}）")
    print("   等待扫码登录...")

    # 等待登录
    for i in range(90):  # 3 min timeout
        await asyncio.sleep(2)
        if "/login" not in page.url:
            try:
                cookies = await context.cookies()
                ua = await page.evaluate("navigator.userAgent")
                logger.info(f"Login OK ({len(cookies)} cookies)")
                await browser.close()
                await pw.stop()
                return {
                    "cookies": cookies,
                    "user_agent": ua,
                }
            except Exception as e:
                logger.error(f"Cookie save failed: {e}")
                break
        if i % 10 == 0:
            print(f"   等待中... ({i*2}s)")

    await browser.close()
    await pw.stop()
    logger.error("Login timed out")
    return None
