from pathlib import Path
import tempfile
import sys
import unittest
import shutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from hub import Hub
from board import model, render


class Transport:
    def __init__(self, root, receive):
        self.calls = []

    def send(self, *args):
        self.calls.append(args)


class TestHub(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copy(ROOT/'examples/research/plan.json', self.root)
        self.h = Hub(self.root, model, Transport)
        self.h.action(dict(action='auto'))

    def finish(self, name, key):
        self.h.receive(name, 'reply', 'result '+key, 'demo-'+key)
        self.h.receive(name, 'ended', 'completed')
        self.h.action(dict(action='override', id=key, status='완료', note='checked'))

    def test_release_and_invalidate(self):
        self.assertEqual(len(self.h.active), 2)
        self.finish('수치분석', 'A1')
        self.assertNotIn('종합검토', self.h.active)
        self.finish('방법검토', 'B1')
        self.assertIn('result A1', self.h.worker.calls[-1][1])
        self.finish('종합검토', 'C1')
        self.assertFalse(self.h.active)
        tasks = model(self.root)['tasks']
        self.assertEqual(tasks[2]['status'], '완료')
        (self.root/tasks[0]['proof']).write_text('changed')
        tasks = model(self.root)['tasks']
        self.assertEqual([tasks[i]['status'] for i in (0,2)], ['검토 요청']*2)

    def test_messages(self):
        msg = '@send {"to":"방법검토","text":"abc"}'
        for i in range(2):
            self.h.receive('수치분석', 'progress', msg)
        self.assertEqual(len(self.h.worker.calls), 3)
        with self.assertRaises(ValueError):
            self.h.action(dict(action='message',to='unlisted',text='x'))
        self.assertEqual(self.h.active['방법검토'], 'B1')

    def test_pin(self):
        with self.assertRaises(ValueError):
            self.h.action(dict(action='override',id='A1',status='완료'))
        self.h.action(dict(action='override',id='A1',status='차단'))
        self.assertEqual(model(self.root)['tasks'][0]['status'], '차단')
        self.h.action(dict(action='override',id='A1',status='자동'))
        self.assertEqual(model(self.root)['tasks'][0]['status'], '진행')

    def test_html(self):
        self.assertNotIn('</script><img', render(dict(title='</script><img>')))
