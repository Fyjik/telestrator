"""End-of-talk handouts and source decks. No external applications required."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

with (patch.object(sys, 'path', [str(Path(__file__).resolve().parents[2]), *sys.path]),
      patch.object(sys, 'argv', ['server.py'])):
    import server as stage

deck = stage.handout


def feed(*ops):
    return [dict(op=op, by='Tom', t=i) for i, op in enumerate(ops)]


class PageSelection(unittest.TestCase):
    def test_revisit_updates_the_original_and_keeps_single_drawings(self):
        pages = deck.pages(feed(
            dict(op='look', name='paper'), dict(op='add', kind='art', id='plant'),
            dict(op='slide'), dict(op='add', kind='text', id='words'),
            dict(op='show', slide=1), dict(op='draw', id='plant'),
            dict(op='mark', how='spot'), dict(op='fade', **{'for': 6}),
            dict(op='add', life=3), dict(op='slide')))
        self.assertEqual([p['number'] for p in pages], [1, 2])
        self.assertEqual([[e['op']['op'] for e in p['events']] for p in pages],
                         [['look', 'add', 'draw'], ['look', 'slide', 'add']])

    def test_wipe_keeps_finished_ink_and_skips_an_empty_last_page(self):
        pages = deck.pages(feed(dict(op='add', id='a'), dict(op='wipe'),
                                dict(op='add', id='b'), dict(op='erase', id='b'), dict(op='clear')))
        self.assertEqual([p['events'][-1]['op']['id'] for p in pages], ['a', 'b'])
        self.assertFalse(deck.pages(feed(dict(op='look'), dict(op='ask'), dict(op='mark'))))

    def test_long_talk_keeps_every_finished_page_in_order(self):
        titles = [str(i) for i in range(120)]
        pages = deck.pages(feed(*(dict(op='slide', title=t) for t in titles)))
        self.assertEqual([page['events'][0]['op']['title'] for page in pages], titles)

    def test_long_reference_rebuilds_an_old_truncated_cache_once(self):
        def convert(args, **kwargs):
            self.assertNotIn('-l', args)
            if args[0] == 'pdftoppm':
                for n in range(1, 126):
                    Path('%s-%03d.png' % (args[-1], n)).touch()
            return stage.subprocess.CompletedProcess(args, 0, stdout='\f'.join(map(str, range(1, 126))))

        with tempfile.TemporaryDirectory() as cache:
            original = Path(cache, 'Notes.pdf')
            original.touch()
            old = Path(cache, 'Notes@%d' % stage.REF_DPI)
            old.mkdir()
            (old / 'meta.json').write_text(json.dumps({'pages': [{}] * 120}))
            with patch.object(stage.subprocess, 'run', side_effect=convert) as run, \
                    patch.object(stage, 'page_looks', return_value=['words'] * 125):
                first = stage.read_pdf(str(original), 'Notes', cache)
                self.assertEqual(first['pages'][-1]['says'], '125')
                self.assertEqual(first, stage.read_pdf(str(original), 'Notes', cache))
                self.assertEqual(run.call_count, 2)


class Saving(unittest.TestCase):
    def setUp(self):
        self.folder = self.enterContext(tempfile.TemporaryDirectory())
        self.state = dict(sid='test', seq=1, feed=feed(dict(op='add', id='first')))
        self.enterContext(patch.multiple(stage, S=self.state, PRIVATE=dict(on=False, since=0),
                                         MADE=set(), SESS=self.folder, TIMELINE=None,
                                         PRIVATE_MARK=os.path.join(self.folder, '.private')))
        self.enterContext(patch.dict(os.environ, SLIDES_DECK='1'))
        self.render = self.enterContext(patch.object(deck, 'render', side_effect=self.write))

    @staticmethod
    def write(events, tmp, handler):
        return Path(tmp).write_bytes(b'%PDF-test')

    def test_end_resume_and_shutdown(self):
        first = stage.save_deck()
        path = Path(first.result(timeout=4))
        self.assertTrue(path.is_file())
        self.assertIs(stage.save_deck(), first)
        self.state['seq'] += 1
        self.assertEqual(stage.save_deck().result(timeout=4), str(path))
        self.assertEqual(self.render.call_count, 2)
        stage.private_set(True)
        self.assertTrue(path.exists())
        self.assertIsNone(stage.save_deck())
        self.state['feed'] += feed(dict(op='add', id='private'))
        stage.private_set(False)
        self.state['feed'] += feed(dict(op='add', id='after'))
        self.state['seq'] += 2
        stage.save_deck().result(timeout=4)
        self.assertEqual([f['op']['id'] for f in self.render.call_args.args[0]], ['first', 'private', 'after'])

    def test_switch_during_print_cancels_even_if_a_new_talk_starts(self):
        def switch(*args):
            stage.private_set(True)
            stage.private_set(False)
            self.state['sid'] = 'next'
            return self.write(*args)
        self.render.side_effect = switch
        self.assertIsNone(stage.save_deck().result(timeout=4))
        self.assertFalse(list(Path(self.folder).glob('*.pdf')))

    def test_quick_restart_preserves_the_previous_talk(self):
        previous = '1212-123456' + ('' if stage.PORT == 8830 else '-%d' % stage.PORT)
        record = Path(self.folder, previous + '.jsonl')
        record.write_text('Earlier talk')
        self.state.clear()  # a fresh server has forgotten the previous sid
        with patch.object(stage.time, 'strftime', return_value='1212-123456'), patch.object(stage, 'opening_look'):
            stage.fresh()
        self.assertNotEqual(self.state['sid'], previous)
        stage.private_set(True)
        self.assertEqual(record.read_text(), 'Earlier talk')

    def test_disabled(self):
        with patch.dict(os.environ, SLIDES_DECK='0'):
            self.assertIsNone(stage.save_deck())
        self.render.assert_not_called()


class LeftWithoutEnd(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(stage, SESS=folder, S=dict(stage.S), PRINTING={}, TENDED=set(), PRIVATE=dict(on=False, since=0),
                                         PRIVATE_MARK=os.path.join(folder, '.private')))
        self.enterContext(patch.dict(os.environ, SLIDES_DECK='1'))
        stage.fresh()

    def test_a_talk_left_without_end_is_printed_and_stays_open(self):
        stage.S['feed'] = feed(dict(op='add', kind='text', id='a', text='Left open'))
        stage.S['seq'] = 1
        sid = stage.S['sid']
        with patch.object(stage.handout, 'render', side_effect=lambda f, out, h: Path(out).write_bytes(b'%PDF-') > 0):
            stage.S['page']['seen'] = time.time()
            stage.caretaker()
            self.assertNotIn(sid, stage.PRINTING)      # somebody was here a moment ago
            stage.S['page']['seen'] = stage.EAR['said'] = 0
            stage.caretaker()
            stage.PRINTING[sid].result(5)
        self.assertEqual(stage.S['sid'], sid)
        self.assertTrue((stage.S['folder'] / 'Slides.pdf').is_file())
        self.assertFalse(json.loads((stage.S['folder'] / 'Talk.json').read_text())['finished'])

    def test_a_talk_cut_off_by_a_crash_is_printed_at_the_next_start(self):
        stage.S['feed'] = feed(dict(op='add', kind='text', id='a', text='Cut off'))
        stage.S['seq'] = 1
        stage.checkpoint()
        sid, folder, printed = stage.S['sid'], stage.S['folder'], []
        with open(Path(stage.SESS) / (sid + '.jsonl'), 'a') as log:      # drawn after the last save
            log.write(json.dumps(dict(t=3, k='op', by='Tom', op=dict(op='add', kind='text', id='b', text='Last'))) + '\n')
        stage.S.clear()
        stage.fresh()
        if stage.S['sid'] == sid:      # both within one second
            stage.S['sid'] = '0101-000000'
        with patch.object(stage.handout, 'render', side_effect=lambda f, out, h: printed.extend(f) or Path(out).write_bytes(b'%PDF-') > 0):
            stage.caretaker()
            stage.PRINTING[sid].result(5)
            stage.caretaker()
        self.assertEqual([e['op']['id'] for e in printed], ['a', 'b'])
        self.assertTrue((folder / 'Slides.pdf').is_file())
