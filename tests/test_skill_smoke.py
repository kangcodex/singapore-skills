"""Synthetic, offline behavior checks for published skill scripts."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_skill(skill, script):
    path = ROOT / "skills" / skill / "scripts" / script
    spec = importlib.util.spec_from_file_location(script.removesuffix(".py"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestSkillSmoke(unittest.TestCase):
    def test_air_quality_classifies_synthetic_psi(self):
        air = load_skill("air-quality-advisor-skill", "air_quality.py")
        payload = {"items": [{"readings": {"psi_twenty_four_hourly": {"national": "75"}}}]}
        self.assertEqual(air._psi_national(payload), 75)
        self.assertEqual(air._classify_psi(75)["band"], "moderate")

    def test_chef_reports_missing_and_invalid_parameters(self):
        chef = load_skill("sg-home-chef-skill", "sg_home_chef.py")
        complete, missing, errors = chef.check_params("", "invalid", "", "none", 2, 30)
        self.assertFalse(complete)
        self.assertEqual(missing, ["dish", "sourcing-track"])
        self.assertTrue(any("skill-level" in error for error in errors))
