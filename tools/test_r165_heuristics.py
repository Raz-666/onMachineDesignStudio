"""R165 heuristics: positive AND negative regression tests.

The R165 checker reported 17 findings that were static false alarms (wrapper
forwarding of {rawparams}, rename_existing aliases, G-code words, documented
mode values). The fix must accept exactly those patterns with evidence and keep
reporting real defects. Each acceptance below has a matching rejection.
"""
import unittest
from r165_doc_check import (is_documented_value, readable_params,
                            load_rename_aliases, load_value_evidence,
                            load_macro_sections, ROOT)


class ValueTokens(unittest.TestCase):
    def test_gcode_word_is_value(self):
        self.assertTrue(is_documented_value('S0', '', ''))

    def test_quoted_literal_in_source_is_value(self):
        src = "stamp_algorithm = 'ADAPTIVE' if x else 'LINEAR'"
        self.assertTrue(is_documented_value('ADAPTIVE', src, ''))

    def test_user_message_word_is_value(self):
        mac = 'RESPOND MSG="Default preset 1/8 SAVED: x | 2 overrides"'
        self.assertTrue(is_documented_value('SAVED', '', mac))

    def test_bare_word_outside_quotes_or_messages_is_rejected(self):
        # appears only as prose / unquoted text: no evidence, stays a finding
        self.assertFalse(is_documented_value('ADAPTIVE', 'ADAPTIVE=1 here', ''))

    def test_invented_token_is_rejected(self):
        src, mac = load_value_evidence()
        self.assertFalse(is_documented_value('ZZ_NOT_A_REAL_THING', src, mac))
        self.assertFalse(is_documented_value('NOSUCH_MACRO_9', src, mac))

    def test_message_word_does_not_leak_into_other_tokens(self):
        mac = 'RESPOND MSG="SAVED: done"'
        self.assertFalse(is_documented_value('SAVE', '', mac))


class Aliases(unittest.TestCase):
    def test_rename_existing_alias_is_known_command(self):
        self.assertIn('BASE_SET_VELOCITY_LIMIT', load_rename_aliases())

    def test_unrenamed_name_is_not_an_alias(self):
        self.assertNotIn('ZZ_NOT_A_REAL_THING', load_rename_aliases())


class ForwardedParams(unittest.TestCase):
    def setUp(self):
        self.real = load_macro_sections()

    def test_real_wrappers_are_accepted(self):
        # the seven documented call examples; each wrapper forwards {rawparams}
        cases = {'FLOW_CAL': ['MEASURE', 'TARGET', 'BASE'],
                 'PA_SD_RESULT': ['SEG'], 'RETRACT_SD_RESULT': ['BLOCK'],
                 'TEMP_SD_RESULT': ['BLOCK'], 'IRON_SD_RESULT': ['CARD']}
        for name, keys in cases.items():
            r = readable_params(name, self.real)
            for k in keys:
                self.assertIn(k, r, '%s should read %s via forwarding' % (name, k))

    def test_forwarded_key_the_callee_never_reads_is_rejected(self):
        macros = {'WRAP': '  CALLEE {rawparams}\n',
                  'CALLEE': '  {% set x = params.SEG %}\n'}
        self.assertIn('SEG', readable_params('WRAP', macros))
        self.assertNotIn('BLOCK', readable_params('WRAP', macros))

    def test_wrapper_without_forwarding_gets_no_keys(self):
        macros = {'WRAP': '  RESPOND MSG="no forwarding"\n',
                  'CALLEE': '  {% set x = params.SEG %}\n'}
        self.assertEqual(set(), readable_params('WRAP', macros))

    def test_forwarding_is_transitive_and_cycle_safe(self):
        macros = {'A': '  B {rawparams}\n', 'B': '  A {rawparams}\n  {% set y = params.X %}\n'}
        self.assertEqual({'X'}, readable_params('A', macros))

    def test_unknown_callee_is_ignored(self):
        macros = {'WRAP': '  NOT_DEFINED {rawparams}\n'}
        self.assertEqual(set(), readable_params('WRAP', macros))


if __name__ == '__main__':
    unittest.main()
