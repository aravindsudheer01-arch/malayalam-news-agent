import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from digest import main, store, feeds
from digest.email_template import build_html_digest


def article(name):
    return dict(title=name, url=f'https://example.com/{name}', published_at='2026-11-29T10:00:00+05:30',text_ml='Malayalam news')


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db=Path(self.temp.name)/'articles.sqlite'
        self.preview=Path(self.temp.name)/'preview.html'
        config={'Kerala':{'type':'rss','url':'kerala'},'Politics':{'type':'scrape','source':'manorama'}}
        patches=[patch.object(store,'DB_PATH',self.db),patch.object(main,'TOPIC_FEEDS',config),
                 patch.object(main,'enrich_article',side_effect=lambda item:item),
                 patch.object(main,'fetch_from_rss',return_value=[article('kerala')]),
                 patch.object(main,'scrape_politics',return_value=[article('politics')]),
                 patch.object(main,'translate_title',side_effect=lambda text, **kwargs:text+' English'),
                 patch.object(main,'translate_ml_to_en',return_value='English article'),
                 patch.object(main,'summarize_en',return_value='Summary')]
        for p in patches: p.start();self.addCleanup(p.stop)

    def sent(self):
        with sqlite3.connect(self.db) as db:
            return db.execute('SELECT SUM(sent) FROM articles').fetchone()[0]

    def test_dry_run_never_sends_or_touches_database(self):
        with patch.object(main,'send_email') as send,patch.object(main,'save_articles') as save,patch.object(main,'mark_as_sent') as mark:
            result=main.run_once(1,dry_run=True,preview_path=self.preview)
        send.assert_not_called();save.assert_not_called();mark.assert_not_called()
        self.assertFalse(self.db.exists())
        self.assertEqual([x['topic'] for x in result],['Kerala','Politics'])
        self.assertIn('Preview only',self.preview.read_text())
        main.scrape_politics.assert_called_once_with(1)

    def test_send_failure_leaves_all_articles_pending(self):
        with patch.object(main,'send_email',side_effect=RuntimeError('delivery failed')):
            with self.assertRaises(RuntimeError): main.run_once(1)
        self.assertEqual(self.sent(),0)

    def test_marks_only_after_success(self):
        def deliver(*args): self.assertEqual(self.sent(),0)
        with patch.object(main,'send_email',side_effect=deliver) as send:
            main.run_once(1)
        send.assert_called_once()
        self.assertEqual(self.sent(),2)

    def test_translation_failure_never_sends_or_marks(self):
        with patch.object(main,'translate_title',side_effect=['Translated',RuntimeError('model limit')]),patch.object(main,'send_email') as send:
            with self.assertRaises(RuntimeError): main.run_once(1)
        send.assert_not_called();self.assertEqual(self.sent(),0)

    def test_pending_articles_cannot_leak_between_topics(self):
        store.save_articles([article('unrelated')])
        with patch.object(main,'send_email'):
            result=main.run_once(1)
        self.assertEqual([i['title'] for i in result],['kerala','politics'])
        self.assertEqual([i['title'] for i in store.get_unsent_articles()],['unrelated'])

    def test_duplicate_article_in_two_topics_is_included_once(self):
        main.scrape_politics.return_value=[article('kerala')]
        with patch.object(main,'send_email') as send:
            result=main.run_once(1,dry_run=True,preview_path=self.preview)
        send.assert_not_called();self.assertEqual(len(result),1)


class FeedTests(unittest.TestCase):
    def test_politics_links_body_and_date(self):
        listing=Mock(text='<a class="cmp-story-list__title-link" href="/news/story.html">Headline</a>')
        data={'@type':'NewsArticle','articleBody':'Article body','datePublished':'2026-11-27T13:54:38+05:30'}
        page=Mock(text='<script type="application/ld+json">'+json.dumps(data)+'</script>')
        with patch.object(feeds.requests,'get',side_effect=[listing,page]) as get:
            items=feeds.scrape_politics(1)
        self.assertEqual(get.call_args_list[1].args[0],'https://www.manoramaonline.com/news/story.html')
        self.assertEqual(items[0]['text_ml'],'Article body')
        self.assertTrue(items[0]['published_at'].startswith('2026-11-27'))

    def test_changed_layout_is_explicit_failure(self):
        with patch.object(feeds.requests,'get',return_value=Mock(text='<html>No cards</html>')):
            with self.assertRaisesRegex(ValueError,'headlines'):feeds.scrape_politics(1)

    def test_invalid_date_does_not_crash_feed(self):
        self.assertIsNone(feeds.parse_date('not a date'))

    def test_html_escapes_external_text(self):
        item=article('<script>');item['summary_en']='<img src=x>'
        html=build_html_digest([item])
        self.assertNotIn('<script>',html);self.assertIn('&lt;img',html)

if __name__=='__main__':unittest.main()
