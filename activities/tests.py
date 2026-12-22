import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from . import services
from .models import ActivityAttempt, Domain, WritingPrompt

ESSAY = (
    "Cloud computing lets companies rent servers and storage over the internet instead "
    "of buying their own hardware. This saves money because they only pay for what they "
    "use, and it lets teams grow quickly when demand rises. However, there is a risk, "
    "since sensitive data is stored outside the company, so strong security is important."
)
assert len(ESSAY.split()) >= services.MIN_WORDS

FAKE_FEEDBACK = {"strengths": ["Clear"], "improvements": ["Add an example"], "rewrite": "Better."}


class ServiceTests(TestCase):
    def test_apply_corrections_uses_first_suggestion_from_the_end(self):
        text = "I has a apple"
        issues = [
            {"offset": 2, "length": 3, "suggestions": ["have"]},
            {"offset": 6, "length": 1, "suggestions": ["an"]},
        ]
        self.assertEqual(services.apply_corrections(text, issues), "I have an apple")

    def test_apply_corrections_skips_overlaps_and_empty_suggestions(self):
        text = "abcdefghij"
        issues = [
            {"offset": 0, "length": 5, "suggestions": ["X"]},
            {"offset": 3, "length": 4, "suggestions": ["Y"]},   # overlaps the later one only
            {"offset": 8, "length": 1, "suggestions": []},
        ]
        out = services.apply_corrections(text, issues)
        self.assertEqual(out, "abcYhij")  # the overlapping earlier issue is skipped

    def test_grammar_score_scales_with_error_density(self):
        text = " ".join(["word"] * 100)
        self.assertEqual(services.grammar_score(text, 0), 100.0)
        self.assertEqual(services.grammar_score(text, 10), 70.0)
        self.assertEqual(services.grammar_score(text, 80), 0.0)

    def test_overall_rescales_when_grammar_missing(self):
        scores = {"Grammar": None, "Vocabulary Usage": 80, "Conciseness": 80, "Readability": 80}
        self.assertEqual(services.overall_score(scores), 80.0)

    def test_parse_feedback_handles_code_fences_and_junk(self):
        raw = '```json\n{"strengths": ["a", 3], "improvements": "oops", "rewrite": " hi "}\n```'
        fb = services.parse_feedback(raw)
        self.assertEqual(fb, {"strengths": ["a"], "improvements": [], "rewrite": "hi"})
        self.assertIsNone(services.parse_feedback("no json here"))
        self.assertIsNone(services.parse_feedback('{"strengths": [], "improvements": [], "rewrite": ""}'))

    def test_clean_text_removes_emoji(self):
        self.assertEqual(services.clean_text("  hello \U0001F600 world "), "hello  world")

    def test_normalize_issues_marks_spelling(self):
        matches = [{"offset": 0, "length": 3, "message": "typo",
                    "replacements": [{"value": "his"}, {"value": "hi"}],
                    "rule": {"issueType": "misspelling"}}]
        issues = services.normalize_issues("hii there", matches)
        self.assertEqual(issues[0]["type"], "spelling")
        self.assertEqual(issues[0]["text"], "hii")
        self.assertEqual(issues[0]["suggestions"], ["his", "hi"])


class ApiTests(TestCase):
    def setUp(self):
        call_command("seed_writing_prompts", verbosity=0)
        self.user = get_user_model().objects.create_user("tester", password="pw")
        self.client.force_login(self.user)
        self.prompt = WritingPrompt.objects.filter(domain__slug="cloud-computing").first()

    def post(self, payload, client=None):
        return (client or self.client).post(
            reverse("activities:write_submit"), data=json.dumps(payload),
            content_type="application/json")

    # --- auth / csrf ---------------------------------------------------
    def test_anonymous_gets_401(self):
        anon = Client()
        self.assertEqual(anon.get(reverse("activities:write_prompt") + "?domain=cloud-computing").status_code, 401)
        self.assertEqual(self.post({"prompt_id": self.prompt.id, "text": ESSAY}, anon).status_code, 401)

    def test_submit_requires_csrf_token(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.user)
        self.assertEqual(self.post({"prompt_id": self.prompt.id, "text": ESSAY}, strict).status_code, 403)

    def test_wrong_method_is_405(self):
        self.assertEqual(self.client.get(reverse("activities:write_submit")).status_code, 405)

    # --- prompt endpoint -----------------------------------------------
    def test_prompt_returns_question_from_domain(self):
        r = self.client.get(reverse("activities:write_prompt") + "?domain=cloud-computing")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["domain"], "Cloud Computing")
        self.assertTrue(body["question"])

    def test_prompt_exclude_avoids_repeat(self):
        url = reverse("activities:write_prompt") + "?domain=cloud-computing&exclude=%d" % self.prompt.id
        for _ in range(15):
            self.assertNotEqual(self.client.get(url).json()["id"], self.prompt.id)

    def test_prompt_single_question_domain_still_answers(self):
        d = Domain.objects.create(name="Solo", slug="solo")
        p = WritingPrompt.objects.create(domain=d, question="Only one?")
        r = self.client.get(reverse("activities:write_prompt") + "?domain=solo&exclude=%d" % p.id)
        self.assertEqual(r.json()["id"], p.id)

    def test_prompt_unknown_domain_404(self):
        self.assertEqual(self.client.get(reverse("activities:write_prompt") + "?domain=nope").status_code, 404)

    # --- submit ----------------------------------------------------------
    @patch("activities.services.generate_feedback", return_value=FAKE_FEEDBACK)
    @patch("activities.services.check_grammar", return_value=[
        {"offset": 0, "length": 5, "message": "m", "replacements": [{"value": "Cloud"}],
         "rule": {"issueType": "misspelling"}}])
    def test_submit_success_saves_attempt(self, _lt, _llm):
        r = self.post({"prompt_id": self.prompt.id, "text": ESSAY})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(set(body["scores"]), {
            "Readability", "Conciseness", "Tone and Sentiment", "Engagement",
            "Grammar", "Vocabulary Usage", "Persuasiveness"})
        self.assertTrue(0 <= body["overall"] <= 100)
        self.assertTrue(body["grammar_available"])
        self.assertEqual(len(body["issues"]), 1)
        self.assertEqual(body["ai_feedback"], FAKE_FEEDBACK)

        attempt = ActivityAttempt.objects.get(pk=body["attempt_id"])
        self.assertEqual(attempt.user, self.user)
        self.assertEqual(attempt.activity_type, "write")
        self.assertEqual(attempt.word_count, len(ESSAY.split()))
        self.assertEqual(attempt.overall, body["overall"])

    @patch("activities.services.generate_feedback", return_value=None)
    @patch("activities.services.check_grammar", return_value=None)
    def test_submit_survives_both_services_down(self, _lt, _llm):
        r = self.post({"prompt_id": self.prompt.id, "text": ESSAY})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertFalse(body["grammar_available"])
        self.assertIsNone(body["scores"]["Grammar"])
        self.assertIsNone(body["ai_feedback"])
        self.assertGreater(body["overall"], 0)
        self.assertEqual(body["corrected_text"], ESSAY)
        self.assertEqual(ActivityAttempt.objects.count(), 1)

    def test_submit_too_short_400_and_not_saved(self):
        r = self.post({"prompt_id": self.prompt.id, "text": "Too short."})
        self.assertEqual(r.status_code, 400)
        self.assertIn("at least", r.json()["error"])
        self.assertEqual(ActivityAttempt.objects.count(), 0)

    def test_submit_too_long_400(self):
        r = self.post({"prompt_id": self.prompt.id, "text": "word " * (services.MAX_WORDS + 1)})
        self.assertEqual(r.status_code, 400)

    def test_submit_bad_payloads(self):
        c = self.client
        url = reverse("activities:write_submit")
        self.assertEqual(c.post(url, data="not json", content_type="application/json").status_code, 400)
        self.assertEqual(c.post(url, data="[1,2]", content_type="application/json").status_code, 400)
        self.assertEqual(self.post({"text": ESSAY}).status_code, 400)                       # no prompt_id
        self.assertEqual(self.post({"prompt_id": 999999, "text": ESSAY}).status_code, 404)  # unknown prompt

    def test_seed_command_is_idempotent(self):
        before = WritingPrompt.objects.count()
        call_command("seed_writing_prompts", verbosity=0)
        self.assertEqual(WritingPrompt.objects.count(), before)
        self.assertEqual(before, 24)
