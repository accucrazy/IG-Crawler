"""Instagram 肯德基貼文爬蟲（多來源、斷點續傳、可無上限）。

來源：
1. hashtag (config.HASHTAGS)         - 公開搜尋池
2. profile (config.PROFILES)         - 官方帳號 (kfctaiwan)

特色：
- MAX_POSTS_PER_TAG=0 / MAX_POSTS_PER_PROFILE=0 表示「不設上限」
- RESUME=1 時自動讀取 posts.json 已有的 shortcode 跳過
- 每抓 N 篇就 flush 到 posts.json，斷掉重啟可續傳
- 隨機延遲 + 429 自動冷卻
"""
from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

import instaloader
from instaloader import Hashtag, Post, Profile
from tqdm import tqdm

import config


@dataclass
class PostRecord:
    shortcode: str
    url: str
    owner_username: str
    owner_id: int
    caption: str
    hashtags: list[str]
    mentions: list[str]
    likes: int
    comments: int
    timestamp: str
    is_video: bool
    video_view_count: int | None
    video_duration: float | None
    image_paths: list[str] = field(default_factory=list)
    video_path: str | None = None
    display_url: str | None = None
    video_url: str | None = None
    sidecar_urls: list[str] = field(default_factory=list)
    source_type: str = "hashtag"
    source_value: str = ""
    source_hashtag: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _build_loader() -> instaloader.Instaloader:
    loader = instaloader.Instaloader(
        dirname_pattern=str(config.MEDIA_DIR / "{shortcode}"),
        filename_pattern="{shortcode}",
        download_pictures=config.DOWNLOAD_PICTURES,
        download_videos=config.DOWNLOAD_VIDEOS,
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        compress_json=False,
        post_metadata_txt_pattern="",
        sleep=True,
        quiet=True,
        max_connection_attempts=3,
    )

    if config.IG_SESSION_FILE and Path(config.IG_SESSION_FILE).exists():
        try:
            loader.load_session_from_file(
                config.IG_USERNAME or "anonymous", config.IG_SESSION_FILE
            )
            print(f"[crawler] 已載入 session: {config.IG_SESSION_FILE}")
        except Exception as exc:
            print(f"[crawler] session 載入失敗，改以匿名模式: {exc}")
    elif config.IG_USERNAME and config.IG_PASSWORD:
        try:
            loader.login(config.IG_USERNAME, config.IG_PASSWORD)
            print(f"[crawler] 以 {config.IG_USERNAME} 登入成功")
        except Exception as exc:
            print(f"[crawler] 登入失敗，改以匿名模式: {exc}")
    else:
        print("[crawler] 匿名模式 (未登入)。建議設定 IG_USERNAME/IG_PASSWORD 或 IG_SESSION_FILE")

    return loader


def _media_paths_for(shortcode: str) -> tuple[list[str], str | None]:
    folder = config.MEDIA_DIR / shortcode
    images: list[str] = []
    video: str | None = None
    if folder.exists():
        for p in sorted(folder.iterdir()):
            suf = p.suffix.lower()
            if suf in {".jpg", ".jpeg", ".png", ".webp"}:
                images.append(str(p))
            elif suf in {".mp4", ".mov"}:
                video = str(p)
    return images, video


def _post_to_record(post: Post, source_type: str, source_value: str) -> PostRecord:
    images, video = _media_paths_for(post.shortcode)

    display_url: str | None = None
    video_url: str | None = None
    sidecar_urls: list[str] = []
    try:
        display_url = post.url  # IG CDN 主圖
    except Exception:
        display_url = None
    try:
        video_url = post.video_url if post.is_video else None
    except Exception:
        video_url = None
    try:
        if post.typename == "GraphSidecar":
            for node in post.get_sidecar_nodes():
                if node.display_url:
                    sidecar_urls.append(node.display_url)
    except Exception:
        pass

    return PostRecord(
        shortcode=post.shortcode,
        url=f"https://www.instagram.com/p/{post.shortcode}/",
        owner_username=post.owner_username or "",
        owner_id=post.owner_id or 0,
        caption=post.caption or "",
        hashtags=list(post.caption_hashtags) if post.caption else [],
        mentions=list(post.caption_mentions) if post.caption else [],
        likes=int(post.likes or 0),
        comments=int(post.comments or 0),
        timestamp=post.date_utc.isoformat() if post.date_utc else "",
        is_video=bool(post.is_video),
        video_view_count=int(post.video_view_count) if post.is_video and post.video_view_count else None,
        video_duration=float(post.video_duration) if post.is_video and post.video_duration else None,
        image_paths=images,
        video_path=video,
        display_url=display_url,
        video_url=video_url,
        sidecar_urls=sidecar_urls,
        source_type=source_type,
        source_value=source_value,
        source_hashtag=source_value if source_type == "hashtag" else "",
    )


def _load_existing() -> dict[str, PostRecord]:
    if not config.RESUME or not config.POSTS_JSON.exists():
        return {}
    try:
        data = json.loads(config.POSTS_JSON.read_text(encoding="utf-8"))
    except Exception:
        return {}
    out: dict[str, PostRecord] = {}
    for d in data:
        try:
            out[d["shortcode"]] = PostRecord(**{k: v for k, v in d.items() if k in PostRecord.__dataclass_fields__})
        except Exception:
            continue
    if out:
        print(f"[crawler] 續傳模式：已讀入 {len(out)} 篇歷史貼文，會跳過重複")
    return out


def _flush(seen: dict[str, PostRecord]) -> None:
    config.POSTS_JSON.write_text(
        json.dumps([r.to_dict() for r in seen.values()], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _sleep_jitter() -> None:
    base = config.REQUEST_SLEEP
    jitter = random.uniform(0, config.REQUEST_SLEEP_JITTER)
    time.sleep(base + jitter)


def _iter_posts(loader: instaloader.Instaloader, source_type: str, value: str) -> Iterable[Post]:
    if source_type == "hashtag":
        ht = Hashtag.from_name(loader.context, value)
        yield from ht.get_posts()
    elif source_type == "profile":
        prof = Profile.from_username(loader.context, value)
        yield from prof.get_posts()
    else:
        raise ValueError(f"Unknown source_type: {source_type}")


def _crawl_one_source(
    loader: instaloader.Instaloader,
    source_type: str,
    value: str,
    limit: int,
    seen: dict[str, PostRecord],
    total_limit: int,
) -> int:
    label = f"#{value}" if source_type == "hashtag" else f"@{value}"
    target_desc = "無上限" if limit == 0 else f"最多 {limit} 篇"
    print(f"\n[crawler] 抓取 {label} ({target_desc})")
    fetched = 0
    pbar = tqdm(desc=label, total=limit if limit else None)
    try:
        for post in _iter_posts(loader, source_type, value):
            if limit and fetched >= limit:
                break
            if total_limit and len(seen) >= total_limit:
                print(f"\n[crawler] 已達總數上限 {total_limit}")
                return fetched
            if post.shortcode in seen:
                continue
            try:
                if config.DOWNLOAD_PICTURES or config.DOWNLOAD_VIDEOS:
                    loader.download_post(post, target=Path(post.shortcode))
            except instaloader.exceptions.TooManyRequestsException:
                print(f"\n[crawler] 429 速率限制，冷卻 {config.COOL_DOWN_AFTER_429}s")
                time.sleep(config.COOL_DOWN_AFTER_429)
            except Exception as exc:
                print(f"\n[crawler] 下載 {post.shortcode} 失敗: {exc}")
            record = _post_to_record(post, source_type, value)
            seen[post.shortcode] = record
            fetched += 1
            pbar.update(1)
            if fetched % 10 == 0:
                _flush(seen)
            _sleep_jitter()
    except instaloader.exceptions.TooManyRequestsException:
        print(f"\n[crawler] {label} 觸發 429，冷卻 {config.COOL_DOWN_AFTER_429}s 後跳下一個來源")
        time.sleep(config.COOL_DOWN_AFTER_429)
    except instaloader.exceptions.LoginRequiredException as exc:
        print(f"\n[crawler] {label} 需要登入: {exc}")
    except Exception as exc:
        print(f"\n[crawler] {label} 發生例外: {exc}")
    finally:
        pbar.close()
        _flush(seen)
    print(f"[crawler] {label} 本次新增 {fetched} 篇，累計 {len(seen)} 篇")
    return fetched


def crawl(
    hashtags: list[str] | None = None,
    profiles: list[str] | None = None,
    max_per_tag: int | None = None,
    max_per_profile: int | None = None,
    max_total: int | None = None,
) -> list[dict[str, Any]]:
    hashtags = hashtags if hashtags is not None else config.HASHTAGS
    profiles = profiles if profiles is not None else config.PROFILES
    per_tag = max_per_tag if max_per_tag is not None else config.MAX_POSTS_PER_TAG
    per_profile = max_per_profile if max_per_profile is not None else config.MAX_POSTS_PER_PROFILE
    total_limit = max_total if max_total is not None else config.MAX_TOTAL_POSTS

    loader = _build_loader()
    seen: dict[str, PostRecord] = _load_existing()

    for tag in hashtags:
        if total_limit and len(seen) >= total_limit:
            break
        _crawl_one_source(loader, "hashtag", tag, per_tag, seen, total_limit)

    for prof in profiles:
        if total_limit and len(seen) >= total_limit:
            break
        _crawl_one_source(loader, "profile", prof, per_profile, seen, total_limit)

    records = [r.to_dict() for r in seen.values()]
    _flush(seen)
    print(f"\n[crawler] 全部來源完成，共 {len(records)} 篇 -> {config.POSTS_JSON}")
    return records


if __name__ == "__main__":
    crawl()
