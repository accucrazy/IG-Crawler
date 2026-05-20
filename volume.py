"""聲量計算與情緒彙總。

公式：聲量 = 貼文數 * 10 + 按讚總數 * 3 + 留言總數 * 5
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

import config


def compute_volume(
    posts: list[dict[str, Any]] | None = None,
    analyses: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if posts is None:
        posts = json.loads(config.POSTS_JSON.read_text(encoding="utf-8")) if config.POSTS_JSON.exists() else []
    if analyses is None:
        analyses = json.loads(config.ANALYSIS_JSON.read_text(encoding="utf-8")) if config.ANALYSIS_JSON.exists() else []

    weights = config.VOLUME_WEIGHTS
    n_posts = len(posts)
    total_likes = sum(int(p.get("likes", 0) or 0) for p in posts)
    total_comments = sum(int(p.get("comments", 0) or 0) for p in posts)

    volume = (
        n_posts * weights["post"]
        + total_likes * weights["like"]
        + total_comments * weights["comment"]
    )

    analysis_by_shortcode = {a.get("shortcode"): a for a in analyses}
    sentiment_counter: Counter[str] = Counter()
    sentiment_scores: list[float] = []
    kfc_relevance_scores: list[float] = []
    topic_counter: Counter[str] = Counter()
    product_counter: Counter[str] = Counter()

    per_post_rows: list[dict[str, Any]] = []
    for p in posts:
        a = analysis_by_shortcode.get(p["shortcode"], {})
        sentiment = (a.get("sentiment") or "unknown").lower()
        sentiment_counter[sentiment] += 1
        if isinstance(a.get("sentiment_score"), (int, float)):
            sentiment_scores.append(float(a["sentiment_score"]))
        if isinstance(a.get("kfc_relevance_score"), (int, float)):
            kfc_relevance_scores.append(float(a["kfc_relevance_score"]))
        for t in a.get("topics", []) or []:
            if isinstance(t, str) and t.strip():
                topic_counter[t.strip()] += 1
        for prod in a.get("products_mentioned", []) or []:
            if isinstance(prod, str) and prod.strip():
                product_counter[prod.strip()] += 1

        post_volume = (
            weights["post"]
            + int(p.get("likes", 0) or 0) * weights["like"]
            + int(p.get("comments", 0) or 0) * weights["comment"]
        )
        per_post_rows.append({
            "shortcode": p["shortcode"],
            "url": p.get("url", ""),
            "owner": p.get("owner_username", ""),
            "timestamp": p.get("timestamp", ""),
            "source_hashtag": p.get("source_hashtag", ""),
            "likes": p.get("likes", 0),
            "comments": p.get("comments", 0),
            "post_volume": post_volume,
            "sentiment": sentiment,
            "sentiment_score": a.get("sentiment_score"),
            "kfc_relevance_score": a.get("kfc_relevance_score"),
            "summary": a.get("summary", ""),
            "products_mentioned": ", ".join(a.get("products_mentioned", []) or []),
            "topics": ", ".join(a.get("topics", []) or []),
        })

    avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else None
    avg_relevance = sum(kfc_relevance_scores) / len(kfc_relevance_scores) if kfc_relevance_scores else None

    summary = {
        "weights": weights,
        "post_count": n_posts,
        "total_likes": total_likes,
        "total_comments": total_comments,
        "volume_score": volume,
        "volume_breakdown": {
            "by_posts": n_posts * weights["post"],
            "by_likes": total_likes * weights["like"],
            "by_comments": total_comments * weights["comment"],
        },
        "sentiment_distribution": dict(sentiment_counter),
        "average_sentiment_score": avg_sentiment,
        "average_kfc_relevance": avg_relevance,
        "top_topics": topic_counter.most_common(15),
        "top_products": product_counter.most_common(15),
        "top_posts_by_volume": sorted(per_post_rows, key=lambda r: r["post_volume"], reverse=True)[:10],
    }

    config.VOLUME_JSON.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    df = pd.DataFrame(per_post_rows)
    df.to_csv(config.SUMMARY_CSV, index=False, encoding="utf-8-sig")

    print("\n========== 聲量報告 ==========")
    print(f"貼文數: {n_posts}  總讚: {total_likes}  總留言: {total_comments}")
    print(
        f"聲量 = {n_posts}×{weights['post']} + {total_likes}×{weights['like']} + "
        f"{total_comments}×{weights['comment']} = {volume}"
    )
    print(f"情緒分佈: {dict(sentiment_counter)}")
    if avg_sentiment is not None:
        print(f"平均情緒分數: {avg_sentiment:.3f}")
    if avg_relevance is not None:
        print(f"平均肯德基相關度: {avg_relevance:.3f}")
    print(f"輸出: {config.VOLUME_JSON}")
    print(f"輸出: {config.SUMMARY_CSV}")
    return summary


if __name__ == "__main__":
    compute_volume()
