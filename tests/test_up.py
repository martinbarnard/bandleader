"""up.py: what it asks Docker for and what it writes, without Docker."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import up


class Up(unittest.TestCase):
    def test_env_is_filled_in_but_never_overrides(self):
        home = Path('/home/x')
        env = up.compose_env({'SINGING_DATA_DIR': '/data/s', 'BREEZE2_UID': '7'}, home, (501, 20))
        self.assertEqual(env['HOME'], str(home))                              # Windows has none
        self.assertEqual(env['SINGING_DATA_DIR'], '/data/s')
        self.assertEqual(env['BREEZE2_MODEL_DIR'], str(home / '.cache' / 'breezetts2'))
        self.assertEqual((env['SINGING_UID'], env['SINGING_GID'], env['BREEZE2_UID']), ('501', '20', '7'))
        self.assertNotIn('SINGING_UID', up.compose_env({}, home, None))       # no user numbers on Windows

    def test_env_covers_every_folder_compose_asks_for(self):
        text = (up.ROOT / 'compose.yaml').read_text()
        for key in up.folders(Path('/h')):
            self.assertIn('${' + key + ':-', text)

    def test_which_services_start(self):
        self.assertEqual(up.to_start(set(), True), ['singing', 'breeze2'])
        self.assertEqual(up.to_start(set(), False), ['singing'])              # no card: no voice explorer
        self.assertEqual(up.to_start(set(), True, voices=False), ['singing'])
        self.assertEqual(up.to_start({'singing'}, True), ['breeze2'])         # one already running is left alone
        self.assertEqual(up.to_start({'singing', 'breeze2'}, True), [])

    def test_singer_conf(self):
        self.assertEqual(up.singer_conf({}, True), {'url': 'http://localhost:8001', 'voices': 'http://localhost:8000/mcp'})
        self.assertEqual(up.singer_conf({'SINGING_PORT': '9001'}, False), {'url': 'http://localhost:9001'})


if __name__ == '__main__':
    unittest.main()
