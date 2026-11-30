# Malayalam News Agent

A Python news digest that collects Malayalam news, translates it with Gemini, summarises it with Groq and prepares a readable English email with the original Malayalam headlines.

This is a **fixed AI workflow**, rather than a model-directed tool-calling agent. Python selects the sources and controls fetching, translation, summarisation and delivery. The research-agent project demonstrates the model-directed LangChain loop separately.

![A bilingual digest example, with a section banner and publisher link](docs/images/digest-example.jpg)

*Actual HTML preview from a 30 November 2026 test. The content is AI-translated and summarised; the linked publisher remains the source. This screenshot is not a Gmail inbox capture.*

## How it works

RSS discovery → select recent stories and remove duplicates → extract article text → Gemini translation → Groq summary → HTML digest → optional Gmail delivery → record sent articles in SQLite.

- Three publishers: Mathrubhumi, News18 Malayalam and Oneindia Malayalam.
- Five topics: Top stories, Kerala, Politics, Entertainment, and Business & Economy.
- Fetches the selected article pages, with clearly labelled RSS fallback if the body is unavailable.
- Translates long inputs in chunks and preserves attribution and allegations in the prompts.
- Uses separate configurable providers for translation and summarisation.
- Keeps English headings above Malayalam subheadings, with large black section banners.
- Dry runs do not send email or read/write delivery history. Normal delivery marks stories sent only after Gmail accepts the message.

## Run a preview

Use Python 3.12 from the project directory:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Add your Gemini and Groq keys to .env locally.
python -m digest.main --dry-run --max-items-per-topic 2
```

Open `outputs/digest-preview.html`. The accompanying JSON is local diagnostic output and must not be committed. Preview generation calls the AI providers and uses your account quota.

See [PROVIDER_SETUP.md](PROVIDER_SETUP.md) for model switching and [RSS_SOURCES.md](RSS_SOURCES.md) for source selection, extraction and length limits.

## Optional email delivery

Enable Gmail API in your Google Cloud project and create a Desktop OAuth client. Save its downloaded configuration locally as `credentials.json`, set `TO_EMAIL` to your own Gmail account in `.env`, then run:

```sh
python gmail_auth_setup.py
python -m digest.main --max-items-per-topic 2
```

The second command **sends an email**. This personal demo uses the recipient account for the From header; authorise that same Gmail account. `FROM_EMAIL` is a legacy setting and is not used by the current sender. OAuth tokens are stored locally in `token.json`; renew authorisation if Google rejects the saved token.

No recurring schedule is enabled by this repository.

## Files to understand

| File | Purpose |
| --- | --- |
| digest/config.py | Topic feeds and environment settings |
| digest/feeds.py | RSS parsing, freshness filtering and source balancing |
| digest/articles.py | Selected article-page extraction and RSS fallback |
| digest/translate_summarize.py | Translation chunks and summary prompts |
| digest/providers.py | Provider configuration and request pacing |
| digest/email_template.py | Black-and-white HTML rendering |
| digest/main.py | Coordinates the pipeline and dry-run/send behaviour |
| digest/store.py | SQLite deduplication and sent flags |
| digest/emailer.py | Gmail API delivery |

## Validation and limitations

```sh
python -m pip install pytest
python -m pytest -q
```

Tests mock feeds, AI calls and delivery. They cover extraction, redirects, fallback labels, translation chunking, provider responses and delivery-state ordering. A separate live test on 30 November 2026 generated ten stories, two per topic, using extracted article bodies, and Gmail accepted a test digest. This is one end-to-end test, not a guarantee of future delivery or translation quality.

News sites and feeds can change. Article extraction does not bypass paywalls. Names, idioms, quotes and allegations still need human review. Model quotas can interrupt a run, and a crash after Gmail accepts a message but before sent flags are saved can cause a later duplicate. The repository is a local portfolio project, not a production news service.

## Credentials and publication

Real `.env` files, Gmail OAuth client files, tokens, databases, raw article text, logs and generated outputs are excluded from Git. Only placeholders belong in `.env.example`. Screenshot examples contain no email address, credentials or inbox UI. Keep keys server-side and rotate any credential that is accidentally exposed.
