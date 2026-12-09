import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

import fallback_openai_search as fallback
import post_process


class BusinessTierTest(unittest.TestCase):
    def test_merge_keeps_inheritance_unranked_and_retains_direct_notes(self):
        primary, inherited, other = fallback.TAXONOMY[:3]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            post_process.dump_json(out / "sib_augmented_web_based_as2biz.json", {
                "64500": {primary: "Direct - Website", inherited: "Inherit from AS64501"},
            })
            post_process.dump_json(out / "wiki_based_as2biz.json", {})
            web = out / "web.json"
            post_process.dump_json(web, {"64500": {"business_tiers": {
                "primary_business": [primary], "other_business": [], "note": None,
            }}})
            fb = out / "fallback_web_search"
            post_process.dump_json(fb / "org_classification_parsed.json", {"Org": [other]})
            post_process.dump_json(fb / "orgname2asn.json", {"Org": ["64502"]})
            tiers = fb / "asn_business_tiers.json"
            post_process.dump_json(tiers, {"64502": {
                "primary_business": [], "other_business": [other], "note": "Cannot rank.",
            }})
            post_process.stage_merge(SimpleNamespace(
                out_dir=out, date="2027-03", web_classification_llm="web",
                web_search_llm="fallback", wiki_classification_llm=None,
                structured_output=True, website_metadata=web, fallback_tiers=tiers))
            result = post_process.load_json(out / "as2biz-business-tiers.2027-03.json")["data"]
            self.assertEqual(result["64500"]["primary_business"], [primary])
            self.assertEqual(result["64500"]["unranked_business"], [inherited])
            self.assertEqual(result["64502"]["other_business"], [other])
            self.assertEqual(result["64502"]["note"], "Cannot rank.")

    def test_fallback_rejects_flat_response_for_new_requests(self):
        flat = {"output_text": json.dumps({"categories": [fallback.TAXONOMY[0]],
                                          "cannot_determine": False})}
        self.assertIsNone(fallback.parse_structured_result(flat)["parse_error"])
        self.assertIsNotNone(fallback.parse_structured_result(flat, require_tiers=True)["parse_error"])

    def test_fallback_note_and_tiers_survive_materialization(self):
        label = fallback.TAXONOMY[0]
        response = {"primary_business": [], "other_business": [label],
                    "note": "The evidence does not establish a principal operation.",
                    "cannot_determine": False}
        parsed = fallback.parse_structured_result(
            {"output_text": json.dumps(response)}, require_tiers=True)
        self.assertIsNone(parsed["parse_error"])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            org = "Example (US)"
            fallback.write_parsed_outputs(
                orgs=[org], orgname2asn={org: ["64500"]},
                cache={fallback.sha1_text(org): {"done": True, "parsed_categories": [label],
                                               "business_tiers": parsed["business_tiers"]}},
                raw_out_path=out / "raw.json", parsed_org_out_path=out / "org.json",
                parsed_asn_out_path=out / "asn.json")
            self.assertEqual(post_process.load_json(out / "asn_business_tiers.json")["64500"],
                             response)
