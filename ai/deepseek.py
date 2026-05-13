"""DeepSeek API 封装"""
import json
import asyncio
import httpx
from core.config import (
    DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL,
    DEEPSEEK_MAX_TOKENS, DEEPSEEK_TEMPERATURE,
)
from core.logger import get_logger

logger = get_logger("deepseek")

CHAT_URL = f"{DEEPSEEK_BASE_URL}/chat/completions"


async def chat(
    messages: list[dict],
    model: str = None,
    temperature: float = DEEPSEEK_TEMPERATURE,
    max_tokens: int = DEEPSEEK_MAX_TOKENS,
    response_format: str = None,
) -> str:
    payload = {
        "model": model or DEEPSEEK_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if response_format == "json_object":
        payload["response_format"] = {"type": "json_object"}

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(CHAT_URL, json=payload, headers=headers)
                if resp.status_code == 429:
                    wait = min(30, 2 ** attempt * 3)
                    logger.warning(f"Rate limited, waiting {wait}s")
                    await asyncio.sleep(wait)
                    continue
                if resp.status_code != 200:
                    logger.error(f"DeepSeek API error {resp.status_code}: {resp.text[:200]}")
                    if attempt < 2:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    return ""
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            logger.warning(f"Timeout on attempt {attempt+1}")
            if attempt < 2:
                await asyncio.sleep(3)
        except Exception as e:
            logger.error(f"DeepSeek API exception: {e}")
            if attempt < 2:
                await asyncio.sleep(2)
    return ""


async def chat_json(
    messages: list[dict],
    model: str = None,
    temperature: float = 0.3,
) -> dict | None:
    text = await chat(messages, model=model, temperature=temperature, response_format="json_object")
    if not text:
        return None
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:])
    if text.endswith("```"):
        text = text[:-3]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        import re
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        logger.error(f"Failed to parse JSON: {text[:200]}")
        return None
