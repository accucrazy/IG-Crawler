"""一條龍：爬蟲 -> Gemini 分析 -> 聲量計算 -> HTML 報告。

用法：
    python main.py                # 全流程 (預設)
    python main.py crawl          # 只跑爬蟲
    python main.py analyze        # 只跑 Gemini 分析
    python main.py volume         # 只跑聲量計算
    python main.py report         # 只產 HTML 報告
    python main.py demo           # 用示範資料跑分析+報告
"""
from __future__ import annotations

import sys

import config
from analyzer import analyze_all
from crawler import crawl
from demo_data import write_demo
from report import render as render_report
from volume import compute_volume


def run_all() -> None:
    print(">>> Step 1/4 抓取 IG 貼文")
    posts = crawl()

    if not posts:
        print("沒有抓到任何貼文，流程結束。")
        return

    print(">>> Step 2/4 Gemini 圖文/影片分析")
    analyses = analyze_all(posts)

    print(">>> Step 3/4 聲量計算")
    compute_volume(posts, analyses)

    print(">>> Step 4/4 HTML 報告")
    render_report()

    print("\n全部完成。檔案位置：")
    print(f"  原始貼文: {config.POSTS_JSON}")
    print(f"  AI 分析:  {config.ANALYSIS_JSON}")
    print(f"  聲量總表: {config.VOLUME_JSON}")
    print(f"  CSV 摘要: {config.SUMMARY_CSV}")
    print(f"  HTML 報告: {config.REPORT_HTML}")
    print(f"  下載媒體: {config.MEDIA_DIR}")


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "crawl":
        crawl()
    elif cmd == "analyze":
        analyze_all()
    elif cmd == "volume":
        compute_volume()
    elif cmd == "all":
        run_all()
    elif cmd == "report":
        render_report()
    elif cmd == "demo":
        posts = write_demo()
        analyses = analyze_all(posts)
        compute_volume(posts, analyses)
        render_report()
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
