#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2027 주택 취득세 계산기 · 생애최초·출산양육 감면 (첫등기 계산소) — 로컬 Playwright 전수 검증

실행 (프로젝트 루트 기준):
    python3 tests/verify.py
"""
import json
import math
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEWS = os.path.join(ROOT, "previews")
REPORT_PATH = os.path.join(HERE, "report.json")
TODAY = "2026-12-22"
DEPLOY_URL = "https://koreansumilim.github.io/acquisition-tax-calc/"
AI_FINDER_URL = "https://koreansumilim.github.io/ai-income-finder/"
OFFICIAL_DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
MOCK_MID_URL = "https://link.coupang.com/a/MOCKACQ1"
MOCK_BOTTOM_URL = "https://link.coupang.com/a/MOCKACQ2"
LIVE_MID_URL = "https://link.coupang.com/a/jFJkpVbIVo?subid=webtool"
LIVE_BOTTOM_URL = "https://link.coupang.com/a/jFJmkeea8y?subid=webtool"

BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

KST = timezone(timedelta(hours=9))
results = []
metrics = {}


def check(cid, name, cond, detail=""):
    ok = bool(cond)
    results.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:500]})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} — {name}" + (f" :: {detail}" if detail else ""))
    return ok


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close(); return port


def start_server():
    port = free_port()
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 10
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc, f"http://127.0.0.1:{port}"
        time.sleep(0.1)
    raise RuntimeError("server did not start")


class ConsoleTracker:
    def __init__(self, base_origin):
        self.base_origin = base_origin
        self.console_errors = []; self.page_errors = []; self.external_requests = []; self.failed_requests = []

    def attach(self, page, label=""):
        def on_console(msg):
            if msg.type == "error":
                self.console_errors.append(f"{label}: {msg.text}")

        def on_pageerror(err):
            self.page_errors.append(f"{label}: {err}")

        def on_request(req):
            url = req.url
            if url.startswith("data:") or url.startswith("blob:"):
                return
            if not url.startswith(self.base_origin):
                (self.external_requests.append(f"{label}: {url}") if ("goatcounter" not in url and "gc.zgo.at" not in url) else None)

        def on_failed(req):
            if req.url.startswith("data:"):
                return
            self.failed_requests.append(f"{label}: {req.url}")

        page.on("console", on_console); page.on("pageerror", on_pageerror)
        page.on("request", on_request); page.on("requestfailed", on_failed)


def overflow_info(page):
    return page.evaluate("""() => {
        const de = document.documentElement; const win = window.innerWidth; const offenders = [];
        document.querySelectorAll('body *').forEach(el => {
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') return;
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > win + 1 || r.left < -1)) {
                offenders.push({tag: el.tagName, cls: el.className && String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right)});
            }
        });
        return {docScrollWidth: de.scrollWidth, innerWidth: win, offenders: offenders.slice(0, 8)};
    }""")


def hide_toast(page):
    page.evaluate("() => { const t = document.querySelector('#toast'); if (t) t.hidden = true; }")


def static_header(page, on):
    page.evaluate("(on) => { const h = document.querySelector('.site-header'); if (h) h.style.position = on ? 'static' : ''; }", on)


def make_og_image(browser, path):
    html = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>
      * { box-sizing: border-box; margin: 0; padding: 0; }
      body { width: 1200px; height: 630px; overflow: hidden; font-family: "Noto Sans CJK KR", "Liberation Sans", sans-serif; background: #FBF1E8; }
      .wrap { position: relative; width: 100%; height: 100%; padding: 50px 70px; display: flex; flex-direction: column; justify-content: space-between;
        background: radial-gradient(620px 420px at 100% 0%, #FCEFD0, transparent 66%), radial-gradient(600px 400px at 0% 100%, #DDF0E9, transparent 66%), #FBF1E8; }
      .topline { display:flex; justify-content:space-between; font-size:16px; font-weight:800; letter-spacing:1px; color:#857167; border-top:3px solid #33251F; border-bottom:1px solid #D9BEA7; padding:10px 0; }
      .brand { display:flex; align-items:center; gap:14px; font-weight:900; font-size:29px; color:#33251F; margin-top:18px; }
      .mark { width:56px; height:56px; border-radius:16px; background:#D95F45; display:flex; align-items:center; justify-content:center; }
      .eyebrow { display:inline-block; margin-top:12px; padding:9px 18px; border-radius:999px; background:#FFFDF9; border:1px solid #EBD8C7; color:#B3472F; font-weight:800; font-size:19px; }
      h1 { font-weight:900; font-size:66px; line-height:1.12; letter-spacing:-3px; color:#33251F; margin-top:12px; }
      h1 em { font-style:normal; color:#D95F45; }
      p.sub { margin-top:10px; font-size:22px; color:#55433B; font-weight:600; }
      .chips { display:flex; gap:11px; margin-top:16px; flex-wrap:wrap; }
      .chips span { font-size:18px; font-weight:800; padding:8px 16px; border-radius:999px; border:1px solid #EBD8C7; background:#FFFDF9; color:#55433B; }
      .chips span:nth-child(1){ background:#FBE3DB; border-color:#F2C6BA; color:#B3472F; }
      .chips span:nth-child(2){ background:#DDF0E9; border-color:#C3E2D7; color:#3A6F5F; }
      .chips span:nth-child(3){ background:#FCEFD0; border-color:#F0DBA8; color:#9C6E16; }
      .chips span:nth-child(4){ background:#E2EFFA; border-color:#C6DDF2; color:#386790; }
      .receipt { position:absolute; right:62px; top:142px; width:330px; background:#FFFDF9; border:1.5px solid #D9BEA7; border-radius:16px; padding:18px 20px; box-shadow:0 22px 40px -26px rgba(80,45,20,.5); }
      .receipt small { display:block; font-size:12px; font-weight:800; color:#857167; letter-spacing:1px; }
      .receipt b { display:block; font-size:23px; font-weight:900; color:#33251F; margin-top:2px; }
      .rrow { display:flex; justify-content:space-between; font-size:14px; font-weight:700; color:#55433B; padding:6px 0; border-bottom:1px dotted #D9BEA7; }
      .rtot { display:flex; justify-content:space-between; font-size:14px; font-weight:900; color:#33251F; padding-top:10px; }
      .rtot b { font-size:27px; color:#B3472F; margin:0; }
    </style></head><body><div class="wrap">
      <div>
        <div class="topline"><span>2027 주택 취득세 계산기</span><span>생애최초 · 출산·양육 감면</span><span>FREE TOOL</span></div>
        <div class="brand"><span class="mark"><svg width="34" height="34" viewBox="0 0 40 40" fill="none"><path d="M9 20L20 10l11 10" stroke="#FFF6EC" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M13 19.5V30h14V19.5" stroke="#FFF6EC" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M17.5 24h5M17.5 27h3" stroke="#F4C56B" stroke-width="2.2" stroke-linecap="round"/></svg></span>첫등기 계산소</div>
        <div class="eyebrow">6억 이하 1% · 6~9억 1~3% · 9억 초과 3%</div>
        <h1 style="max-width:700px">첫 집 <em>취득세</em>,<br>얼마 나올까요?</h1>
        <p class="sub">취득세 · 지방교육세 · 농어촌특별세 · 감면 후 납부액</p>
      </div>
      <div class="chips"><span>생애최초 200만·300만</span><span>출산·양육 500만</span><span>중과 8%·12%</span><span>무료·회원가입 없음</span></div>
      <div class="receipt"><small>취득세 납부 예상 영수증</small><b>6억원 · 생애최초</b>
        <div class="rrow"><span>취득세</span><span>6,000,000원</span></div>
        <div class="rrow"><span>생애최초 감면</span><span>−2,000,000원</span></div>
        <div class="rrow"><span>지방교육세</span><span>600,000원</span></div>
        <div class="rtot"><span>총 납부세액</span><b>460만원</b></div>
      </div>
    </div></body></html>"""
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(200)
    page.screenshot(path=path)
    page.close()


# ----------------------------------------------------------------------------
# Independent Python reference model (만원 단위)
# ----------------------------------------------------------------------------
def floor10(x):
    return math.floor(x / 10 + 1e-9) * 10


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def base_rate(price):
    if price <= 60000:
        return 0.01
    if price <= 90000:
        raw = (price / 30000 * 2 - 3) / 100
        return math.floor(raw * 10000 + 1e-9 + 0.5) / 10000
    return 0.03


def ref_acq(c):
    price = max(0, c.get("price", 0))
    over85 = bool(c.get("over85", False))
    count = int(clamp(round(c.get("count", 1) or 1), 1, 4))
    adjusted = bool(c.get("adjusted", False)); temp2 = bool(c.get("temp2", False))
    reduction = c.get("reduction", "none"); first_type = c.get("firstType", "general")
    first_ok = c.get("firstOk", True); first_young = bool(c.get("firstYoung", False)); birth_ok = c.get("birthOk", True)

    base = base_rate(price)
    heavy = 0
    if count >= 4:
        heavy = 12
    elif count == 3:
        heavy = 12 if adjusted else 8
    elif count == 2:
        heavy = 8 if (adjusted and not temp2) else 0
    temp2_applied = (count == 2 and temp2)
    rate = heavy / 100 if heavy else base
    pw = price * 10000
    acq = floor10(pw * rate)
    edu = floor10(pw * 0.004) if heavy else floor10(acq * 0.1)
    farm = 0
    if over85:
        fr = 0.010 if heavy == 12 else (0.006 if heavy == 8 else 0.002)
        farm = floor10(pw * fr)

    single = count == 1 or temp2_applied
    limit = 0; reason = False; label = "감면 없음"
    if reduction == "first":
        label = "생애최초"
        if price > 120000:
            reason = True
        elif not single:
            reason = True
        elif not first_ok:
            reason = True
        else:
            limit = 2000000
            if first_type in ("small", "region"):
                limit = 3000000
            if first_young:
                limit = max(limit, 3000000)
    elif reduction == "birth":
        label = "출산·양육"
        if price > 120000 or (not single) or (not birth_ok):
            reason = True
        else:
            limit = 5000000

    applied = min(acq, limit)
    final = acq - applied
    total = final + edu + farm
    eff = total / pw if pw > 0 else 0
    return {"rate": rate, "heavy": heavy, "acqTax": acq, "eduTax": edu, "farmTax": farm, "reductionApplied": applied,
            "acqFinal": final, "total": total, "effectiveRate": eff, "reductionReason": reason, "label": label}


ACQ_BASE = {"price": 60000, "over85": False, "count": 1, "adjusted": False, "temp2": False, "reduction": "first", "firstType": "general", "firstOk": True, "firstYoung": False, "birthOk": True}


def case(**kw):
    c = dict(ACQ_BASE); c.update(kw); return c


ACQ_CASES = [
    case(),
    case(price=30000),
    case(price=60000, over85=True),
    case(price=60000, reduction="none"),
    case(price=60000, reduction="birth"),
    case(price=60000, reduction="birth", birthOk=False),
    case(price=65000),
    case(price=70000),
    case(price=75000),
    case(price=80000),
    case(price=80000, over85=True),
    case(price=90000),
    case(price=95000, over85=True, reduction="none"),
    case(price=120000, reduction="first"),
    case(price=120001, reduction="first"),
    case(price=130000, reduction="birth"),
    case(price=60000, firstType="small"),
    case(price=60000, firstType="region"),
    case(price=60000, firstYoung=True),
    case(price=60000, firstOk=False),
    case(price=50000, firstType="small", firstYoung=True),
    case(price=60000, count=2),
    case(price=60000, count=2, adjusted=True),
    case(price=60000, count=2, adjusted=True, temp2=True),
    case(price=60000, count=2, adjusted=True, reduction="none"),
    case(price=60000, count=3),
    case(price=60000, count=3, adjusted=True),
    case(price=60000, count=3, adjusted=True, over85=True, reduction="none"),
    case(price=60000, count=4, over85=True, reduction="none"),
    case(price=100000, count=4),
    case(price=0),
    case(price=60000, over85=True, reduction="birth"),
    case(price=60000, count=2, temp2=True),
]

MOCK_CFG = """window.ACQUISITION_TAX_CONFIG = {
  siteName: '2027 주택 취득세 계산기', publisherName: '첫등기 계산소',
  siteUrl: 'https://koreansumilim.github.io/acquisition-tax-calc/',
  paidKit: { enabled: true, badge: '집 계약 전에 한 번쯤', title: 'AI 부수익 루트 1분 진단', description: '6문항으로 확인해 보세요.', bullets: [], priceLabel: '', priceNote: '', ctaLabel: '1분 무료 진단 해보기', url: 'https://koreansumilim.github.io/ai-income-finder/', note: '무료 · 회원가입 없음', rel: 'noopener' },
  coupangMidBanner: { enabled: true, kicker: '💡 계약·잔금·입주 전에 같이 챙기는 것', title: '첫 집 입주, 등기 끝나고 급하게 사는 것보다 미리 재 두는 치수가 편해요', description: '신발장·커튼·가전 자리처럼 이사 전에 줄자로 미리 재 두면 좋은 것들.', ctaLabel: '입주 준비용품 살펴보기', url: 'https://link.coupang.com/a/MOCKACQ1', disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' },
  coupangBanner: { enabled: true, badge: '쿠팡 파트너스', title: '내 집 마련 전에 읽어 두면 좋은 부동산·세금 안내서', description: '취득세·등기·대출 흐름을 정리한 첫 집 입문서', imageUrl: '', ctaLabel: '쿠팡에서 보기', url: 'https://link.coupang.com/a/MOCKACQ2', disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' }
};"""


def won(n):
    return f"{int(n):,}원"


def main():
    started = datetime.now(KST)
    os.makedirs(PREVIEWS, exist_ok=True)
    server, base = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])

            def fetch(path):
                with urllib.request.urlopen(base + "/" + path, timeout=20) as r:
                    return r.status, r.headers.get("Content-Type", ""), r.read()

            st, ct, html_bytes = fetch("")
            html = html_bytes.decode("utf-8")
            check("static.root", "index.html HTTP 200 text/html", st == 200 and "text/html" in ct and len(html_bytes) > 20000, f"{st} {ct} {len(html_bytes)}b")
            for path, want in [("styles.css", "css"), ("app.js", "javascript"), ("config.js", "javascript"), ("robots.txt", "text/plain"), ("sitemap.xml", "xml")]:
                st, ct, body = fetch(path)
                check("static." + path, f"{path} HTTP 200 ({want})", st == 200 and want in ct, f"{st} {ct} {len(body)}b")
            check("static.nojekyll", ".nojekyll empty file", os.path.exists(os.path.join(ROOT, ".nojekyll")) and os.path.getsize(os.path.join(ROOT, ".nojekyll")) == 0)

            _, _, robots = fetch("robots.txt"); robots = robots.decode()
            check("seo.robots", "robots.txt Allow + Sitemap", "User-agent: *" in robots and "Allow: /" in robots and DEPLOY_URL + "sitemap.xml" in robots)
            _, _, sm = fetch("sitemap.xml"); smx = sm.decode()
            check("seo.sitemap", "sitemap.xml loc = deploy URL · lastmod 2026-12-22", f"<loc>{DEPLOY_URL}</loc>" in smx and "<lastmod>2026-12-22</lastmod>" in smx)

            title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
            title_dec = title.replace("&amp;", "&")
            check("seo.title", "title: 2027 주택 취득세 계산기 · 생애최초·출산양육 감면 | 첫등기 계산소", all(k in title_dec for k in ["2027", "주택 취득세 계산기", "생애최초", "출산양육", "첫등기 계산소"]), title)
            desc = re.search(r'<meta name="description" content="(.*?)"', html, re.S).group(1)
            check("seo.description", "description: 2027·6억 이하 1%·생애최초·출산·양육·지방교육세·농어촌특별세·국회 계류", all(k in desc for k in ["2027", "6억 이하 1%", "생애최초", "출산·양육", "지방교육세", "농어촌특별세", "신혼부부 전용 감면은 2020년 종료"]), f"{len(desc)}자")
            check("seo.canonical", "canonical = deploy URL", f'<link rel="canonical" href="{DEPLOY_URL}">' in html)
            check("seo.og", "OG title/description/url/image/type/locale ko_KR", all(x in html for x in ['property="og:title"', 'property="og:description"', f'property="og:url" content="{DEPLOY_URL}"', f'property="og:image" content="{DEPLOY_URL}previews/og.png"', 'property="og:type" content="website"', 'property="og:locale" content="ko_KR"']))
            check("seo.twitter", "twitter summary_large_image card", 'name="twitter:card" content="summary_large_image"' in html and 'name="twitter:image"' in html)
            check("seo.verify_meta", "google-site-verification meta tag", '<meta name="google-site-verification" content="mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0" />' in html)
            check("seo.lang", "html lang=ko + robots index,follow", '<html lang="ko">' in html and 'name="robots" content="index, follow"' in html)

            blocks = re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', html, re.S)
            lds = [json.loads(b) for b in blocks]
            faq_ld = next((x for x in lds if x.get("@type") == "FAQPage"), None)
            app_ld = next((x for x in lds if x.get("@type") == "WebApplication"), None)
            check("seo.jsonld.faq", "JSON-LD FAQPage 10문항", faq_ld is not None and len(faq_ld["mainEntity"]) == 10, f"{len(faq_ld['mainEntity']) if faq_ld else 0}")
            check("seo.jsonld.app", "JSON-LD WebApplication + 무료 offer", app_ld is not None and app_ld.get("url") == DEPLOY_URL and app_ld.get("inLanguage") == "ko")
            faq_html = html.split('id="faq"')[1].split("</section>")[0]
            vis_q = re.findall(r"<summary>(.*?)</summary>", faq_html)
            ld_q = [q["name"] for q in faq_ld["mainEntity"]] if faq_ld else []
            check("seo.faq_match", "화면 FAQ 10문항 ↔ JSON-LD 질문 완전 일치", len(vis_q) == 10 and [v.replace("&amp;", "&") for v in vis_q] == ld_q, f"{len(vis_q)} vs {len(ld_q)}")

            # ---------------- desktop ----------------
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
            tracker = ConsoleTracker(base)
            page = ctx.new_page(); tracker.attach(page, "desktop")
            page.goto(base, wait_until="load"); page.wait_for_timeout(300)

            pol = page.evaluate("() => window.AcquisitionTaxCalc.POLICY")
            check("policy.constants", "POLICY: 2026-12-22 · 생애최초 200만/300만 · 출산·양육 500만 · 12억 한도",
                  pol["standardDate"] == "2026-12-22" and pol["limits"]["firstGeneral"] == 2000000 and pol["limits"]["firstSmall"] == 3000000
                  and pol["limits"]["firstRegion"] == 3000000 and pol["limits"]["firstYoung"] == 3000000 and pol["limits"]["birth"] == 5000000
                  and pol["limits"]["priceLimitMan"] == 120000)
            br = page.evaluate("() => [30000,60000,64999,65000,70000,75000,80000,90000,90001,150000].map(x => window.AcquisitionTaxCalc.baseRate(x))")
            exp_br = [base_rate(x) for x in [30000, 60000, 64999, 65000, 70000, 75000, 80000, 90000, 90001, 150000]]
            check("policy.base_rate", "baseRate: 6억 1% · 6.5억 1.33% · 7억 1.67% · 7.5억 2% · 8억 2.33% · 9억 3% · 9억↑ 3%",
                  all(abs(a - b) < 1e-12 for a, b in zip(br, exp_br)), f"{br}")

            ok_cnt = 0; bad = ""
            for i, c in enumerate(ACQ_CASES):
                ref = ref_acq(c)
                js = page.evaluate("(c) => window.AcquisitionTaxCalc.calcAcquisition(c)", c)
                same = (abs(js["rate"] - ref["rate"]) < 1e-12 and js["heavy"] == ref["heavy"] and js["acqTax"] == ref["acqTax"] and js["eduTax"] == ref["eduTax"]
                        and js["farmTax"] == ref["farmTax"] and js["reductionApplied"] == ref["reductionApplied"] and js["acqFinal"] == ref["acqFinal"]
                        and js["total"] == ref["total"] and bool(js["reductionReason"]) == ref["reductionReason"] and js["reductionLabel"] == ref["label"]
                        and abs(js["effectiveRate"] - ref["effectiveRate"]) < 1e-9)
                ok_cnt += 1 if same else 0
                if not same:
                    bad = f"case {i}: js={ {k: js[k] for k in ['rate','heavy','acqTax','eduTax','farmTax','reductionApplied','acqFinal','total','reductionLabel']} } ref={ref} case={c}"
                    check(f"engine.case.{i}", f"calcAcquisition case {i}", False, bad)
            check("engine.cases", f"calcAcquisition 독립 Python 대조 {len(ACQ_CASES)}케이스", ok_cnt == len(ACQ_CASES), f"{ok_cnt}/{len(ACQ_CASES)} {bad}")

            # default DOM
            check("dom.default_total", "기본값(6억·1주택·생애최초 일반) → 총 4,600,000원", page.inner_text("#tax-total") == "4,600,000원", page.inner_text("#tax-total"))
            check("dom.default_lines", "취득세율 1% · 취득세 6,000,000원 · 감면 −2,000,000원 · 감면 후 4,000,000원 · 지방교육세 600,000원 · 농특세 0원",
                  page.inner_text("#tax-rate") == "1%" and page.inner_text("#tax-acq") == "6,000,000원" and page.inner_text("#tax-reduction") == "−2,000,000원"
                  and page.inner_text("#tax-acq-final") == "4,000,000원" and page.inner_text("#tax-edu") == "600,000원" and page.inner_text("#tax-farm") == "0원",
                  f"{page.inner_text('#tax-rate')} / {page.inner_text('#tax-acq')} / {page.inner_text('#tax-reduction')} / {page.inner_text('#tax-edu')}")
            check("dom.default_badge", "배지: 1주택 · 표준세율 · 감면 라벨 생애최초", page.inner_text("#tax-badge") == "1주택 · 표준세율" and page.inner_text("#tax-reduction-label") == "생애최초", page.inner_text("#tax-badge"))
            check("dom.default_effective", "실효세율 0.77%", page.inner_text("#tax-effective").startswith("실효세율 0.77%"), page.inner_text("#tax-effective"))
            check("dom.default_note", "감면은 취득세 본세에서만 · 지방교육세·농특세는 감면 전 기준 안내", "지방교육세·농어촌특별세는 감면 전 기준" in page.inner_text("#tax-note"), page.inner_text("#tax-note"))

            # price chips & boundaries
            page.click('.chip-btn[data-price="80000"]'); page.wait_for_timeout(120)
            check("dom.8eok", "8억원 → 세율 2.33% · 취득세 18,640,000원 · 감면 후 16,640,000원 · 지방교육세 1,864,000원 · 총 18,504,000원",
                  page.inner_text("#tax-rate") == "2.33%" and page.inner_text("#tax-acq") == "18,640,000원" and page.inner_text("#tax-acq-final") == "16,640,000원" and page.inner_text("#tax-edu") == "1,864,000원" and page.inner_text("#tax-total") == "18,504,000원",
                  f"{page.inner_text('#tax-rate')} / {page.inner_text('#tax-acq')} / {page.inner_text('#tax-total')}")
            page.click('.chip-btn[data-price="70000"]'); page.wait_for_timeout(100)
            check("dom.7eok", "7억원 → 세율 1.67% · 취득세 11,690,000원 · 총 10,859,000원", page.inner_text("#tax-rate") == "1.67%" and page.inner_text("#tax-acq") == "11,690,000원" and page.inner_text("#tax-total") == "10,859,000원", f"{page.inner_text('#tax-rate')} / {page.inner_text('#tax-acq')} / {page.inner_text('#tax-total')}")
            page.click('.chip-btn[data-price="150000"]'); page.wait_for_timeout(100)
            check("dom.over_12eok", "15억원 → 3% · 취득세 45,000,000원 · 12억원 초과로 생애최초 감면 불가 · 감면 0원 · 총 49,500,000원 · 사유 표시",
                  page.inner_text("#tax-rate") == "3%" and page.inner_text("#tax-acq") == "45,000,000원" and page.inner_text("#tax-reduction") == "−0원" and page.inner_text("#tax-total") == "49,500,000원" and "12억원 초과" in page.inner_text("#tax-sub"),
                  f"{page.inner_text('#tax-reduction')} / {page.inner_text('#tax-total')} / {page.inner_text('#tax-sub')}")

            # 9.5억 + 85㎡ 초과 + 감면 none
            page.fill("#acq-price", "95000"); page.wait_for_timeout(100)
            page.check("#acq-over85"); page.wait_for_timeout(100)
            page.select_option("#acq-reduction", "none"); page.wait_for_timeout(120)
            check("dom.reduction_none_hidden", "감면 없음 선택 → 감면 행 hidden · first/birth 서브필드 hidden", page.locator("#tax-reduction-row").is_hidden() and page.locator("#first-fields").is_hidden() and page.locator("#birth-fields").is_hidden())
            check("dom.9_5eok_over85", "9.5억·85㎡ 초과·감면 없음 → 취득세 28,500,000원 · 지방교육세 2,850,000원 · 농특세 1,900,000원 · 총 33,250,000원",
                  page.inner_text("#tax-acq") == "28,500,000원" and page.inner_text("#tax-edu") == "2,850,000원" and page.inner_text("#tax-farm") == "1,900,000원" and page.inner_text("#tax-total") == "33,250,000원",
                  f"{page.inner_text('#tax-acq')} / {page.inner_text('#tax-edu')} / {page.inner_text('#tax-farm')} / {page.inner_text('#tax-total')}")
            check("dom.over85_note", "농특세 라벨 '전용 85㎡ 초과 과세'", "85㎡ 초과 과세" in page.inner_text("#tax-farm-note"))

            # heavy rates
            page.fill("#acq-price", "60000"); page.uncheck("#acq-over85"); page.wait_for_timeout(100)
            page.select_option("#acq-reduction", "first"); page.wait_for_timeout(80)
            page.select_option("#acq-count", "2"); page.check("#acq-adjusted"); page.wait_for_timeout(120)
            check("dom.heavy8", "조정대상지역 2주택 → 8% · 취득세 48,000,000원 · 지방교육세 2,400,000원 · 감면 불가(1가구 1주택 미충족) · 총 50,400,000원 · 배지 '중과 8%'",
                  page.inner_text("#tax-rate") == "8% (중과)" and page.inner_text("#tax-acq") == "48,000,000원" and page.inner_text("#tax-edu") == "2,400,000원"
                  and page.inner_text("#tax-total") == "50,400,000원" and "중과 8%" in page.inner_text("#tax-badge") and "1가구 1주택 요건 미충족" in page.inner_text("#tax-sub"),
                  f"{page.inner_text('#tax-rate')} / {page.inner_text('#tax-total')} / {page.inner_text('#tax-badge')} / {page.inner_text('#tax-sub')}")
            page.check("#acq-temp2"); page.wait_for_timeout(120)
            check("dom.temp2", "일시적 2주택 체크 → 1주택 세율 1% · 생애최초 감면 가능 · 총 4,600,000원 · 배지 '일시적 2주택'",
                  page.inner_text("#tax-rate") == "1%" and page.inner_text("#tax-total") == "4,600,000원" and "일시적 2주택" in page.inner_text("#tax-badge"), f"{page.inner_text('#tax-rate')} / {page.inner_text('#tax-total')} / {page.inner_text('#tax-badge')}")
            page.uncheck("#acq-temp2"); page.select_option("#acq-count", "3"); page.uncheck("#acq-adjusted"); page.check("#acq-over85"); page.wait_for_timeout(120)
            check("dom.heavy8_nonadj3", "비조정 3주택·85㎡ 초과 → 8% · 농특세 0.6% 3,600,000원 · 지방교육세 2,400,000원 · 총 54,000,000원",
                  page.inner_text("#tax-rate") == "8% (중과)" and page.inner_text("#tax-farm") == "3,600,000원" and page.inner_text("#tax-total") == "54,000,000원", f"{page.inner_text('#tax-farm')} / {page.inner_text('#tax-total')}")
            page.check("#acq-adjusted"); page.wait_for_timeout(120)
            check("dom.heavy12", "조정대상지역 3주택·85㎡ 초과 → 12% · 농특세 1.0% 6,000,000원 · 지방교육세 2,400,000원 · 총 80,400,000원",
                  page.inner_text("#tax-rate") == "12% (중과)" and page.inner_text("#tax-farm") == "6,000,000원" and page.inner_text("#tax-total") == "80,400,000원" and "중과 12%" in page.inner_text("#tax-badge"),
                  f"{page.inner_text('#tax-rate')} / {page.inner_text('#tax-farm')} / {page.inner_text('#tax-total')}")

            # reset → birth reduction → first small/young
            page.click("#calc-reset"); page.wait_for_timeout(120)
            check("dom.reset", "초기화 → 6억·1주택·생애최초 일반 · 4,600,000원 복귀", page.inner_text("#tax-total") == "4,600,000원" and page.input_value("#acq-price") == "60000" and page.input_value("#acq-reduction") == "first")
            page.select_option("#acq-reduction", "birth"); page.wait_for_timeout(120)
            check("dom.birth", "출산·양육 감면(500만원) → 감면 −5,000,000원 · 취득세 1,000,000원 · 총 1,600,000원 · 라벨 출산·양육",
                  page.inner_text("#tax-reduction") == "−5,000,000원" and page.inner_text("#tax-acq-final") == "1,000,000원" and page.inner_text("#tax-total") == "1,600,000원" and page.inner_text("#tax-reduction-label") == "출산·양육",
                  f"{page.inner_text('#tax-reduction')} / {page.inner_text('#tax-total')}")
            page.uncheck("#acq-birth-ok"); page.wait_for_timeout(120)
            check("dom.birth_not_ok", "출산·양육 요건 미체크 → 감면 0원 · 총 6,600,000원 · 사유 표시", page.inner_text("#tax-reduction") == "−0원" and page.inner_text("#tax-total") == "6,600,000원" and "요건 미충족" in page.inner_text("#tax-sub"))
            page.check("#acq-birth-ok"); page.select_option("#acq-reduction", "first"); page.wait_for_timeout(100)
            page.select_option("#acq-first-type", "small"); page.wait_for_timeout(120)
            check("dom.first_small", "생애최초 소형 비아파트(300만원) → 감면 −3,000,000원 · 총 3,600,000원", page.inner_text("#tax-reduction") == "−3,000,000원" and page.inner_text("#tax-total") == "3,600,000원", f"{page.inner_text('#tax-reduction')} / {page.inner_text('#tax-total')}")
            page.select_option("#acq-first-type", "general"); page.check("#acq-first-young"); page.wait_for_timeout(120)
            check("dom.first_young", "2027 개편안 40세 미만(300만원) → 감면 −3,000,000원 · 총 3,600,000원 · 노트에 개편안 문구", page.inner_text("#tax-reduction") == "−3,000,000원" and page.inner_text("#tax-total") == "3,600,000원" and "개편안" in page.inner_text("#tax-note"), f"{page.inner_text('#tax-reduction')} / {page.inner_text('#tax-note')}")
            page.uncheck("#acq-first-young"); page.uncheck("#acq-first-ok"); page.wait_for_timeout(120)
            check("dom.first_not_ok", "무주택·거주 목적 미체크 → 감면 0원 · 총 6,600,000원", page.inner_text("#tax-reduction") == "−0원" and page.inner_text("#tax-total") == "6,600,000원")
            page.click("#calc-reset"); page.wait_for_timeout(100)

            # copy result & link
            page.click("#copy-result"); page.wait_for_timeout(200)
            clip = page.evaluate("() => navigator.clipboard.readText()")
            check("dom.copy_result", "결과 복사 → 첫등기 계산소·취득가액 6억원·취득세 6,000,000원·생애최초 감면·총 4,600,000원", all(t in clip for t in ["첫등기 계산소", "6억원", "6,000,000원", "생애최초", "4,600,000원"]), clip[:160].replace("\n", " | "))
            hide_toast(page)
            page.fill("#acq-price", "80000"); page.wait_for_timeout(100)
            page.click("#copy-link"); page.wait_for_timeout(200)
            link_clip = page.evaluate("() => navigator.clipboard.readText()")
            check("dom.copy_link", "링크 복사 → p=80000·red=first 포함", "p=80000" in link_clip and "red=first" in link_clip, link_clip[-140:])
            hide_toast(page)

            # query restore
            page.goto(base + "/?p=95000&o85=1&cnt=1&adj=0&t2=0&red=none&ft=general&fok=1&fy=0&bok=1", wait_until="load"); page.wait_for_timeout(250)
            ref = ref_acq({"price": 95000, "over85": True, "count": 1, "reduction": "none"})
            check("dom.query_restore", "쿼리 복원: 9.5억·85㎡ 초과·감면 없음 → 총액·농특세 독립 모델 일치", page.inner_text("#tax-total") == won(ref["total"]) and page.inner_text("#tax-farm") == won(ref["farmTax"]) and page.locator("#acq-over85").is_checked(), f"{page.inner_text('#tax-total')} vs {won(ref['total'])}")
            page.goto(base + "/?p=60000&o85=0&cnt=1&adj=0&t2=0&red=birth&ft=general&fok=1&fy=0&bok=1", wait_until="load"); page.wait_for_timeout(250)
            check("dom.query_birth", "쿼리 복원: 출산·양육 → 총 1,600,000원 · birth 서브필드 노출", page.inner_text("#tax-total") == "1,600,000원" and page.locator("#birth-fields").is_visible())
            page.goto(base, wait_until="load"); page.wait_for_timeout(250)

            # ---------------- slots default ----------------
            check("slots.paidkit_default", "기본: AI 부수익 진단기 배너 활성 · CTA = ai-income-finder · target _blank rel noopener",
                  page.locator("#paid-kit-card").is_visible() and page.get_attribute("#paid-kit-cta", "href") == AI_FINDER_URL and page.get_attribute("#paid-kit-cta", "target") == "_blank" and page.get_attribute("#paid-kit-cta", "rel") == "noopener",
                  page.get_attribute("#paid-kit-cta", "href"))
            cfg_src = open(os.path.join(ROOT, "config.js"), encoding="utf-8").read()
            cm_m = re.search(r"coupangMidBanner:\s*\{([\s\S]*?)\n  \}", cfg_src)
            cp_m = re.search(r"coupangBanner:\s*\{([\s\S]*?)\n  \}", cfg_src)
            cm_block = cm_m.group(1) if cm_m else ""
            cp_block = cp_m.group(1) if cp_m else ""
            check("config.coupang_mid_ready", "config.js coupangMidBanner: 라이브 활성 · 발급 단축 링크 · 줄자 팁 카피 · 공식 대가성 문구",
                  bool(cm_block) and "enabled: true" in cm_block and ("url: '" + LIVE_MID_URL + "'") in cm_block and ("disclosure: '" + OFFICIAL_DISCLOSURE + "'") in cm_block and "kicker:" in cm_block and "title:" in cm_block and "ctaLabel:" in cm_block and "줄자" in cm_block)
            check("config.coupang_bottom_ready", "config.js coupangBanner: 라이브 활성 · 발급 단축 링크 · 공식 대가성 문구",
                  bool(cp_block) and "enabled: true" in cp_block and ("url: '" + LIVE_BOTTOM_URL + "'") in cp_block and ("disclosure: '" + OFFICIAL_DISCLOSURE + "'") in cp_block)
            check("slots.live_active", "기본: 쿠팡 중간·하단 슬롯 활성 · 발급 단축 링크 2건 · rel noopener sponsored · 공식 문구",
                  page.get_attribute("#coupang-mid-slot", "data-slot-state") == "active" and page.locator("#coupang-mid-card").is_visible()
                  and page.get_attribute("#coupang-mid-card", "href") == LIVE_MID_URL and page.get_attribute("#coupang-mid-card", "rel") == "noopener sponsored"
                  and page.inner_text("#coupang-mid-disclosure").strip() == OFFICIAL_DISCLOSURE
                  and page.get_attribute("#coupang-banner-slot", "data-slot-state") == "active" and page.locator("#coupang-banner").is_visible()
                  and page.get_attribute("#coupang-cta", "href") == LIVE_BOTTOM_URL and page.get_attribute("#coupang-cta", "rel") == "noopener sponsored"
                  and page.inner_text("#coupang-disclosure").strip() == OFFICIAL_DISCLOSURE)

            # ---------------- layout desktop ----------------
            def layout_checks(pg, label, expected_w):
                ov = overflow_info(pg)
                metrics[label + "_landing"] = ov
                check(f"layout.{label}.landing", f"{label} 초기 화면 가로 스크롤 0 ({expected_w}px)", ov["docScrollWidth"] <= expected_w and ov["innerWidth"] == expected_w and not ov["offenders"], f"scrollWidth={ov['docScrollWidth']} / inner={ov['innerWidth']} / 넘침={len(ov['offenders'])}")
                pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = true)")
                pg.wait_for_timeout(100)
                ov2 = overflow_info(pg)
                check(f"layout.{label}.faq_open", f"{label} FAQ 모두 펼침 가로 스크롤 0", ov2["docScrollWidth"] <= expected_w and not ov2["offenders"], f"scrollWidth={ov2['docScrollWidth']} / 넘침={len(ov2['offenders'])}")
                pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = false)")

            page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(100)
            layout_checks(page, "desktop", 1280)
            page.screenshot(path=os.path.join(PREVIEWS, "landing.png"))
            page.locator("#result-card").screenshot(path=os.path.join(PREVIEWS, "result.png"))
            page.locator("#rates").scroll_into_view_if_needed(); page.wait_for_timeout(100)
            page.locator("#rates .table-card").screenshot(path=os.path.join(PREVIEWS, "rates.png"))
            page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(100)

            # ---------------- mobile ----------------
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            mtracker = ConsoleTracker(base)
            mp = mctx.new_page(); mtracker.attach(mp, "mobile")
            mp.goto(base, wait_until="load"); mp.wait_for_timeout(250)
            static_header(mp, True)
            layout_checks(mp, "mobile", 390)
            check("layout.mobile.best", "모바일 기본 결과 4,600,000원", mp.inner_text("#tax-total") == "4,600,000원")
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_landing.png"))
            mp.locator("#result-card").scroll_into_view_if_needed(); mp.wait_for_timeout(120)
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_result.png"))
            ov_after = overflow_info(mp)
            check("layout.mobile.result_overflow", "모바일 결과 영수증 후 가로 스크롤 0", ov_after["docScrollWidth"] <= 390 and not ov_after["offenders"], f"scrollWidth={ov_after['docScrollWidth']} / 넘침={len(ov_after['offenders'])}")
            btn_h = mp.locator("#calc-submit").bounding_box()["height"]
            check("layout.mobile.tap_target", "모바일 계산 버튼 높이 44px 이상", btn_h >= 44, f"{btn_h:.0f}px")

            # ---------------- slots mock-enabled (mid + bottom) ----------------
            cctx = browser.new_context(viewport={"width": 1280, "height": 900})
            ctracker = ConsoleTracker(base)
            cp = cctx.new_page(); ctracker.attach(cp, "slots")
            cp.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript", body=MOCK_CFG))
            cp.goto(base, wait_until="load"); cp.wait_for_timeout(300)
            static_header(cp, True)
            check("slots.mock_mid_visible_first_load", "중간 쿠팡 팁 카드: 첫 로드부터 상시 노출(계산·입력 전) · 활성 상태", cp.locator("#coupang-mid-card").is_visible() and cp.get_attribute("#coupang-mid-slot", "data-slot-state") == "active")
            check("slots.mock_mid_link", "중간 카드 전체가 단축 URL 링크 · target _blank · rel noopener sponsored", cp.get_attribute("#coupang-mid-card", "href") == MOCK_MID_URL and cp.get_attribute("#coupang-mid-card", "target") == "_blank" and cp.get_attribute("#coupang-mid-card", "rel") == "noopener sponsored")
            check("slots.mock_mid_copy", "중간 카드: kicker·title·desc·CTA·쿠팡 파트너스 표기", all(t in cp.inner_text("#coupang-mid-card") for t in ["💡 계약·잔금·입주 전에 같이 챙기는 것", "첫 집 입주", "입주 준비용품 살펴보기", "쿠팡 파트너스"]))
            mid_disc_size = cp.evaluate("() => getComputedStyle(document.querySelector('#coupang-mid-disclosure')).fontSize")
            check("slots.mock_mid_disclosure", "대가성 문구 공식 원문 그대로 + 11px 회색 캡션", cp.inner_text("#coupang-mid-disclosure").strip() == OFFICIAL_DISCLOSURE and mid_disc_size == "11px", f"{mid_disc_size}")
            form_box = cp.locator("#input-card").bounding_box()
            mid_box = cp.locator("#coupang-mid-card").bounding_box()
            rec_box = cp.locator("#result-card").bounding_box()
            kit_box = cp.locator("#paid-kit-card").bounding_box()
            bot_box = cp.locator("#coupang-banner").bounding_box()
            check("slots.mock_mid_position", "중간 카드가 입력 카드 바로 아래 · 결과 영수증 위 (겹침 없음)", mid_box and form_box and rec_box and mid_box["y"] >= form_box["y"] + form_box["height"] - 1 and mid_box["y"] + mid_box["height"] <= rec_box["y"] + 1, f"form bottom={form_box['y'] + form_box['height']:.0f} mid y={mid_box['y']:.0f} receipt y={rec_box['y']:.0f}")
            check("slots.mock_bottom_link", "하단 쿠팡 배너: 활성 · 단축 URL · rel noopener sponsored · 공식 대가성 문구", cp.locator("#coupang-banner").is_visible() and cp.get_attribute("#coupang-cta", "href") == MOCK_BOTTOM_URL and cp.get_attribute("#coupang-cta", "rel") == "noopener sponsored" and cp.inner_text("#coupang-disclosure").strip() == OFFICIAL_DISCLOSURE)
            check("slots.mock_stack", "결과 하단: AI 진단기 배너(위) → 쿠팡 배너(아래) 위아래 스택 · 겹침 없음", kit_box and bot_box and kit_box["y"] + kit_box["height"] <= bot_box["y"] + 1 and kit_box["y"] < bot_box["y"], f"kit y={kit_box['y']:.0f} h={kit_box['height']:.0f} / coupang y={bot_box['y']:.0f}")
            check("slots.mock_order", "순서: 입력 카드 → 중간 카드 → 결과 영수증 → 진단기 배너 → 하단 쿠팡 배너", mid_box["y"] < rec_box["y"] < kit_box["y"] < bot_box["y"])
            ov_cp = overflow_info(cp)
            check("slots.mock_overflow", "배너 3종 활성 상태 데스크톱 가로 스크롤 0", ov_cp["docScrollWidth"] <= 1280 and not ov_cp["offenders"], f"scrollWidth={ov_cp['docScrollWidth']} / 넘침={len(ov_cp['offenders'])}")
            cp.locator("#coupang-mid-slot").screenshot(path=os.path.join(PREVIEWS, "coupang_mid_card.png"))
            cp.evaluate("() => window.scrollTo(0, document.body.scrollHeight)"); cp.wait_for_timeout(150)
            cp.locator(".slot-stack").screenshot(path=os.path.join(PREVIEWS, "slots_stacked.png"))

            cmctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            cmtracker = ConsoleTracker(base)
            cmp_ = cmctx.new_page(); cmtracker.attach(cmp_, "slots_mobile")
            cmp_.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript", body=MOCK_CFG))
            cmp_.goto(base, wait_until="load"); cmp_.wait_for_timeout(250)
            static_header(cmp_, True)
            ov_cm = overflow_info(cmp_)
            check("slots.mock_mobile", "모바일: 중간 카드 첫 로드부터 노출 · 가로 스크롤 0", cmp_.locator("#coupang-mid-card").is_visible() and ov_cm["docScrollWidth"] <= 390 and not ov_cm["offenders"], f"scrollWidth={ov_cm['docScrollWidth']} / 넘침={len(ov_cm['offenders'])}")
            cmctx.close(); cctx.close()

            # ---------------- runtime ----------------
            all_console = tracker.console_errors + mtracker.console_errors + ctracker.console_errors + cmtracker.console_errors
            all_pageerr = tracker.page_errors + mtracker.page_errors + ctracker.page_errors + cmtracker.page_errors
            all_ext = tracker.external_requests + mtracker.external_requests + ctracker.external_requests + cmtracker.external_requests
            all_fail = tracker.failed_requests + mtracker.failed_requests + ctracker.failed_requests + cmtracker.failed_requests
            metrics.update({"console_errors": all_console, "page_errors": all_pageerr, "external_requests": all_ext, "failed_requests": all_fail})
            check("runtime.console", "콘솔 에러 0", len(all_console) == 0, str(all_console[:5]))
            check("runtime.pageerror", "페이지 예외 0", len(all_pageerr) == 0, str(all_pageerr[:5]))
            check("runtime.external", "외부 네트워크 요청 0", len(all_ext) == 0, str(all_ext[:5]))
            check("runtime.failed", "리소스 로드 실패 0", len(all_fail) == 0, str(all_fail[:5]))

            og_path = os.path.join(PREVIEWS, "og.png")
            make_og_image(browser, og_path)
            check("preview.og", "OG 이미지 previews/og.png 생성 (1200×630)", os.path.exists(og_path) and os.path.getsize(og_path) > 8000, f"{os.path.getsize(og_path)}b")

            mctx.close(); ctx.close(); browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    finished = datetime.now(KST)
    report = {"generated_at": finished.isoformat(), "today": TODAY, "deploy_url": DEPLOY_URL, "passed": passed, "failed": failed, "total": len(results), "metrics": metrics, "results": results}
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("\n" + "=" * 70)
    print(f"결과: {passed} / {len(results)} 통과 · 실패 {failed} · 소요 {(finished - started).total_seconds():.1f}s")
    if failed:
        print("실패 목록:")
        for r in results:
            if not r["ok"]:
                print(f" - {r['id']}: {r['name']} :: {r['detail']}")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
