"""Email-friendly news strips with escaped source and model text."""
from datetime import datetime
from html import escape
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from dateutil import parser as dtp


def build_html_digest(items):
    """Render article strips inside a topic, with English above Malayalam."""
    parts = []
    for item in items:
        title_en = item.get('title_en', '').strip()
        title_ml = item.get('title', '').strip()
        parts.append('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;margin:0 0 18px;background:#ffffff;border:1px solid #dddddd;"><tr><td class="story" style="padding:25px 26px;border-left:4px solid #111111;">')
        if item.get('published_at'):
            try:
                date = dtp.parse(item['published_at']).astimezone(ZoneInfo('Asia/Kolkata')).strftime('%d %b %Y, %I:%M %p IST')
                label = escape(item.get('content_kind', 'Article'))
                parts.append(f'<p style="margin:0 0 12px;font-family:Arial,sans-serif;font-size:11px;color:#666666;">{label} &middot; {date}</p>')
            except (ValueError, TypeError, OverflowError):
                pass
        parts.append(f'<h3 lang="en" style="margin:0 0 10px;font-family:Georgia,serif;font-size:25px;line-height:1.3;font-weight:bold;color:#111111;">{escape(title_en or "News update")}</h3>')
        if title_ml:
            parts.append(f'<p lang="ml" style="margin:0 0 18px;font-family:\'Noto Sans Malayalam\',\'Malayalam Sangam MN\',sans-serif;font-size:16px;line-height:1.8;color:#555555;">{escape(title_ml)}</p>')
        parts.append(f'<p style="margin:0 0 20px;font-family:Arial,sans-serif;font-size:16px;line-height:1.75;color:#222222;">{escape(item.get("summary_en", ""))}</p>')
        url = item.get('url', '')
        try:
            parsed = urlsplit(url)
            valid_url = parsed.scheme in ('http', 'https') and bool(parsed.hostname)
        except ValueError:
            valid_url = False
        if valid_url:
            source = item.get('source') or parsed.hostname.removeprefix('www.')
            parts.append(f'<p style="margin:0;padding-top:15px;border-top:1px solid #e5e5e5;font-family:Arial,sans-serif;font-size:12px;line-height:1.8;color:#666666;">{escape(source)} &nbsp;&middot;&nbsp; <a href="{escape(url, quote=True)}" style="color:#111111;font-weight:bold;text-decoration:underline;">Read original in Malayalam &rarr;</a></p>')
        parts.append('</td></tr></table>')
    return '\n'.join(parts)


def render_digest(items, *, preview=False):
    """Wrap strips in a responsive layout that also works in email clients."""
    grouped = {}
    for item in items:
        grouped.setdefault(item.get('topic', 'News'), []).append(item)
    date = datetime.now(ZoneInfo('Asia/Kolkata')).strftime('%d %B %Y')
    count = len(items)
    parts = ['''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Malayalam News Digest</title>
<style>@media only screen and (max-width:600px){.outer{padding:12px 8px!important}.content{padding:22px 14px!important}.story{padding:20px 18px!important}.masthead{font-size:32px!important}.section-title{font-size:30px!important}.story h3{font-size:23px!important}}</style>
</head><body style="margin:0;padding:0;background:#f0f0f0;color:#222222;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f0f0f0;"><tr><td class="outer" align="center" style="padding:32px 16px;">
<table role="presentation" width="680" cellpadding="0" cellspacing="0" style="width:100%;max-width:680px;border-collapse:collapse;background:#ffffff;">
<tr><td style="padding:30px 28px;background:#111111;color:#ffffff;border-top:5px solid #111111;">
<p style="margin:0 0 12px;font-family:Arial,sans-serif;font-size:11px;letter-spacing:3px;color:#ffffff;">THE DAILY BRIEF</p>
<h1 class="masthead" style="margin:0 0 12px;font-family:Georgia,serif;font-size:38px;line-height:1.15;font-weight:normal;">Malayalam News Digest</h1>
<p style="margin:0;font-family:Arial,sans-serif;font-size:14px;line-height:1.6;color:#dddddd;">Malayalam headlines. A clear English briefing.</p>
</td></tr>''',
        f'<tr><td style="padding:13px 28px;border-bottom:1px solid #dddddd;font-family:Arial,sans-serif;font-size:12px;color:#555555;">{date} &nbsp;&middot;&nbsp; {count} {"story" if count == 1 else "stories"}</td></tr>',
        '<tr><td class="content" style="padding:26px 28px 10px;">']
    if preview:
        parts.append('<p style="margin:0 0 24px;padding:10px 12px;border:1px dashed #bbbbbb;font-family:Arial,sans-serif;font-size:12px;line-height:1.6;color:#555555;">Preview only &middot; No email sent and no delivery history changed.</p>')
    for topic, articles in grouped.items():
        parts.append(f'<h2 class="section-title" style="margin:34px 0 20px;padding:18px 20px;background:#111111;color:#ffffff;font-family:Arial,sans-serif;font-size:34px;line-height:1.2;font-weight:800;letter-spacing:-0.5px;">{escape(topic)}</h2>')
        parts.append(build_html_digest(articles))
    parts.append('''</td></tr><tr><td style="padding:12px 28px 28px;font-family:Arial,sans-serif;font-size:12px;line-height:1.7;color:#666666;">Prepared by Aravind Sudheer’s Malayalam news agent.<br>AI-translated and summarised. Summaries use extracted article text where available. RSS fallbacks and length-limited excerpts are labelled. Read the linked source for the full report.</td></tr></table></td></tr></table></body></html>''')
    return '\n'.join(parts)
