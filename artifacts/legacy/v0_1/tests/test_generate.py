import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('generator', ROOT / 'src/generate.py')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.source = ROOT / 'baseline/cookbook.md'
        self.profile_path = ROOT / 'profiles/L4_source.conf'
        self.baseline = g.extract(self.source.read_text(encoding='utf-8-sig'))
        self.profile = g.load_profile(self.profile_path)

    def test_roles(self):
        self.assertEqual(list(self.baseline), g.ROLES)

    def test_page_override_and_cli_unchanged(self):
        result = g.adapt(self.baseline['prefill'], 'prefill', self.profile['prefill'])
        self.assertIn('export SGLANG_HICACHE_DIRECT_STORAGE_PAGE_SIZE=128', result)
        self.assertIn('--page-size 64', result)
        self.assertEqual(result.count('export SGLANG_HICACHE_DIRECT_STORAGE_PAGE_SIZE='), 1)

    def test_cli_and_case(self):
        p = g.adapt(self.baseline['prefill'], 'prefill', self.profile['prefill'])
        self.assertIn('  --mooncake-enable-page-wise-load\n', p)
        self.assertIn('MOONCAKE_DFS_FORCE_ONE_REPLICA=True', p)
        m = g.adapt(self.baseline['master'], 'master', self.profile['master'])
        self.assertIn('--enable_offload=true', m)
        self.assertNotIn('MOONCAKE_EXT_DIR', m)

    def test_duplicate_rejected(self):
        original = self.baseline['prefill']
        with self.assertRaises(ValueError):
            g.adapt('export MOONCAKE_ENABLE_DFS=0\nexport MOONCAKE_ENABLE_DFS=1\n' + original,
                    'prefill', self.profile['prefill'])
        original = original.replace('  --enable-metrics', '  --mooncake-enable-page-wise-load\n  --mooncake-enable-page-wise-load\n  --enable-metrics')
        with self.assertRaises(ValueError):
            g.adapt(original, 'prefill', self.profile['prefill'])

    def test_untouched_roles(self):
        for role in ['decode_2node', 'decode_4node', 'router']:
            self.assertEqual(g.adapt(self.baseline[role], role, {}), self.baseline[role])

    def test_unset_rejected(self):
        with self.assertRaises(ValueError):
            g.adapt('unset MOONCAKE_ENABLE_DFS\n' + self.baseline['prefill'], 'prefill', self.profile['prefill'])

    def test_deterministic_and_source_unchanged(self):
        before = self.source.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            output = pathlib.Path(tmp)
            report = g.generate(self.source, self.profile_path, output)
            first = {p.name:p.read_bytes() for p in output.iterdir()}
            g.generate(self.source, self.profile_path, output)
            self.assertEqual(first, {p.name:p.read_bytes() for p in output.iterdir()})
            self.assertEqual(report['status'], 'PREVIEW_NOT_DEPLOYMENT_VALIDATED')
            self.assertIn('__DFS_CACHE_ROOT__', (output/'master.sh').read_text(encoding='utf-8'))
        self.assertEqual(before, self.source.read_bytes())

if __name__ == '__main__':
    unittest.main(verbosity=2)
