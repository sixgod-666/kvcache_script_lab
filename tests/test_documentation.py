"""Static documentation and skill checks only; not a model behavior evaluation."""
import json
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]
NAMES=['kvcache-lab-config','kvcache-lab-model','kvcache-lab-run','kvcache-lab-results']

class DocumentationTests(unittest.TestCase):
    def documents(self):
        return [ROOT/'README.md',ROOT/'CLAUDE.md',ROOT/'.claude/skills/README.md',
                *[p for p in (ROOT/'docs').glob('*.md') if p.name!='history.md'],
                ROOT/'models/spark_300b/README.md',ROOT/'models/spark_x2_5_4b/README.md',
                ROOT/'workloads/long_doc_qa/README.md',
                *[ROOT/'.claude/skills'/name/'SKILL.md' for name in NAMES]]

    def test_local_links_exist(self):
        for p in self.documents():
            text=p.read_text(encoding='utf-8')
            for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)',text):
                if '://' in target or target.startswith('#'):continue
                path=target.split('#')[0]
                self.assertTrue((p.parent/path).exists(),f'{p.relative_to(ROOT)} -> {target}')

    def test_skill_frontmatter(self):
        for name in NAMES:
            p=ROOT/'.claude/skills'/name/'SKILL.md';text=p.read_text(encoding='utf-8')
            self.assertTrue(text.startswith('---\n'))
            front=text.split('---',2)[1]
            fields=dict(line.split(':',1) for line in front.strip().splitlines())
            self.assertEqual(fields['name'].strip(),name)
            self.assertGreater(len(fields['description'].strip()),30)
            self.assertLess(len(text.splitlines()),500)
            self.assertIn('evals/evals.json',text)

    def test_skill_evaluations_are_real_json(self):
        for name in NAMES:
            value=json.loads((ROOT/'.claude/skills'/name/'evals/evals.json').read_text(encoding='utf-8'))
            self.assertEqual(value['skill_name'],name)
            self.assertGreaterEqual(len(value['evals']),2)
            self.assertEqual(len({x['id'] for x in value['evals']}),len(value['evals']))
            for entry in value['evals']:
                self.assertTrue(entry['prompt']);self.assertTrue(entry['expected_output']);self.assertIsInstance(entry['files'],list)

    def test_document_json_examples(self):
        for p in self.documents():
            for example in re.findall(r'```json\s*\n(.*?)```',p.read_text(encoding='utf-8'),re.S):
                json.loads(example)

    def test_cli_and_referenced_examples(self):
        cli=(ROOT/'src/kvcache_lab/cli.py').read_text(encoding='utf-8')
        for flag in ['compact-batch','--config','--state-dir','--execute']:
            self.assertIn(flag,cli)
        for p in [ROOT/'configs/batches/026_multi_benchmark_validation.json',ROOT/'configs/service/spark300b_p8.json',ROOT/'configs/workload/longdoc_64k_1doc_c12.json']:
            json.loads(p.read_text(encoding='utf-8'))

    def test_history_preserved_and_limitations_visible(self):
        history=(ROOT/'docs/history.md').read_text(encoding='utf-8')
        self.assertIn('历史开发阶段记录',history)
        self.assertIn('37项测试通过',history)
        readme=(ROOT/'README.md').read_text(encoding='utf-8')
        self.assertIn('尚未完成该新功能真实验证',readme)
        self.assertIn('运行适配未完成',readme)
        skills=(ROOT/'.claude/skills/README.md').read_text(encoding='utf-8')
        self.assertIn('不启动多agent',skills)

if __name__=='__main__':
    unittest.main(verbosity=2)
