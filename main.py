#!/usr/bin/env python3
"""Toutiao-Auto-Master — 今日头条 AI 自动化系统

用法:
  python main.py scan             扫描热榜 + AI 仿写
  python main.py scan --top 20    扫描前20条
  python main.py login            二维码登录头条号
  python main.py publish          发布审核通过的文章
  python main.py status           查看系统状态
"""
import asyncio
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


async def cmd_scan(args):
    """扫描热榜 → 找文章 → AI 评测 → 仿写"""
    from toutiao.pipeline import run_pipeline

    print(f"\n🔍 今日头条 AI 扫描流水线")
    print(f"   热榜条数: {args.top}")
    print(f"   最低评分: {args.min_score}")
    print(f"   Headless: {args.headless}\n")

    result = await run_pipeline(
        limit=args.top,
        min_score=args.min_score,
        headless=args.headless,
    )

    print(f"\n{'='*50}")
    print(f"📊 扫描完成")
    print(f"   热榜:     {result['scanned']} 条")
    print(f"   找到文章: {result['found']} 篇")
    print(f"   成功抓取: {result['scraped']} 篇")
    print(f"   完成评测: {result['evaluated']} 篇")
    print(f"   AI 仿写:  {result['rewritten']} 篇")

    if result["articles"]:
        print(f"\n{'='*50}")
        print(f"🔥 仿写结果:\n")
        for i, art in enumerate(result["articles"]):
            print(f"  [{i+1}] {art['score']}分 | {art['style']}")
            print(f"      原文: {art['original_title'][:60]}")
            print(f"      仿写: {art['rewritten_title'][:60]}")
            print(f"      传播: {art.get('core_driver', '?')}")
            print()

            # Save to file
            out_dir = Path("data") / "output"
            out_dir.mkdir(parents=True, exist_ok=True)
            fname = out_dir / f"article_{i+1}.json"
            fname.write_text(
                json.dumps(art, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f"      💾 已保存: {fname}")

            # Show body preview
            body = art.get("rewritten_body", "")
            if body:
                print(f"      📄 正文预览: {body[:200]}...")
            print()


async def cmd_login(args):
    """二维码登录头条号"""
    from toutiao.login import login_with_qr

    print("\n📱 今日头条二维码登录\n")
    result = await login_with_qr()
    if result:
        print(f"\n✅ 登录成功!")
        print(f"   Cookies: {len(result['cookies'])} 条")
    else:
        print("\n❌ 登录超时，请重试")


async def cmd_publish(args):
    """发布文章"""
    from toutiao.publisher import publish_article

    data_dir = Path("data") / "output"
    if not data_dir.exists():
        print("❌ 没有待发布文章，请先运行 scan")
        return

    files = sorted(data_dir.glob("article_*.json"))
    if not files:
        print("❌ 没有待发布文章")
        return

    article = json.loads(files[0].read_text(encoding="utf-8"))
    print(f"\n📤 发布: {article['rewritten_title'][:60]}\n")

    # 需要完整的浏览器上下文（含登录态），这里提供接口
    print("请在已登录的浏览器中运行发布，或使用 main.py 的完整流程")


async def cmd_status(args):
    """查看系统状态"""
    from core.config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL

    print("\n📊 系统状态\n")
    print(f"   DeepSeek API:  {'✅ 已配置' if DEEPSEEK_API_KEY else '❌ 未配置'}")
    print(f"   DeepSeek 模型: {DEEPSEEK_MODEL}")
    print(f"   数据目录:     data/")

    # Check if Playwright is installed
    try:
        from playwright.async_api import async_playwright
        print(f"   Playwright:    ✅ 已安装")
    except ImportError:
        print(f"   Playwright:    ❌ 未安装 (运行 setup.sh)")

    print()


def main():
    parser = argparse.ArgumentParser(
        description="Toutiao-Auto-Master — 今日头条 AI 自动化",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py scan                    # 扫描热榜 + AI仿写
  python main.py scan --top 30           # 扫描前30条
  python main.py login                   # 二维码登录头条号
  python main.py status                  # 查看系统状态
        """,
    )

    sub = parser.add_subparsers(dest="command")

    p_scan = sub.add_parser("scan", help="扫描热榜 + AI 评测 + 仿写")
    p_scan.add_argument("--top", type=int, default=10, help="热榜条数 (默认10)")
    p_scan.add_argument("--min-score", type=int, default=70, help="最低仿写评分 (默认70)")
    p_scan.add_argument("--headless", action="store_true", default=False, help="无头模式")

    p_login = sub.add_parser("login", help="二维码登录头条号")

    p_pub = sub.add_parser("publish", help="发布待审文章")

    p_status = sub.add_parser("status", help="系统状态")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    if args.command == "scan":
        asyncio.run(cmd_scan(args))
    elif args.command == "login":
        asyncio.run(cmd_login(args))
    elif args.command == "publish":
        asyncio.run(cmd_publish(args))
    elif args.command == "status":
        asyncio.run(cmd_status(args))


if __name__ == "__main__":
    main()
