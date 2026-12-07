import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import gemini_utils


class GeminiConfigurationTests(unittest.TestCase):
    def test_standard_key_needs_no_custom_base_url(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
            self.assertEqual(gemini_utils._client_options(), {"api_key": "test-key"})

    def test_legacy_workshop_configuration_remains_supported(self):
        environment = {
            "GEMINI_WORKSHOP_API_KEY": "legacy-test-key",
            "GEMINI_WORKSHOP_BASE_URL": "https://example.test/gemini",
        }
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(
                gemini_utils._client_options(),
                {
                    "api_key": "legacy-test-key",
                    "http_options": {
                        "api_version": "v1alpha",
                        "base_url": environment["GEMINI_WORKSHOP_BASE_URL"],
                    },
                },
            )

    def test_missing_key_has_actionable_error(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "GEMINI_API_KEY"):
                gemini_utils._client_options()

    def test_analysis_keeps_at_and_asterisk_glyphs(self):
        client = Mock()
        client.models.generate_content.return_value = SimpleNamespace(
            text=(
                '{"style":"clean","glyphs":['
                '{"char":"@","bbox":[0.1,0.2,0.3,0.4]},'
                '{"char":"*","bbox":[0.4,0.2,0.6,0.4]},'
                '{"char":"%","bbox":[0.6,0.2,0.8,0.4]},'
                '{"char":"#","bbox":[0.8,0.2,1.2,0.4]}]}'
            )
        )
        with patch.object(gemini_utils, "_get_client", return_value=client):
            result = gemini_utils.analyze_handwriting(b"image")

        self.assertEqual([glyph["char"] for glyph in result["glyphs"]], ["@", "*"])

    def test_symbol_regeneration_prompt_uses_symbol_hint(self):
        client = Mock()
        client.models.generate_content.return_value = SimpleNamespace(parts=[])
        with patch.object(gemini_utils, "_get_client", return_value=client):
            self.assertIsNone(gemini_utils.generate_missing_glyph("@", "", []))

        prompt = client.models.generate_content.call_args.kwargs["contents"][0]
        self.assertIn("The character must be a symbol", prompt)


if __name__ == "__main__":
    unittest.main()
