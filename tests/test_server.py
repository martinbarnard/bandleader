"""Checks for the parts of the server that do not need a browser or a model. Run: python3 -m unittest -v"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server as S

CODE = '''setcpm(120/4)
const kick = s("bd*4")
const hats = s("hh*8").gain(0.4)
const intro = stack(kick)
const main = stack(kick, hats)
arrange([4, intro], [8, main])
'''


class Helpers(unittest.TestCase):
    def test_sections_and_length(self):
        self.assertEqual(S.section_list(CODE), 'intro 1-4, main 5-12')
        self.assertEqual(S.total_bars(CODE), 12)
        self.assertEqual(S.total_bars('s("bd")'), 0)

    def test_ranges(self):
        self.assertEqual(S.ranges([2, 3, 4, 9]), '2-4, 9')
        self.assertEqual(S.ranges([7]), '7')
        self.assertEqual(S.ranges([]), '')

    def test_marks_are_described(self):
        text = S.selected_line({'targets': [{'part': 'kick', 'sounds': ['bd'], 'lines': [2], 'bars': [1, 2], 'where': 'intro'}]})
        self.assertIn('part "kick"', text)
        self.assertIn('bars 1-2 [intro]', text)
        self.assertIn('not marked', S.selected_line({}))

    def test_edits_apply_once(self):
        reply = '<<<<<<< SEARCH\nconst hats = s("hh*8").gain(0.4)\n=======\nconst hats = s("hh*4").gain(0.2)\n>>>>>>> REPLACE\nSUMMARY: sparser hats'
        new, problem = S.apply_edits(CODE, reply)
        self.assertIsNone(problem)
        self.assertIn('s("hh*4").gain(0.2)', new)

    def test_edits_refuse_ambiguous_or_missing(self):
        twice = '<<<<<<< SEARCH\nkick\n=======\nsnare\n>>>>>>> REPLACE'
        self.assertIn('must appear exactly once', S.apply_edits(CODE, twice)[1])
        self.assertIn('no edit blocks', S.apply_edits(CODE, 'I changed the hats.')[1])


class Packs(unittest.TestCase):
    def test_pack_names(self):
        self.assertEqual(S.normalise_ref("'github:user/repo')"), 'github:user/repo')
        self.assertEqual(S.normalise_ref('https://github.com/user/repo.git'), 'github:user/repo')
        self.assertEqual(S.normalise_ref('https://example.org/x/strudel.json'), 'https://example.org/x/strudel.json')
        for bad in ('user/repo', 'http://example.org/a.json', 'file:///etc/passwd', 'github:../x'):
            with self.assertRaises(ValueError, msg=bad):
                S.normalise_ref(bad)

    def test_packs_are_found_in_a_request(self):
        text = "add some breaks from here: samples('github:torenuk/breaks') and https://github.com/a/b please"
        self.assertEqual(S.PACK_REF.findall(text), ['github:torenuk/breaks', 'https://github.com/a/b'])

    def test_permission_rule_paths(self):
        from pathlib import PurePosixPath, PureWindowsPath
        self.assertEqual(S.rule_path(PurePosixPath('/home/a/b/work.js')), '//home/a/b/work.js')
        self.assertEqual(S.rule_path(PureWindowsPath('C:/Users/a/b/work.js')), '//c/Users/a/b/work.js')

    def test_sample_map_forms(self):
        m = {'_base': 'https://x.org/s/', 'bd': ['a.wav', 'b.wav'], 'one': 'c.wav', 'piano': {'c3': 'p1.wav', 'e3': ['p2.wav']}}
        got = S.map_sounds(m, m['_base'])
        self.assertEqual(got['bd'], ['https://x.org/s/a.wav', 'https://x.org/s/b.wav'])
        self.assertEqual(got['one'], ['https://x.org/s/c.wav'])
        self.assertEqual(len(got['piano']), 2)
        self.assertNotIn('_base', got)


class Prompts(unittest.TestCase):
    def test_save_and_load_round_trip(self):
        import tempfile
        old = S.PROMPTS
        with tempfile.TemporaryDirectory() as tmp:
            S.PROMPTS = Path(tmp)
            try:
                name, existed = S.save_prompt({'name': 'Dub  Techno!', 'bpm': '118', 'key': 'F minor', 'text': 'Deep  chords\nin fog.'})
                self.assertEqual((name, existed), ('dub-techno', False))
                self.assertEqual(S.save_prompt({'name': 'dub techno', 'text': 'Again at 120 bpm.'}), ('dub-techno', True))
                S.save_prompt({'name': '../../etc/passwd', 'bpm': 90, 'text': 'x'})
                got = {p['name']: p for p in S.load_prompts()}
                self.assertEqual(sorted(got), ['dub-techno', 'etc-passwd'])
                self.assertEqual(got['dub-techno']['bpm'], '120')          # read from the text when the form gave none
                self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ['dub-techno.txt', 'etc-passwd.txt', 'index.tsv'])
                with self.assertRaises(ValueError):
                    S.save_prompt({'name': 'x', 'text': ''})
            finally:
                S.PROMPTS = old

    def test_shipped_prompts_load(self):
        got = S.load_prompts()
        self.assertGreaterEqual(len(got), 28)
        self.assertTrue(all(p['text'] for p in got))


class Evaluation(unittest.TestCase):
    """These run the code through Node and Strudel, so they need `npm install` to have been run."""

    def test_good_code_passes(self):
        self.assertIsNone(S.check_code(CODE))

    def test_broken_and_silent_code_is_refused(self):
        self.assertIn('does not run', S.check_code(CODE.replace('stack(kick, hats)', 'stack(kick, hats')))
        self.assertIn('plays nothing', S.check_code('setcpm(120/4)\nconst a = silence\narrange([4, a])\n'))
        self.assertIn('setcpm(<bpm>/4)', S.check_code(CODE.replace('setcpm(120/4)', 'setcpm(30)')))
        self.assertIn('no final arrange', S.check_code('s("bd")'))

    def test_example_pieces_run(self):
        for name in S.ORIGINALS:
            self.assertIsNone(S.check_code((S.ROOT / 'pieces' / f'{name}.js').read_text()), name)


SONG = '''setcpm(120/4)
const tune = "<[c4 d4 e4 ~] [g4@2 e4@2] [c4 d4 e4 f4] g4>"
const chords = "<[c3,e3,g3] [f3,a3,c4]>"
const lead = note(tune).s("triangle")
const verse = stack(lead, note(chords).s("sawtooth").gain(0.2))
const chorus = stack(lead.add(note(12)), lead)
/* lyrics
[verse: tune]
Ring the bells | to-night
all the way to | town
[chorus: tune]
Ring the bells | to-night | all the way to
*/
arrange([8, verse], [4, chorus])
'''


class Lyrics(unittest.TestCase):
    def test_tokens(self):
        L = S.lyrics
        self.assertEqual(L.tokens("Christ-mas time, _ here!"), ['Christ', 'mas', 'time', '_', 'here'])
        self.assertEqual(L.tokens(" ~ "), [])
        self.assertEqual(L.pitch('c4'), 60)
        self.assertEqual(L.pitch('F#3'), 54)
        self.assertEqual(L.pitch('bb2'), 46)
        self.assertIsNone(L.pitch('bd'))
        self.assertEqual(L.pitch('62'), 62)
        self.assertEqual(L.pitch(64.0), 64)

    def test_block_is_read(self):
        blocks = S.lyrics.parse(SONG)
        self.assertEqual([(b['sections'], b['tune'], len(b['bars'])) for b in blocks], [(['verse'], 'tune', 4), (['chorus'], 'tune', 3)])
        self.assertEqual(blocks[0]['lines'][1], {'text': 'all the way to | town', 'bar': 2, 'bars': 2})
        self.assertEqual(S.lyrics.parse(CODE), [])
        rests = S.lyrics.parse('/* lyrics\n[a: t]\n| la la | |\nla | la |\n*/')[0]
        self.assertEqual(rests['bars'], [[], ['la', 'la'], [], ['la'], ['la']])

    def test_words_are_checked_against_the_tune(self):
        self.assertIsNone(S.check_code(SONG))
        rep = S.lyric_report(SONG)
        verse = rep['blocks'][0]['sections'][0]
        self.assertEqual([b['notes'] for b in verse['bars']], [3, 2, 4, 1, 3, 2, 4, 1])      # chords are not counted
        self.assertEqual(verse['repeat'], 4)                                                 # four bars of words, sung twice
        self.assertEqual(verse['bars'][0]['rhythm'], 'DUM DUM DUM')
        # the verse fits; the chorus words cover three of its four bars
        self.assertEqual(rep['problems'], ['lyrics: chorus has 4 bars but its words cover 3'])
        bad = S.lyric_report(SONG.replace('to-night\nall', 'to-night now\nall'))
        self.assertIn('lyrics: verse bar 2 has 2 notes but 3 syllables ("to night now")', bad['problems'])
        self.assertIsNone(S.lyric_report(CODE))

    def test_tunes_are_listed_and_requests_recognised(self):
        rows = S.events_of(SONG)
        self.assertEqual(S.lyrics.tunes(SONG, rows), 'tune (c4 to g4): verse (20 notes), chorus (10 notes)')
        self.assertTrue(S.lyrics.asked('write some words for the chorus'))
        self.assertTrue(S.lyrics.asked('Lyrics please'))
        self.assertFalse(S.lyrics.asked('make the chorus bigger'))
        self.assertFalse(S.lyrics.asked('more reverb on the snare'))
        self.assertFalse(S.lyrics.asked('add a vocal chop; in other words, more texture'))
        numbered = SONG.replace('"<[c4 d4 e4 ~] [g4@2 e4@2] [c4 d4 e4 f4] g4>"', '"<[60 62 64 ~] [67@2 64@2] [60 62 64 65] 67>"')
        self.assertIn('tune (60 to 67): verse (20 notes)', S.lyrics.tunes(numbered, S.events_of(numbered)))

    def test_unsplit_words_are_pointed_out(self):
        L = S.lyrics
        for w in ('turkey', 'Christmas', 'sherry', "o'clock", "Grandad's", 'silence', 'really'):
            self.assertTrue(L.crowded(w), w)
        for w in ('time', 'Queen', 'three', 'tree', "there's", 'poured', 'yeah', 'they', 'joy', 'goes', "here", "me", "sky", "one", "the"):
            self.assertFalse(L.crowded(w), w)
        rep = S.lyric_report(SONG.replace('to-night', 'tonight _'))
        self.assertEqual(rep['problems'], ['lyrics: chorus has 4 bars but its words cover 3'])
        self.assertTrue(any('tonight may be more than one syllable' in n for n in rep['notes']))

    def test_page_gets_a_placeholder_then_the_check(self):
        code = SONG.replace('town', 'home')
        self.assertTrue(S.lyrics_for_page(code)['pending'])
        S.lyric_report(code)
        self.assertEqual(len(S.lyrics_for_page(code)['blocks']), 2)
        self.assertIsNone(S.lyrics_for_page(CODE))


if __name__ == '__main__':
    unittest.main()
