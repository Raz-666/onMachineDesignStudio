#!/usr/bin/env python3
"""Exercise the exact update.sh restart function with a fake curl transport."""
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
text = (ROOT / 'update.sh').read_text()
function = text[text.index('r2_request_firmware_restart() {'):text.index('\necho "[i] sending FIRMWARE_RESTART', text.index('r2_request_firmware_restart() {'))]


def run(responses):
    # Responses are consumed by a fake executable, preserving command substitution
    # semantics: the number of POST attempts is recorded outside the shell.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td); counter = root / 'calls'; counter.write_text('')
        fake = root / 'curl'
        choices = ' '.join("'%s:%s'" % r for r in responses)
        fake.write_text('''#!/usr/bin/env bash
n=$(wc -l < "$CALLS")
printf '%%s\\n' "$*" >> "$CALLS"
replies=(%s)
r=${replies[$n]:-000:99}
printf '%%s' "${r%%:*}"
exit "${r#*:}"
''' % choices)
        fake.chmod(0o755)
        shell = '''export PATH="$FAKE:$PATH" CALLS="$FAKE/calls" MOONRAKER=http://example.invalid
''' + function + '''
if r2_request_firmware_restart; then echo OK; else echo UNCERTAIN; fi
'''
        p = subprocess.run(['bash', '-c', shell], text=True, capture_output=True,
                           env={'FAKE': str(root), 'PATH': '/usr/bin:/bin'}, check=True)
        return p.stdout.strip(), counter.read_text().splitlines()


class RestartTest(unittest.TestCase):
    def test_ack_only_one_post(self):
        for status in ('200', '204'):
            state, calls = run([(status, 0)])
            self.assertEqual(state, 'OK'); self.assertEqual(len(calls), 1)
            self.assertIn('/printer/firmware_restart', calls[0])

    def test_only_explicit_unsupported_endpoint_allows_legacy_fallback(self):
        for status in ('404', '405'):
            state, calls = run([(status, 0), ('200', 0)])
            self.assertEqual(state, 'OK'); self.assertEqual(len(calls), 2)
            self.assertIn('/printer/gcode/script', calls[1])

    def test_timeout_disconnect_or_server_error_never_retries(self):
        for response in [('000', 28), ('000', 7), ('000', 52), ('500', 0), ('403', 0)]:
            with self.subTest(response=response):
                state, calls = run([response, ('200', 0)])
                self.assertEqual(state, 'UNCERTAIN'); self.assertEqual(len(calls), 1)

    def test_failed_fallback_never_retries(self):
        state, calls = run([('404', 0), ('000', 28), ('200', 0)])
        self.assertEqual(state, 'UNCERTAIN'); self.assertEqual(len(calls), 2)

if __name__ == '__main__': unittest.main()
