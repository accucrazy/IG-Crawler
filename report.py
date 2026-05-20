"""產出單一 HTML 互動式報告。

產出檔：data/report.html
- 把 posts + analysis + volume 全部內嵌成 JSON
- 純前端 vanilla JS + Chart.js (CDN)
- JS 過濾器：日期區間、情緒、來源 hashtag、作者、關鍵字、排序
- 卡片網格顯示每一篇貼文，含 Gemini 分析欄位
"""
from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path
from typing import Any

import config


def _embed_image_b64(path: str) -> str | None:
    p = Path(path)
    if not p.exists():
        return None
    mime, _ = mimetypes.guess_type(str(p))
    if not mime:
        mime = "image/jpeg"
    try:
        b = p.read_bytes()
    except Exception:
        return None
    if len(b) > 1_500_000:
        return None
    return f"data:{mime};base64,{base64.b64encode(b).decode('ascii')}"


def _build_dataset(embed_images: bool = True) -> dict[str, Any]:
    posts = json.loads(config.POSTS_JSON.read_text(encoding="utf-8")) if config.POSTS_JSON.exists() else []
    analyses = json.loads(config.ANALYSIS_JSON.read_text(encoding="utf-8")) if config.ANALYSIS_JSON.exists() else []
    volume = json.loads(config.VOLUME_JSON.read_text(encoding="utf-8")) if config.VOLUME_JSON.exists() else {}

    a_by_sc = {a.get("shortcode"): a for a in analyses}
    merged = []
    for p in posts:
        a = a_by_sc.get(p["shortcode"], {})
        thumb = None
        if embed_images:
            for ip in p.get("image_paths") or []:
                thumb = _embed_image_b64(ip)
                if thumb:
                    break
        all_image_urls: list[str] = []
        if p.get("display_url"):
            all_image_urls.append(p["display_url"])
        for u in p.get("sidecar_urls") or []:
            if u and u not in all_image_urls:
                all_image_urls.append(u)
        merged.append({
            **p,
            "thumb": thumb,
            "all_image_urls": all_image_urls,
            "analysis": {
                "summary": a.get("summary", ""),
                "sentiment": a.get("sentiment", ""),
                "sentiment_score": a.get("sentiment_score"),
                "sentiment_reason": a.get("sentiment_reason", ""),
                "topics": a.get("topics", []) or [],
                "products_mentioned": a.get("products_mentioned", []) or [],
                "visual_description": a.get("visual_description", ""),
                "engagement_hooks": a.get("engagement_hooks", []) or [],
                "marketing_value": a.get("marketing_value", ""),
                "kfc_relevance_score": a.get("kfc_relevance_score"),
            },
        })
    return {"posts": merged, "volume": volume, "weights": config.VOLUME_WEIGHTS}


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8" />
<title>肯德基 IG 聲量與情緒分析</title>
<meta name="viewport" content="width=device-width, initial-scale=1" />
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
:root{
  --bg:#0d0e10; --panel:#16181c; --panel2:#1d2024; --line:#2a2d33;
  --fg:#e6e8eb; --fg-soft:#a3a8b1; --fg-mute:#6c727b;
  --pos:#43a26a; --neg:#cf5b5b; --neu:#7a8390; --info:#5b9be7; --warn:#d4a44a;
  --accent:#e74c3c;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--bg);color:var(--fg);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang TC","Microsoft JhengHei",sans-serif;
  font-size:14px;line-height:1.55}
header{padding:24px 32px;border-bottom:1px solid var(--line)}
h1{font-size:22px;margin:0 0 4px}
h2{font-size:16px;margin:0 0 12px;color:var(--fg)}
.sub{color:var(--fg-soft);font-size:13px}
main{padding:24px 32px;max-width:1480px;margin:0 auto}
.metrics{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:20px}
.metric{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:14px}
.metric .v{font-size:22px;font-weight:600;letter-spacing:-0.02em}
.metric .l{color:var(--fg-soft);font-size:12px;margin-top:4px}
.metric.pos .v{color:var(--pos)}
.metric.neg .v{color:var(--neg)}
.metric.info .v{color:var(--info)}
.metric.accent .v{color:var(--accent)}
.row{display:grid;grid-template-columns:1.4fr 1fr 1fr;gap:16px;margin-bottom:20px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:16px}
.panel.compact{padding:12px}
.charts{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:20px}
.filters{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;align-items:end}
.filters label{font-size:12px;color:var(--fg-soft);display:block;margin-bottom:4px}
.filters input,.filters select{width:100%;background:var(--panel2);border:1px solid var(--line);
  color:var(--fg);padding:8px 10px;border-radius:4px;font-size:13px;outline:none}
.filters input:focus,.filters select:focus{border-color:var(--info)}
.filters .full{grid-column:1 / -1}
button.reset{background:var(--panel2);border:1px solid var(--line);color:var(--fg);
  padding:8px 14px;border-radius:4px;cursor:pointer;font-size:13px}
button.reset:hover{background:var(--line)}
.count-bar{display:flex;justify-content:space-between;align-items:center;
  margin:18px 0 12px;color:var(--fg-soft);font-size:13px}
.count-bar strong{color:var(--fg)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:6px;
  display:flex;flex-direction:column;overflow:hidden}
.card .top{display:flex;justify-content:space-between;align-items:center;
  padding:10px 14px;border-bottom:1px solid var(--line);font-size:12px;color:var(--fg-soft)}
.card .top .author{color:var(--fg);font-weight:500}
.card .media{position:relative;aspect-ratio:16/10;background:var(--panel2);
  overflow:hidden;display:flex;align-items:center;justify-content:center;
  border-bottom:1px solid var(--line)}
.card .media img{width:100%;height:100%;object-fit:cover;display:block}
.card .media .placeholder{position:absolute;inset:0;display:flex;flex-direction:column;
  align-items:center;justify-content:center;gap:8px;color:var(--fg-soft);
  background:repeating-linear-gradient(45deg,var(--panel2) 0,var(--panel2) 14px,#1a1c20 14px,#1a1c20 15px)}
.card .media .placeholder .ph-type{font-size:10px;color:var(--fg-mute);letter-spacing:0.18em;
  text-transform:uppercase;font-weight:600}
.card .media .placeholder .ph-name{font-size:14px;color:var(--fg);font-weight:500}
.card .media .placeholder .ph-meta{font-size:11px;color:var(--fg-mute);
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.card .media .play-badge{position:absolute;top:8px;right:8px;
  background:rgba(0,0,0,0.55);color:#fff;font-size:11px;padding:2px 8px;border-radius:11px}
.card .body{padding:12px 14px;display:flex;flex-direction:column;gap:10px;flex:1}
.card .caption{color:var(--fg);font-size:13px;max-height:140px;overflow:auto;
  white-space:pre-wrap;line-height:1.55;border-left:2px solid var(--line);padding-left:8px}
.card .stats{display:flex;gap:12px;color:var(--fg-soft);font-size:12px;
  border-top:1px solid var(--line);padding-top:10px;margin-top:auto;align-items:center}
.card .stats b{color:var(--fg);font-weight:600}
.tag{display:inline-block;font-size:11px;padding:2px 7px;border-radius:11px;
  border:1px solid var(--line);color:var(--fg-soft);margin-right:4px;margin-bottom:4px}
.tag.pos{color:var(--pos);border-color:#2f5e44;background:rgba(67,162,106,0.1)}
.tag.neg{color:var(--neg);border-color:#5e3030;background:rgba(207,91,91,0.1)}
.tag.neu{color:var(--neu);border-color:#3a3f47}
.tag.prod{color:var(--info);border-color:#284362}
.tag.topic{color:var(--warn);border-color:#5a4626}
.tag.hash{color:var(--fg-soft)}
.section{font-size:12.5px;color:var(--fg);
  background:var(--panel2);border-radius:5px;padding:8px 10px;
  border-left:2px solid var(--info)}
.section.summary{border-left-color:var(--info)}
.section.summary.pos{border-left-color:var(--pos)}
.section.summary.neg{border-left-color:var(--neg)}
.section.reason.neg{border-left-color:var(--neg)}
.section.reason.pos{border-left-color:var(--pos)}
.section.visual{border-left-color:var(--warn)}
.section.hooks{border-left-color:#9b6dd6}
.section.value{border-left-color:#3fb6b4}
.section .label{display:block;color:var(--fg-mute);font-size:10.5px;
  text-transform:uppercase;letter-spacing:0.06em;margin-bottom:4px;font-weight:500}
.section .content{color:var(--fg);line-height:1.6;font-size:12.5px}
.url-box{display:flex;align-items:center;gap:6px;padding:7px 10px;border:1px solid var(--line);
  border-radius:4px;background:var(--panel2);font-size:11.5px;color:var(--fg-soft);
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  word-break:break-all;max-height:40px;overflow:hidden}
.url-box .key{color:var(--fg-mute);text-transform:uppercase;font-size:10px;flex-shrink:0}
a.permalink{color:var(--info);font-size:12px;text-decoration:none}
a.permalink:hover{text-decoration:underline}
a.permalink-btn{display:inline-flex;align-items:center;gap:4px;
  background:var(--info);color:#0d0e10;font-weight:600;font-size:12px;
  padding:6px 12px;border-radius:4px;text-decoration:none;margin-left:auto}
a.permalink-btn:hover{background:#7eb6ed}
.empty{padding:60px;text-align:center;color:var(--fg-mute)}
@media (max-width:1100px){
  .metrics{grid-template-columns:repeat(3,1fr)}
  .row,.charts{grid-template-columns:1fr}
  .filters{grid-template-columns:repeat(2,1fr)}
}
</style>
</head>
<body>
<header>
  <h1>肯德基 Instagram 聲量與情緒分析</h1>
  <div class="sub">資料來源：Instagram hashtag / profile · Gemini 多模態分析 · 聲量公式：貼文 ×__W_POST__ + 按讚 ×__W_LIKE__ + 留言 ×__W_COMMENT__</div>
</header>

<main>
  <div class="metrics" id="metrics"></div>

  <div class="charts">
    <div class="panel"><h2>聲量組成</h2><canvas id="chart-breakdown" height="180"></canvas></div>
    <div class="panel"><h2>情緒分佈</h2><canvas id="chart-sentiment" height="180"></canvas></div>
    <div class="panel"><h2>每日聲量趨勢</h2><canvas id="chart-trend" height="180"></canvas></div>
  </div>

  <div class="charts">
    <div class="panel"><h2>熱門產品 (Gemini 擷取)</h2><canvas id="chart-products" height="200"></canvas></div>
    <div class="panel"><h2>熱門主題 (Gemini 擷取)</h2><canvas id="chart-topics" height="200"></canvas></div>
    <div class="panel"><h2>來源分佈</h2><canvas id="chart-sources" height="200"></canvas></div>
  </div>

  <div class="panel" style="margin-bottom:14px">
    <h2 style="margin-bottom:14px">過濾與排序</h2>
    <div class="filters">
      <div>
        <label>起始日期</label>
        <input id="f-from" type="date" />
      </div>
      <div>
        <label>結束日期</label>
        <input id="f-to" type="date" />
      </div>
      <div>
        <label>情緒</label>
        <select id="f-sent">
          <option value="">全部</option>
          <option value="positive">正面</option>
          <option value="neutral">中性</option>
          <option value="negative">負面</option>
        </select>
      </div>
      <div>
        <label>來源 hashtag / 帳號</label>
        <select id="f-source"></select>
      </div>
      <div>
        <label>作者</label>
        <select id="f-owner"></select>
      </div>
      <div>
        <label>排序</label>
        <select id="f-sort">
          <option value="volume">聲量 (高→低)</option>
          <option value="likes">按讚 (高→低)</option>
          <option value="comments">留言 (高→低)</option>
          <option value="time_desc">時間 (新→舊)</option>
          <option value="time_asc">時間 (舊→新)</option>
          <option value="sentiment_desc">情緒分數 (高→低)</option>
          <option value="sentiment_asc">情緒分數 (低→高)</option>
        </select>
      </div>
      <div class="full">
        <label>關鍵字 (內文 / 摘要 / 產品 / 主題)</label>
        <input id="f-q" type="text" placeholder="例如：蛋撻、咔啦、迪士尼、客訴…" />
      </div>
      <div class="full" style="display:flex;justify-content:space-between;align-items:center;gap:8px">
        <span class="sub" id="filter-summary"></span>
        <button class="reset" id="f-reset">重設過濾</button>
      </div>
    </div>
  </div>

  <div class="count-bar">
    <div>顯示 <strong id="visible-count">0</strong> / <span id="total-count">0</span> 篇貼文</div>
    <div>過濾後聲量：<strong id="filtered-volume">0</strong></div>
  </div>

  <div id="grid" class="grid"></div>
  <div id="empty" class="empty" style="display:none">沒有符合條件的貼文</div>
</main>

<script id="DATASET" type="application/json">__DATASET__</script>
<script>
(function(){
  const DS = JSON.parse(document.getElementById('DATASET').textContent);
  const POSTS = DS.posts || [];
  const W = DS.weights || {post:10,like:3,comment:5};

  for(const p of POSTS){
    p.likes = +(p.likes||0); p.comments = +(p.comments||0);
    p.volume = W.post + p.likes*W.like + p.comments*W.comment;
    p.dateObj = p.timestamp ? new Date(p.timestamp) : null;
    p.dateKey = p.dateObj ? p.dateObj.toISOString().slice(0,10) : '';
  }

  function fmt(n){ return Number(n||0).toLocaleString('en-US'); }
  function escapeHtml(s){ return (s||'').replace(/[&<>"]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

  const sourceSel = document.getElementById('f-source');
  const ownerSel = document.getElementById('f-owner');
  const sourceSet = new Set(); const ownerSet = new Set();
  for(const p of POSTS){
    if(p.source_value) sourceSet.add((p.source_type||'hashtag')+':'+p.source_value);
    if(p.owner_username) ownerSet.add(p.owner_username);
  }
  function fillSelect(sel, list, prefix){
    sel.innerHTML = '<option value="">全部</option>' + list.sort().map(v=>{
      const label = prefix==='source' ? v.replace(/^hashtag:/,'#').replace(/^profile:/,'@') : '@'+v;
      return `<option value="${escapeHtml(v)}">${escapeHtml(label)}</option>`;
    }).join('');
  }
  fillSelect(sourceSel, [...sourceSet], 'source');
  fillSelect(ownerSel, [...ownerSet], 'owner');

  const dates = POSTS.map(p=>p.dateObj).filter(Boolean).sort((a,b)=>a-b);
  if(dates.length){
    document.getElementById('f-from').value = dates[0].toISOString().slice(0,10);
    document.getElementById('f-to').value = dates[dates.length-1].toISOString().slice(0,10);
  }

  function totalsOf(list){
    let likes=0,comments=0;
    for(const p of list){ likes+=p.likes; comments+=p.comments; }
    return {posts:list.length, likes, comments,
      volume:list.length*W.post + likes*W.like + comments*W.comment};
  }

  function renderMetrics(filtered){
    const t = totalsOf(filtered);
    const allT = totalsOf(POSTS);
    let sentScores=[], sentCount={positive:0,neutral:0,negative:0,unknown:0};
    let relScores=[];
    for(const p of filtered){
      const a=p.analysis||{};
      const s=(a.sentiment||'unknown').toLowerCase();
      if(sentCount[s]==null) sentCount[s]=0;
      sentCount[s]++;
      if(typeof a.sentiment_score==='number') sentScores.push(a.sentiment_score);
      if(typeof a.kfc_relevance_score==='number') relScores.push(a.kfc_relevance_score);
    }
    const avgSent = sentScores.length ? (sentScores.reduce((a,b)=>a+b,0)/sentScores.length).toFixed(2) : '—';
    const avgRel = relScores.length ? (relScores.reduce((a,b)=>a+b,0)/relScores.length*100).toFixed(0)+'%' : '—';
    document.getElementById('metrics').innerHTML = [
      ['accent', fmt(t.volume), '總聲量 (過濾後)'],
      ['', fmt(t.posts) + ' / ' + fmt(allT.posts), '貼文數 (顯示 / 全部)'],
      ['', fmt(t.likes), '按讚總和'],
      ['', fmt(t.comments), '留言總和'],
      [avgSent>=0?'pos':'neg', avgSent, '平均情緒分數 (-1 ~ 1)'],
      ['info', avgRel, '平均肯德基相關度'],
    ].map(([cls,v,l])=>`<div class="metric ${cls}"><div class="v">${v}</div><div class="l">${l}</div></div>`).join('');
    document.getElementById('filtered-volume').textContent = fmt(t.volume);
    document.getElementById('visible-count').textContent = fmt(t.posts);
    document.getElementById('total-count').textContent = fmt(allT.posts);
  }

  let charts={};
  function destroyChart(k){ if(charts[k]){charts[k].destroy(); delete charts[k]; } }
  const PALETTE = {pos:'#43a26a', neg:'#cf5b5b', neu:'#7a8390', info:'#5b9be7', warn:'#d4a44a', accent:'#e74c3c',
                  series:['#5b9be7','#43a26a','#d4a44a','#cf5b5b','#9b6dd6','#3fb6b4','#e88a3d','#7c8ea8']};

  function renderCharts(filtered){
    const t = totalsOf(filtered);
    destroyChart('breakdown');
    charts.breakdown = new Chart(document.getElementById('chart-breakdown'),{
      type:'bar',
      data:{labels:['貼文 ×'+W.post,'按讚 ×'+W.like,'留言 ×'+W.comment],
        datasets:[{label:'聲量貢獻', data:[t.posts*W.post, t.likes*W.like, t.comments*W.comment],
          backgroundColor:[PALETTE.info,PALETTE.pos,PALETTE.warn]}]},
      options:{plugins:{legend:{display:false}},scales:{y:{ticks:{color:'#a3a8b1'},grid:{color:'#2a2d33'}},x:{ticks:{color:'#a3a8b1'},grid:{display:false}}}}
    });

    const sc = {positive:0,neutral:0,negative:0,unknown:0};
    for(const p of filtered){ const s=(p.analysis?.sentiment||'unknown').toLowerCase(); sc[s]=(sc[s]||0)+1; }
    destroyChart('sentiment');
    charts.sentiment = new Chart(document.getElementById('chart-sentiment'),{
      type:'doughnut',
      data:{labels:['正面','中性','負面','未知'],
        datasets:[{data:[sc.positive,sc.neutral,sc.negative,sc.unknown],
          backgroundColor:[PALETTE.pos,PALETTE.neu,PALETTE.neg,'#3a3f47'], borderColor:'#16181c'}]},
      options:{plugins:{legend:{position:'bottom',labels:{color:'#a3a8b1'}}}}
    });

    const trend = {};
    for(const p of filtered){
      if(!p.dateKey) continue;
      trend[p.dateKey] = trend[p.dateKey] || {posts:0,likes:0,comments:0};
      trend[p.dateKey].posts++;
      trend[p.dateKey].likes+=p.likes;
      trend[p.dateKey].comments+=p.comments;
    }
    const days = Object.keys(trend).sort();
    const trendData = days.map(d=>trend[d].posts*W.post + trend[d].likes*W.like + trend[d].comments*W.comment);
    destroyChart('trend');
    charts.trend = new Chart(document.getElementById('chart-trend'),{
      type:'line',
      data:{labels:days, datasets:[{label:'每日聲量', data:trendData, fill:true,
        backgroundColor:'rgba(91,155,231,0.15)', borderColor:PALETTE.info, tension:0.3, pointRadius:3}]},
      options:{plugins:{legend:{display:false}},scales:{y:{ticks:{color:'#a3a8b1'},grid:{color:'#2a2d33'}},x:{ticks:{color:'#a3a8b1'},grid:{display:false}}}}
    });

    function topCounter(field, max){
      const c = {};
      for(const p of filtered){ for(const v of p.analysis?.[field]||[]){ if(v) c[v]=(c[v]||0)+1; } }
      return Object.entries(c).sort((a,b)=>b[1]-a[1]).slice(0,max);
    }
    const prods = topCounter('products_mentioned',10);
    destroyChart('products');
    charts.products = new Chart(document.getElementById('chart-products'),{
      type:'bar',
      data:{labels:prods.map(x=>x[0]),
        datasets:[{label:'提及次數',data:prods.map(x=>x[1]),backgroundColor:PALETTE.info}]},
      options:{indexAxis:'y',plugins:{legend:{display:false}},
        scales:{x:{ticks:{color:'#a3a8b1'},grid:{color:'#2a2d33'}},y:{ticks:{color:'#a3a8b1'},grid:{display:false}}}}
    });

    const topics = topCounter('topics',10);
    destroyChart('topics');
    charts.topics = new Chart(document.getElementById('chart-topics'),{
      type:'bar',
      data:{labels:topics.map(x=>x[0]),
        datasets:[{label:'提及次數',data:topics.map(x=>x[1]),backgroundColor:PALETTE.warn}]},
      options:{indexAxis:'y',plugins:{legend:{display:false}},
        scales:{x:{ticks:{color:'#a3a8b1'},grid:{color:'#2a2d33'}},y:{ticks:{color:'#a3a8b1'},grid:{display:false}}}}
    });

    const sources = {};
    for(const p of filtered){
      const k = (p.source_type||'hashtag')+':'+(p.source_value||'未分類');
      sources[k] = (sources[k]||0)+1;
    }
    const srcArr = Object.entries(sources).sort((a,b)=>b[1]-a[1]).slice(0,12);
    destroyChart('sources');
    charts.sources = new Chart(document.getElementById('chart-sources'),{
      type:'bar',
      data:{labels:srcArr.map(x=>x[0].replace(/^hashtag:/,'#').replace(/^profile:/,'@')),
        datasets:[{label:'貼文數',data:srcArr.map(x=>x[1]),backgroundColor:PALETTE.series}]},
      options:{indexAxis:'y',plugins:{legend:{display:false}},
        scales:{x:{ticks:{color:'#a3a8b1'},grid:{color:'#2a2d33'}},y:{ticks:{color:'#a3a8b1'},grid:{display:false}}}}
    });
  }

  function buildMedia(p){
    const author = escapeHtml(p.owner_username||'kfc');
    const date = p.dateKey || '';
    const typeLabel = p.is_video?'VIDEO':'IMAGE';
    const placeholderInner = `
      <div class="ph-type">${typeLabel}${date?(' · '+date):''}</div>
      <div class="ph-name">@${author}</div>
      <div class="ph-meta">${escapeHtml(p.shortcode||'')}</div>
    `;
    const playBadge = p.is_video ? `<div class="play-badge">▶ 影片</div>` : '';
    const fallbackJs = "this.style.display='none';this.nextElementSibling.style.display='flex';";
    let imgTag = '';
    if(p.thumb){
      imgTag = `<img src="${p.thumb}" alt="${author}" loading="lazy" onerror="${fallbackJs}" />`;
    } else if(p.display_url){
      imgTag = `<img src="${escapeHtml(p.display_url)}" alt="${author}" loading="lazy" referrerpolicy="no-referrer" onerror="${fallbackJs}" />`;
    }
    if(!imgTag){
      return `<div class="media"><div class="placeholder">${placeholderInner}</div>${playBadge}</div>`;
    }
    return `<div class="media">${imgTag}<div class="placeholder" style="display:none">${placeholderInner}</div>${playBadge}</div>`;
  }

  function renderCard(p){
    const a = p.analysis || {};
    const sent = (a.sentiment || '').toLowerCase();
    const sentLabel = sent==='positive'?'正面':sent==='negative'?'負面':sent==='neutral'?'中性':'—';
    const sentClass = sent==='positive'?'pos':sent==='negative'?'neg':'neu';
    const score = (typeof a.sentiment_score==='number') ? a.sentiment_score.toFixed(2) : '—';
    const rel = (typeof a.kfc_relevance_score==='number') ? Math.round(a.kfc_relevance_score*100)+'%' : '';
    const products = (a.products_mentioned||[]).map(x=>`<span class="tag prod">${escapeHtml(x)}</span>`).join('');
    const topics = (a.topics||[]).map(x=>`<span class="tag topic">${escapeHtml(x)}</span>`).join('');
    const hashtags = (p.hashtags||[]).map(x=>`<span class="tag hash">#${escapeHtml(x)}</span>`).join('');
    const hooks = (a.engagement_hooks||[]).map(escapeHtml).join(' · ');
    const mediaUrl = p.display_url || (p.all_image_urls||[])[0] || '';

    return `<article class="card" data-shortcode="${p.shortcode}">
      <div class="top">
        <span class="author">@${escapeHtml(p.owner_username||'—')}</span>
        <span>${p.dateKey || '—'} · ${p.is_video?'影片':'圖片'}${rel?(' · 相關度 '+rel):''}</span>
      </div>
      ${buildMedia(p)}
      <div class="body">
        <div>
          <span class="tag ${sentClass}">${sentLabel} ${score}</span>
          ${products}${topics}
        </div>

        <div class="caption">${escapeHtml(p.caption||'')}</div>

        ${a.summary?`<div class="section summary ${sentClass}"><span class="label">Gemini 摘要</span><div class="content">${escapeHtml(a.summary)}</div></div>`:''}
        ${a.sentiment_reason?`<div class="section reason ${sentClass}"><span class="label">情緒判斷依據</span><div class="content">${escapeHtml(a.sentiment_reason)}</div></div>`:''}
        ${a.visual_description?`<div class="section visual"><span class="label">視覺描述</span><div class="content">${escapeHtml(a.visual_description)}</div></div>`:''}
        ${hooks?`<div class="section hooks"><span class="label">互動鉤子</span><div class="content">${hooks}</div></div>`:''}
        ${a.marketing_value?`<div class="section value"><span class="label">行銷價值</span><div class="content">${escapeHtml(a.marketing_value)}</div></div>`:''}
        ${hashtags?`<div><span class="label" style="color:var(--fg-mute);font-size:10.5px;text-transform:uppercase;letter-spacing:0.06em">原文 hashtag</span><div style="margin-top:4px">${hashtags}</div></div>`:''}

        <div class="url-box" title="${escapeHtml(p.url)}"><span class="key">IG 原文</span>${escapeHtml(p.url)}</div>
        ${mediaUrl?`<div class="url-box" title="${escapeHtml(mediaUrl)}"><span class="key">原圖 URL</span>${escapeHtml(mediaUrl)}</div>`:''}
        ${p.video_url?`<div class="url-box" title="${escapeHtml(p.video_url)}"><span class="key">影片 URL</span>${escapeHtml(p.video_url)}</div>`:''}

        <div class="stats">
          <div>讚 <b>${fmt(p.likes)}</b></div>
          <div>留言 <b>${fmt(p.comments)}</b></div>
          <div>聲量 <b>${fmt(p.volume)}</b></div>
          <a class="permalink-btn" href="${p.url}" target="_blank" rel="noreferrer">在 Instagram 開啟</a>
        </div>
      </div>
    </article>`;
  }

  function applyFilters(){
    const fFrom = document.getElementById('f-from').value;
    const fTo = document.getElementById('f-to').value;
    const fSent = document.getElementById('f-sent').value;
    const fSrc = document.getElementById('f-source').value;
    const fOwner = document.getElementById('f-owner').value;
    const fSort = document.getElementById('f-sort').value;
    const fQ = (document.getElementById('f-q').value||'').trim().toLowerCase();

    let list = POSTS.filter(p=>{
      if(fFrom && p.dateKey && p.dateKey < fFrom) return false;
      if(fTo && p.dateKey && p.dateKey > fTo) return false;
      if(fSent && (p.analysis?.sentiment||'').toLowerCase() !== fSent) return false;
      if(fSrc){
        const k = (p.source_type||'hashtag')+':'+(p.source_value||'');
        if(k !== fSrc) return false;
      }
      if(fOwner && p.owner_username !== fOwner) return false;
      if(fQ){
        const hay = [p.caption||'', p.analysis?.summary||'',
          (p.analysis?.products_mentioned||[]).join(' '),
          (p.analysis?.topics||[]).join(' '),
          (p.hashtags||[]).join(' '),
          p.owner_username||''].join(' ').toLowerCase();
        if(!hay.includes(fQ)) return false;
      }
      return true;
    });

    list.sort((a,b)=>{
      switch(fSort){
        case 'likes': return b.likes - a.likes;
        case 'comments': return b.comments - a.comments;
        case 'time_desc': return (b.dateObj?.getTime()||0) - (a.dateObj?.getTime()||0);
        case 'time_asc': return (a.dateObj?.getTime()||0) - (b.dateObj?.getTime()||0);
        case 'sentiment_desc': return (b.analysis?.sentiment_score||0) - (a.analysis?.sentiment_score||0);
        case 'sentiment_asc': return (a.analysis?.sentiment_score||0) - (b.analysis?.sentiment_score||0);
        case 'volume':
        default: return b.volume - a.volume;
      }
    });

    const grid = document.getElementById('grid');
    const empty = document.getElementById('empty');
    if(list.length === 0){
      grid.innerHTML=''; empty.style.display='block';
    } else {
      empty.style.display='none';
      grid.innerHTML = list.map(renderCard).join('');
    }
    renderMetrics(list);
    renderCharts(list);

    const parts=[];
    if(fFrom) parts.push('從 '+fFrom);
    if(fTo) parts.push('到 '+fTo);
    if(fSent) parts.push('情緒='+fSent);
    if(fSrc) parts.push('來源='+fSrc.replace(/^hashtag:/,'#').replace(/^profile:/,'@'));
    if(fOwner) parts.push('作者=@'+fOwner);
    if(fQ) parts.push('關鍵字="'+fQ+'"');
    document.getElementById('filter-summary').textContent = parts.length ? parts.join(' · ') : '未套用過濾條件';
  }

  ['f-from','f-to','f-sent','f-source','f-owner','f-sort'].forEach(id=>{
    document.getElementById(id).addEventListener('change', applyFilters);
  });
  document.getElementById('f-q').addEventListener('input', applyFilters);
  document.getElementById('f-reset').addEventListener('click', ()=>{
    document.getElementById('f-sent').value='';
    document.getElementById('f-source').value='';
    document.getElementById('f-owner').value='';
    document.getElementById('f-sort').value='volume';
    document.getElementById('f-q').value='';
    if(dates.length){
      document.getElementById('f-from').value = dates[0].toISOString().slice(0,10);
      document.getElementById('f-to').value = dates[dates.length-1].toISOString().slice(0,10);
    }
    applyFilters();
  });

  Chart.defaults.color = '#a3a8b1';
  Chart.defaults.borderColor = '#2a2d33';
  applyFilters();
})();
</script>
</body>
</html>
"""


def render(embed_images: bool = True) -> Path:
    data = _build_dataset(embed_images=embed_images)
    payload = json.dumps(data, ensure_ascii=False)
    payload = payload.replace("</", "<\\/")
    html = (
        HTML_TEMPLATE
        .replace("__DATASET__", payload)
        .replace("__W_POST__", str(config.VOLUME_WEIGHTS["post"]))
        .replace("__W_LIKE__", str(config.VOLUME_WEIGHTS["like"]))
        .replace("__W_COMMENT__", str(config.VOLUME_WEIGHTS["comment"]))
    )
    config.REPORT_HTML.write_text(html, encoding="utf-8")
    print(f"[report] HTML 報告已產出 -> {config.REPORT_HTML}  (共 {len(data['posts'])} 篇)")
    return config.REPORT_HTML


if __name__ == "__main__":
    render()
