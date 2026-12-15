import json
from pathlib import Path
import sys
import tempfile
import unittest

from pocketport.recipes import run_recipe


class RecipeTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        root = Path(t.name)
        self.src = root / 'source'; self.src.mkdir()
        self.cache = root / 'cache'
        self.manifest = root / 'recipe.json'
        (self.src / 'convert.py').write_text('import sys\nfrom pathlib import Path\nPath(sys.argv[2]).write_bytes(Path(sys.argv[1]).read_bytes()+b"!")\n')
        (self.src / 'data.bin').write_bytes(b'abc')
        def step(sid, ref):
            return {'id': sid, 'tool': sys.executable, 'args': ['{in:script}', '{in:data}', '{out:file}'],
                    'inputs': {'script': 'source:convert.py', 'data': ref}, 'outputs': {'file': 'result.bin'}, 'timeout': 10}
        self.recipe = {'environment_id': 'fixture-v1', 'steps': [step('first', 'source:data.bin'), step('second', 'first:file')]}

    def run_it(self, trusted=True):
        self.manifest.write_text(json.dumps(self.recipe), encoding='utf-8')
        return run_recipe(self.manifest, self.src, self.cache, trusted=trusted)

    def test_resume_and_invalidate(self):
        a = self.run_it(); self.assertEqual([s['status'] for s in a['steps']], ['built', 'built'])
        self.assertEqual(Path(a['steps'][1]['outputs']['file']).read_bytes(), b'abc!!')
        self.assertEqual([s['status'] for s in self.run_it()['steps']], ['reused', 'reused'])
        (self.src / 'data.bin').write_bytes(b'xyz')
        b = self.run_it(); self.assertEqual([s['status'] for s in b['steps']], ['built', 'built'])
        self.assertEqual(Path(b['steps'][1]['outputs']['file']).read_bytes(), b'xyz!!')

    def test_tampering(self):
        a = self.run_it(); Path(a['steps'][0]['outputs']['file']).write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'integrity'): self.run_it()
        self.assertFalse((self.cache / '.recipe-lock').exists())

    def test_trust_and_invalid_graph(self):
        with self.assertRaisesRegex(ValueError, 'trusted'): self.run_it(False)
        self.recipe['steps'][1]['inputs']['data'] = 'second:file'
        with self.assertRaises(ValueError): self.run_it()
        self.assertFalse(self.cache.exists())

    def test_failed_stage_not_published(self):
        self.recipe['steps'][1]['args'].insert(0, '-z')
        with self.assertRaises(RuntimeError): self.run_it()
        self.assertEqual(len(list(self.cache.iterdir())), 1)
        self.recipe['steps'][1]['args'].pop(0)
        self.assertEqual([s['status'] for s in self.run_it()['steps']], ['reused', 'built'])

    def test_reject_output_traversal(self):
        self.recipe['steps'][0]['outputs']['file'] = '../escape'
        with self.assertRaises(ValueError): self.run_it()
        self.assertFalse(self.cache.exists())

    def test_reject_symlink_input(self):
        (self.src / 'alias').symlink_to(self.src / 'data.bin')
        self.recipe['steps'][0]['inputs']['data'] = 'source:alias'
        with self.assertRaises(ValueError): self.run_it()

    def test_cache_lock(self):
        self.cache.mkdir(); (self.cache / '.recipe-lock').mkdir()
        with self.assertRaises(FileExistsError): self.run_it()
        self.assertTrue((self.cache / '.recipe-lock').is_dir())

    @unittest.skipUnless(__import__('shutil').which('ffmpeg'), 'optional FFmpeg required')
    def test_real_ffmpeg(self):
        import wave
        with wave.open(str(self.src / 'input.wav'), 'wb') as w:
            w.setparams((2, 2, 32000, 3200, 'NONE', 'not compressed'))
            w.writeframes(b'\x01\0\x02\0' * 3200)
        path = Path(__file__).resolve().parents[1] / 'examples' / 'recipes' / 'media.json'
        self.recipe = json.loads(path.read_text())
        self.recipe['steps'] = self.recipe['steps'][:1]
        r = self.run_it()
        with wave.open(r['steps'][0]['outputs']['audio'], 'rb') as w:
            self.assertEqual((w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()), (1, 16000, 2, 1600))
        self.assertEqual(self.run_it()['steps'][0]['status'], 'reused')
