"""Headless tests using the actual source; GUI integration is mocked, not native Qt."""
import ast
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock

SOURCE = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'quranplayer.py'
source = SOURCE.read_text(encoding='utf-8')
tree = ast.parse(source)
module = types.ModuleType('quranplayer_core_test')
sys.modules[module.__name__] = module
# Execute actual non-Qt code up to first Qt import.
exec(compile(source.split('from PySide6.QtCore import', 1)[0], str(SOURCE), 'exec'), module.__dict__)
# Execute actual Playbox methods without the Qt dependency, with explicit mocked surfaces.
playbox = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'PlayboxDialog')
method_names = {'_set_mode', '_step', '_on_finished', '_play_selection', '_play_or_pause', '_play_row_action', '_play_reciter_action', '_save_preferences'}
methods = [n for n in playbox.body if isinstance(n, ast.FunctionDef) and n.name in method_names]
mock_class = ast.ClassDef(name='PlayboxMethods', bases=[], keywords=[], body=methods, decorator_list=[])
mock_class = ast.fix_missing_locations(mock_class)
exec(compile(ast.Module(body=[mock_class], type_ignores=[]), str(SOURCE), 'exec'), module.__dict__)
M = module.PlaybackMode
R = module.RepeatMode
S = module.QuranSequence

class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.config_file = self.root / 'remindus.config'
        self.config_file.write_text('''allowed_play_domains="example.org"
reciter(name=first, title="First", pattern="first/{nnn}.mp3")
reciter(name=remote, title="Remote", pattern="https://example.org/{nnn}.mp3")
reciter(name=last, title="Last", pattern="last/{nnn}.mp3")
reciter(name=missing, title="Missing", pattern="missing/{nnn}.mp3")
play(this is deliberately ignored)
global_theme="silver"
''', encoding='utf-8')
        for reciter, nums in [('first', (1, 3, 114)), ('last', (1, 2))]:
            folder = self.root / 'media' / reciter
            folder.mkdir(parents=True)
            for num in nums:
                (folder / f'{num:03d}.mp3').touch()
        self.config = module.load_config(self.config_file)
        self.assertTrue(self.config.valid, self.config.diagnostics)

    def seq(self, mode=M.BY_RECITER, name='first', number=1, repeat=R.OFF, **kw):
        return S.for_selection(self.config, mode, name, number, repeat, **kw)

    def test_config_compatibility_and_relative_paths(self):
        self.assertEqual(tuple(self.config.reciters), ('first', 'remote', 'last', 'missing'))
        self.assertEqual(self.seq().current.audio, self.root / 'media/first/001.mp3')

    def test_by_reciter_canonical_sparse(self):
        q = self.seq(number=3)
        self.assertEqual(q.surah_numbers, (1, 3, 114))
        self.assertEqual(q.reciter_names, ('first',)*3)
        self.assertEqual(q.index, 1)
        self.assertEqual(q.target(), 2)
        self.assertEqual(q.target(-1), 0)

    def test_by_surah_config_order(self):
        q = self.seq(M.BY_SURAH, 'remote', 1)
        self.assertEqual(q.reciter_names, ('first', 'remote', 'last'))
        self.assertEqual(q.surah_numbers, (1, 1, 1))
        self.assertEqual(q.index, 1)
        self.assertEqual(q.tracks[1].audio, 'https://example.org/001.mp3')
        self.assertEqual(q.tracks[2].audio, self.root / 'media/last/001.mp3')

    def test_local_missing_is_excluded(self):
        q = self.seq(M.BY_SURAH, 'remote', 3)
        self.assertEqual(q.reciter_names, ('first', 'remote'))
        self.assertIsNone(self.seq(M.BY_SURAH, 'last', 3))
        self.assertIsNone(self.seq(name='missing'))

    def test_remote_catalog_unprobed(self):
        q = self.seq(name='remote', number=114)
        self.assertEqual(q.surah_numbers, tuple(range(1, 115)))
        self.assertEqual(q.index, 113)
        self.assertIsNone(q.target(completed=True))

    def test_no_repeat_stops_both_modes(self):
        for q in (self.seq(number=114), self.seq(M.BY_SURAH, 'last', 1)):
            self.assertIsNone(q.target(completed=True))
            self.assertIsNone(q.target())
            q.index = 0
            self.assertIsNone(q.target(-1))

    def test_repeat_one_and_manual_navigation(self):
        for q in (self.seq(number=3, repeat=R.ONE), self.seq(M.BY_SURAH, 'remote', 1, R.ONE)):
            self.assertEqual(q.target(completed=True), q.index)
            self.assertEqual(q.target(), q.index + 1)
            self.assertEqual(q.target(-1), q.index - 1)

    def test_repeat_all_wrap_both_directions(self):
        for q in (self.seq(number=114, repeat=R.ALL), self.seq(M.BY_SURAH, 'last', 1, R.ALL)):
            self.assertEqual(q.target(completed=True), 0)
            q.index = 0
            self.assertEqual(q.target(-1), len(q.tracks)-1)

    def test_single_recording_repeat(self):
        q = self.seq(M.BY_SURAH, 'remote', 99, R.ALL)
        self.assertEqual(q.reciter_names, ('remote',))
        self.assertEqual(q.target(completed=True), 0)
        q.repeat_mode = R.OFF
        self.assertIsNone(q.target(completed=True))

    def test_more_than_114_reciters(self):
        for i in range(120):
            self.config.reciters[f'online{i}'] = {'pattern': 'https://example.org/{nnn}.mp3'}
        q = self.seq(M.BY_SURAH, 'remote', 1)
        self.assertEqual(len(q.tracks), 123)
        self.assertEqual(q.reciter_names[-1], 'online119')

    def test_flip_retains_exact_occurrence_even_if_local_file_removed(self):
        q = self.seq(number=3)
        q.current.audio.unlink()
        new = self.seq(M.BY_SURAH, 'first', 3, current_track=q.current)
        self.assertIs(new.current, q.current)
        self.assertEqual(new.reciter_names, ('first', 'remote'))
        old = self.seq(M.BY_RECITER, 'first', 3, current_track=new.current)
        self.assertIs(old.current, q.current)
        self.assertEqual(old.surah_numbers, (1, 3, 114))

    def test_invalid_selection_and_config(self):
        self.assertIsNone(self.seq(number=0))
        self.assertIsNone(self.seq(number=115))
        self.assertIsNone(self.seq(name='unknown'))
        self.config.diagnostics.append('invalid')
        self.assertIsNone(self.seq())

    def make_window(self, seq=None, mode=M.BY_RECITER):
        w = module.PlayboxMethods()
        w.config = self.config
        w.sequence = seq
        w.playback_mode = mode
        w.repeat_mode = R.OFF
        w.audio = Mock()
        w.audio.active = True
        w.audio.paused = False
        w.audio.player.position.return_value = 123456
        w.pending_seek = 4200
        w.resume_track = None
        w._closing = False
        w._selected_reciter = Mock(return_value='last')
        w._selected_surah = Mock(return_value=1)
        w.browse_numbers = (1, 2)
        w.browse_reciters = ('first', 'remote', 'last')
        for key in ('library', 'reciter_panel', 'surah_panel', 'reciters_list', 'surah_list', 'previous_button', 'next_button', 'surah_search', '_refresh_library', '_select_current_row', '_refresh_controls', '_start_current', '_status'):
            setattr(w, key, Mock())
        w.surah_search.text.return_value = '001'
        return w

    def test_mode_flip_while_browsing_and_playing(self):
        q = self.seq(name='remote', number=3)
        w = self.make_window(q)
        w._set_mode(M.BY_SURAH)
        self.assertEqual(w.playback_mode, M.BY_SURAH)
        self.assertIs(w.sequence.current, q.current)
        self.assertEqual(w.sequence.reciter_names, ('first', 'remote'))
        w._refresh_library.assert_called_once_with('remote', 3)
        w.library.insertWidget.assert_called_once_with(0, w.surah_panel)
        w.reciters_list.setColumnHidden.assert_called_once_with(1, False)
        w.surah_list.setColumnHidden.assert_called_once_with(3, True)
        w.surah_search.clear.assert_called_once()
        self.assertEqual(w.pending_seek, 4200)
        self.assertEqual(w.audio.mock_calls, [])
        w._start_current.assert_not_called()

    def test_mode_flip_paused_back_to_reciter(self):
        q = self.seq(M.BY_SURAH, 'remote', 1)
        w = self.make_window(q, M.BY_SURAH)
        w.audio.paused = True
        w._set_mode(M.BY_RECITER)
        self.assertIs(w.sequence.current, q.current)
        self.assertEqual(w.sequence.surah_numbers, tuple(range(1, 115)))
        w.surah_search.clear.assert_not_called()
        self.assertEqual(w.audio.mock_calls, [])
        w._start_current.assert_not_called()

    def test_mode_flip_idle_no_autoplay(self):
        w = self.make_window()
        w.audio.active = False
        w._set_mode(M.BY_SURAH)
        self.assertIsNone(w.sequence)
        w._refresh_library.assert_called_once_with('last', 1)
        w._start_current.assert_not_called()
        self.assertEqual(w.audio.mock_calls, [])

    def test_same_mode_noop(self):
        w = self.make_window(self.seq())
        old = w.sequence
        w._set_mode(M.BY_RECITER)
        self.assertIs(w.sequence, old)
        w._refresh_library.assert_not_called()

    def test_completion_after_flip_and_next_reciter(self):
        w = self.make_window(self.seq(number=1))
        w._set_mode(M.BY_SURAH)
        w._on_finished()
        self.assertEqual(w.sequence.reciter_names[w.sequence.index], 'remote')
        self.assertEqual(w.sequence.surah_numbers[w.sequence.index], 1)
        w._start_current.assert_called_once_with()
        w._step(1)
        self.assertEqual(w.sequence.reciter_names[w.sequence.index], 'last')
        self.assertEqual(w.sequence.surah_numbers[w.sequence.index], 1)
        w._start_current.reset_mock()
        w._on_finished()
        w._start_current.assert_not_called()

    def test_previous_reciter_and_repeat_one(self):
        w = self.make_window(self.seq(M.BY_SURAH, 'remote', 1, R.ONE), M.BY_SURAH)
        w._on_finished()
        self.assertEqual(w.sequence.index, 1)
        w._step(-1)
        self.assertEqual(w.sequence.index, 0)

    def test_row_play_reciter_and_pause(self):
        w = self.make_window(self.seq(M.BY_SURAH, 'first', 1), M.BY_SURAH)
        w._play_reciter_action('first')
        w.audio.toggle_pause.assert_called_once()
        w._start_current.assert_not_called()
        w._play_reciter_action('last')
        self.assertEqual(w.sequence.reciter_names[w.sequence.index], 'last')
        w._start_current.assert_called_once_with(0)

    def test_row_play_surah_uses_full_sequence_despite_filter(self):
        w = self.make_window()
        w.audio.active = False
        w._selected_reciter.return_value = 'first'
        w.browse_numbers = (3,)
        w.resume_track = ('first', 3, 12345)
        w._play_row_action(3)
        self.assertEqual(w.sequence.surah_numbers, (1, 3, 114))
        w._start_current.assert_called_once_with(12345)

    def test_idle_previous_next_in_both_modes(self):
        w = self.make_window(mode=M.BY_SURAH)
        w.audio.active = False
        w._selected_reciter.return_value = 'remote'
        w._step(-1)
        self.assertEqual(w.sequence.reciter_names[w.sequence.index], 'first')
        w = self.make_window()
        w.audio.active = False
        w._step(1)
        self.assertEqual(w.sequence.surah_numbers[w.sequence.index], 2)

    def test_no_selection_while_playing_can_still_pause(self):
        w = self.make_window(self.seq())
        w._selected_reciter.return_value = None
        w._play_or_pause()
        w.audio.toggle_pause.assert_called_once()
        w._start_current.assert_not_called()

if __name__ == '__main__':
    unittest.main(verbosity=2)
