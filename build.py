#!/usr/bin/env python3
"""Static site generator & QA checker for Tâm An Spa (Single Source of Truth).

Usage:
    python build.py          # Generate index.html, robots.txt, sitemap.xml
    python build.py --check  # Verify outputs match data/*.json, assets, WCAG, no prices/secrets
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
TEMPLATE_PATH = ROOT / "src" / "index.template.html"
OUT_INDEX = ROOT / "index.html"
OUT_ROBOTS = ROOT / "robots.txt"
OUT_SITEMAP = ROOT / "sitemap.xml"

FORBIDDEN_PRICE_PATTERNS = [
    r"\b99\s*[kK]\b",
    r"\b199\s*[kK]\b",
    r"\b249\s*[kK]\b",
    r"\b270\s*[kK]\b",
    r"\b299\s*[kK]\b",
    r"\b399\s*[kK]\b",
    r"\b450\s*[kK]\b",
    r"\b\d{1,3}(?:[.,]\d{3})+\s*(?:đ|₫|VND|VNĐ)\b",
]

SECRET_PATTERNS = [
    r"AIza[0-9A-Za-z\-_]{20,}",
    r"sk-[0-9A-Za-z]{20,}",
    r"ghp_[0-9A-Za-z]{20,}",
    r"AKIA[0-9A-Z]{16}",
    r"(?i)ftp_password\s*=\s*['\"][^'\"]+['\"]",
]

ICONS: dict[str, str] = {
    "phone": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>',
    "calendar": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
    "arrow-right": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
    "chevron-down": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>',
    "pin": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>',
    "lotus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20c-4 0-8-2.5-9-7 3 0 5.5 1.5 7 3.5C9.5 12 10.5 7.5 12 4c1.5 3.5 2.5 8 2 12.5 1.5-2 4-3.5 7-3.5-1 4.5-5 7-9 7z"/></svg>',
    "sparkle": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2L12 3z"/></svg>',
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l8 3v6c0 5-3.5 8.5-8 9-4.5-.5-8-4-8-9V6l8-3z"/><polyline points="9 12 11 14 15 10"/></svg>',
    "waves": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 8c2.5-2 5.5-2 8 0s5.5 2 8 0"/><path d="M3 13c2.5-2 5.5-2 8 0s5.5 2 8 0"/><path d="M3 18c2.5-2 5.5-2 8 0s5.5 2 8 0"/></svg>',
    "droplet": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/></svg>',
    "feather": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.24 12.24a6 6 0 0 0-8.49-8.49L5 10.5V19h8.5z"/><line x1="16" y1="8" x2="2" y2="22"/><line x1="17.5" y1="15" x2="9" y2="15"/></svg>',
    "chat": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>',
}


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def load_json(name: str) -> dict[str, Any]:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = rel_luminance(c1), rel_luminance(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def render_seo_meta(site: dict[str, Any]) -> str:
    seo = site["seo"]
    base = seo["canonical_url"].rstrip("/")
    og_url = f"{base}/{site['assets']['og_image']}"
    og_alt = seo.get("og_image_alt", seo["title"])
    return "\n  ".join([
        f'<title>{esc(seo["title"])}</title>',
        f'<meta name="title" content="{esc(seo["title"])}">',
        f'<meta name="description" content="{esc(seo["description"])}">',
        f'<meta name="image" content="{esc(og_url)}">',
        f'<link rel="canonical" href="{esc(seo["canonical_url"])}">',
        f'<meta itemprop="name" content="{esc(seo["title"])}">',
        f'<meta itemprop="description" content="{esc(seo["description"])}">',
        f'<meta itemprop="image" content="{esc(og_url)}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{esc(seo["site_name"])}">',
        f'<meta property="og:locale" content="{esc(seo["locale"])}">',
        f'<meta property="og:url" content="{esc(seo["canonical_url"])}">',
        f'<meta property="og:title" content="{esc(seo["title"])}">',
        f'<meta property="og:description" content="{esc(seo["description"])}">',
        f'<meta property="og:image" content="{esc(og_url)}">',
        f'<meta property="og:image:url" content="{esc(og_url)}">',
        f'<meta property="og:image:secure_url" content="{esc(og_url)}">',
        '<meta property="og:image:type" content="image/jpeg">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{esc(og_alt)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{esc(seo["title"])}">',
        f'<meta name="twitter:description" content="{esc(seo["description"])}">',
        f'<meta name="twitter:image" content="{esc(og_url)}">',
        f'<link rel="image_src" href="{esc(og_url)}">',
    ])


def render_jsonld(site: dict[str, Any], faq: dict[str, Any]) -> str:
    seo = site["seo"]
    contact = site["contact"]
    base = seo["canonical_url"].rstrip("/")
    graph = [
        {
            "@type": "HealthAndBeautyBusiness",
            "@id": f"{base}/#organization",
            "name": site["brand"]["name"],
            "slogan": site["brand"]["slogan"],
            "description": seo["description"],
            "url": seo["canonical_url"],
            "image": f"{base}/{site['assets']['og_image']}",
            "telephone": contact["hotlines"][0]["tel"],
            "openingHours": "Mo-Su 08:30-20:30",
            "department": [
                {
                    "@type": "HealthAndBeautyBusiness",
                    "name": f"{site['brand']['name']} — {b['code']}",
                    "telephone": b["phone_tel"],
                    "address": {
                        "@type": "PostalAddress",
                        "streetAddress": b["short_address"],
                        "addressLocality": "Quận Bình Tân",
                        "addressRegion": "TP.HCM",
                        "addressCountry": "VN",
                    },
                }
                for b in contact["branches"]
            ],
        },
        {
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": item["question"],
                    "acceptedAnswer": {"@type": "Answer", "text": item["answer"]},
                }
                for item in faq["items"]
            ],
        },
    ]
    payload = {"@context": "https://schema.org", "@graph": graph}
    return f'<script type="application/ld+json">\n{json.dumps(payload, ensure_ascii=False, indent=2)}\n  </script>'


def render_header_brand(site: dict[str, Any]) -> str:
    b = site["brand"]
    return (
        f'<a class="brand-link" href="#top" aria-label="{esc(b["name"])} — Về đầu trang">'
        f'<img class="brand-logo" src="{esc(site["assets"]["logo_full"])}" width="52" height="47" alt="Logo {esc(b["name"])}">'
        f'<span class="brand-text">'
        f'<span class="brand-name">{esc(b["name_upper"])}</span>'
        f'<span class="brand-slogan">{esc(b["slogan"])}</span>'
        f'</span></a>'
    )


def render_nav(site: dict[str, Any]) -> str:
    return "\n        ".join(
        f'<a href="{esc(item["href"])}">{esc(item["label"])}</a>' for item in site["navigation"]
    )


def render_header_actions(site: dict[str, Any]) -> str:
    hl = site["contact"]["hotlines"][0]
    return (
        f'<a class="hotline-pill" href="tel:{esc(hl["tel"])}">{ICONS["phone"]}<span>{esc(hl["display"])}</span></a>'
        f'<a class="btn btn--primary btn--sm" href="#dat-lich">{ICONS["calendar"]}<span>Đặt lịch ngay</span></a>'
    )


def render_mobile_foot(site: dict[str, Any]) -> str:
    hl = site["contact"]["hotlines"][0]
    return (
        f'<a class="btn btn--primary" href="#dat-lich">{ICONS["calendar"]}<span>Đặt lịch trải nghiệm</span></a>'
        f'<a class="btn btn--secondary" href="tel:{esc(hl["tel"])}">{ICONS["phone"]}<span>Gọi {esc(hl["display"])}</span></a>'
    )


def render_hero(site: dict[str, Any]) -> str:
    h = site["hero"]
    branches = site["contact"]["branches"]
    chips = "\n            ".join(
        f'<button type="button" class="branch-chip" data-select-branch="{esc(b["id"])}">'
        f'<strong>{esc(b["code"])}</strong><span>{esc(b["short_address"])}</span></button>'
        for b in branches
    )
    return f'''<div class="hero-copy">
          <p class="eyebrow">{esc(h["eyebrow"])}</p>
          <h1 class="hero-title" id="hero-title">
            {esc(h["headline_main"])}
            <em>{esc(h["headline_accent"])}</em>
          </h1>
          <p class="hero-lead">{esc(h["lead"])}</p>
          <div class="hero-actions">
            <a class="btn btn--primary" href="{esc(h["primary_cta_href"])}">{ICONS["calendar"]}<span>{esc(h["primary_cta"])}</span></a>
            <a class="btn btn--secondary" href="{esc(h["secondary_cta_href"])}"><span>{esc(h["secondary_cta"])}</span>{ICONS["arrow-right"]}</a>
          </div>
          <div class="hero-branches" aria-label="Chọn nhanh chi nhánh">
            {chips}
          </div>
        </div>
        <div class="hero-media">
          <div class="hero-frame">
            <img src="{esc(h["image"])}" width="{h["image_width"]}" height="{h["image_height"]}" alt="{esc(h["image_alt"])}" fetchpriority="high">
          </div>
          <div class="hero-caption-card">
            <div>
              <p class="hero-caption-title">{esc(site["brand"]["name"])} — {esc(site["brand"]["slogan"])}</p>
              <p class="hero-caption-sub">Mở cửa: {esc(site["contact"]["hours"])}</p>
            </div>
            <span class="hero-caption-badge">2 Chi nhánh</span>
          </div>
        </div>'''


def render_commitments(site: dict[str, Any]) -> str:
    cards = "\n          ".join(
        f'''<div class="commitment-item">
            <div class="commitment-head">
              <span class="commitment-icon">{ICONS[c["icon"]]}</span>
              <h2 class="commitment-title">{esc(c["title"])}</h2>
            </div>
            <p class="commitment-desc">{esc(c["description"])}</p>
          </div>'''
        for c in site["commitments"]
    )
    return f'<div class="commitments-grid">\n          {cards}\n        </div>'


def render_pain_solutions(site: dict[str, Any]) -> str:
    ps = site["pain_solutions"]
    cards = "\n          ".join(
        f'''<article class="pain-card">
            <div>
              <div class="pain-card__head">
                <span class="pain-card__icon">{ICONS[item["icon"]]}</span>
                <div>
                  <p class="pain-card__label">{esc(item["pain_label"])}</p>
                  <h3 class="pain-card__title">{esc(item["pain_title"])}</h3>
                </div>
              </div>
              <p class="pain-card__desc">{esc(item["pain_desc"])}</p>
            </div>
            <div class="pain-card__solution">
              <p class="pain-card__sol-label">{esc(item["solution_label"])}</p>
              <p class="pain-card__sol-text">{esc(item["solution_text"])}</p>
              <button type="button" class="inline-link" data-open-service="{esc(item["target_service"])}">
                <span>Xem liệu trình gợi ý</span>{ICONS["arrow-right"]}
              </button>
            </div>
          </article>'''
        for item in ps["items"]
    )
    return f'''<div class="section-header section-header--center">
          <p class="eyebrow">{esc(ps["eyebrow"])}</p>
          <h2 class="section-heading" id="pain-title">{esc(ps["title"])} <em>{esc(ps["title_accent"])}</em></h2>
        </div>
        <div class="pain-grid">
          {cards}
        </div>'''


def render_services(services: dict[str, Any]) -> str:
    sec = services["section"]
    cats = services["categories"]
    tabs_html = []
    panels_html = []
    for idx, cat in enumerate(cats):
        active = idx == 0
        count = len(cat["items"])
        tabs_html.append(
            f'<button type="button" role="tab" class="service-tab" '
            f'id="tab-{esc(cat["id"])}" aria-controls="panel-{esc(cat["id"])}" '
            f'aria-selected="{"true" if active else "false"}" tabindex="{"0" if active else "-1"}" '
            f'data-service-tab="{esc(cat["id"])}">'
            f'<span class="service-tab__label">{esc(cat["tab_label"])}</span>'
            f'<span class="service-tab__count" aria-label="{count} dịch vụ">{count}</span>'
            f'</button>'
        )
        cards = []
        for item in cat["items"]:
            benefits = "".join(f"<li>{esc(bf)}</li>" for bf in item["benefits"])
            cards.append(
                f'''<article class="service-card">
              <span class="service-card__badge">{esc(item["badge"])}</span>
              <h4 class="service-card__title">{esc(item["name"])}</h4>
              <p class="service-card__summary">{esc(item["summary"])}</p>
              <ul class="benefit-list">{benefits}</ul>
              <div class="service-card__foot">
                <button type="button" class="service-card__cta" data-select-service="{esc(item["name"])}">
                  <span>Tư vấn & đặt lịch</span>{ICONS["arrow-right"]}
                </button>
              </div>
            </article>'''
            )
        hidden_attr = "" if active else " hidden"
        active_cls = " is-active" if active else ""
        loading = "eager" if active else "lazy"
        panels_html.append(
            f'''<div role="tabpanel" id="panel-{esc(cat["id"])}" aria-labelledby="tab-{esc(cat["id"])}" class="service-panel{active_cls}" data-service-panel="{esc(cat["id"])}"{hidden_attr}>
          <div class="service-overview">
            <div class="service-overview__img">
              <img src="{esc(cat["image"])}" width="{cat["image_width"]}" height="{cat["image_height"]}" alt="{esc(cat["image_alt"])}" loading="{loading}">
            </div>
            <div>
              <h3 class="service-overview__title">{esc(cat["title"])} <em>{esc(cat["accent_italic"])}</em></h3>
              <p class="service-overview__desc">{esc(cat["description"])}</p>
              <a class="btn btn--primary btn--sm" href="#dat-lich" data-select-service="{esc(cat["tab_label"])}">
                {ICONS["calendar"]}<span>Đặt lịch tư vấn nhóm này</span>
              </a>
            </div>
          </div>
          <div class="service-items-grid">
            {"".join(cards)}
          </div>
        </div>'''
        )

    return f'''<div class="section-header section-header--center">
          <p class="eyebrow">{esc(sec["eyebrow"])}</p>
          <h2 class="section-heading" id="services-title">{esc(sec["title"])} <em>{esc(sec["title_accent"])}</em></h2>
          <p class="section-lead">{esc(sec["lead"])}</p>
        </div>
        <div class="services-tablist" role="tablist" aria-label="Nhóm dịch vụ Tâm An Spa">
          {"".join(tabs_html)}
        </div>
        {"".join(panels_html)}
        <div class="pricing-note">
          <p><strong>Tư vấn chi phí minh bạch:</strong> Tâm An Spa đang cập nhật bảng giá niêm yết trên website. Để nhận báo giá chính xác kèm ưu đãi hiện hành cho đúng dịch vụ bạn quan tâm, hãy để lại thông tin hoặc nhắn Zalo trực tiếp.</p>
          <a class="btn btn--turquoise btn--sm" href="#dat-lich"><span>Nhận tư vấn ngay</span>{ICONS["arrow-right"]}</a>
        </div>'''


def render_process(process: dict[str, Any]) -> str:
    sec = process["section"]
    steps = process["steps"]

    # Editorial SVG diagram (4px grid, 1.5px stroke, 0 shadow, Denim/Orange/Turquoise/Pure)
    node_xs = [14, 254, 494, 734]
    node_w = 212
    svg_nodes = []
    svg_arrows = []
    for i, st in enumerate(steps):
        x = node_xs[i]
        accent = "#FD8916" if i == 1 else ("#17616E" if i == 2 else "#173B61")
        fill_tint = "#FFF6E8" if i % 2 == 0 else "#FFFDF9"
        svg_nodes.append(
            f'<g>'
            f'<rect x="{x}" y="28" width="{node_w}" height="148" rx="16" fill="{fill_tint}" stroke="{accent}" stroke-width="1.5"/>'
            f'<circle cx="{x + 32}" cy="60" r="16" fill="{accent}"/>'
            f'<text x="{x + 32}" y="65" text-anchor="middle" font-family="Lora, Georgia, serif" font-size="13" font-weight="600" fill="#FFFDF9">{esc(st["number"])}</text>'
            f'<text x="{x + 58}" y="65" font-family="Be Vietnam Pro, sans-serif" font-size="11.5" font-weight="600" fill="#17616E">{esc(st["short_label"].upper())}</text>'
            f'<line x1="{x + 16}" y1="92" x2="{x + node_w - 16}" y2="92" stroke="#7697A0" stroke-opacity="0.35" stroke-width="1"/>'
            f'<text x="{x + 16}" y="122" font-family="Lora, Georgia, serif" font-size="13.5" font-weight="600" fill="#173B61">{esc(st["title"])}</text>'
            f'<text x="{x + 16}" y="148" font-family="Be Vietnam Pro, sans-serif" font-size="11.5" fill="#425B6B">Bước {esc(st["number"])} trong quy trình chuẩn</text>'
            f'</g>'
        )
        if i < len(steps) - 1:
            ax1 = x + node_w + 4
            ax2 = node_xs[i + 1] - 4
            svg_arrows.append(
                f'<g>'
                f'<line x1="{ax1}" y1="102" x2="{ax2 - 4}" y2="102" stroke="#FD8916" stroke-width="1.5"/>'
                f'<polyline points="{ax2 - 9},97 {ax2 - 2},102 {ax2 - 9},107" fill="none" stroke="#FD8916" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
                f'</g>'
            )

    diagram_svg = (
        '<div class="process-diagram-wrap" aria-hidden="true">'
        '<svg viewBox="0 0 960 204" role="img" aria-label="Sơ đồ 4 bước trải nghiệm tại Tâm An Spa">'
        f'{"".join(svg_arrows)}{"".join(svg_nodes)}'
        '</svg></div>'
    )

    cards = "\n          ".join(
        f'''<article class="process-step-card">
            <div class="process-step-head">
              <span class="process-step-num">{esc(st["number"])}</span>
              <h3 class="process-step-title">{esc(st["title"])}</h3>
            </div>
            <p class="process-step-desc">{esc(st["description"])}</p>
          </article>'''
        for st in steps
    )

    return f'''<div class="section-header section-header--center">
          <p class="eyebrow">{esc(sec["eyebrow"])}</p>
          <h2 class="section-heading" id="process-title">{esc(sec["title"])} <em>{esc(sec["title_accent"])}</em></h2>
          <p class="section-lead">{esc(sec["lead"])}</p>
        </div>
        {diagram_svg}
        <div class="process-steps-grid">
          {cards}
        </div>'''


def render_branches(site: dict[str, Any]) -> str:
    hours = site["contact"]["hours"]
    cards = "\n          ".join(
        f'''<article class="branch-card">
            <div class="branch-head">
              <span class="branch-code">{esc(b["code"])}</span>
              <h3 class="branch-name">{esc(b["name"])}</h3>
            </div>
            <ul class="branch-meta">
              <li>{ICONS["pin"]}<span>{esc(b["address"])}</span></li>
              <li>{ICONS["phone"]}<span>Hotline: <a href="tel:{esc(b["phone_tel"])}">{esc(b["phone_display"])}</a></span></li>
              <li>{ICONS["clock"]}<span>{esc(hours)}</span></li>
            </ul>
            <div class="branch-actions">
              <button type="button" class="btn btn--primary btn--sm" data-select-branch="{esc(b["id"])}">
                {ICONS["calendar"]}<span>Đặt lịch tại {esc(b["code"])}</span>
              </button>
              <a class="btn btn--secondary btn--sm" href="{esc(b["map_url"])}" target="_blank" rel="noopener noreferrer">
                {ICONS["pin"]}<span>Xem chỉ đường</span>
              </a>
            </div>
          </article>'''
        for b in site["contact"]["branches"]
    )
    return f'''<div class="section-header section-header--center">
          <p class="eyebrow">Hệ thống cơ sở</p>
          <h2 class="section-heading" id="branches-title">Hai không gian thư giãn <em>tại P. An Lạc, Bình Tân</em></h2>
          <p class="section-lead">Chọn chi nhánh gần bạn nhất để thuận tiện di chuyển và được phục vụ chu đáo đúng giờ hẹn.</p>
        </div>
        <div class="branches-grid">
          {cards}
        </div>'''


def render_faq(faq: dict[str, Any]) -> str:
    sec = faq["section"]
    items = []
    for idx, item in enumerate(faq["items"]):
        is_open = idx == 0
        items.append(
            f'''<div class="faq-item{" is-open" if is_open else ""}">
            <button type="button" class="faq-trigger" aria-expanded="{"true" if is_open else "false"}" aria-controls="ans-{esc(item["id"])}">
              <span>{esc(item["question"])}</span>
              {ICONS["chevron-down"]}
            </button>
            <div class="faq-answer" id="ans-{esc(item["id"])}">
              <div class="faq-answer__inner">
                <p>{esc(item["answer"])}</p>
              </div>
            </div>
          </div>'''
        )
    return f'''<div class="section-header section-header--center">
          <p class="eyebrow">{esc(sec["eyebrow"])}</p>
          <h2 class="section-heading" id="faq-title">{esc(sec["title"])} <em>{esc(sec["title_accent"])}</em></h2>
          <p class="section-lead">{esc(sec["lead"])}</p>
        </div>
        <div class="faq-list">
          {"".join(items)}
        </div>'''


def render_booking(site: dict[str, Any], services: dict[str, Any]) -> str:
    bk = site["booking"]
    contact = site["contact"]
    trust_html = "".join(f"<li>{esc(t)}</li>" for t in bk["trust_notes"])
    branch_opts = "".join(
        f'<option value="{esc(b["id"])}">{esc(b["code"])}: {esc(b["short_address"])}</option>'
        for b in contact["branches"]
    )
    service_optgroups = []
    for cat in services["categories"]:
        opts = [f'<option value="{esc(cat["tab_label"])}">Tư vấn nhóm {esc(cat["tab_label"])}</option>']
        for item in cat["items"]:
            opts.append(f'<option value="{esc(item["name"])}">{esc(item["name"])}</option>')
        service_optgroups.append(f'<optgroup label="{esc(cat["tab_label"])}">{"".join(opts)}</optgroup>')

    hl1 = contact["hotlines"][0]
    return f'''<div>
          <p class="eyebrow">{esc(bk["eyebrow"])}</p>
          <h2 class="section-heading" id="booking-title">{esc(bk["title"])} <em>{esc(bk["title_accent"])}</em></h2>
          <p class="section-lead">{esc(bk["lead"])}</p>
          <ul class="booking-trust">{trust_html}</ul>
          <div class="booking-direct">
            <a class="btn btn--denim btn--sm" href="tel:{esc(hl1["tel"])}">{ICONS["phone"]}<span>Gọi {esc(hl1["display"])}</span></a>
            <a class="btn btn--turquoise btn--sm" href="{esc(contact["zalo_url"])}" target="_blank" rel="noopener noreferrer">{ICONS["chat"]}<span>Nhắn Zalo tư vấn</span></a>
          </div>
        </div>
        <div class="booking-card">
          <form id="booking-form" novalidate>
            <div class="form-grid form-grid--2">
              <div class="form-field">
                <label for="booking-name">Họ và tên <span aria-hidden="true">*</span></label>
                <input id="booking-name" class="form-control" type="text" name="name" placeholder="Ví dụ: Nguyễn Minh Anh" autocomplete="name" required>
              </div>
              <div class="form-field">
                <label for="booking-phone">Số điện thoại / Zalo <span aria-hidden="true">*</span></label>
                <input id="booking-phone" class="form-control" type="tel" name="phone" placeholder="Ví dụ: 09xx xxx xxx" autocomplete="tel" inputmode="tel" required>
              </div>
            </div>
            <div class="form-grid form-grid--2" style="margin-top:1.15rem;">
              <div class="form-field">
                <label for="booking-branch">Chọn chi nhánh</label>
                <select id="booking-branch" class="form-control" name="branch">
                  {branch_opts}
                </select>
              </div>
              <div class="form-field">
                <label for="booking-service">Dịch vụ quan tâm</label>
                <select id="booking-service" class="form-control" name="service">
                  {"".join(service_optgroups)}
                </select>
              </div>
            </div>
            <div class="form-field" style="margin-top:1.15rem;">
              <label for="booking-note">Khung giờ mong muốn / ghi chú (không bắt buộc)</label>
              <textarea id="booking-note" class="form-control" name="note" placeholder="Ví dụ: Chiều thứ Bảy khoảng 15:00, cần tư vấn da nhạy cảm..."></textarea>
            </div>
            <p id="booking-error" class="form-error" role="alert" aria-live="polite" style="margin-top:0.75rem;"></p>
            <button type="submit" class="btn btn--primary" style="width:100%;margin-top:0.5rem;">
              {ICONS["calendar"]}<span>Xác nhận thông tin đặt lịch</span>
            </button>
            <p class="form-hint">Thông tin của bạn chỉ dùng để liên hệ xác nhận lịch hẹn tại Tâm An Spa.</p>
          </form>
          <div id="booking-success" class="booking-success" tabindex="-1" aria-live="polite">
            <h3>Đã ghi nhận yêu cầu đặt lịch</h3>
            <p>Vui lòng nhấn nút bên dưới để sao chép nhanh hoặc gửi trực tiếp qua Zalo / gọi Hotline để giữ khung giờ ưu tiên ngay.</p>
            <div id="booking-summary" class="booking-summary"></div>
            <div class="booking-success__actions">
              <a id="booking-zalo-btn" class="btn btn--turquoise btn--sm" data-zalo-base="{esc(contact["zalo_url"])}" href="{esc(contact["zalo_url"])}" target="_blank" rel="noopener noreferrer">{ICONS["chat"]}<span>Mở Zalo gửi lịch</span></a>
              <button type="button" id="booking-copy-btn" class="btn btn--secondary btn--sm">Sao chép nội dung đặt lịch</button>
              <button type="button" id="booking-reset-btn" class="btn btn--secondary btn--sm">Chỉnh sửa lại</button>
            </div>
          </div>
        </div>'''


def render_footer(site: dict[str, Any]) -> str:
    contact = site["contact"]
    brand = site["brand"]
    branches_li = "".join(
        f'<li><strong>{esc(b["code"])}:</strong> <a href="{esc(b["map_url"])}" target="_blank" rel="noopener noreferrer">{esc(b["address"])}</a></li>'
        for b in contact["branches"]
    )
    hotlines_li = "".join(
        f'<li>Hotline: <a href="tel:{esc(h["tel"])}">{esc(h["display"])}</a></li>'
        for h in contact["hotlines"]
    )
    nav_li = "".join(
        f'<li><a href="{esc(n["href"])}">{esc(n["label"])}</a></li>' for n in site["navigation"]
    )
    return f'''<div class="footer-grid">
        <div>
          <img class="footer-logo" src="{esc(site["assets"]["logo_orange"])}" width="112" height="102" alt="Logo {esc(brand["name"])}" loading="lazy">
          <p class="footer-desc">{esc(brand["short_description"])}</p>
        </div>
        <div>
          <h3 class="footer-title">Chi nhánh & Liên hệ</h3>
          <ul class="footer-list">
            {branches_li}
            {hotlines_li}
            <li>Giờ mở cửa: {esc(contact["hours"])}</li>
          </ul>
        </div>
        <div>
          <h3 class="footer-title">Khám phá</h3>
          <ul class="footer-list">
            {nav_li}
            <li><a href="#dat-lich">Đặt lịch trải nghiệm</a></li>
            <li><a href="{esc(contact["zalo_url"])}" target="_blank" rel="noopener noreferrer">Tư vấn qua Zalo</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>&copy; 2026 {esc(brand["name"])} — {esc(brand["slogan"])}. Bảo lưu mọi quyền.</span>
        <span>P. An Lạc, Q. Bình Tân, TP.HCM</span>
      </div>'''


def render_mobile_action_bar(site: dict[str, Any]) -> str:
    hl = site["contact"]["hotlines"][0]
    return (
        f'<a class="mab-btn" href="tel:{esc(hl["tel"])}">{ICONS["phone"]}<span>Gọi ngay</span></a>'
        f'<a class="mab-btn" href="{esc(site["contact"]["zalo_url"])}" target="_blank" rel="noopener noreferrer">{ICONS["chat"]}<span>Zalo</span></a>'
        f'<a class="mab-btn mab-btn--primary" href="#dat-lich">{ICONS["calendar"]}<span>Đặt lịch</span></a>'
    )


def build_outputs() -> dict[Path, str]:
    site = load_json("site.json")
    services = load_json("services.json")
    process = load_json("process.json")
    faq = load_json("faq.json")

    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    ver = site["assets"]["version"]
    replacements = {
        "{{FAVICON}}": esc(site["assets"]["favicon"]),
        "{{APPLE_TOUCH_ICON}}": esc(site["assets"]["apple_touch_icon"]),
        "{{CSS_TOKENS}}": esc(f'{site["assets"]["css_tokens"]}?v={ver}'),
        "{{CSS_MAIN}}": esc(f'{site["assets"]["css_main"]}?v={ver}'),
        "{{JS_MAIN}}": esc(f'{site["assets"]["js_main"]}?v={ver}'),
        "{{SEO_META}}": render_seo_meta(site),
        "{{JSON_LD}}": render_jsonld(site, faq),
        "{{HEADER_BRAND}}": render_header_brand(site),
        "{{HEADER_NAV}}": render_nav(site),
        "{{HEADER_ACTIONS}}": render_header_actions(site),
        "{{MOBILE_NAV}}": render_nav(site),
        "{{MOBILE_FOOT}}": render_mobile_foot(site),
        "{{HERO_SECTION}}": render_hero(site),
        "{{COMMITMENTS_SECTION}}": render_commitments(site),
        "{{PAIN_SOLUTIONS_SECTION}}": render_pain_solutions(site),
        "{{SERVICES_SECTION}}": render_services(services),
        "{{PROCESS_SECTION}}": render_process(process),
        "{{BRANCHES_SECTION}}": render_branches(site),
        "{{FAQ_SECTION}}": render_faq(faq),
        "{{BOOKING_SECTION}}": render_booking(site, services),
        "{{FOOTER_CONTENT}}": render_footer(site),
        "{{MOBILE_ACTION_BAR}}": render_mobile_action_bar(site),
    }
    html_out = tpl
    for marker, val in replacements.items():
        html_out = html_out.replace(marker, val)

    canonical = site["seo"]["canonical_url"]
    robots_out = f"User-agent: *\nAllow: /\nSitemap: {canonical.rstrip('/')}/sitemap.xml\n"
    sitemap_out = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{esc(canonical)}</loc>\n"
        "    <changefreq>weekly</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )
    return {
        OUT_INDEX: html_out,
        OUT_ROBOTS: robots_out,
        OUT_SITEMAP: sitemap_out,
    }


def run_checks(outputs: dict[Path, str]) -> list[str]:
    errors: list[str] = []

    # 1. Byte-for-byte generated output check
    for path, expected in outputs.items():
        if not path.exists():
            errors.append(f"MISSING generated file: {path.name}")
            continue
        actual = path.read_text(encoding="utf-8")
        if actual != expected:
            errors.append(f"OUT OF SYNC (hand-edited or stale): {path.name} — run 'python build.py'")

    # 2. Data integrity & asset existence
    site = load_json("site.json")
    services = load_json("services.json")
    process = load_json("process.json")
    faq = load_json("faq.json")

    if (DATA_DIR / "pricing.json").exists():
        errors.append("UNEXPECTED data/pricing.json exists (pricing disabled for this phase).")

    asset_refs = [
        site["assets"]["css_tokens"],
        site["assets"]["css_main"],
        site["assets"]["js_main"],
        site["assets"]["logo_full"],
        site["assets"]["logo_orange"],
        site["assets"]["logo_white"],
        site["assets"]["logo_bg_denim"],
        site["assets"]["favicon"],
        site["assets"]["apple_touch_icon"],
        site["assets"]["og_image"],
        site["hero"]["image"],
    ]
    seen_ids: set[str] = set()
    for cat in services["categories"]:
        asset_refs.append(cat["image"])
        if cat["id"] in seen_ids:
            errors.append(f"DUPLICATE service category id: {cat['id']}")
        seen_ids.add(cat["id"])
        for item in cat["items"]:
            if item["id"] in seen_ids:
                errors.append(f"DUPLICATE service item id: {item['id']}")
            seen_ids.add(item["id"])
    for st in process["steps"]:
        if st["id"] in seen_ids:
            errors.append(f"DUPLICATE process step id: {st['id']}")
        seen_ids.add(st["id"])
    for fq in faq["items"]:
        if fq["id"] in seen_ids:
            errors.append(f"DUPLICATE faq id: {fq['id']}")
        seen_ids.add(fq["id"])

    for ref in asset_refs:
        if not (ROOT / ref).exists():
            errors.append(f"MISSING asset referenced in data: {ref}")

    # 2b. OG social preview image spec check (1200x630 sRGB JPEG <= 500 KiB)
    og_path = ROOT / site["assets"]["og_image"]
    if og_path.exists():
        og_bytes = og_path.stat().st_size
        if og_bytes > 512000:
            errors.append(f"OG IMAGE TOO LARGE: {og_bytes} bytes > 512000 bytes ({site['assets']['og_image']})")
        try:
            from PIL import Image
            with Image.open(og_path) as og_im:
                if og_im.format != "JPEG":
                    errors.append(f"OG IMAGE FORMAT must be JPEG, got {og_im.format}")
                if og_im.mode != "RGB":
                    errors.append(f"OG IMAGE MODE must be RGB (sRGB), got {og_im.mode}")
                if og_im.size != (1200, 630):
                    errors.append(f"OG IMAGE SIZE must be (1200, 630), got {og_im.size}")
        except Exception as exc:
            errors.append(f"OG IMAGE DECODE FAILED: {exc}")

    # 3. Unresolved placeholders check
    if "{{" in outputs[OUT_INDEX] or "}}" in outputs[OUT_INDEX]:
        errors.append("UNRESOLVED template placeholder found in index.html")

    # 4. Forbidden price strings scan
    scan_files = [OUT_INDEX, *sorted(DATA_DIR.glob("*.json"))]
    for sf in scan_files:
        text = sf.read_text(encoding="utf-8")
        for pat in FORBIDDEN_PRICE_PATTERNS:
            for m in re.finditer(pat, text):
                errors.append(f"FORBIDDEN price text '{m.group(0)}' found in {sf.relative_to(ROOT)}")

    # 5. WCAG AA contrast check on core brand token pairs
    wcag_pairs = [
        ("Denim on WarmWhite", "#173B61", "#FFFDF9", 4.5),
        ("Denim on Pure", "#173B61", "#FFEBD0", 4.5),
        ("Denim on Orange CTA", "#173B61", "#FD8916", 4.5),
        ("Secondary on WarmWhite", "#425B6B", "#FFFDF9", 4.5),
        ("DeepTurquoise on WarmWhite", "#17616E", "#FFFDF9", 4.5),
        ("OrangeText on WarmWhite", "#A84F00", "#FFFDF9", 4.5),
        ("OnDark on Denim Footer", "#FFFDF9", "#173B61", 4.5),
        ("Orange Logo on Denim Footer", "#FD8916", "#173B61", 4.5),
        ("OnDark on DeepTurquoise", "#FFFDF9", "#17616E", 4.5),
    ]
    for label, fg, bg, minimum in wcag_pairs:
        ratio = contrast_ratio(fg, bg)
        if ratio < minimum:
            errors.append(f"WCAG FAIL {label}: {ratio:.2f}:1 < {minimum}:1")

    # 6. Basic secret-leak scan
    web_scan = [
        OUT_INDEX,
        ROOT / site["assets"]["js_main"],
        ROOT / site["assets"]["css_main"],
        ROOT / site["assets"]["css_tokens"],
        *sorted(DATA_DIR.glob("*.json")),
    ]
    for wf in web_scan:
        if not wf.exists():
            continue
        text = wf.read_text(encoding="utf-8")
        for pat in SECRET_PATTERNS:
            if re.search(pat, text):
                errors.append(f"POTENTIAL SECRET pattern matched in {wf.relative_to(ROOT)}")

    return errors


def main() -> int:
    outputs = build_outputs()
    if "--check" in sys.argv:
        errors = run_checks(outputs)
        if errors:
            print("CHECK FAILED:")
            for err in errors:
                print(f"  - {err}")
            return 1
        print("OK (generated files synced, assets present, WCAG AA verified, 0 prices, 0 secrets)")
        return 0

    for path, content in outputs.items():
        path.write_text(content, encoding="utf-8")
        print(f"Generated {path.name} ({len(content.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
