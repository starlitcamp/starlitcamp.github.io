# -*- coding: utf-8 -*-
"""Builds the Starlit Camp site in 4 languages.

    python3 _src/build.py

Korean pages go to the site root, the others to en/, ja/ and es/.
Text: _src/strings.py and _src/legal/*.html. Game status per platform
(Android "status", "ios", "steam"): games.js (the live site reads games.js at
runtime, so changing a status there takes effect without rebuilding; rebuilding
only refreshes the no-JavaScript defaults and games.json).
"""
import hashlib
import html
import json
import os
import re
import sys
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from strings import LANGS, LANG_NAMES, GROUP_NAME, EMAIL, UI, GAMES  # noqa: E402

SITE = "https://starlitcamp.github.io/"
PAGES = ["index.html", "stellarbloom.html", "wizardtower.html", "myawesomepaperplane.html", "starlitfishing.html", "privacy.html", "terms.html", "data-deletion.html"]
AUTO_LANG_PAGES = {"index.html", "stellarbloom.html", "wizardtower.html", "myawesomepaperplane.html", "starlitfishing.html"}
STATUSES = ["soon", "recruiting", "testing", "released"]          # Android (games.js "status")
PLATS = {                                                          # platform -> statuses ("" = not on that platform)
    "android": STATUSES,
    "ios": ["soon", "testing", "released"],
    "steam": ["dev", "soon", "wishlist", "demo", "released"],
}
PLAT_LABEL = {"android": "Android", "ios": "iOS", "steam": "Steam"}
OG_LOCALE = {"ko": "ko_KR", "en": "en_US", "ja": "ja_JP", "es": "es_ES"}
SITE_VERIFICATION = {
    "google-site-verification": "",
    "naver-site-verification": "",
}

# 사이트 규칙: 마켓은 글자 대신 마켓 아이콘으로 표기한다.
#   - 상태 태그·안내 제목: 마켓 아이콘(Simple Icons, CC0 — _src/market_icons.json) + 상태
#   - Google Play·App Store 로 가는 링크: 각 회사의 공식 배지(img/badges/, 언어별) 그대로 — 색·글자를 바꾸지 않는다
#   - Steam 링크: Steam 아이콘 + 글자 버튼
#   - 아이콘·배지를 쓰는 페이지 아래에 상표 고지(footer .tm)
MARKET = {"android": "googleplay", "ios": "appstore", "steam": "steam"}
MARKET_NAME = {"googleplay": "Google Play", "appstore": "App Store", "steam": "Steam"}
ICON_PATHS = json.load(open(os.path.join(HERE, "market_icons.json"), encoding="utf-8"))
TM_NOTE = ("Google Play and the Google Play logo are trademarks of Google LLC. "
           "Apple and the Apple logo are trademarks of Apple Inc., registered in the U.S. and other countries and regions. App Store is a service mark of Apple Inc. "
           "Steam and the Steam logo are trademarks and/or registered trademarks of Valve Corporation in the U.S. and/or other countries.")


def icon(market, cls="mi"):
    """Inline market icon (fill = currentColor)."""
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="{ICON_PATHS[market]}"/></svg>'


def load_config():
    src = open(os.path.join(ROOT, "games.js"), encoding="utf-8").read()
    m = re.search(r"/\*CONFIG\*/(.*?)/\*END\*/", src, re.S)
    cfg = json.loads(m.group(1))
    for k, v in cfg.items():
        for plat, ok in PLATS.items():
            assert stat(v, plat) in [""] + ok, (k, plat, stat(v, plat))
    return cfg


def stat(g, plat):
    """A game's status on one platform ("" = not on that platform)."""
    return (g.get("status") if plat == "android" else g.get(plat)) or ""


CFG = load_config()


def esc(s):
    return html.escape(s, quote=True)


def folder(lang):
    return "" if lang == "ko" else lang + "/"


def up(lang):
    return "" if lang == "ko" else "../"


def page_href(page):
    return "./" if page == "index.html" else page


def link_between(src_lang, dst_lang, page):
    target = "" if page == "index.html" else page
    if src_lang == dst_lang:
        return page_href(page)
    return up(src_lang) + folder(dst_lang) + target if (up(src_lang) + folder(dst_lang) + target) else "./"


def url_of(game, kind):
    g = CFG[game]
    pkg, app = g.get("package") or "", int(g.get("steamAppId") or 0)
    return {
        "group": "https://groups.google.com/g/" + g["group"] if g.get("group") else "",
        "optin": "https://play.google.com/apps/testing/" + pkg if pkg else "",
        "store": (f"https://play.google.com/store/apps/details?id={pkg}"
                  f"&referrer=utm_source%3Dstarlitcamp_site%26utm_medium%3Dweb%26utm_campaign%3D{game}") if pkg else "",
        "appstore": g.get("appStore") or "",
        "testflight": g.get("testFlight") or "",
        "steam": f"https://store.steampowered.com/app/{app}/" if app else "",
    }[kind]


def when(game, statuses, plat="android"):
    """Attributes for a block shown only while `game` has one of `statuses` on `plat`."""
    hidden = "" if stat(CFG[game], plat) in statuses else " hidden"
    p = "" if plat == "android" else f' data-plat="{plat}"'
    return f' data-game="{game}"{p} data-when="{" ".join(statuses)}"{hidden}'


def ahref(game, kind, label, cls="btn", market=None):
    u = url_of(game, kind)
    hidden = "" if u else " hidden"
    ic = icon(market) if market else ""
    return f'<a class="{cls}" data-game="{game}" data-href="{kind}" href="{esc(u or "#")}" rel="noopener"{hidden}>{ic}{esc(label)}</a>'


def badge(lang, game, kind):
    """Official store badge link: kind "store" (Google Play) or "appstore" (App Store), in the page's language."""
    t = UI[lang]
    u = url_of(game, kind)
    hidden = "" if u else " hidden"
    if kind == "store":
        img, alt, cls = f"img/badges/googleplay_{lang}.png", t["b_play"], "googleplay"
    else:
        img, alt, cls = f"img/badges/appstore_{lang}.svg", t["b_appstore"], "appstore"
    return (f'<a class="badge {cls}" data-game="{game}" data-href="{kind}" href="{esc(u or "#")}" rel="noopener"{hidden}>'
            f'<img src="{up(lang)}{img}" alt="{esc(alt)}" height="44"></a>')


def plat_icons(html_):
    """<span class="plat">Google Play</span> in headings -> the market icon."""
    for name, market in (("Google Play", "googleplay"), ("App Store", "appstore"), ("TestFlight", "appstore"), ("Steam", "steam")):
        html_ = html_.replace(f'<span class="plat">{name}</span>', f'<span class="plat" title="{name}">{icon(market)}<span class="sr">{name}</span></span>')
    return html_


def mailto(subject):
    return f"mailto:{EMAIL}?subject={quote(subject)}"


AUTO_LANG_JS = (
    '<script>(function(){if(/bot|crawl|spider|slurp|preview|lighthouse/i.test(navigator.userAgent))return;'
    'var L=["ko","en","ja","es"],p=null;try{p=localStorage.getItem("sc_lang")}catch(e){}'
    'if(L.indexOf(p)<0){p=null;var n=navigator.languages||[navigator.language||""];'
    'for(var i=0;i<n.length&&!p;i++){var c=String(n[i]).slice(0,2).toLowerCase();if(L.indexOf(c)>=0)p=c}p=p||"en"}'
    'if(p!=="ko")location.replace(p+"/"+location.pathname.split("/").pop()+location.search+location.hash)})();</script>'
)


def ver(name):
    """?v=<내용 해시>: 파일이 바뀌면 주소가 바뀌어, 휴대폰 브라우저가 예전 games.js·site.js·style.css 를 캐시에서 쓰지 않는다."""
    with open(os.path.join(ROOT, name), "rb") as f:
        return name + "?v=" + hashlib.md5(f.read()).hexdigest()[:8]


def json_ld(data):
    raw = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{raw}</script>\n'


def head(lang, page, title, desc, og_image=None, extra="", og_alt=""):
    u = up(lang)
    alts = "\n".join(
        f'<link rel="alternate" hreflang="{l}" href="{SITE}{folder(l)}{"" if page == "index.html" else page}">' for l in LANGS
    )
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{SITE}{"" if page == "index.html" else page}">'
    canonical = f'{SITE}{folder(lang)}{"" if page == "index.html" else page}'
    verify = "".join(
        f'<meta name="{k}" content="{esc(v)}">\n' for k, v in SITE_VERIFICATION.items() if v
    )
    og = ""
    if og_image:
        og = (f'<meta property="og:type" content="website">\n'
              f'<meta property="og:url" content="{canonical}">\n'
              f'<meta property="og:site_name" content="Starlit Camp">\n'
              f'<meta property="og:locale" content="{OG_LOCALE[lang]}">\n'
              + "".join(f'<meta property="og:locale:alternate" content="{OG_LOCALE[l]}">\n' for l in LANGS if l != lang) +
              f'<meta property="og:title" content="{esc(title.split(" | ")[0])}">\n'
              f'<meta property="og:description" content="{esc(desc)}">\n'
              f'<meta property="og:image" content="{SITE}{og_image}">\n'
              + (f'<meta property="og:image:alt" content="{esc(og_alt)}">\n' if og_alt else "") +
              f'<meta name="twitter:card" content="summary_large_image">\n')
    auto = AUTO_LANG_JS + "\n" if (lang == "ko" and page in AUTO_LANG_PAGES) else ""
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{auto}<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{verify}{og}<link rel="canonical" href="{canonical}">
{alts}
<link rel="icon" href="{u}img/favicon.png" type="image/png">
<link rel="stylesheet" href="{u}{ver('style.css')}">
<script src="{u}{ver('games.js')}"></script>
<script src="{u}{ver('site.js')}" defer></script>
{extra}</head>
<body>
<div class="wrap">
"""


def header(lang, page):
    t = UI[lang]
    u = up(lang)
    langs = "".join(
        f'<a href="{link_between(lang, l, page)}" data-setlang="{l}" hreflang="{l}" lang="{l}"'
        + (' aria-current="true"' if l == lang else "") + f">{LANG_NAMES[l]}</a>"
        for l in LANGS
    )
    return f"""  <nav class="langbar" aria-label="Language">{langs}</nav>
  <header class="site">
    <a class="brand" href="./"><img src="{u}img/starlitcamp_icon.png" alt="" style="image-rendering:pixelated;border-radius:8px"><span class="brand-name">Starlit Camp</span></a>
    <nav><a href="./#games">{t['nav_games']}</a><a href="privacy.html">{t['nav_privacy']}</a><a href="terms.html">{t['nav_terms']}</a><a href="./#contact">{t['nav_contact']}</a></nav>
  </header>
"""


def footer(lang):
    t = UI[lang]
    return f"""
  <footer><span>&copy; 2026 Starlit Camp</span><a href="privacy.html">{t['f_privacy']}</a><a href="terms.html">{t['f_terms']}</a><a href="data-deletion.html">{t['f_deletion']}</a><a href="mailto:{EMAIL}">{EMAIL}</a></footer>
  <p class="tm">{TM_NOTE}</p>
</div>
</body>
</html>
"""


def status_spans(lang, game, plat="android"):
    t = UI[lang]
    key = "st_" if plat == "android" else plat + "_"
    return "".join(f'<span{when(game, [s], plat)}>{t[key + s]}</span>' for s in PLATS[plat])


def plat_tags(lang, game):
    """One tag per platform the game is on, e.g. "Android · 비공개 테스트 중" "iOS · 출시 준비 중" (games.js decides which show)."""
    out = "".join(
        f'<span class="tag {plat}" title="{MARKET_NAME[MARKET[plat]]}"{when(game, PLATS[plat], plat)}>{icon(MARKET[plat])}'
        f'<span class="sr">{MARKET_NAME[MARKET[plat]]}: </span>{status_spans(lang, game, plat)}</span>'
        for plat in PLATS
    )
    return f'<span class="tags">{out}</span>'


# ---------------------------------------------------------------- home
def build_index(lang):
    t = UI[lang]
    u = up(lang)
    ld = json_ld({
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Starlit Camp",
        "url": SITE,
        "logo": f"{SITE}img/starlitcamp_icon.png",
        "email": EMAIL,
        "description": t["home_desc"],
    })
    out = head(lang, "index.html", t["home_title"], t["home_desc"], "img/starlitcamp_header.png", ld)
    out += header(lang, "index.html")
    out += f"""
  <div class="hero"><img src="{u}img/starlitcamp_header.png" alt="Starlit Camp" style="image-rendering:pixelated"></div>
  <h1>{t['home_h1']}</h1>
  <p class="lead">{t['home_lead']}</p>

  <h2 id="games">{t['games_h2']}</h2>
"""
    for key, g in GAMES.items():
        name = g["name"][lang]
        sub = g["name"]["en"] if lang == "ko" else g["name"]["ko"]
        px = ' style="image-rendering:pixelated"' if g["pixel"] else ""
        out += f"""  <a class="card" href="{g['page']}">
    <img class="icon" src="{u}{g['icon']}" alt="{esc(name)}"{px}>
    <div>
      <h3>{esc(name)} <span class="alt">{esc(sub)}</span> {plat_tags(lang, key)}</h3>
      <p>{g['card'][lang]}</p>
    </div>
  </a>
"""
    active = [k for k, v in CFG.items() if v["status"] in ("recruiting", "testing")]
    hidden = "" if active else " hidden"
    btns = "".join(
        f'<a class="btn primary"{when(k, ["recruiting", "testing"])} href="{g["page"]}#join">{esc(t["testers_btn"].format(name=g["name"][lang]))}</a>'
        for k, g in GAMES.items()
    )
    out += f"""
  <section class="callout" data-any="recruiting testing"{hidden}>
    <h2 id="testers">{t['testers_h2']}</h2>
    <p>{t['testers_p']}</p>
    <div class="links">{btns}</div>
  </section>

  <h2 id="contact">{t['contact_h2']}</h2>
  <p>{t['contact_line']}: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
"""
    out += footer(lang)
    return out


# ---------------------------------------------------------------- game pages
def join_section(lang, key):
    t = UI[lang]
    g = GAMES[key]
    name = g["name"][lang]
    group = esc(GROUP_NAME)
    fb = mailto(t["feedback_subject"].format(name=name))

    def step(title, desc, buttons=""):
        links = f'<div class="links">{buttons}</div>' if buttons else ""
        return f"      <li><b class=\"t\">{title}</b>{desc}{links}</li>\n"

    s1 = step(t["j1_t"], t["j1_d"].format(group=group), ahref(key, "group", t["j1_b"], "btn primary"))
    testing = (f'    <div{when(key, ["testing"])}>\n      <h2>{t["j_test_h"]}</h2>\n      <p>{t["j_test_p"].format(name=esc(name))}</p>\n'
               f'    <ol class="steps">\n{s1}'
               + step(t["j2_t"], t["j2_d"], ahref(key, "optin", t["j2_b"], "btn primary"))
               + step(t["j3_t"], t["j3_d"], badge(lang, key, "store"))
               + step(t["j4_t"], t["j4_d"], f'<a class="btn" href="{esc(fb)}">{t["j4_b"]}</a>')
               + f'    </ol>\n      <p class="note">{t["j_test_note"]}</p>\n    </div>\n')
    recruiting = (f'    <div{when(key, ["recruiting"])}>\n      <h2>{t["j_rec_h"]}</h2>\n      <p>{t["j_rec_p"].format(name=esc(name))}</p>\n'
                  f'    <ol class="steps">\n{s1}'
                  + step(t["r2_t"], t["r2_d"])
                  + step(t["j4_t"], t["r3_d"])
                  + f'    </ol>\n      <p class="note">{t["j_rec_note"]}</p>\n    </div>\n')
    released = (f'    <div{when(key, ["released"])}>\n      <h2>{t["j_rel_h"]}</h2>\n      <p>{t["j_rel_p"].format(name=esc(name))}</p>\n'
                f'      <div class="links">{badge(lang, key, "store")}</div>\n'
                f'      <p class="note">{t["j_rel_thanks"]}</p>\n    </div>\n')
    soon = (f'    <div{when(key, ["soon"])}>\n      <h2>{t["j_soon_h"]}</h2>\n      <p>{t["j_soon_p"].format(name=esc(name))}</p>\n    </div>\n')
    android = f'  <section id="join" class="join">\n{testing}{recruiting}{released}{soon}  </section>\n'

    def block(plat, s, h, p, buttons="", note="", steps=""):
        links = f'      <div class="links">{buttons}</div>\n' if buttons else ""
        n = f'      <p class="note">{note}</p>\n' if note and not g.get("no_sync_note") else ""
        return (f'    <div{when(key, [s], plat)}>\n      <h2>{h}</h2>\n      <p>{p.format(name=esc(name))}</p>\n'
                f'{steps}{links}{n}    </div>\n')

    ios = (block("ios", "soon", t["ios_soon_h"], t["ios_soon_p"], note=t["ios_note"])
           + block("ios", "testing", t["ios_test_h"], t["ios_test_p"], note=t["ios_note"], steps=(
               '    <ol class="steps">\n'
               + step(t["tf1_t"], t["tf1_d"], f'<a class="btn" href="https://apps.apple.com/app/testflight/id899247664" rel="noopener">{icon("appstore")}{t["tf1_b"]}</a>')
               + step(t["tf2_t"], t["tf2_d"], ahref(key, "testflight", t["tf2_b"], "btn primary", "appstore"))
               + step(t["tf3_t"], t["tf3_d"], f'<a class="btn" href="{esc(fb)}">{t["j4_b"]}</a>')
               + '    </ol>\n'))
           + block("ios", "released", t["ios_rel_h"], t["ios_rel_p"], badge(lang, key, "appstore"), t["ios_note"]))
    ios = f'  <section id="ios" class="join"{when(key, PLATS["ios"], "ios")}>\n{ios}  </section>\n'

    steam = (block("steam", "dev", t["steam_dev_h"], t["steam_dev_p"])
             + block("steam", "soon", t["steam_soon_h"], t["steam_soon_p"], ahref(key, "steam", t["b_steam_page"], "btn", "steam"))
             + block("steam", "wishlist", t["steam_wish_h"], t["steam_wish_p"], ahref(key, "steam", t["b_steam_wish"], "btn primary", "steam"))
             + block("steam", "demo", t["steam_demo_h"], t["steam_demo_p"], ahref(key, "steam", t["b_steam_demo"], "btn primary", "steam"))
             + block("steam", "released", t["steam_rel_h"], t["steam_rel_p"], ahref(key, "steam", t["b_steam"], "btn primary", "steam")))
    steam = f'  <section id="steam" class="join"{when(key, PLATS["steam"], "steam")}>\n{steam}  </section>\n'
    return android + ios + steam


def build_game(lang, key):
    t = UI[lang]
    g = GAMES[key]
    c = CFG.get(key, {})
    u = up(lang)
    name = g["name"][lang]
    genre = (g.get("genre") or {}).get(lang, "")
    if genre:
        title = f"{name} ({g['alt_name']}) - {genre} | Starlit Camp" if lang == "ko" else f"{name} - {genre} | Starlit Camp"
    else:
        title = f"{name} ({g['alt_name']}) | Starlit Camp" if lang == "ko" else f"{name} | Starlit Camp"
    plats, os_list = [], []
    if stat(c, "android"):
        plats.append("Android")
        os_list.append("Android")
    if stat(c, "ios"):
        plats.append("iOS")
        os_list.append("iOS")
    if stat(c, "steam"):
        plats.append("PC")
        os_list.append("Windows")
    store_urls = []
    if stat(c, "android") == "released" and c.get("package"):
        store_urls.append(f"https://play.google.com/store/apps/details?id={c['package']}")
    if stat(c, "ios") == "released" and c.get("appStore"):
        store_urls.append(c["appStore"])
    if stat(c, "steam") == "released" and c.get("steamAppId"):
        store_urls.append(url_of(key, "steam"))
    vg = {
        "@context": "https://schema.org",
        "@type": "VideoGame",
        "name": name,
        "description": g["desc"][lang],
        "image": f"{SITE}{g.get('feature') or g['icon']}",
        "url": f"{SITE}{folder(lang)}{g['page']}",
        "gamePlatform": plats,
        "operatingSystem": ", ".join(os_list),
        "applicationCategory": "GameApplication",
        "inLanguage": lang,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "author": {"@type": "Organization", "name": "Starlit Camp", "url": SITE},
        "publisher": {"@type": "Organization", "name": "Starlit Camp", "url": SITE},
    }
    others = sorted({n for n in g["name"].values() if n != name})
    if others:
        vg["alternateName"] = others
    shot_list = g["shots"][lang] if isinstance(g["shots"], dict) else g["shots"]
    if shot_list:
        vg["screenshot"] = [f"{SITE}{s}" for s in shot_list]
    if genre:
        vg["genre"] = genre
    if store_urls:
        vg["sameAs"] = store_urls
    extra = json_ld(vg)
    if stat(c, "ios") == "released" and c.get("appStore"):
        m = re.search(r"id(\d+)", c["appStore"])
        if m:
            extra += f'<meta name="apple-itunes-app" content="app-id={m.group(1)}">\n'
    if g["pixel"]:
        extra += "<style>.pixel img{image-rendering:pixelated}</style>\n"
    og_alt = g["hero_alt"][lang] if g.get("feature") and g.get("hero_alt") else name
    out = head(lang, g["page"], title, g["desc"][lang], g.get("feature") or g["icon"], extra, og_alt)
    out += header(lang, g["page"])
    px = " pixel" if g["pixel"] else ""
    if genre:
        sub = f"{g['alt_name']} · {genre}" if lang == "ko" else genre
    else:
        sub = g["alt_name"] if lang == "ko" else ""
    hero = f'\n  <div class="hero{px}"><img src="{u}{g["feature"]}" alt="{esc(g["hero_alt"][lang])}"></div>' if g.get("feature") else ""
    out += f"""
  <div class="gamehead{px}">
    <img src="{u}{g['icon']}" alt="{esc(name)}">
    <div>
      <h1>{esc(name)}</h1>
      <p class="sub">{esc(sub.rstrip(" ·"))}{plat_tags(lang, key)}</p>
    </div>
  </div>{hero}

  <p class="lead">{g['lead'][lang]}</p>
  <div class="links">
    <a class="btn primary"{when(key, ["recruiting", "testing"])} href="#join">{t['cta_join']}</a>
    <span{when(key, ["released"])}>{badge(lang, key, "store")}</span>
    <span{when(key, ["released"], "ios")}>{badge(lang, key, "appstore")}</span>
    <a class="btn"{when(key, ["testing"], "ios")} href="#ios">{icon("appstore")}{t['cta_testflight']}</a>
    <span{when(key, ["wishlist", "soon"], "steam")}>{ahref(key, "steam", t["b_steam_wish"], "btn primary", "steam")}</span>
    <span{when(key, ["demo"], "steam")}>{ahref(key, "steam", t["b_steam_demo"], "btn primary", "steam")}</span>
    <span{when(key, ["released"], "steam")}>{ahref(key, "steam", t["b_steam"], "btn primary", "steam")}</span>
  </div>
"""
    shots = g["shots"][lang] if isinstance(g["shots"], dict) else g["shots"]   # localized store shots per language
    if shots:
        imgs = "\n".join(f'    <img src="{u}{ver(s)}" alt="{esc(a)}" loading="lazy">' for s, a in zip(shots, g["shot_alts"][lang]))
        wide = " wide" if g.get("landscape") else ""
        out += f'\n  <div class="shots{px}{wide}">\n{imgs}\n  </div>\n'
    feats = "\n".join(f"    <li><b>{a}</b>{b}</li>" for a, b in g["features"][lang])
    out += f"""
  <h2>{t['features_h2']}</h2>
  <ul class="features">
{feats}
  </ul>

{plat_icons(join_section(lang, key))}
  <h2>{t['support_h2']}</h2>
  <div class="links">
    <a class="btn" href="{esc(mailto(t['contact_subject'].format(name=name)))}">{t['b_contact']}</a>
    <a class="btn" href="privacy.html">{t['b_privacy']}</a>
    <a class="btn" href="terms.html">{t['b_terms']}</a>
    <a class="btn" href="data-deletion.html">{t['b_deletion']}</a>
  </div>
  <p class="note">{note_html(lang, key)}</p>
"""
    out += footer(lang)
    return out


def note_html(lang, key):
    """Game page note. note_pre (optional) is shown only while the Android status is before release (games.js decides)."""
    g = GAMES[key]
    note = g["note"][lang]
    pre = (g.get("note_pre") or {}).get(lang)
    if not pre:
        return note
    span = f'<span{when(key, ["soon", "recruiting", "testing"])}>{pre} </span>'
    return note.replace("※ ", "※ " + span, 1) if note.startswith("※ ") else span + note


# ---------------------------------------------------------------- legal
def build_legal(lang, page):
    t = UI[lang]
    base = page[:-5]
    h, meta, scope = {
        "privacy": (t["privacy_h"], t["privacy_meta"], t["privacy_scope"]),
        "terms": (t["terms_h"], t["terms_meta"], t["terms_scope"]),
        "data-deletion": (t["deletion_h"], "", t["deletion_scope"]),
    }[base]
    body = open(os.path.join(HERE, "legal", f"{base}.{lang}.html"), encoding="utf-8").read().rstrip()
    body = "\n".join(("  " + l) if l else l for l in body.split("\n"))
    out = head(lang, page, f"{h} | Starlit Camp", f"Starlit Camp - {h}")
    out += header(lang, page)
    out += f"\n  <h1>{h}</h1>\n"
    if t["translation_note"]:
        out += f'  <p class="note">{t["translation_note"]} <a href="{link_between(lang, "ko", page)}" data-setlang="ko" lang="ko">한국어 원문</a></p>\n'
    if meta:
        out += f"  <p>{meta}</p>\n"
    out += f"  <p>{scope}</p>\n\n{body}\n"
    out += footer(lang)
    return out


def main():
    written = []
    for lang in LANGS:
        d = os.path.join(ROOT, folder(lang))
        os.makedirs(d, exist_ok=True)
        for page in PAGES:
            if page == "index.html":
                s = build_index(lang)
            elif page[:-5] in GAMES:
                s = build_game(lang, page[:-5])
            else:
                s = build_legal(lang, page)
            p = os.path.join(d, page)
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(s)
            written.append(os.path.relpath(p, ROOT))
    write_games_json()
    write_robots()
    write_sitemap()
    print("built", len(written), "pages:", " ".join(written), "+ games.json + robots.txt + sitemap.xml")


def write_robots():
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n")


def write_sitemap():
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    for page in PAGES:
        suffix = "" if page == "index.html" else page
        alts = "".join(
            f'    <xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{folder(l)}{suffix}"/>\n'
            for l in LANGS
        )
        alts += f'    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{suffix}"/>\n'
        for lang in LANGS:
            lines.append("  <url>")
            lines.append(f"    <loc>{SITE}{folder(lang)}{suffix}</loc>")
            lines.append(alts.rstrip("\n"))
            lines.append("  </url>")
    lines.append("</urlset>\n")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


def write_games_json():
    """games.json: the list the games show in their "Starlit Camp games" window (StarlitCampSDK StudioGames)."""
    games = []
    for key, g in GAMES.items():
        c = CFG.get(key, {})
        # StarlitCampSDK StudioGames reads: android (Play package), ios (App Store address, only once released there),
        # steam (app ID, once the store page is public), status (Android status; Steam-only games: released or soon).
        andro, ios, st = stat(c, "android"), stat(c, "ios"), stat(c, "steam")
        e = {"id": key,
             "android": (c.get("package") or "") if andro else "",
             "ios": (c.get("appStore") or "") if ios == "released" else "",
             "steam": int(c.get("steamAppId") or 0) if st in ("wishlist", "demo", "released") else 0,
             "status": andro or ("released" if st == "released" else "soon"),
             "status_ios": ios, "status_steam": st,
             "page": g["page"], "icon": g["icon"], "pixel": bool(g.get("pixel"))}
        for lang in LANGS:
            e["name_" + lang] = g["name"][lang]
            e["desc_" + lang] = g["desc"][lang]
        games.append(e)
    with open(os.path.join(ROOT, "games.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"games": games}, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
