"""Translate with Gemini and summarise with the separately configured provider."""
from digest.providers import generate_text


TRANSLATION_RULES = (
    'Translate only the supplied source. Preserve its names, titles, speakers, and attribution. '
    'Do not correct titles or facts from your own knowledge, introduce outside information, '
    'or add translator notes. '
    'Keep accusations, complaints, and disputed claims explicitly attributed; '
    'never present alleged wrongdoing as an established fact. '
    'Use conventional English proper names and resolve Malayalam location suffixes: '
    'for example, കോട്ടയത്ത് means in Kottayam, not Kotayath. '
)


def _translate_chunk(text_ml: str) -> str:
    """Translate the article, preserving allegations and the meaning of quotations."""
    if not text_ml.strip():
        return ''
    return generate_text(
        'Translate the following news text into clear, fluent English. '
        'If any text is already English, retain its factual meaning. '
        + TRANSLATION_RULES
        + 'Translate quoted idioms by their contextual meaning, not word-for-word. '
        'Do not intensify rhetoric or add a specific threat, action, or method of '
        'retaliation that the original does not state. In Malayalam, the idiom '
        'പകരം ചോദിക്കുക expresses seeking retribution or avenging something; '
        'it does not specify the means of retaliation. Do not infer a second act '
        'of bloodshed merely because the grievance mentions blood. Preserve the speaker and '
        'the source of any reported quotation. If an idiom cannot be translated '
        'confidently, use cautious attributed indirect speech without quotation '
        'marks rather than inventing a direct quote. Return the translation only.',
        text_ml, task='translation',
    )


def translation_chunks(text, limit=3500):
    """Keep paragraphs together when possible and bound each translation request."""
    chunks, current = [], ''
    for paragraph in text.split('\n\n'):
        paragraph = paragraph.strip()
        while paragraph:
            room = limit - len(current) - (2 if current else 0)
            if len(paragraph) <= room:
                current += ('\n\n' if current else '') + paragraph
                break
            if current:
                chunks.append(current)
                current = ''
                continue
            cut = paragraph.rfind(' ', 0, limit + 1)
            if cut < limit // 2:
                cut = limit
            chunks.append(paragraph[:cut])
            paragraph = paragraph[cut:].lstrip()
    if current:
        chunks.append(current)
    return chunks


def translate_ml_to_en(text_ml: str) -> str:
    """Translate the whole selected body in bounded chunks, preserving its order."""
    return '\n\n'.join(_translate_chunk(chunk) for chunk in translation_chunks(text_ml))


def summarize_en(title: str, text_en: str) -> str:
    """Summarise without dropping attribution or rewriting direct quotations."""
    if not text_en.strip():
        return ''
    return generate_text(
        'Write a neutral, informative English news summary using only the supplied '
        'headline and source text. For a complete article, aim for 100-160 words '
        'in one paragraph, covering the main event, key people, relevant figures, '
        'reasons and consequences supported by the text. For a short excerpt, '
        'write only one or two sentences; never pad or invent missing details. '
        'Attribute analysis, criticism, allegations and predictions to the report, '
        'complainant or speaker rather than asserting them as established facts. '
        'Do not guess places of origin or who ordered an action. Cultural titles '
        'are not automatically place names. Copy retained quotations exactly or '
        'paraphrase without quotation marks. Omit promotional language, related '
        'stories and calls to subscribe. Always return a non-empty summary.',
        f'Title: {title}\n\n{text_en}', task='summary',
    )


def translate_title(title_ml: str, context: str = '') -> str:
    """Translate a headline while retaining the status of allegations."""
    if not title_ml.strip():
        return ''
    return generate_text(
        'Translate this Malayalam news headline into concise English. '
        "Use the accompanying article text only to resolve the headline's context, "
        'including cultural titles; do not infer a place of origin from an honorific. '
        'Do not add details absent from the headline. '
        + TRANSLATION_RULES
        + 'When a headline reports a complaint about wrongdoing, explicitly use '
        'wording such as "alleged", "alleging", or "accused of" for the wrongdoing, '
        'even when the Malayalam headline is compressed. A complaint being filed '
        'does not establish that the wrongdoing occurred. Preserve who makes the '
        'complaint and who it is against. Return only the English headline.',
        f'Headline: {title_ml}\n\nContext from the same publisher: {context}', task='translation',
    )
