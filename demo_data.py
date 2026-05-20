"""示範用肯德基 IG 貼文資料集。

當 Instagram 封鎖未登入抓取時，使用這份資料展示完整 pipeline。
內容仿造實際肯德基台灣社群常見類型（促銷 / 新品 / 活動 / 客訴），
所有按讚/留言數為示範值，並非真實貼文。
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any

import config


def _ts(days_ago: int) -> str:
    return (datetime.utcnow() - timedelta(days=days_ago)).isoformat()


DEMO_POSTS: list[dict[str, Any]] = [
    {
        "shortcode": "DEMO001",
        "url": "https://www.instagram.com/p/DEMO001/",
        "owner_username": "kfctaiwan",
        "owner_id": 0,
        "caption": "全新【香脆雙星派對餐】登場！咔啦脆雞 x 義式香草烤雞，雙享受只要 $299！週末限定加贈勁辣鷄翅2塊，快揪好友一起來分享~ #肯德基 #KFC #派對餐 #咔啦脆雞 #限時優惠",
        "hashtags": ["肯德基", "KFC", "派對餐", "咔啦脆雞", "限時優惠"],
        "mentions": [],
        "likes": 4820,
        "comments": 312,
        "timestamp": _ts(2),
        "is_video": False,
        "video_view_count": None,
        "video_duration": None,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "肯德基",
    },
    {
        "shortcode": "DEMO002",
        "url": "https://www.instagram.com/p/DEMO002/",
        "owner_username": "foodie_taipei",
        "owner_id": 0,
        "caption": "今天去肯德基排了快40分鐘😡 點了蛋撻結果說賣完，店員態度也很差，真的很失望。希望總公司可以改善服務品質。 #肯德基 #客訴 #排隊 #服務態度",
        "hashtags": ["肯德基", "客訴", "排隊", "服務態度"],
        "mentions": [],
        "likes": 156,
        "comments": 89,
        "timestamp": _ts(3),
        "is_video": False,
        "video_view_count": None,
        "video_duration": None,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "肯德基",
    },
    {
        "shortcode": "DEMO003",
        "url": "https://www.instagram.com/p/DEMO003/",
        "owner_username": "kfctaiwan",
        "owner_id": 0,
        "caption": "🐔【蛋撻買6送2】會員APP 限定優惠！下載肯德基APP 任點任選蛋撻 6入即送 2入，週週天天有！#肯德基蛋撻 #KFCApp #會員專屬",
        "hashtags": ["肯德基蛋撻", "KFCApp", "會員專屬"],
        "mentions": [],
        "likes": 6710,
        "comments": 421,
        "timestamp": _ts(5),
        "is_video": True,
        "video_view_count": 88210,
        "video_duration": 18.5,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "肯德基",
    },
    {
        "shortcode": "DEMO004",
        "url": "https://www.instagram.com/p/DEMO004/",
        "owner_username": "weekend_eats_tw",
        "owner_id": 0,
        "caption": "週末家庭聚餐就是要肯德基的全家餐桶啊！9塊咔啦脆雞配上薯條跟玉米濃湯，CP值超高👍 小朋友吃到嘴角笑開花。 #kfc #肯德基 #家庭聚餐 #全家餐",
        "hashtags": ["kfc", "肯德基", "家庭聚餐", "全家餐"],
        "mentions": [],
        "likes": 980,
        "comments": 47,
        "timestamp": _ts(1),
        "is_video": False,
        "video_view_count": None,
        "video_duration": None,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "kfc",
    },
    {
        "shortcode": "DEMO005",
        "url": "https://www.instagram.com/p/DEMO005/",
        "owner_username": "kfctaiwan",
        "owner_id": 0,
        "caption": "【期間限定】青花椒紙包雞回歸！麻香四溢、皮脆多汁，搭配獨家青花椒粉，給你前所未有的麻爽體驗。指定門市開賣中，售完為止！#青花椒紙包雞 #KFC #期間限定 #肯德基新品",
        "hashtags": ["青花椒紙包雞", "KFC", "期間限定", "肯德基新品"],
        "mentions": [],
        "likes": 5430,
        "comments": 268,
        "timestamp": _ts(7),
        "is_video": False,
        "video_view_count": None,
        "video_duration": None,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "kfctaiwan",
    },
    {
        "shortcode": "DEMO006",
        "url": "https://www.instagram.com/p/DEMO006/",
        "owner_username": "fitness_fang",
        "owner_id": 0,
        "caption": "增肌期偷吃肯德基的咔啦雞腿堡，蛋白質爆表還超滿足～減脂期的我看著流口水😭 但訓練後一份真的很滋補。#肯德基 #咔啦雞腿堡 #增肌餐 #健身飲食",
        "hashtags": ["肯德基", "咔啦雞腿堡", "增肌餐", "健身飲食"],
        "mentions": [],
        "likes": 2310,
        "comments": 134,
        "timestamp": _ts(4),
        "is_video": False,
        "video_view_count": None,
        "video_duration": None,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "肯德基",
    },
    {
        "shortcode": "DEMO007",
        "url": "https://www.instagram.com/p/DEMO007/",
        "owner_username": "complaint_tw",
        "owner_id": 0,
        "caption": "今天買肯德基外送漏了一份蛋撻，打去客服等了半小時都沒人接...這服務真的有點糟。希望能盡快處理。 #肯德基外送 #客服 #漏餐",
        "hashtags": ["肯德基外送", "客服", "漏餐"],
        "mentions": [],
        "likes": 89,
        "comments": 56,
        "timestamp": _ts(2),
        "is_video": False,
        "video_view_count": None,
        "video_duration": None,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "肯德基",
    },
    {
        "shortcode": "DEMO008",
        "url": "https://www.instagram.com/p/DEMO008/",
        "owner_username": "kfctaiwan",
        "owner_id": 0,
        "caption": "🎉肯德基x迪士尼聯名限定杯來了！購買任意全餐即可加價99元收藏，6款隨機，集滿全套打卡分享抽月卡！#肯德基 #迪士尼聯名 #限定杯 #KFCxDisney",
        "hashtags": ["肯德基", "迪士尼聯名", "限定杯", "KFCxDisney"],
        "mentions": ["disneytaiwan"],
        "likes": 12450,
        "comments": 873,
        "timestamp": _ts(6),
        "is_video": True,
        "video_view_count": 215000,
        "video_duration": 22.3,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "肯德基",
    },
    {
        "shortcode": "DEMO009",
        "url": "https://www.instagram.com/p/DEMO009/",
        "owner_username": "student_food_blog",
        "owner_id": 0,
        "caption": "宿舍午餐就是肯德基的學生優惠餐$89有夠划算 雞腿堡+薯條+飲料 學生時代的小確幸💛 #肯德基 #學生優惠 #平價午餐",
        "hashtags": ["肯德基", "學生優惠", "平價午餐"],
        "mentions": [],
        "likes": 678,
        "comments": 32,
        "timestamp": _ts(8),
        "is_video": False,
        "video_view_count": None,
        "video_duration": None,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "kfc",
    },
    {
        "shortcode": "DEMO010",
        "url": "https://www.instagram.com/p/DEMO010/",
        "owner_username": "taipei_lunchbox",
        "owner_id": 0,
        "caption": "比一比！肯德基咔啦脆雞 vs 麥當勞勁辣雞腿堡，到底誰才是炸雞之王？個人投咔啦脆雞一票，皮真的更脆！你選誰？留言告訴我 #肯德基 #麥當勞 #炸雞之王 #食物比較",
        "hashtags": ["肯德基", "麥當勞", "炸雞之王", "食物比較"],
        "mentions": ["mcdonaldstw"],
        "likes": 3420,
        "comments": 542,
        "timestamp": _ts(9),
        "is_video": False,
        "video_view_count": None,
        "video_duration": None,
        "image_paths": [],
        "video_path": None,
        "source_hashtag": "kfc",
    },
]


def write_demo() -> list[dict[str, Any]]:
    posts = []
    for p in DEMO_POSTS:
        p = dict(p)
        if p.get("owner_username") == "kfctaiwan":
            p.setdefault("source_type", "profile")
            p.setdefault("source_value", "kfctaiwan")
        else:
            p.setdefault("source_type", "hashtag")
            p.setdefault("source_value", p.get("source_hashtag") or "肯德基")
        p.setdefault(
            "display_url",
            f"https://picsum.photos/seed/{p['shortcode']}/600/600",
        )
        p.setdefault("video_url", None)
        p.setdefault("sidecar_urls", [])
        posts.append(p)
    config.POSTS_JSON.write_text(
        json.dumps(posts, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[demo_data] 寫入 {len(posts)} 筆示範貼文 -> {config.POSTS_JSON}")
    return posts


if __name__ == "__main__":
    write_demo()
