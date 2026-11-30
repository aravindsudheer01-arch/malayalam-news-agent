"""Feed sources and environment settings for the news digest."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / '.env')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
FROM_EMAIL = os.getenv('FROM_EMAIL')
TO_EMAIL = os.getenv('TO_EMAIL')

# Only current, dated stories are eligible. Slower economy feeds can be several days old.
MAX_NEWS_AGE_DAYS = 7
POLITICS_TERMS = ('politic', 'election', 'congress', 'bjp', 'cpm', 'minister',
                  'parliament', 'delimitation', 'government', 'assembly',
                  'രാഷ്ട്രീയ', 'തിരഞ്ഞെടുപ്പ്', 'കോൺഗ്രസ്', 'കോണ്‍ഗ്രസ്', 'ബിജെപി',
                  'ബി.ജെ.പി', 'സിപിഎം', 'സി.പി.എം', 'മുഖ്യമന്ത്രി', 'സർക്കാർ', 'സര്‍ക്കാര്‍')

def rss(name, url, **filters):
    return {'name': name, 'url': url, **filters}

ONEINDIA = 'https://malayalam.oneindia.com/rss/feeds/malayalam-news-fb.xml'
MATHRUBHUMI = 'https://www.mathrubhumi.com/rss'
NEWS18 = 'https://malayalam.news18.com/commonfeeds/v1/mal/rss/'

TOPIC_FEEDS = {
    'Top stories': {'type': 'rss', 'sources': [
        rss('Oneindia Malayalam', ONEINDIA),
        rss('Mathrubhumi', MATHRUBHUMI, paths=('/news/',)),
    ]},
    'Kerala': {'type': 'rss', 'sources': [
        rss('News18 Malayalam', NEWS18 + 'kerala.xml'),
        rss('Mathrubhumi', MATHRUBHUMI + '/news/kerala'),
    ]},
    'Politics': {'type': 'rss', 'sources': [
        rss('Oneindia Malayalam', ONEINDIA, keywords=POLITICS_TERMS),
        rss('Mathrubhumi', MATHRUBHUMI + '/news/india', keywords=POLITICS_TERMS),
    ]},
    'Entertainment': {'type': 'rss', 'sources': [
        rss('Mathrubhumi', MATHRUBHUMI + '/movies-music'),
    ]},
    'Business & Economy': {'type': 'rss', 'sources': [
        rss('News18 Malayalam', NEWS18 + 'money.xml', exclude=('lottery', 'ലോട്ടറി', 'ഭാഗ്യക്കുറി')),
        rss('Mathrubhumi', MATHRUBHUMI + '/money'),
    ]},
}
