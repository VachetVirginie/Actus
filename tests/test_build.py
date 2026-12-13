"""Tests hors réseau des règles éditoriales et de sécurité."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from zoneinfo import ZoneInfo

SPEC = importlib.util.spec_from_file_location("journal", Path(__file__).resolve().parents[1] / "scripts/build.py")
b = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = b
SPEC.loader.exec_module(b)


def article(media, rank=0, title="Budget parlement adoption décision"):
    return b.Article(title, "Résumé", "https://example.org/" + media + str(rank), media, media, rank, b.tokens(title))


def draft():
    return {"titre": "Édition de test", "bref": "Un fait documenté. Un contexte documenté.", "points": [{"label": label, "texte": "Texte de test."} for label in ("Les faits", "Le contexte", "La suite")], "retenir": "Une décision documentée."}


def fiche():
    return {"id": 1, "date": datetime.now(ZoneInfo("Europe/Paris")).date().isoformat(), "rubrique": "Tech", "score": 7, **draft(), "sources": [{"nom": "Exemple", "url": "https://example.org/?a=1&b=2"}]}


class JournalTests(unittest.TestCase):
    def test_multiple_media_always_first(self):
        solo = b.Group([article("a", n) for n in range(5)], set())
        plural = b.Group([article("b", 10), article("c", 10)], set())
        self.assertGreater(solo.score, plural.score)
        self.assertGreater(plural.priority, solo.priority)

    def test_tokens_cluster_dedup(self):
        self.assertIn("décision", b.tokens("The décision avec parlement"))
        self.assertNotIn("avec", b.tokens("The décision avec parlement"))
        a = article("a")
        groups = b.cluster([a, a, article("b"), article("c", title="Processeur nouvelle puce informatique")])
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0].sources_count, 2)
        self.assertEqual(groups[0].score, 8)
        self.assertEqual(b.media_identity("https://www.lemonde.fr/pixels/rss_full.xml", "Pixels"), ("lemonde", "Le Monde"))

    def test_missing_key_before_network(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True), patch.object(b, "urlopen", side_effect=AssertionError("réseau interdit")):
            self.assertEqual(b.run(Path(directory)), 1)

    def test_render_only_is_offline_and_idempotent(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True), patch.object(b, "urlopen", side_effect=AssertionError("réseau interdit")):
            root = Path(directory)
            b.save(root / "data/fiches.json", [fiche()])
            before = (root / "data/fiches.json").read_bytes()
            self.assertEqual(b.run(root, render_only=True), 0)
            self.assertTrue((root / "docs/fiches/001.html").exists())
            first = (root / "docs/index.html").read_bytes()
            self.assertEqual(b.run(root, render_only=True), 0)
            self.assertEqual(before, (root / "data/fiches.json").read_bytes())
            self.assertEqual(first, (root / "docs/index.html").read_bytes())

    def test_html_injection_and_urls(self):
        f = fiche()
        f["titre"] = '<script>alert("x")</script>'
        f["sources"].append({"nom": "Piège", "url": "javascript:alert(1)"})
        with tempfile.TemporaryDirectory() as directory:
            b.render([f], Path(directory))
            output = (Path(directory) / "fiches/001.html").read_text()
            self.assertNotIn('<script>alert(', output)
            self.assertIn('&lt;script&gt;', output)
            self.assertNotIn('javascript:', output)
            self.assertIn('?a=1&amp;b=2', output)
            self.assertIn('lang="fr"', output)
            self.assertIn('href="#contenu"', output)

    def test_invalid_draft_rejected(self):
        self.assertEqual(b.validate_draft(draft())["titre"], "Édition de test")
        value = draft()
        value["points"] = []
        with self.assertRaises(ValueError):
            b.validate_draft(value)

    def test_retry_headers_and_json_extraction(self):
        from io import BytesIO
        response = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "```json\n" + json.dumps(draft()) + "\n```"}]}}]}
        requests = []
        def fetch(request, **kwargs):
            requests.append(request)
            if len(requests) == 1:
                raise HTTPError(request.full_url, 429, "quota", {}, BytesIO())
            return BytesIO(json.dumps(response).encode())
        with patch.object(b, "urlopen", side_effect=fetch), patch.object(b.time, "sleep") as sleep:
            result = b.Gemini("local-test-key", "gemini-2.5-flash").write(b.Group([article("a")], set()))
        self.assertEqual(result["titre"], "Édition de test")
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0].get_header("X-goog-api-key"), "local-test-key")
        self.assertNotIn("local-test-key", requests[0].full_url)
        self.assertIn(unittest.mock.call(15), sleep.call_args_list)

    def test_collection_dates_limits_and_html(self):
        import feedparser
        from io import BytesIO
        now = b.datetime(2026, 12, 13, 12, tzinfo=b.timezone.utc)
        entries = []
        for number in range(45):
            date = '<pubDate>Sat, 12 Dec 2026 10:00:00 GMT</pubDate>' if number == 1 else ''
            if number == 2:
                date = '<pubDate>Fri, 11 Dec 2026 01:00:00 GMT</pubDate>'
            entries.append(f'<item><title>Décision parlement budget numéro {number}</title><link>https://example.org/{number}</link><description>&lt;b&gt;Résumé&lt;/b&gt;</description>{date}</item>')
        xml = ('<?xml version="1.0"?><rss version="2.0"><channel><title>Test</title><link>https://example.org</link><description>Test</description>' + ''.join(entries) + '</channel></rss>').encode()
        with patch.object(b, "urlopen", return_value=BytesIO(xml)):
            articles = b.fetch_articles('https://www.lemonde.fr/politique/rss_full.xml', now)
        self.assertEqual(len(articles), 39)
        self.assertEqual(articles[0].resume, 'Résumé')
        self.assertEqual(articles[0].source, 'Le Monde')
        self.assertIn('https://example.org/1', [a.lien for a in articles])
        self.assertNotIn('https://example.org/2', [a.lien for a in articles])
        with patch.object(b, "urlopen", return_value=BytesIO(b'<broken')):
            self.assertEqual(b.fetch_articles('https://example.org/rss', now), [])

    def test_partial_failures_keep_other_fiches(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'GEMINI_API_KEY': 'local-test-key'}):
            root = Path(directory)
            (root / 'sources.json').write_text(json.dumps({'Tech': ['https://example.org/rss']}))
            articles = [article('a'), article('b'), article('c', title='Processeur nouvelle puce informatique'), article('d', title='Processeur nouvelle puce informatique')]
            with patch.object(b, 'resolve_model', return_value='gemini-2.5-flash'), patch.object(b, 'fetch_articles', return_value=articles), patch.object(b.Gemini, 'write', side_effect=[ValueError('échec simulé'), draft()]):
                self.assertEqual(b.run(root), 0)
            stored = json.loads((root / 'data/fiches.json').read_text())
            self.assertEqual(len(stored), 1)
            self.assertEqual(stored[0]['id'], 1)
            with patch.object(b.Gemini, 'write', side_effect=AssertionError('API interdite')):
                self.assertEqual(b.run(root, render_only=True), 0)

    def test_http_diagnostic_never_exposes_body_or_key(self):
        from io import BytesIO
        body = {"error": {"message": "local-test-key must stay private", "status": "INVALID_ARGUMENT", "details": [{"reason": "API_KEY_INVALID"}]}}
        error = HTTPError("https://example.org", 400, "bad request", {}, BytesIO(json.dumps(body).encode()))
        with patch.object(b, "urlopen", side_effect=error):
            with self.assertRaises(b.GeminiHTTPError) as raised:
                b.Gemini("local-test-key", "gemini-2.5-flash").write(b.Group([article("a")], set()))
        self.assertIn("HTTP 400", str(raised.exception))
        self.assertIn("API_KEY_INVALID", str(raised.exception))
        self.assertNotIn("local-test-key", str(raised.exception))
        self.assertNotIn("must stay private", str(raised.exception))

    def test_model_selection_uses_accessible_models(self):
        from io import BytesIO
        response = {"models": [{"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]}]}
        with patch.object(b, "urlopen", return_value=BytesIO(json.dumps(response).encode())):
            self.assertEqual(b.resolve_model("local-test-key", "gemini-2.5-flash", True), "gemini-3.5-flash-lite")
        with patch.object(b, "urlopen", return_value=BytesIO(json.dumps(response).encode())):
            with self.assertRaises(b.DraftError):
                b.resolve_model("local-test-key", "explicit-model", False)

    def test_generation_404_falls_back_without_repeating_retired_model(self):
        from io import BytesIO
        response = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(draft())}]}}]}
        requests = []
        def fetch(request, **kwargs):
            requests.append(request.full_url)
            if len(requests) == 1:
                raise HTTPError(request.full_url, 404, "retired", {}, BytesIO(b'{"error":{"status":"NOT_FOUND"}}'))
            return BytesIO(json.dumps(response).encode())
        with patch.object(b, "urlopen", side_effect=fetch), patch.object(b, "resolve_model", return_value="gemini-2.5-flash-lite") as resolve, patch.object(b.time, "sleep"):
            client = b.Gemini("local-test-key", "gemini-2.5-flash", allow_fallback=True)
            self.assertEqual(client.write(b.Group([article("a")], set()))["titre"], "Édition de test")
        self.assertIn("gemini-2.5-flash-lite:generateContent", requests[-1])
        self.assertEqual(resolve.call_args.args[-1], {"gemini-2.5-flash"})

    def test_title_limit_keeps_fiche_and_full_summary(self):
        for title in ["La décision du parlement sur le budget " * 3, "é" * 70, "x" * 71, "e\u0301" * 70, "Budget " + "a" * 62 + " suite"]:
            with self.subTest(title=title):
                value = draft()
                value["titre"] = title
                result = b.validate_draft(value)
                self.assertLessEqual(len(result["titre"]), 70)
                self.assertTrue(result["titre"])
                self.assertEqual(result["bref"], draft()["bref"])
        self.assertEqual(b.short_title("é" * 70), "é" * 70)
        result = b.short_title("La décision du parlement sur le budget " * 3)
        self.assertTrue(result.endswith("…"))
        self.assertTrue(("La décision du parlement sur le budget " * 3).startswith(result[:-1] + " "))

    def test_selection_rejects_solo_opinion_and_shopping(self):
        solid = [article('a'), article('b')]
        solo = [article('c', title='Un joueur recommence son jeu favori')]
        opinion = article('d', title='Édito : le budget parlement adoption décision')
        shopping = article('e', title='La meilleure voiture électrique du marché')
        groups = b.select_groups(solid + solo + [opinion, shopping], 'Tech')
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].sources_count, 2)
        self.assertNotIn(opinion, groups[0].articles)
        self.assertEqual(b.select_groups(solo, 'Tech'), [])

    def test_retired_fiche_keeps_url_but_not_archive(self):
        retired = fiche()
        retired.update(statut='retiree', titre='Ancien sujet sans intérêt')
        with tempfile.TemporaryDirectory() as directory:
            b.render([retired], Path(directory))
            home = (Path(directory) / 'index.html').read_text()
            detail = (Path(directory) / 'fiches/001.html').read_text()
            self.assertNotIn('Ancien sujet sans intérêt', home)
            self.assertIn('retirée de la sélection', detail)
            self.assertNotIn('data-export-tiktok', detail)

    def test_morning_evening_additions_are_merged_without_rewriting(self):
        class Clock(datetime):
            current = datetime(2026, 12, 13, 8, tzinfo=ZoneInfo('Europe/Paris'))
            @classmethod
            def now(cls, tz=None):
                return cls.current.astimezone(tz) if tz else cls.current.replace(tzinfo=None)
        morning = [article('a'), article('b')]
        evening = morning + [article('c', title='Cyberattaque banque données clients'), article('d', title='Cyberattaque banque données clients')]
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'GEMINI_API_KEY': 'local-test-key'}), patch.object(b, 'datetime', Clock):
            root = Path(directory)
            (root / 'sources.json').write_text(json.dumps({'Tech': ['https://example.org/rss']}))
            with patch.object(b, 'resolve_model', return_value='gemini-2.5-flash') as resolve, patch.object(b.Gemini, 'write', side_effect=lambda group: draft()) as write:
                with patch.object(b, 'fetch_articles', return_value=morning):
                    self.assertEqual(b.run(root), 0)
                Clock.current = Clock.current.replace(hour=18)
                with patch.object(b, 'fetch_articles', return_value=evening):
                    self.assertEqual(b.run(root), 0)
                stored = json.loads((root / 'data/fiches.json').read_text())
                self.assertEqual([f['id'] for f in stored], [1, 2])
                self.assertEqual([f['edition'] for f in stored], ['matin', 'soir'])
                before = (root / 'data/fiches.json').read_bytes()
                with patch.object(b, 'fetch_articles', return_value=evening):
                    self.assertEqual(b.run(root), 0)
                self.assertEqual(before, (root / 'data/fiches.json').read_bytes())
                expanded = evening + [article('e')]
                with patch.object(b, 'fetch_articles', return_value=expanded):
                    self.assertEqual(b.run(root), 0)
                stored = json.loads((root / 'data/fiches.json').read_text())
                self.assertEqual(stored[0]['couverture']['medias'], 3)
                self.assertEqual(stored[0]['score'], 12)
                self.assertEqual(stored[0]['bref'], draft()['bref'])
                self.assertEqual(write.call_count, 2)
                self.assertEqual(resolve.call_count, 2)

    def test_no_new_topic_does_not_consume_gemini(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'GEMINI_API_KEY': 'local-test-key'}):
            root = Path(directory)
            (root / 'sources.json').write_text(json.dumps({'Tech': ['https://example.org/rss']}))
            with patch.object(b, 'fetch_articles', return_value=[article('a')]), patch.object(b, 'resolve_model', side_effect=AssertionError('Gemini interdit')):
                self.assertEqual(b.run(root), 0)
            self.assertTrue((root / 'docs/index.html').exists())

    def test_rerun_does_not_fill_lower_ranked_topics(self):
        headlines = ['Budget parlement adoption décision', 'Cyberattaque banque données clients', 'Satellite spatial mission européenne', 'Vaccination recherche épidémie scientifique']
        articles = [article(str(n) + media, title=title) for n, title in enumerate(headlines) for media in ('a', 'b')]
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'GEMINI_API_KEY': 'local-test-key'}):
            root = Path(directory)
            (root / 'sources.json').write_text(json.dumps({'Tech': ['https://example.org/rss']}))
            with patch.object(b, 'fetch_articles', return_value=articles), patch.object(b, 'resolve_model', return_value='gemini-2.5-flash'), patch.object(b.Gemini, 'write', side_effect=lambda group: draft()) as write:
                self.assertEqual(b.run(root), 0)
                self.assertEqual(b.run(root), 0)
            self.assertEqual(write.call_count, 3)
            self.assertEqual(len(json.loads((root / 'data/fiches.json').read_text())), 3)

    def test_tracking_links_are_one_observation(self):
        a, other = article('a'), article('a')
        other.lien += '?utm_source=newsletter#suivi'
        self.assertEqual(len(b.cluster([a, other])[0].articles), 1)
        self.assertEqual(b.canonical_url('https://www.example.org/article?id=12&utm_campaign=test#top'), 'https://example.org/article?id=12')

    def test_new_rubriques_are_visible_even_when_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            b.render([], Path(directory))
            home = (Path(directory) / 'index.html').read_text()
            self.assertIn('Écologie', home)
            self.assertIn('Politique européenne', home)
            self.assertTrue((Path(directory) / 'rubriques/ecologie.html').exists())
            self.assertTrue((Path(directory) / 'rubriques/politique-europeenne.html').exists())

    def test_latest_day_hero(self):
        old, recent = fiche(), fiche()
        old.update(id=1, date="2020-01-01", score=999, titre="Ancienne une")
        recent.update(id=2, titre="Nouvelle une")
        with tempfile.TemporaryDirectory() as directory:
            b.render([old, recent], Path(directory))
            output = (Path(directory) / "index.html").read_text()
            self.assertIn('<h3>Nouvelle une</h3>', output)
            self.assertNotIn('<h3>Ancienne une</h3>', output)


if __name__ == "__main__":
    unittest.main()
