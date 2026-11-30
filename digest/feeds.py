"""Retrieve Malayalam RSS entries and Manorama politics articles."""
import json
import logging
from datetime import datetime, timedelta, timezone
from itertools import zip_longest
import re
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
import feedparser
from dateutil import parser as dtp
import requests
from bs4 import BeautifulSoup

POLITICS_URL = 'https://www.manoramaonline.com/topics/news/common/kerala-politics.html'


def clean_html(html):
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup(['script', 'style']):
        tag.decompose()
    return '\n'.join(line.strip() for line in soup.get_text('\n').splitlines() if line.strip())


def parse_date(value):
    try:
        return dtp.parse(value).isoformat() if value else None
    except (ValueError, TypeError, OverflowError):
        return None


def canonical_url(url):
    """Discard tracking parameters and fragments, keeping meaningful query fields."""
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith('utm_') and k.lower() not in ('fbclid', 'gclid')]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path,
                       urlencode(query), ''))


def title_key(title):
    return re.sub(r'\W+', '', title.casefold())


def fetch_from_rss(feed_urls, *, max_age_days=7, now=None):
    """Merge feeds fairly; skip stale entries and keep going if one source fails.

    Sources can be URL strings (legacy) or dictionaries with name, URL and filters.
    RSS content/description is the evidence; this does not fetch article pages.
    """
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=max_age_days)
    queues = []
    for source in feed_urls:
        spec = {'url': source} if isinstance(source, str) else source
        url = spec['url']
        try:
            response = requests.get(url, timeout=20)
            response.raise_for_status()
            parsed = feedparser.parse(response.content)
            if not parsed.entries:
                raise ValueError('Feed contains no entries')
        except (requests.RequestException, ValueError) as error:
            logging.warning('Skipping unavailable RSS feed %s (%s)', url, type(error).__name__)
            continue
        entries = []
        for entry in parsed.entries:
            link = entry.get('link', '')
            try:
                parts = urlsplit(link)
                if parts.scheme not in ('https', 'http') or not parts.hostname:
                    continue
                link = canonical_url(link)
            except ValueError:
                continue
            title = clean_html(entry.get('title', ''))
            # Exclude undated, future, stale, and non-Malayalam headlines.
            published = parse_date(entry.get('published') or entry.get('updated'))
            if not published or not any('\u0d00' <= c <= '\u0d7f' for c in title):
                continue
            date = dtp.parse(published)
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
            if date < cutoff or date > now + timedelta(minutes=5):
                continue
            searchable = (title + ' ' + link).casefold()
            if spec.get('paths') and not any(parts.path.startswith(p) for p in spec['paths']):
                continue
            if spec.get('keywords') and not any(k.casefold() in searchable for k in spec['keywords']):
                continue
            if any(k.casefold() in searchable for k in spec.get('exclude', ())):
                continue
            content = '\n'.join(c.get('value', '') for c in entry.get('content', []))
            body = clean_html(content or entry.get('summary', ''))
            if len(body) < 60 or body.startswith(('http://', 'https://')):
                continue
            entries.append({'title': title, 'url': link, 'published_at': date.isoformat(),
                            'text_ml': body, 'source': spec.get('name', parts.hostname),
                            'content_kind': 'RSS brief'})
        entries.sort(key=lambda item: dtp.parse(item['published_at']), reverse=True)
        if entries:
            queues.append(entries)
        else:
            logging.warning('No eligible recent stories in RSS feed %s', url)
    if not queues:
        raise ValueError('No usable recent RSS articles from the configured sources.')
    # One fresh story per source in turn avoids a prolific publisher dominating.
    merged, seen_urls, seen_titles = [], set(), set()
    for row in zip_longest(*queues):
        for item in row:
            if item is None:
                continue
            key = title_key(item['title'])
            if item['url'] in seen_urls or key in seen_titles:
                continue
            seen_urls.add(item['url']); seen_titles.add(key)
            merged.append(item)
    return merged


def scrape_politics(max_items=5):
    response = requests.get(POLITICS_URL, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    cards = soup.select('a.cmp-story-list__title-link')
    if not cards:
        raise ValueError('No politics headlines found; Manorama page layout may have changed.')
    articles, seen = [], set()
    for card in cards:
        link = urljoin(POLITICS_URL, card.get('href', ''))
        if urlsplit(link).hostname != 'www.manoramaonline.com' or urlsplit(link).scheme != 'https' or link in seen:
            continue
        title = card.get_text(' ', strip=True)
        if not title:
            continue
        seen.add(link)
        page = requests.get(link, timeout=20)
        page.raise_for_status()
        article_soup = BeautifulSoup(page.text, 'html.parser')
        body, published = '', None
        for script in article_soup.select('script[type="application/ld+json"]'):
            try:
                data = json.loads(script.get_text())
            except (ValueError, TypeError):
                continue
            if isinstance(data, dict) and data.get('@type') == 'NewsArticle':
                body = clean_html(data.get('articleBody') or '')
                published = parse_date(data.get('datePublished'))
                break
        if not body:
            body = '\n'.join(p.get_text(' ', strip=True) for p in article_soup.select('.rtearticle p'))
        if not body:
            raise ValueError('Politics article has no readable body; refusing to summarize only its headline.')
        articles.append({'title': title, 'url': link, 'text_ml': body, 'published_at': published})
        if len(articles) >= max_items:
            break
    return articles
