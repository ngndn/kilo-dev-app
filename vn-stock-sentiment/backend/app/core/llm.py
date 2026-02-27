"""LLM provider abstraction for sentiment scoring."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class SentimentResult:
    score: float                      # -1.0 to +1.0
    label: str                        # "bullish" | "bearish" | "neutral"
    confidence: float                 # 0.0 to 1.0
    reasoning: str
    tickers_mentioned: list[str]
    sectors_mentioned: list[str]
    llm_provider: str
    llm_model: str


SYSTEM_PROMPT = """Bạn là chuyên gia phân tích tài chính thị trường chứng khoán Việt Nam.
Nhiệm vụ của bạn là phân tích cảm xúc (sentiment) của tin tức tài chính đối với thị trường chứng khoán Việt Nam.

Hãy trả về JSON với cấu trúc sau (KHÔNG có bất kỳ markdown hay text nào khác):
{
  "score": <float từ -1.0 đến +1.0; -1.0=rất bearish, 0.0=trung lập, +1.0=rất bullish>,
  "label": <"bullish" hoặc "bearish" hoặc "neutral">,
  "confidence": <float từ 0.0 đến 1.0>,
  "reasoning": <giải thích ngắn gọn tại sao bằng tiếng Việt, tối đa 3 câu>,
  "tickers_mentioned": <danh sách mã cổ phiếu được đề cập, ví dụ: ["VIC", "VNM"]>,
  "sectors_mentioned": <danh sách ngành được đề cập, ví dụ: ["Banking", "Real Estate"]>
}

Quy tắc scoring:
- Bullish (+0.5 đến +1.0): Tin tốt, lợi nhuận tăng, tăng vốn, dự án mới, kết quả kinh doanh vượt kỳ vọng
- Slightly bullish (+0.1 đến +0.5): Tin tích cực nhẹ, ổn định, triển vọng khả quan
- Neutral (-0.1 đến +0.1): Không có tác động rõ ràng
- Slightly bearish (-0.5 đến -0.1): Rủi ro nhẹ, không đạt kỳ vọng
- Bearish (-1.0 đến -0.5): Thua lỗ, vi phạm pháp luật, khủng hoảng thanh khoản, tin xấu nghiêm trọng
"""


def _build_user_prompt(title: str, summary: str | None, content: str | None) -> str:
    text = f"Tiêu đề: {title}\n"
    if summary:
        text += f"Tóm tắt: {summary}\n"
    if content:
        # Limit content to first 1500 chars to stay within token limits
        text += f"Nội dung:\n{content[:1500]}\n"
    return text


def _parse_llm_json(raw: str) -> dict[str, Any]:
    """Extract and parse JSON from LLM response, handling markdown fences."""
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.split("\n")
        raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    return json.loads(raw)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def score_with_gemini(
    title: str,
    summary: str | None,
    content: str | None,
) -> SentimentResult:
    import google.generativeai as genai  # type: ignore

    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel(
        model_name=settings.LLM_MODEL_GEMINI,
        system_instruction=SYSTEM_PROMPT,
    )

    user_msg = _build_user_prompt(title, summary, content)
    response = await model.generate_content_async(user_msg)
    raw = response.text

    data = _parse_llm_json(raw)
    return SentimentResult(
        score=float(data.get("score", 0.0)),
        label=data.get("label", "neutral"),
        confidence=float(data.get("confidence", 0.8)),
        reasoning=data.get("reasoning", ""),
        tickers_mentioned=data.get("tickers_mentioned", []),
        sectors_mentioned=data.get("sectors_mentioned", []),
        llm_provider="gemini",
        llm_model=settings.LLM_MODEL_GEMINI,
    )


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def score_with_claude(
    title: str,
    summary: str | None,
    content: str | None,
) -> SentimentResult:
    import anthropic  # type: ignore

    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    user_msg = _build_user_prompt(title, summary, content)

    message = await client.messages.create(
        model=settings.LLM_MODEL_CLAUDE,
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )
    raw = message.content[0].text

    data = _parse_llm_json(raw)
    return SentimentResult(
        score=float(data.get("score", 0.0)),
        label=data.get("label", "neutral"),
        confidence=float(data.get("confidence", 0.8)),
        reasoning=data.get("reasoning", ""),
        tickers_mentioned=data.get("tickers_mentioned", []),
        sectors_mentioned=data.get("sectors_mentioned", []),
        llm_provider="claude",
        llm_model=settings.LLM_MODEL_CLAUDE,
    )


async def score_article(
    title: str,
    summary: str | None = None,
    content: str | None = None,
    provider: str | None = None,
) -> SentimentResult:
    """Score a single article using the configured (or overridden) LLM provider."""
    provider = provider or settings.LLM_PROVIDER
    if provider == "gemini":
        return await score_with_gemini(title, summary, content)
    elif provider == "claude":
        return await score_with_claude(title, summary, content)
    else:
        raise ValueError(f"Unknown LLM provider: {provider!r}")
