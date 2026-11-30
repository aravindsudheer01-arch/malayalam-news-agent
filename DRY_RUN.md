# Preview the digest without sending email

From the project directory:

```bash
venv/bin/python -m digest.main --dry-run --max-items-per-topic 1
```

This fetches the latest items for each topic, translates and summarizes them with the configured AI provider, and writes `outputs/digest-preview.html`. It uses model quota but never imports the Gmail sender, sends email, or reads/writes the article database. Preview items may include previously emailed stories because preview mode intentionally ignores delivery history.

The legacy `venv/bin/python test_pipeline.py` command now invokes the same safe one-article-per-topic dry run.

Open the HTML file in a browser to review the digest. Increase `--max-items-per-topic` when ready to test larger batches; Groq free-tier quotas still apply.

Normal delivery remains `venv/bin/python -m digest.main` (without `--dry-run`). This sends email. Articles are now marked sent only after the sender returns successfully. If translation, fetching or email delivery raises an error, nothing is newly marked sent. A crash between successful delivery and saving sent flags can still result in a duplicate on a later retry.

The active configuration now uses RSS feeds from News18 Malayalam, Mathrubhumi and Oneindia for five sections. See RSS_SOURCES.md for exact selection rules, excerpt limitations and the preview command for two articles per topic. The older Manorama scraper is retained for compatibility but is not active.

Pending article selection is scoped to the URLs fetched for each topic, with duplicates removed across sections. Legacy sent flags are left unchanged because old database rows do not prove whether email delivery actually happened.

Offline regression tests (no network, no real email, temporary database only):

```bash
venv/bin/python -m unittest discover -s tests -p test_digest.py -v
```
