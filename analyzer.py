"""使用 Gemini 對抓下來的圖文/影片做內容理解與情緒分析。"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import google.generativeai as genai
from tqdm import tqdm

import config

_GENAI_CONFIGURED = False


def _ensure_genai_configured() -> None:
    global _GENAI_CONFIGURED
    if _GENAI_CONFIGURED:
        return
    genai.configure(api_key=config.require_gemini_key())
    _GENAI_CONFIGURED = True

ANALYSIS_PROMPT = """你是社群媒體分析師，請分析下方這則 Instagram 貼文（與隨附的圖片/影片）。
請以「繁體中文」回答，並嚴格輸出 JSON，不要加上 ```json 或任何說明文字。

要求 JSON 結構如下：
{
  "summary": "30~80 字的貼文摘要，需綜合圖文/影片內容",
  "topics": ["主題1", "主題2"],
  "products_mentioned": ["提到的肯德基產品名稱"],
  "visual_description": "對圖片/影片的視覺描述 (場景、人物、產品、構圖)",
  "is_kfc_related": true,
  "kfc_relevance_score": 0.0,
  "sentiment": "positive | neutral | negative",
  "sentiment_score": 0.0,
  "sentiment_reason": "解釋為何是這個情緒，引用文字或畫面證據",
  "engagement_hooks": ["這篇可能引發互動的點"],
  "marketing_value": "這則內容對肯德基品牌的行銷價值簡評"
}

規則：
- kfc_relevance_score: 0~1，1 表示完全與肯德基相關。
- sentiment_score: -1~1，正向越接近 1，負向越接近 -1。
- 若無法判斷某欄位請填空字串或空陣列，但 JSON 結構必須完整。
- 不要輸出 JSON 以外任何文字。

貼文資訊：
- 作者: __OWNER__
- 發佈時間: __TIMESTAMP__
- 來源 hashtag: #__SOURCE_TAG__
- 按讚: __LIKES__，留言: __COMMENTS__
- 內文:
\"\"\"
__CAPTION__
\"\"\"
"""


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
    return {"_raw": text, "_parse_error": True}


def _upload_media(paths: list[str]) -> list[Any]:
    parts: list[Any] = []
    for path in paths:
        p = Path(path)
        if not p.exists():
            continue
        try:
            uploaded = genai.upload_file(path=str(p))
            if uploaded.mime_type and uploaded.mime_type.startswith("video"):
                deadline = time.time() + 60
                while uploaded.state.name == "PROCESSING" and time.time() < deadline:
                    time.sleep(2)
                    uploaded = genai.get_file(uploaded.name)
            parts.append(uploaded)
        except Exception as exc:
            print(f"[analyzer] 上傳 {p.name} 失敗: {exc}")
    return parts


def analyze_post(model: genai.GenerativeModel, post: dict[str, Any]) -> dict[str, Any]:
    prompt = (
        ANALYSIS_PROMPT
        .replace("__OWNER__", str(post.get("owner_username", "")))
        .replace("__TIMESTAMP__", str(post.get("timestamp", "")))
        .replace("__SOURCE_TAG__", str(post.get("source_hashtag", "")))
        .replace("__LIKES__", str(post.get("likes", 0)))
        .replace("__COMMENTS__", str(post.get("comments", 0)))
        .replace("__CAPTION__", (post.get("caption") or "").strip()[:4000])
    )

    media_paths: list[str] = list(post.get("image_paths") or [])
    if post.get("video_path"):
        media_paths.append(post["video_path"])

    parts: list[Any] = [prompt]
    parts.extend(_upload_media(media_paths))

    try:
        response = model.generate_content(parts, request_options={"timeout": 120})
        text = (response.text or "").strip()
    except Exception as exc:
        return {
            "shortcode": post["shortcode"],
            "error": f"Gemini 呼叫失敗: {exc}",
        }

    parsed = _extract_json(text)
    parsed["shortcode"] = post["shortcode"]
    parsed["url"] = post.get("url", "")
    parsed["owner_username"] = post.get("owner_username", "")
    parsed["likes"] = post.get("likes", 0)
    parsed["comments"] = post.get("comments", 0)
    parsed["timestamp"] = post.get("timestamp", "")
    parsed["source_hashtag"] = post.get("source_hashtag", "")
    return parsed


def analyze_all(posts: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    if posts is None:
        if not config.POSTS_JSON.exists():
            raise FileNotFoundError(f"找不到 {config.POSTS_JSON}，請先執行 crawler.py")
        posts = json.loads(config.POSTS_JSON.read_text(encoding="utf-8"))

    _ensure_genai_configured()
    model = genai.GenerativeModel(config.GEMINI_MODEL)
    results: list[dict[str, Any]] = []

    for post in tqdm(posts, desc="Gemini 分析"):
        result = analyze_post(model, post)
        results.append(result)
        config.ANALYSIS_JSON.write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        time.sleep(1.0)

    print(f"[analyzer] 完成 {len(results)} 篇分析，輸出到 {config.ANALYSIS_JSON}")
    return results


if __name__ == "__main__":
    analyze_all()
