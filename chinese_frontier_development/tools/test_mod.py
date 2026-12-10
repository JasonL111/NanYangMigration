#!/usr/bin/env python3
"""Check the mod's script subset, state/eligibility model, and release isolation."""

import argparse
from dataclasses import dataclass
from decimal import Decimal
import json
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import tempfile
import unittest

from package_mod import ARCHIVE, MOD, build_archive, source_files, verify_archive

DECREES = {
    "cfd_frontier_settlement": ("state_migration_pull_mult", 200),
    "cfd_cultural_integration": ("state_assimilation_mult", 1000),
}
CHINA = "cfd_is_chinese_country"
TARGET = "cfd_can_target_state"
TOKEN = re.compile(r'"[^"\n]*"|#[^\n]*|\?=|[{}=]|[^\s{}=?#"]+|[^\s]')
OPTIONS = None


def script(path):
    text = path.read_text(encoding="utf-8-sig")
    tokens = iter(token for token in TOKEN.findall(text) if not token.startswith("#"))

    def block(nested=False):
        fields = []
        for key in tokens:
            if key == "}" and nested:
                return fields
            if re.fullmatch(r"[\w.:]+", key) is None:
                raise ValueError(f"{path}: invalid key {key!r}")
            op, value = next(tokens, None), next(tokens, None)
            if op not in ("=", "?=") or value in ("=", "?=", "}", None):
                raise ValueError(f"{path}: malformed assignment at {key}")
            fields.append((key, op, block(True) if value == "{" else value.strip('"')))
        if nested:
            raise ValueError(f"{path}: missing closing brace")
        return fields

    return block()


def fields(block):
    result = {}
    for key, operator, value in block:
        if operator != "=" or key in result:
            raise ValueError(f"Expected a single assignment to {key}")
        result[key] = value
    return result


@dataclass(frozen=True)
class Country:
    identity: str
    definition: str
    government: str = "monarchy"
    primary_cultures: tuple = ()


@dataclass(frozen=True)
class State:
    owner: Country
    incorporated: bool = True
    overseas: bool = False
    split_region: str = ""


class Conditions:
    """Evaluate only the predicate forms used here on supplied test scopes."""

    def __init__(self, triggers, central=None, issuer=None):
        self.triggers = triggers
        self.central = central
        self.issuer = issuer

    def all(self, block, scope):
        return all(self.evaluate(key, op, value, scope) for key, op, value in block)

    def evaluate(self, key, op, value, scope):
        if key == "AND":
            return self.all(value, scope)
        if key == "OR":
            return any(self.evaluate(k, o, v, scope) for k, o, v in value)
        if key == "custom_tooltip":
            return self.all([(k, o, v) for k, o, v in value if k != "text"], scope)
        if key == "trigger_if":
            (limit_key, _, limit), *body = value
            if limit_key != "limit":
                raise ValueError("Expected a conditional trigger limit")
            return not self.all(limit, scope) or self.all(body, scope)
        if key in self.triggers and value == "yes":
            return self.all(self.triggers[key], scope)
        if isinstance(scope, Country):
            if (key, op) == ("country_definition", "="):
                return scope.definition == value
            if (key, op, value) == ("has_global_variable", "=", "chinese_central_government"):
                return self.central is not None
            if (key, op, value) == ("global_var:chinese_central_government", "?=", "this"):
                return self.central is not None and scope.identity == self.central.identity
        if isinstance(scope, State):
            if (key, op) == ("owner", "?="):
                return self.all(value, scope.owner)
            if (key, op, value) == ("exists", "=", "scope:country"):
                return self.issuer is not None
            if (key, op, value) == ("owner", "=", "scope:country"):
                return scope.owner.identity == self.issuer.identity
        raise ValueError(f"Unsupported predicate or scope: {(key, op, value, scope)!r}")


def alpha_at(data, x, y, blocks_wide):
    offset = 128 + 16 * ((y // 4) * blocks_wide + (x // 4))
    first, second = data[offset:offset + 2]
    palette = [first, second]
    if first > second:
        palette.extend(((7 - step) * first + step * second) // 7 for step in range(1, 7))
    else:
        palette.extend(((5 - step) * first + step * second) // 5 for step in range(1, 5))
        palette.extend((0, 255))
    bits = int.from_bytes(data[offset + 2:offset + 8], "little")
    return palette[(bits >> (3 * ((y % 4) * 4 + (x % 4)))) & 7]


class ModTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.definitions = {
            key: fields(value)
            for key, value in fields(script(MOD / "common/decrees/cfd_decrees.txt")).items()
        }
        cls.triggers = fields(script(MOD / "common/scripted_triggers/cfd_conditions.txt"))
        cls.qing = Country("qing", "cd:CHI", primary_cultures=("han", "manchu"))

    def test_native_field_and_modifier_configuration(self):
        self.assertEqual(self.definitions.keys(), DECREES.keys())
        self.assertEqual(self.triggers.keys(), {CHINA, TARGET})
        for decree, (modifier, percentage) in DECREES.items():
            with self.subTest(decree=decree):
                data = self.definitions[decree]
                self.assertEqual(
                    data.keys(), {"texture", "country_trigger", "state_trigger", "modifier", "cost", "ai_weight"}
                )
                self.assertEqual(fields(data["country_trigger"]), {CHINA: "yes"})
                self.assertEqual(fields(data["state_trigger"]), {TARGET: "yes"})
                effects = fields(data["modifier"])
                self.assertEqual(effects.keys(), {modifier})
                self.assertEqual(Decimal(effects[modifier]) * 100, percentage)
                self.assertEqual(data["cost"], "50")
                self.assertEqual(fields(data["ai_weight"]), {"value": "0"})

    def test_country_eligibility(self):
        central = Country("central", "cd:TPG")
        cases = (
            (self.qing, None, True),
            (Country("republic", "cd:CHI", "presidential_republic"), None, True),
            (Country("socialist", "cd:CHI", "council_republic"), None, True),
            (Country("unrecognised-breakaway", "cd:DYN"), None, False),
            (central, central, True),
            (central, None, False),
            (Country("france", "cd:FRA"), central, False),
            (Country("diaspora", "cd:BRZ", primary_cultures=("brazilian", "han")), None, False),
        )
        for country, pointer, expected in cases:
            for decree in self.definitions.values():
                with self.subTest(country=country.identity, has_pointer=pointer is not None):
                    model = Conditions(self.triggers, central=pointer)
                    self.assertEqual(model.all(decree["country_trigger"], country), expected)

    def test_selected_state_and_revoke_model(self):
        domestic = State(self.qing)
        overseas = State(self.qing, incorporated=False, overseas=True)
        china_split = State(self.qing, split_region="split")
        foreign = State(Country("subject", "cd:GBR", primary_cultures=("han",)), split_region="split")
        central = Country("successor", "cd:TPG")
        other_successor = State(central)
        for name, decree in self.definitions.items():
            model = Conditions(self.triggers, central=central, issuer=self.qing)
            for state in domestic, overseas, china_split:
                self.assertTrue(model.all(decree["state_trigger"], state))
            for state in foreign, other_successor:
                self.assertFalse(model.all(decree["state_trigger"], state))
            no_issuer = Conditions(self.triggers, central=central)
            self.assertTrue(no_issuer.all(decree["state_trigger"], china_split))
            self.assertFalse(no_issuer.all(decree["state_trigger"], foreign))
            foreign_issuer = Conditions(self.triggers, central=central, issuer=foreign.owner)
            self.assertFalse(foreign_issuer.all(decree["country_trigger"], foreign.owner))
            self.assertFalse(foreign_issuer.all(decree["state_trigger"], china_split))

            # A native decree has a single State attachment. This exercise models
            # that contract and checks the loaded modifier set before and after.
            active = {china_split: {name}}
            modifiers = lambda state: {
                key: value
                for decree_id in active.get(state, ())
                for key, value in fields(self.definitions[decree_id]["modifier"]).items()
            }
            self.assertEqual(len(modifiers(china_split)), 1)
            for state in domestic, overseas, foreign:
                self.assertEqual(modifiers(state), {})
            active[china_split].remove(name)
            self.assertEqual(modifiers(china_split), {})

    def test_localization(self):
        tooltip_keys = set(re.findall(r"\btext\s*=\s*(cfd_\w+)",
                                      (MOD / "common/scripted_triggers/cfd_conditions.txt").read_text()))
        expected = set(DECREES) | {f"{name}_desc" for name in DECREES} | tooltip_keys
        for language in ("english", "simp_chinese"):
            path = MOD / "localization" / language / f"cfd_decrees_l_{language}.yml"
            self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"))
            header, *entries = path.read_text(encoding="utf-8-sig").splitlines()
            self.assertEqual(header, f"l_{language}:")
            parsed = [re.fullmatch(r' (cfd_\w+): "([^"]+)"', line) for line in entries]
            self.assertTrue(all(parsed))
            self.assertEqual(len(parsed), len(expected))
            self.assertEqual({match[1] for match in parsed}, expected)

    def test_dds_format_and_alpha(self):
        folder = "gfx/interface/icons/decree"
        for name, decree in self.definitions.items():
            self.assertEqual(decree["texture"], f"{folder}/{name}.dds")
            data = (MOD / decree["texture"]).read_bytes()
            self.assertEqual(data[:4], b"DDS ")
            header_size, _, height, width = unpack_from("<4I", data, 4)
            self.assertEqual((header_size, height, width), (124, 158, 158))
            self.assertEqual(data[84:88], b"DXT5")
            self.assertEqual(unpack_from("<I", data, 76)[0], 32)
            blocks_wide, blocks_high = (width + 3) // 4, (height + 3) // 4
            self.assertEqual(len(data), 128 + 16 * blocks_wide * blocks_high)
            for x, y in ((0, 0), (0, height - 1), (width - 1, 0), (width - 1, height - 1)):
                self.assertEqual(alpha_at(data, x, y, blocks_wide), 0)
            self.assertEqual(alpha_at(data, width // 2, height // 2, blocks_wide), 255)

    def test_metadata_and_runtime_independence(self):
        metadata = json.loads((MOD / ".metadata/metadata.json").read_text())
        self.assertEqual((metadata["id"], metadata["version"], metadata["supported_game_version"]),
                         (MOD.name, "1.0.0", "1.15.3"))
        self.assertEqual(metadata["relationships"], [])
        runtime = [
            path for path in source_files().values()
            if path.relative_to(MOD).parts[0] in ("common", ".metadata", "localization", "gfx")
        ]
        expected = {
            ".metadata/metadata.json",
            "common/decrees/cfd_decrees.txt",
            "common/scripted_triggers/cfd_conditions.txt",
            *(f"localization/{lang}/cfd_decrees_l_{lang}.yml" for lang in ("english", "simp_chinese")),
            *(decree["texture"] for decree in self.definitions.values()),
        }
        self.assertEqual({path.relative_to(MOD).as_posix() for path in runtime}, expected)
        for path in runtime:
            if path.suffix != ".dds":
                self.assertNotRegex(path.read_text(encoding="utf-8-sig"),
                                    r"\b(?:nym_|ocm_|ssr_|cie_)|replace_path|has_dlc(?:_feature)?")

    def test_archive_integrity_and_reproducibility(self):
        if OPTIONS.sources_only:
            self.skipTest("Requested source-only checks")
        extras = [path.relative_to(MOD).as_posix() for path in source_files().values()
                  if path.relative_to(MOD).parts[0] in ("docs", "tools")]
        self.assertCountEqual(extras, [
            "docs/CHANGELOG.md", "docs/DESIGN.md", "docs/NATIVE_SCRIPT_REFERENCE.md", "docs/VALIDATION.md",
            "tools/package_mod.py", "tools/test_mod.py",
        ])
        verify_archive(ARCHIVE)
        with tempfile.TemporaryDirectory() as tmp:
            rebuilt = Path(tmp) / ARCHIVE.name
            build_archive(rebuilt)
            self.assertEqual(ARCHIVE.read_bytes(), rebuilt.read_bytes())

    def test_native_snapshot(self):
        if OPTIONS.native is None:
            self.skipTest("Pass --native with the reference directories")
        digest, snapshot = OPTIONS.native
        manifest = json.loads((snapshot / "manifest.json").read_text())
        self.assertEqual(manifest["game_version"], "1.15.3")
        self.assertEqual(manifest["game_version_source"], "launcher-settings.json")
        vanilla = json.loads((snapshot / "common/decrees.json").read_text())
        modifiers = json.loads((snapshot / "common/modifier_types.json").read_text())
        self.assertFalse(vanilla.keys() & self.definitions.keys())
        mobility = vanilla["decree_promote_social_mobility"][1]
        self.assertIn("country_trigger", mobility)
        self.assertIn("state_trigger", mobility)
        self.assertNotIn("unlocking_technologies", mobility)
        self.assertEqual(vanilla["decree_emergency_relief"][1]["cost"], ["=", "50"])
        official_examples = ("decree_greener_grass_campaign", "decree_promote_national_values")
        modifier_log = (digest / "docs/modifiers.log").read_text(encoding="utf-8-sig")
        for (modifier, _), example in zip(DECREES.values(), official_examples):
            self.assertIn(modifier, vanilla[example][1]["modifier"][1])
            self.assertEqual(modifiers[modifier][1]["percent"], ["=", "yes"])
            self.assertIn(f"{modifier}:\n  Mask: state", modifier_log)
        targets = (digest / "docs/event_targets.log").read_text(encoding="utf-8-sig")
        for link in ("owner", "country_definition", "global_var", "decree_cost"):
            self.assertIn(f"### {link}\n", targets)
        journals = json.loads((snapshot / "common/journal_entries.json").read_text())
        self.assertIn('"global_var:chinese_central_government": ["?=", "this"]',
                      json.dumps(journals["je_reunify_china"]))

    def test_repository_change_scope(self):
        if OPTIONS.base is None:
            self.skipTest("Pass --base to check against a repository revision")
        git = lambda *args: subprocess.check_output(("git", "-C", str(MOD.parent), *args))
        edited = git("diff", "--name-only", "-z", OPTIONS.base).decode().strip("\0").split("\0")
        untracked = git("ls-files", "--others", "--exclude-standard", "-z").decode().strip("\0").split("\0")
        changed = set(edited + untracked) - {""}
        allowed = {
            "README.md", ARCHIVE.name, ARCHIVE.with_suffix(".zip.sha256").name,
            *(f"dev/{MOD.name}/art/{name}.svg" for name in DECREES),
            *source_files(),
        }
        self.assertFalse(changed - allowed, sorted(changed - allowed))
        baseline = git("show", f"{OPTIONS.base}:README.md")
        readme = (MOD.parent / "README.md").read_bytes()
        self.assertTrue(readme.startswith(baseline))
        self.assertIn("## 中华开拓 / Chinese Frontier Development".encode(), readme[len(baseline):])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources-only", action="store_true", help="Skip ZIP verification before packaging")
    parser.add_argument("--base", help="Git revision used to check isolation from the other mods")
    parser.add_argument("--native", nargs=2, type=Path, metavar=("DIGEST_1_15_3", "VANILLA_PARSED"),
                        help="Cross-check the exact-version engine docs and parsed vanilla snapshot")
    OPTIONS, args = parser.parse_known_args()
    unittest.main(argv=[__file__, *args], verbosity=2)
