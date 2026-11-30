# Multi-source RSS digest

The active sections are Top stories, Kerala, Politics, Entertainment, and Business & Economy. A preview with two stories per section targets ten unique articles.

## Publishers

- News18 Malayalam: Kerala and Money feeds.
- Mathrubhumi: main news, Kerala, India, Movies-Music, and Money feeds.
- Oneindia Malayalam: general news feed, also filtered for politics.

Exact URLs and topic filters are in `digest/config.py`. The feeds were fetched and validated on 30 November 2026. Oneindia's cinema feed was excluded because the returned entries were months old. Dedicated politics feed URLs were unavailable; Politics uses explicit keyword matching on headlines and URLs from the general/India news feeds. This is a simple filter, not a semantic classifier, and can miss relevant coverage or include borderline matches.

## Selection

- Accept dated stories from the last seven days; reject future dates, undated items, non-Malayalam headlines and empty descriptions.
- Sort each publisher's eligible stories newest first, then alternate publishers within a section.
- Remove tracking parameters and fragments when comparing URLs. Also suppress identical normalised headlines, including across sections.
- Different headlines about the same event can still appear; there is no semantic deduplication.
- Skip a failed feed with a logged warning. If all feeds for a section have no eligible content, raise an error. Never fill a section with stale or invented articles.
- Fewer than the requested count is reported explicitly when duplicates or a lack of eligible stories prevent a full section.

## Article text and processing

RSS discovers and selects stories. Only selected links are fetched for article text, so a two-per-section digest normally opens ten article pages.

`digest/articles.py` extracts direct paragraphs from Mathrubhumi's `.article-body` and Oneindia's `.oi-story-wrapper`. News18 uses its `NewsArticle.articleBody` structured data. Extraction avoids menus, comments and embedded related-story widgets. Only HTTPS requests to the configured publisher hosts are allowed, including redirects. Requests time out after 25 seconds and pages are limited to 5 MB. Pages marked restricted by the publisher are not extracted.

Coverage is shown on every story:
- **Article text:** a substantial article body was extracted.
- **RSS brief (article unavailable):** the article could not be fetched/extracted, so the original feed excerpt is used.
- **Article excerpt (length limit):** articles exceeding 18,000 characters are capped for model processing. The complete extraction is retained as `full_text_ml` in preview JSON.

Gemini receives article context when translating the headline. It translates the selected body in ordered chunks of at most 3,500 characters. Groq then summarises the combined English translation, targeting 100–160 words for complete articles and a shorter brief for excerpts. Source claims and quotations must retain attribution. AI output still needs review; successful extraction does not guarantee a perfect translation.

Calls to Gemini are spaced by at least 13 seconds and other providers by 3 seconds. `LLM_MIN_INTERVAL_SECONDS` can override this. Longer articles require additional translation calls. Pacing does not guarantee that account-specific quotas will not be reached. No automatic paid-provider fallback is used.

The original Manorama politics scraper is retained for compatibility but is not active. New publisher extraction requires updating the allowed hosts and extraction rules in `digest/articles.py` as well as the RSS configuration.

## Preview without sending

From the project folder:

```sh
venv/bin/python -m digest.main --dry-run --max-items-per-topic 2
```

This writes `outputs/digest-preview.html` and a matching JSON file for inspecting or restyling the same output without extra model calls. Dry run never invokes email delivery or reads/writes delivery history. Running the command without `--dry-run` sends email.
