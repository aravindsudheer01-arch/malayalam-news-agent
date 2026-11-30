import json
import unittest
from unittest.mock import Mock, patch
import requests
from digest.articles import extract_article, enrich_article, download_article
from digest.translate_summarize import translation_chunks

TEXT = 'വാർത്തയുടെ ഉള്ളടക്കം ഇവിടെ നൽകുന്നു. ' * 20


class ArticleTests(unittest.TestCase):
    def test_visible_paragraphs_exclude_sidebar_and_embedded_ads(self):
        html=f'<div class="article-body"><p>{TEXT}</p><aside><p>advertisement</p></aside><div class="related"><p>unrelated story</p></div></div><div class="comments"><p>reader comment</p></div>'
        text, method=extract_article(html,'https://www.mathrubhumi.com/news/test')
        self.assertEqual(text,TEXT.strip())
        self.assertEqual(method,'Article paragraphs')
        self.assertNotIn('advertisement',text)

    def test_newsarticle_in_graph_and_ignore_other_schema(self):
        data={'@graph':[{'@type':'WebSite','articleBody':'wrong '*100},
                        {'@type':['Article','NewsArticle'],'articleBody':TEXT}]}
        text,_=extract_article('<script type="application/ld+json">'+json.dumps(data)+'</script>', 'https://malayalam.news18.com/test')
        self.assertEqual(text,TEXT.strip())

    def test_restricted_article_falls_back_even_if_schema_contains_body(self):
        data={'@type':'NewsArticle','articleBody':TEXT,'isAccessibleForFree':False}
        with self.assertRaisesRegex(ValueError,'restricted'):
            extract_article('<script type="application/ld+json">'+json.dumps(data)+'</script>', 'https://malayalam.news18.com/test')

    def test_fetch_failure_preserves_excerpt(self):
        item={'title':'Headline','url':'https://malayalam.news18.com/test','text_ml':'RSS excerpt'}
        with patch('digest.articles.download_article',side_effect=requests.Timeout()):
            result=enrich_article(item)
        self.assertEqual(result['text_ml'],'RSS excerpt')
        self.assertIn('unavailable',result['content_kind'])
        self.assertNotIn('rss_excerpt',item)

    def test_redirect_outside_publishers_is_not_requested(self):
        response=Mock(status_code=302,headers={'Location':'http://127.0.0.1/private'})
        context=Mock();context.__enter__=Mock(return_value=response);context.__exit__=Mock(return_value=False)
        with patch('digest.articles.requests.get',return_value=context) as get:
            with self.assertRaises(ValueError):download_article('https://www.mathrubhumi.com/news/test')
        self.assertEqual(get.call_count,1)

    def test_length_limit_is_labelled_and_full_extraction_retained(self):
        body=(TEXT+'\n\n')*30
        with patch('digest.articles.download_article',return_value=(b'page','https://malayalam.news18.com/test')), \
             patch('digest.articles.extract_article',return_value=(body,'Publisher article data')):
            result=enrich_article({'url':'https://malayalam.news18.com/test','text_ml':'RSS excerpt'})
        self.assertLessEqual(len(result['text_ml']),18000)
        self.assertEqual(result['full_text_ml'],body)
        self.assertIn('length limit',result['content_kind'])

    def test_translation_chunks_preserve_words_in_order(self):
        text=('വാക്ക് '*1500)+'\n\n'+('അടുത്തത് '*900)
        chunks=translation_chunks(text)
        self.assertGreater(len(chunks),1)
        self.assertTrue(all(len(c)<=3500 for c in chunks))
        self.assertEqual(' '.join(chunks).split(),text.split())
        self.assertEqual(translation_chunks('  '),[])
