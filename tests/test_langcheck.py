"""Regression scenario 40 (incorrect language detection): a feed configured in one language whose headlines are in
another is noticed, routed by the language its headlines are in, and reported."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import langcheck  # noqa: E402

FR = ["Le gouvernement interdit les manifestations dans la capitale", "Les journalistes sont arrêtés après la publication",
      "La police disperse une marche de l'opposition", "Le président dissout le parlement et annonce des élections",
      "Des militants condamnés à cinq ans de prison pour une publication", "La justice suspend la loi sur les médias",
      "Les étudiants dans la rue contre la réforme", "Une ONG dénonce des arrestations arbitraires dans le pays",
      "Le ministre de l'Intérieur défend la loi sur la sécurité"]
EN = ["Government bans protests in the capital", "Journalists arrested after the report was published", "Police disperse an opposition march",
      "President dissolves parliament and calls elections", "Activists sentenced to five years for a post", "Court suspends the media law",
      "Students take to the streets against the reform", "NGO reports arbitrary arrests in the country", "Interior minister defends the security law"]


class LangCheckTest(unittest.TestCase):
    def test_single_headlines(self):
        self.assertEqual(langcheck.guess(FR[0]), "fr")
        self.assertEqual(langcheck.guess(EN[0]), "en")
        self.assertEqual(langcheck.guess("Задержаны журналисты в Москве"), "ru")
        self.assertEqual(langcheck.guess("اعتقال صحفيين في القاهرة"), "ar")
        self.assertEqual(langcheck.guess("بازداشت روزنامه‌نگاران در تهران پس از گزارش"), "fa")
        self.assertEqual(langcheck.guess("政府禁止抗议活动"), "zh")
        self.assertIsNone(langcheck.guess("Breaking: Kyiv"))

    def test_feed_in_another_language_is_reported(self):
        self.assertEqual(langcheck.feed_language(FR, "en"), {"configured": "en", "detected": "fr", "share": 1.0, "titles": 9})
        self.assertIsNone(langcheck.feed_language(FR, "fr"))
        self.assertIsNone(langcheck.feed_language(EN, "en"))
        self.assertIsNone(langcheck.feed_language(FR[:4], "en"))                 # too few headlines to tell
        self.assertIsNone(langcheck.feed_language(FR[:6] + EN[:3], "en"))        # a mixed feed is not misconfigured


    def test_ukrainian_routing(self):
        uk = "В Україні відкрили нові школи"
        ru = "В Москве открыли новые школы"
        shared = "Новини дня"
        self.assertEqual(langcheck.guess(uk.upper()), "uk")
        self.assertIsNone(langcheck.guess(shared))
        self.assertIsNone(langcheck.feed_language([uk, shared] * 10, "uk"))
        self.assertIsNone(langcheck.feed_language([shared] * 40 + [ru] * 8, "uk"))
        self.assertEqual(langcheck.feed_language([ru] * 10, "uk")["detected"], "ru")
        self.assertEqual(langcheck.feed_language([uk] * 10, "ru")["detected"], "uk")


    def test_polish(self):
        self.assertEqual(langcheck.guess("Rząd nie zgadza się na zmiany"), "pl")


if __name__ == "__main__":
    unittest.main()


def qualify_sources():
    import time
    from pipeline import sources
    from pipeline.util import http_get
    for url in ["https://www.ansa.it/sito/notizie/cronaca/cronaca_rss.xml", "https://www.ilpost.it/feed/", "https://www.radiosvoboda.org/api/zrqiteuuir", "https://www.pravda.com.ua/rss/", "https://hindi.news18.com/commonfeeds/v1/hin/rss/nation.xml", "https://www.amarujala.com/rss/india-news.xml"]:
        try:
            items = sources.parse_feed(http_get(url, timeout=10, retries=0))
            recent = [x for x in items if x["ts"] and 0 <= time.time() - x["ts"] < 86400]
            print("PROBE", url, len(recent), [x["title"][:35] for x in recent[:2]])
        except Exception as exc:
            print("PROBE", url, str(exc)[:60])


qualify_sources()
