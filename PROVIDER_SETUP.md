# AI provider settings

Add GEMINI_API_KEY to the .env file in this project root. Create the key at https://aistudio.google.com/apikey. Never commit this file or paste keys into chat.

```dotenv
TRANSLATION_PROVIDER=gemini
TRANSLATION_MODEL=gemini-3.5-flash-lite
GEMINI_API_KEY=your_key_here
SUMMARY_PROVIDER=groq
SUMMARY_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=your_key_here
```

Gemini translates the headline and article. Groq summarises the English article. Python assembles the email and tracks delivery. Each article uses one Gemini headline request, one or more Gemini body-translation requests (3,500-character chunks), and one Groq summary request. Free-tier quotas apply independently.

The existing OpenAI Python library supports both endpoints; these calls do not use OpenAI credits. No new SDK is required. Provider choices are groq, gemini and openai. Change each task's provider and model together. Explicit task providers ignore the old LLM_MODEL setting; without task settings the old LLM_PROVIDER/LLM_MODEL configuration still works.

Requests have a 45-second timeout, a 2048-token output limit, no automatic retries, and reject incomplete or empty output. Long articles may need a larger output budget. Translation should still be reviewed for names, quotes and attribution.

Safe preview (no email or delivery-history changes):

```sh
python -m digest.main --dry-run --max-items-per-topic 1
```

See DRY_RUN.md. Running python -m digest.main without --dry-run sends email.

Provider tests: python -m pytest tests/test_provider.py -q

API reference: https://ai.google.dev/gemini-api/docs/openai

GPT-OSS summaries use low reasoning effort to leave more of the response budget for the summary. Incomplete responses still raise an error rather than being sent.
