import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch
import requests
from digest.feeds import fetch_from_rss

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


def entry(title, url, date='Mon, 30 Nov 2026 09:00:00 +0530', **extra):
    return dict(title=title, link=url, published=date, summary='വാർത്തയുടെ വിശദമായ വിവരണം ഇവിടെ നൽകുന്നു. സംഭവത്തെക്കുറിച്ചുള്ള വിവരങ്ങളും ഇവിടെ നൽകുന്നു.', **extra)


class RssTests(unittest.TestCase):
    def fetch(self, batches, specs=None):
        with patch('digest.feeds.requests.get', return_value=Mock(content=b'feed')) as get, \
             patch('digest.feeds.feedparser.parse', side_effect=[Mock(entries=b) for b in batches]):
            return fetch_from_rss(specs or ['https://a.example/rss', 'https://b.example/rss'][:len(batches)], now=NOW)

    def test_source_rotation_and_date_order(self):
        rows=self.fetch([[entry('വാർത്ത ഒന്ന്', 'https://a.example/1', 'Sun, 29 Nov 2026 09:00:00 +0530'),
                          entry('വാർത്ത രണ്ട്', 'https://a.example/2')],
                         [entry('വാർത്ത മൂന്ന്', 'https://b.example/3')]])
        self.assertEqual([r['url'] for r in rows], ['https://a.example/2','https://b.example/3','https://a.example/1'])

    def test_stale_future_undated_and_empty_are_skipped(self):
        rows=self.fetch([[entry('പഴയ വാർത്ത','https://a.example/old','Wed, 13 May 2026 09:00:00 +0530'),
                          entry('നാളത്തെ വാർത്ത','https://a.example/future','Tue, 01 Dec 2026 09:00:00 +0530'),
                          entry('തീയതിയില്ല','https://a.example/no-date',''),
                          entry('ഇന്നത്തെ വാർത്ത','https://a.example/new')]])
        self.assertEqual([r['url'] for r in rows], ['https://a.example/new'])

    def test_tracking_links_and_repeated_headlines_are_deduplicated(self):
        rows=self.fetch([[entry('വാർത്ത ഒന്ന്','https://a.example/1?utm_source=x#part'),
                          entry('വാർത്ത ഒന്ന്!','https://a.example/other'),
                          entry('മറ്റൊരു തലക്കെട്ട്','https://a.example/1')]])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['url'],'https://a.example/1')

    def test_topic_filter_and_longer_content(self):
        rows=self.fetch([[entry('തിരഞ്ഞെടുപ്പ് വാർത്ത','https://a.example/election',content=[{'value':'<p>'+'വിശദമായ വാർത്ത '*20+'</p>'}]),
                          entry('സിനിമ വാർത്ത','https://a.example/cinema')]],
                        [{'name':'Publisher A','url':'https://a.example/rss','keywords':['election']}])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['source'],'Publisher A')
        self.assertGreater(len(rows[0]['text_ml']),200)

    def test_one_failed_feed_does_not_block_healthy_feed(self):
        with patch('digest.feeds.requests.get',side_effect=[requests.Timeout(),Mock(content=b'feed')]), \
             patch('digest.feeds.feedparser.parse',return_value=Mock(entries=[entry('പുതിയ വാർത്ത','https://b.example/1')])):
            rows=fetch_from_rss(['https://a.example/rss','https://b.example/rss'],now=NOW)
        self.assertEqual(len(rows),1)

    def test_all_failed_feeds_raise_clear_error(self):
        with patch('digest.feeds.requests.get',side_effect=requests.Timeout()):
            with self.assertRaisesRegex(ValueError,'No usable'):
                fetch_from_rss(['https://a.example/rss'],now=NOW)
