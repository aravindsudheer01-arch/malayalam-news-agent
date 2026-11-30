"""Build a digest; preview it without email using --dry-run."""
import argparse
import json
from datetime import datetime
from pathlib import Path
from digest.config import TOPIC_FEEDS, MAX_NEWS_AGE_DAYS
from digest.feeds import fetch_from_rss, scrape_politics, title_key
from digest.translate_summarize import translate_ml_to_en, summarize_en, translate_title
from digest.store import save_articles, get_unsent_articles, mark_as_sent, hash_id
from digest.email_template import render_digest
from digest.articles import enrich_article

DEFAULT_PREVIEW = Path(__file__).resolve().parents[1] / 'outputs' / 'digest-preview.html'


def send_email(subject, html):
    # Dry runs never import or initialize the Gmail client.
    from digest.emailer import send_email as deliver
    return deliver(subject, html)


def run_once(max_items_per_topic=3, *, dry_run=False, preview_path=DEFAULT_PREVIEW):
    if max_items_per_topic < 1:
        raise ValueError('max_items_per_topic must be at least 1.')
    processed, selected_ids, selected_titles = [], set(), set()
    for topic, feed in TOPIC_FEEDS.items():
        print(f'Fetching {topic}...', flush=True)
        if feed['type'] == 'rss':
            items = fetch_from_rss(feed.get('sources') or [feed['url']], max_age_days=MAX_NEWS_AGE_DAYS)
        elif feed['type'] == 'scrape' and feed['source'] == 'manorama':
            items = scrape_politics(max_items_per_topic)
        else:
            raise ValueError(f'Unsupported source for {topic}.')
        if dry_run:
            # Preview the latest fetched items, without reading/writing delivery history.
            candidates = [dict(item, id=hash_id(item['url'])) for item in items]
        else:
            save_articles(items)
            pending = get_unsent_articles(limit=len(items),
                urls=[item['url'] for item in items], exclude_ids=tuple(selected_ids))
            pending_ids = {item['id'] for item in pending}
            # Keep source/date metadata and the same balanced ordering as preview mode.
            candidates = [dict(item, id=hash_id(item['url'])) for item in items
                          if hash_id(item['url']) in pending_ids]
        count = 0
        for item in candidates:
            if item['id'] in selected_ids or title_key(item['title']) in selected_titles:
                continue
            print(f'Processing {topic}: {item["title"][:70]}', flush=True)
            item = enrich_article(item)
            print(f'  {item.get("content_kind", "Article")}: {len(item["text_ml"])} characters', flush=True)
            item['title_en'] = translate_title(item['title'], context=item['text_ml'][:2000])
            text_en = translate_ml_to_en(item['text_ml'])
            item['text_en'] = text_en
            item['summary_en'] = summarize_en(item['title_en'], text_en)
            item['topic'] = topic
            processed.append(item)
            selected_ids.add(item['id'])
            selected_titles.add(title_key(item['title']))
            count += 1
            if count >= max_items_per_topic:
                break
        print(f'{topic}: {count}/{max_items_per_topic} articles selected.', flush=True)
    if not processed:
        print('No articles to include.')
        return []
    html = render_digest(processed, preview=dry_run)
    if dry_run:
        path = Path(preview_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding='utf-8')
        path.with_suffix('.json').write_text(json.dumps(processed, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'Preview saved: {path}')
    else:
        send_email(f'Malayalam Daily Digest – {datetime.now():%Y-%m-%d}', html)
        # If Gmail raises an error, execution never reaches this line.
        mark_as_sent([item['id'] for item in processed])
        print('Digest delivered; included articles marked as sent.')
    return processed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', help='Save HTML only; no email or database changes.')
    parser.add_argument('--max-items-per-topic', type=int, default=3)
    parser.add_argument('--preview-path', type=Path, default=DEFAULT_PREVIEW)
    args = parser.parse_args()
    run_once(args.max_items_per_topic, dry_run=args.dry_run, preview_path=args.preview_path)
