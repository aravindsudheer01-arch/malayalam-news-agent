"""Read publisher article bodies for selected RSS links, with an honest fallback."""
import json
import logging
from urllib.parse import urlsplit, urljoin
import requests
from bs4 import BeautifulSoup
from digest.feeds import clean_html

# Only the publishers configured for this digest are eligible for article requests.
PUBLISHERS = {'www.mathrubhumi.com', 'mathrubhumi.com',
              'malayalam.oneindia.com', 'malayalam.news18.com'}
SELECTORS = {
    'www.mathrubhumi.com': '.article-body',
    'mathrubhumi.com': '.article-body',
    'malayalam.oneindia.com': '.oi-story-wrapper',
}
MAX_PAGE_BYTES = 5_000_000
MAX_ARTICLE_CHARS = 18_000


def _allowed(url):
    p = urlsplit(url)
    return p.scheme == 'https' and p.hostname in PUBLISHERS and not p.username and not p.password and p.port in (None, 443)


def download_article(url):
    """Follow only publisher-hosted HTTPS redirects; never read a paywall/login."""
    for _ in range(4):
        if not _allowed(url):
            raise ValueError('Unsupported publisher URL')
        with requests.get(url, timeout=25, allow_redirects=False, stream=True) as response:
            if response.status_code in (301, 302, 303, 307, 308):
                url = urljoin(url, response.headers.get('Location', ''))
                continue
            response.raise_for_status()
            if 'html' not in response.headers.get('Content-Type', '').lower():
                raise ValueError('Article response is not HTML')
            chunks, size = [], 0
            for chunk in response.iter_content(65536):
                size += len(chunk)
                if size > MAX_PAGE_BYTES:
                    raise ValueError('Article page exceeds size limit')
                chunks.append(chunk)
            return b''.join(chunks), url
    raise ValueError('Too many publisher redirects')


def _schema_articles(data):
    if isinstance(data, list):
        for value in data:
            yield from _schema_articles(value)
    elif isinstance(data, dict):
        types = data.get('@type', [])
        if isinstance(types, str):
            types = [types]
        if any(t in ('NewsArticle', 'Article', 'ReportageNewsArticle') for t in types):
            yield data
        # @graph commonly holds the page's article and metadata.
        yield from _schema_articles(data.get('@graph', []))


def extract_article(html, url):
    """Prefer clean article paragraphs; use NewsArticle.articleBody as fallback."""
    soup = BeautifulSoup(html, 'html.parser')
    schemas = []
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            schemas.extend(_schema_articles(json.loads(script.get_text())))
        except (ValueError, TypeError):
            continue
    if any(str(a.get('isAccessibleForFree', '')).lower() == 'false' for a in schemas):
        raise ValueError('Publisher marks this article as restricted')
    selector = SELECTORS.get(urlsplit(url).hostname)
    root = soup.select_one(selector) if selector else None
    if root:
        # Direct paragraphs avoid embedded recommendations, ads, comments and widgets.
        paragraphs = [clean_html(str(p)) for p in root.find_all(['p', 'h2', 'h3'], recursive=False)]
        body = '\n\n'.join(p for p in paragraphs if p)
        if len(body) >= 300:
            return body, 'Article paragraphs'
    for article in schemas:
        body = article.get('articleBody', '')
        if isinstance(body, str):
            body = clean_html(body)
            if len(body) >= 300:
                return body, 'Publisher article data'
    raise ValueError('No substantial readable article body')


def enrich_article(item):
    """Return a copy; retain the RSS excerpt if extraction fails or adds no detail."""
    result = dict(item)
    # Never repeatedly replace the original RSS evidence on subsequent previews.
    result['rss_excerpt'] = item.get('rss_excerpt', item['text_ml'])
    try:
        html, url = download_article(item['url'])
        body, method = extract_article(html, url)
        if len(body) <= len(result['rss_excerpt']):
            raise ValueError('Article extraction is no longer than the RSS excerpt')
        result['article_chars'] = len(body)
        result['extraction_method'] = method
        result['text_ml'] = body
        result['content_kind'] = 'Article text'
        if len(body) > MAX_ARTICLE_CHARS:
            # Keep the complete extraction for inspection, but cap free-tier input.
            result['full_text_ml'] = body
            prefix = body[:MAX_ARTICLE_CHARS]
            boundary = prefix.rfind('\n\n')
            result['text_ml'] = prefix[:boundary] if boundary > MAX_ARTICLE_CHARS // 2 else prefix
            result['content_kind'] = 'Article excerpt (length limit)'
        result.pop('extraction_note', None)
    except (requests.RequestException, ValueError) as error:
        result['text_ml'] = result['rss_excerpt']
        result['content_kind'] = 'RSS brief (article unavailable)'
        result['extraction_note'] = type(error).__name__
        logging.warning('Using RSS excerpt for %s (%s)', item['url'], type(error).__name__)
    return result
