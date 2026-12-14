import json

from autodriver import context, settings
from tests.helpers import IsolatedTest

BASE = {"models": {"default": ["a"], "architect": "b"},
        "sprint": {"budget_tokens": 200000, "clean_stop_share": 0.85, "handoff_reserve_tokens": 40000}}


class SettingsTest(IsolatedTest):
    def write(self, name, data):
        path = self.tmp / name
        path.write_text(json.dumps(data))
        return path

    def test_local_override_replaces_one_role(self):
        loaded = settings.load(self.write("s.json", BASE), self.write("l.json", {"models": {"default": ["c"]}}))
        self.assertEqual(loaded.models_for(None), ["c"])
        self.assertEqual(loaded.models_for("architect"), ["b"])
        self.assertEqual(loaded.models_for("unknown"), ["c"])

    def test_missing_default_is_an_error(self):
        with self.assertRaises(settings.SettingsError):
            settings.load(self.write("s.json", {**BASE, "models": {"x": ["a"]}}), self.tmp / "none.json")

    def test_the_repository_settings_load(self):
        self.assertTrue(settings.load(local_path=self.tmp / "none.json").models_for(None))


class ContextTest(IsolatedTest):
    def test_brief_comes_first_then_rules_then_local(self):
        local = self.tmp / "prompts" / "coding"
        local.mkdir(parents=True)
        (local / "a.md").write_text("Private rule.")
        message = context.coding_message("THE BRIEF", )
        self.assertTrue(message.startswith("THE BRIEF"))
        self.assertLess(message.index("coding rules v1"), message.index("Private rule."))

    def test_root_prompt_has_the_hub_prompt(self):
        self.assertIn("root system prompt v1", context.root_prompt())
