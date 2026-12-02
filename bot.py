import os
import json
import html
import urllib.parse
from datetime import datetime, timezone
import requests

SITE_URL = "https://yuvi130.github.io"
GPLINKS_KEY = os.environ.get("GPLINKS_API_KEY", "").strip()
POSTED_FILE = "posted.json"
PACKS_DIR = "packs"
HEADERS = {"User-Agent": "Yuvi130-MC-Portal/1.0 (contact@yuvi130.github.io)"}

os.makedirs(PACKS_DIR, exist_ok=True)


def load_posted():
    if os.path.exists(POSTED_FILE):
        with open(POSTED_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_posted(items):
    with open(POSTED_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)


def shorten_gplink(target_url):
    if not GPLINKS_KEY:
        return target_url
    encoded = urllib.parse.quote(target_url, safe="")
    endpoints = [
        f"https://api.gplinks.com/api?api={GPLINKS_KEY}&url={encoded}",
        f"https://gplinks.com/api?api={GPLINKS_KEY}&url={encoded}"
    ]
    for api_url in endpoints:
        try:
            res = requests.get(api_url, timeout=15).json()
            if res.get("status") == "success" and res.get("shortenedUrl"):
                return res["shortenedUrl"]
        except Exception:
            pass
    return target_url


def get_valid_hd_image(item):
    for candidate in [item.get("featured_gallery") or "", item.get("icon_url") or ""]:
        clean = candidate.split("?")[0].lower()
        if candidate.startswith("https://") and (clean.endswith(".png") or clean.endswith(".jpg") or clean.endswith(".jpeg")):
            mime = "image/png" if clean.endswith(".png") else "image/jpeg"
            return candidate, mime
    return "", ""


def fetch_new_packs(posted_ids, count=2):
    selected = []
    for offset in range(0, 500, 50):
        url = f"https://api.modrinth.com/v2/search?limit=50&offset={offset}&index=downloads"
        res = requests.get(url, headers=HEADERS, timeout=20).json()
        hits = res.get("hits", [])
        if not hits:
            break
        for item in hits:
            pid = item.get("project_id")
            img_url, mime = get_valid_hd_image(item)
            if pid and pid not in posted_ids and img_url and item.get("featured_gallery"):
                item["_hd_img"] = img_url
                item["_mime"] = mime
                selected.append(item)
                if len(selected) >= count:
                    return selected
    return selected


def build_pack_page(item, short_url):
    slug = item["slug"]
    title = html.escape(item["title"])
    desc = html.escape(item.get("description", "Popular Minecraft Shader and Mod Pack."))
    img = html.escape(item["_hd_img"])
    ptype = html.escape(item.get("project_type", "mod").upper())
    downloads = f"{item.get('downloads', 0):,}"
    cats = ", ".join(item.get("categories", [])[:4]).title() or "Minecraft"

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} - Free Minecraft {ptype} Download</title>
<meta name="description" content="{desc}">
<style>
  body {{ font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 20px; }}
  .card {{ max-width: 640px; margin: 20px auto; background: #1e293b; border-radius: 16px; padding: 24px; box-shadow: 0 10px 25px rgba(0,0,0,0.4); }}
  .hero {{ width: 100%; max-height: 360px; object-fit: cover; border-radius: 12px; background: #0f172a; }}
  .badge {{ display: inline-block; background: #10b981; color: #06281e; font-weight: 700; padding: 4px 10px; border-radius: 6px; font-size: 12px; margin-top: 14px; }}
  h1 {{ margin: 10px 0; font-size: 24px; }}
  p {{ color: #cbd5e1; line-height: 1.6; }}
  .meta {{ font-size: 14px; color: #94a3b8; margin: 14px 0; }}
  .btn {{ display: block; text-align: center; background: #22c55e; color: #052e16; font-weight: 800; text-decoration: none; padding: 16px; border-radius: 12px; font-size: 18px; margin-top: 20px; }}
  .steps {{ background: #0f172a; padding: 14px; border-radius: 10px; margin-top: 20px; font-size: 14px; color: #cbd5e1; }}
</style>
</head>
<body>
<div class="card">
  <img class="hero" src="{img}" alt="{title}">
  <span class="badge">MINECRAFT {ptype}</span>
  <h1>{title}</h1>
  <p>{desc}</p>
  <div class="meta">Downloads: <strong>{downloads}</strong> | Tags: {html.escape(cats)}</div>
  <a class="btn" href="{html.escape(short_url)}" rel="nofollow noopener" target="_blank">Download Pack File</a>
  <div class="steps">
    <strong>Quick Install Guide:</strong><br>
    1. Tap the Download button above to get the official pack.<br>
    2. Move the downloaded file into your Minecraft shaders/mods folder.<br>
    3. Launch Minecraft and activate the pack in Video/Resource Settings.
  </div>
</div>
</body>
</html>"""
    with open(f"{PACKS_DIR}/{slug}.html", "w", encoding="utf-8") as f:
        f.write(page_html)


def rebuild_index_and_rss(posted_items):
    valid_items = []
    for p in posted_items:
        img = p.get("hd_img") or p.get("icon_url") or ""
        clean = img.split("?")[0].lower()
        if img.startswith("https://") and (clean.endswith(".png") or clean.endswith(".jpg") or clean.endswith(".jpeg")):
            p["hd_img"] = img
            p["mime"] = "image/png" if clean.endswith(".png") else "image/jpeg"
            valid_items.append(p)

    recent = list(reversed(valid_items))[:30]
    cards = ""
    rss_items = ""

    for p in recent:
        t = html.escape(p["title"])
        d = html.escape(p["description"])
        img = html.escape(p["hd_img"])
        mime = p["mime"]
        link = f"{SITE_URL}/packs/{p['slug']}.html"
        pub_date = p["pub_date"]

        cards += f"""<a class="item" href="packs/{p['slug']}.html">
  <img src="{img}" alt="{t}">
  <div><h3>{t}</h3><p>{d}</p></div>
</a>\n"""

        rss_items += f"""<item>
  <title>{t} - Minecraft Pack Download</title>
  <link>{link}</link>
  <guid isPermaLink="true">{link}</guid>
  <pubDate>{pub_date}</pubDate>
  <description>{d}</description>
  <media:content url="{img}" medium="image" type="{mime}" />
  <enclosure url="{img}" type="{mime}" length="65536" />
</item>\n"""

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MC Shaders &amp; Mods Hub</title>
<style>
  body {{ font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 20px; }}
  .wrap {{ max-width: 720px; margin: auto; }}
  h1 {{ text-align: center; color: #22c55e; }}
  .item {{ display: flex; gap: 14px; background: #1e293b; padding: 14px; border-radius: 12px; margin-bottom: 12px; text-decoration: none; color: inherit; align-items: center; }}
  .item img {{ width: 84px; height: 64px; border-radius: 10px; object-fit: cover; background: #0f172a; }}
  .item h3 {{ margin: 0 0 6px 0; font-size: 17px; }}
  .item p {{ margin: 0; font-size: 13px; color: #94a3b8; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Minecraft Shaders &amp; Mods Hub</h1>
  {cards}
</div>
</body>
</html>"""
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(index_html)

    rss_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>Minecraft Shaders &amp; Mods Hub</title>
  <link>{SITE_URL}</link>
  <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml" />
  <description>Latest trending Minecraft shaders, mods, and resource packs.</description>
  {rss_items}
</channel>
</rss>"""
    with open("feed.xml", "w", encoding="utf-8") as f:
        f.write(rss_xml)


def main():
    posted_items = load_posted()
    posted_ids = {p["project_id"] for p in posted_items}
    new_packs = fetch_new_packs(posted_ids, count=2)
    if not new_packs:
        print("No new packs found.")
        return

    now_rfc = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    for item in new_packs:
        orig_url = f"https://modrinth.com/{item.get('project_type', 'mod')}/{item['slug']}"
        short_url = shorten_gplink(orig_url)
        build_pack_page(item, short_url)
        posted_items.append({
            "project_id": item["project_id"],
            "slug": item["slug"],
            "title": item["title"],
            "description": item.get("description", ""),
            "icon_url": item.get("icon_url", ""),
            "hd_img": item["_hd_img"],
            "mime": item["_mime"],
            "pub_date": now_rfc
        })

    save_posted(posted_items)
    rebuild_index_and_rss(posted_items)
    print(f"Published {len(new_packs)} new HD pack pages.")


if __name__ == "__main__":
    main()
