"""Keep native translation paths and interpolation fields in sync."""
import json
import string
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1] / "custom_components" / "family_pickup_planner"


def leaves(value, path=()):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from leaves(child, (*path, key))
    else:
        yield path, value


class TranslationTests(unittest.TestCase):
    def test_native_translations(self):
        base, en, de = [
            json.loads((ROOT / path).read_text(encoding="utf-8"))
            for path in ("strings.json", "translations/en.json", "translations/de.json")
        ]
        self.assertEqual(base, en)
        source, translated = dict(leaves(base)), dict(leaves(de))
        self.assertEqual(source.keys(), translated.keys())
        for path, value in source.items():
            with self.subTest(path=path):
                self.assertIsInstance(value, str)
                self.assertIsInstance(translated[path], str)
                self.assertTrue(translated[path].strip())
                fields = lambda text: sorted(
                    field for _, field, _, _ in string.Formatter().parse(text)
                    if field is not None
                )
                self.assertEqual(fields(value), fields(translated[path]))
