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

    def test_library_lists_what_each_piece_was_made_from(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            sess = Path(tmp)
            (sess / 'tune-1').mkdir(); (sess / 'bare').mkdir(); (sess / 'odd').mkdir()
            (sess / 'odd' / 'meta.json').write_text(json.dumps({'spec': 'x', 'versions': [{'id': 1, 'time': 'soon'}, 3]}))
            (sess / 'tune-1' / 'meta.json').write_text(json.dumps({'head': 1, 'spec': {'genre': 'dub', 'theme': 'rain', 'bpm': None}, 'versions': [
                {'id': 1, 'parent': 0, 'prompt': 'new tune: dub', 'time': 100.0}, {'id': 2, 'parent': 1, 'prompt': 'more bass', 'time': 250.0}]}))
            rows = {r['name']: r for r in S.library(sess)}
        self.assertEqual((rows['tune-1']['genre'], rows['tune-1']['theme'], rows['tune-1']['bpm']), ('dub', 'rain', None))
        self.assertEqual((rows['tune-1']['made'], rows['tune-1']['changed'], rows['tune-1']['versions']), (100.0, 250.0, 2))
        self.assertEqual(rows['tune-1']['last'], 'new tune: dub')        # the version that plays, not the newest
        self.assertEqual((rows['odd']['versions'], rows['odd']['made'], rows['odd']['genre']), (1, None, ''))
        self.assertEqual((rows['bare']['versions'], rows['bare']['made'], rows['bare']['genre']), (0, None, ''))

    def test_takes_of_one_voice_are_told_apart(self):
        import sing
        cards = [{'id': 'b', 'name': 'Husky Hush', 'created': '2026-12-21T20:30:08'}, {'id': 'a', 'name': 'Husky Hush', 'created': '2026-12-21T15:46:12'},
                 {'id': 'c', 'name': 'Santa', 'note': 'jolly'}, {'id': 'd', 'name': 'husky hush', 'created': '2026-12-22T09:00:00'}]
        self.assertEqual([(v['id'], v['name']) for v in sing.named(cards)],
                         [('b', 'Husky Hush (1)'), ('a', 'Husky Hush'), ('c', 'Santa (jolly)'), ('d', 'husky hush (2)')])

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
        self.assertEqual({k: blocks[0]['lines'][1][k] for k in ('text', 'bar', 'bars', 'who')}, {'text': 'all the way to | town', 'bar': 2, 'bars': 2, 'who': ['lead']})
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


class Singing(unittest.TestCase):
    """Bandleader's side of singing, which needs no engine: the song sheet, and placing the voice."""

    def test_words_stay_whole(self):
        G = S.sing
        us = G.units(["Crack-ers at three o'-", "clock, yeah _"])
        self.assertEqual([u[0] for u in us], ["Crack", "ers", "at", "three", "o'", "clock", "yeah", "_"])
        self.assertEqual([u[1] for u in us], [0, 0, 1, 2, 3, 3, 4, 4])            # o'clock runs over the bar line as one word
        self.assertEqual([u[2] for u in us], [0, 1, 0, 0, 0, 1, 0, None])

    def test_song_sheet(self):
        G = S.sing
        sheet = G.sheet(SONG, S.events_of(SONG), title='song', source={'app': 'bandleader', 'piece': 'song', 'version': 1})
        self.assertEqual((sheet['format'], sheet['bpm'], sheet['bar_seconds'], sheet['bars']), ('song-sheet/1', 120.0, 2.0, 12))
        self.assertEqual(sheet['sections'], [{'name': 'verse', 'bar': 1, 'bars': 8}, {'name': 'chorus', 'bar': 9, 'bars': 4}])
        self.assertEqual(sheet['problems'], ['chorus was not sung: its words do not fit its notes yet'])
        (verse,) = sheet['parts']
        self.assertEqual((verse['id'], verse['bar'], verse['bars'], verse['seconds'], verse['tune']), ('verse', 1, 8, 16.0, 'tune'))
        self.assertEqual(verse['phrases'], [0.0, 4.0, 8.0, 12.0])
        self.assertEqual(verse['lines'], ['Ring the bells | to-night', 'all the way to | town'])
        self.assertEqual(len(verse['notes']), 20)                                    # one note for each syllable
        self.assertEqual(verse['notes'][0], {'start': 0.0, 'end': 0.5, 'pitch': 60, 'word': 0, 'text': 'Ring'})
        self.assertEqual([(n['text'], n['word']) for n in verse['notes'][3:5]], [('to', 3), ('night', 3)])   # two notes, one word
        starts = [n['start'] for n in verse['notes']]
        self.assertEqual(starts, sorted(starts))
        self.assertLess(starts[-1], verse['seconds'])
        held = G.sheet(SONG.replace('to-night\nall', 'to _\nall'), S.events_of(SONG))
        self.assertEqual(held['parts'][0]['notes'][4], {'start': 3.0, 'end': 4.0, 'pitch': 64, 'word': 3, 'hold': True})
        self.assertEqual(G.sheet('note("c")', [])['parts'], [])                      # nothing to sing is still a sheet
        self.assertEqual(G.sample('3f9c2a1d0b7e44aa99'), 'sung_3f9c2a1d0b7e44aa')

    def test_voice_is_placed_in_the_piece(self):
        G = S.sing
        new = G.place(SONG, [("verse", "sung_abc")])
        self.assertIn('const sung = arrange(\n  [8, s("sung_abc").slow(8)],\n  [4, silence]\n).gain(1)', new)
        self.assertTrue(new.rstrip().endswith("stack(arrange([8, verse], [4, chorus]), sung)"))
        self.assertIsNone(S.check_code(new))
        self.assertEqual(S.lyrics.sections(new), S.lyrics.sections(SONG))
        self.assertEqual(S.total_bars(new), 12)
        self.assertEqual(G.place(new, [("verse", "sung_abc")]), new)                    # doing it again changes nothing
        louder = new.replace(").gain(1)", ").gain(1.5)")
        self.assertIn(").gain(1.5)", G.place(louder, [("verse", "sung_xyz")]))           # a level set by hand is kept
        self.assertIsNone(G.place('note("c")', []))
        self.assertEqual(G.close('f(a, ")", [b]) + 1', 1), 14)
        split = G.place('setcpm(120/4)\nconst a = note("c")\nconst song =\n  arrange([4, a])\n', [("a", "sung_x")])
        self.assertIn('// sung-end\nconst song =\n  stack(arrange([4, a]), sung)', split)   # placed before the whole statement

    def test_lines_can_be_given_to_different_singers(self):
        G = S.sing
        duet = SONG.replace('Ring the bells', '@anna Ring the bells').replace('all the way', '@anna+ben\nall the way')
        self.assertEqual(G.roles(duet), ['anna', 'ben'])
        self.assertEqual(G.roles(SONG), ['lead'])
        self.assertIsNone(S.check_code(duet))
        self.assertEqual(S.lyrics.report(duet, S.events_of(duet))['blocks'][0]['sections'],
                         S.lyrics.report(SONG, S.events_of(SONG))['blocks'][0]['sections'])       # the names are not counted as words
        sheet = G.sheet(duet, S.events_of(duet))
        anna, ben = sheet['parts']
        self.assertEqual([(p['id'], p['section'], p['role']) for p in sheet['parts']], [('verse~anna', 'verse', 'anna'), ('verse~ben', 'verse', 'ben')])
        whole = G.sheet(SONG, S.events_of(SONG))['parts'][0]
        self.assertEqual(anna['notes'], whole['notes'])                               # anna sings every line
        self.assertEqual(ben['notes'], [n for n in whole['notes'] if 4.0 <= n['start'] < 8.0 or n['start'] >= 12.0])
        self.assertEqual(ben['phrases'], [0.0, 4.0, 8.0, 12.0])                       # every line start, so long waits can be cut out
        late = G.sheet(SONG.replace('Ring the bells', '@ben Ring the bells').replace('all the way to', '@anna\n_ the way to'), S.events_of(SONG))
        self.assertEqual([p['role'] for p in late['parts']], ['ben', 'anna'])
        self.assertNotIn(True, [n.get('hold') for n in late['parts'][1]['notes'][:1]])  # anna does not carry on ben's note
        self.assertFalse(any(n.get('hold') for n in late['parts'][0]['notes'] if n['start'] >= 4.0))
        bad = G.sheet(SONG.replace('Ring the bells', '@ben: Ring the'), S.events_of(SONG))
        self.assertEqual(bad['parts'], [])
        self.assertTrue(any('@name' in x for x in bad['problems']), bad['problems'])
        self.assertIsNone(S.lyrics.WHO.match('@' + 'x' * 41 + ' la'))
        self.assertEqual((ben['seconds'], ben['bars']), (anna['seconds'], anna['bars']))  # each part spans the whole section
        new = G.place(duet, [('verse', ['sung_a', 'sung_b'])])
        self.assertIn('[8, s("sung_a, sung_b").slow(8)]', new)                        # the two sound together
        self.assertIsNone(S.check_code(new))
        self.assertEqual(G.place(new, [('verse', ['sung_a']), ('verse', 'sung_b')]), new)

    def test_bars_are_given_to_singers(self):
        L, G = S.lyrics, S.sing
        one = L.assign(SONG, 0, 1, 1, ['anna', 'ben'])                      # the second bar: "to-night"
        self.assertIn('Ring the bells | @anna+ben to-night\n@lead all the way to | town', one)
        blk = L.parse(one)[0]
        self.assertEqual(blk['whos'], [['lead'], ['anna', 'ben'], ['lead'], ['lead']])
        self.assertEqual(blk['bars'], L.parse(SONG)[0]['bars'])               # the names are not sung
        self.assertEqual(L.report(one, S.events_of(one))['problems'], L.report(SONG, S.events_of(SONG))['problems'])
        self.assertEqual(L.assign(one, 0, 1, 1, ['lead']), L.assign(SONG, 0, 0, 0, ['lead']))     # and back again
        self.assertEqual(L.BLOCK.search(L.assign(one, 0, 0, 3, ['santa'])).group(0).count('@'), 1)     # one name covers the whole block
        self.assertIsNone(L.assign(SONG, 0, 3, 9, ['x']))
        self.assertIsNone(L.assign(SONG, 5, 0, 0, ['x']))
        self.assertIsNone(L.assign('note("c")', 0, 0, 0, ['x']))
        sheet = G.sheet(one, S.events_of(one))
        self.assertEqual(sorted(p['role'] for p in sheet['parts']), ['anna', 'ben', 'lead'])
        ben = next(p for p in sheet['parts'] if p['role'] == 'ben')
        self.assertEqual([n['text'] for n in ben['notes']], ['to', 'night', 'to', 'night'])      # the block's words are sung twice in the section
        self.assertIsNone(S.check_code(one))

    def test_voice_is_not_added_twice(self):
        G = S.sing
        new = G.place(SONG, [("verse", "sung_abc")])
        moved = new.replace('stack(arrange([8, verse], [4, chorus]), sung)', 'stack(sung.gain(.8), arrange([8, verse], [4, chorus]))')
        again = G.place(moved, [("verse", "sung_xyz")])
        self.assertEqual(again.count('sung)') + again.count('sung.gain(.8)'), 1)
        self.assertIsNone(S.check_code(again))
        labelled = G.place(SONG.replace('note("c")', 'note("c").label("sung")', 1) if 'note("c")' in SONG else SONG, [('verse', 'sung_q')])
        self.assertIn(', sung)', labelled)                                              # a word in a string is not the voice
        self.assertEqual(G.sample('3f9c2a1d0b7e44aa99'), 'sung_3f9c2a1d0b7e44aa')
        self.assertNotEqual(G.sample('chorus1-v2-aaaa'), G.sample('chorus1-v2-aaab'))
        self.assertRegex(G.sample('../x'), r'^sung_[0-9a-f]{16}$')

    def test_voice_maker_replies_are_read(self):
        V = S.voicebox
        self.assertEqual(V.pick({'job_id': 'j', 'result': {'render_id': 'r'}}, 'render_id'), 'r')
        self.assertEqual(V.pick({'map_id': 'm'}, 'map_id', 'id'), 'm')
        self.assertIsNone(V.pick({'status': 'running'}, 'render_id'))
        calls = []
        def fake(url, name, args, timeout=60):
            calls.append((name, args))
            return {'create_map': {'map_id': 'santa-1'}, 'render_point': {'job_id': 'j1', 'status': 'running'},
                    'wait': {'status': 'done', 'result': {'render_id': 'r9'}}, 'bake': {'stem': 'santa-1_x+0.00'}}[name]
        real, V.tool = V.tool, fake
        try:
            made = V.make('http://x/mcp', 'Santa', 'a jolly old man with a deep voice', 'Ho ho ho, good evening everyone')
            with self.assertRaises(RuntimeError):
                V.make('http://x/mcp', 'Santa', 'deep', 'Ho ho ho, good evening everyone')
        finally:
            V.tool = real
        self.assertEqual(made, {'stem': 'santa-1_x+0.00', 'name': 'Santa', 'map_id': 'santa-1'})
        self.assertEqual([c[0] for c in calls], ['create_map', 'render_point', 'wait', 'bake'])
        self.assertEqual(calls[3][1], {'map_id': 'santa-1', 'render_id': 'r9'})

    def test_singing_is_off_without_settings(self):
        self.assertIsNone(S.sing.settings() if not S.sing.CONF.exists() else None)
        self.assertEqual(S.sing.files(Path('/nonexistent')), {})


if __name__ == '__main__':
    unittest.main()
