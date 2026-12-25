import json
from pathlib import Path
import tempfile
import unittest
from lint import load_glossary,mask_inline,run,scan
from sources import accepted

RULES=[{'id':'case','kind':'case','term':'Meadow CLI','preferred':'Meadow CLI'},{'id':'retired','kind':'forbidden','term':'whitelist','preferred':'allowlist'}]

class LintTests(unittest.TestCase):
    def test_case_rule_preserves_canonical_spelling(self):
        found,_,_=scan('Meadow CLI and Meadow cli.\n',RULES)
        self.assertEqual(len(found),1);self.assertEqual(found[0]['observed'],'Meadow cli')
    def test_whole_word_rule_does_not_match_substrings(self):
        found,_,_=scan('whitelisted whitelist whitelisting\n',RULES)
        self.assertEqual(len(found),1);self.assertEqual(found[0]['column'],13)
    def test_balanced_inline_code_is_masked(self):
        found,_,_=scan('Use `whitelist` then whitelist.\n',RULES)
        self.assertEqual(len(found),1);self.assertEqual(found[0]['column'],22)
    def test_long_inline_delimiters_preserve_inner_backtick(self):
        self.assertEqual(mask_inline('``whitelist ` data``'), ' '*20)
    def test_fenced_body_is_excluded(self):
        found,issues,skipped=scan('~~~~\nwhitelist\n~~~\nwhitelist\n~~~~\nwhitelist\n',RULES)
        self.assertEqual(len(found),1);self.assertEqual(found[0]['line'],6);self.assertEqual(skipped,5);self.assertFalse(issues)
    def test_unclosed_fence_is_a_review_item(self):
        found,issues,_=scan('```text\nwhitelist\n',RULES)
        self.assertFalse(found);self.assertEqual(issues[0]['reason'],'unclosed_fence')
    def test_crlf_and_character_column(self):
        found,_,_=scan('Header\r\n  whitelist\r\n',RULES)
        self.assertEqual((found[0]['line'],found[0]['column']),(2,3))
    def test_unmatched_inline_backtick_stays_prose(self):
        found,_,_=scan('`whitelist is unmatched\n',RULES);self.assertEqual(len(found),1)
    def test_duplicate_rule_id_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'g.json';path.write_text(json.dumps([RULES[0],RULES[0]]))
            with self.assertRaises(ValueError):load_glossary(path)
    def test_output_is_not_overwritten(self):
        root=Path(__file__).parent.parent
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'out';run(root/'fixtures/pages.json',root/'glossary.json',out);before=(out/'report.json').read_bytes()
            with self.assertRaises(FileExistsError):run(root/'fixtures/pages.json',root/'glossary.json',out)
            self.assertEqual((out/'report.json').read_bytes(),before)
    def test_boolean_http_status_is_not_accepted(self):
        self.assertFalse(accepted(dict(status='completed',success=True,http_status=True,truncated=False)))

if __name__=='__main__':unittest.main()
