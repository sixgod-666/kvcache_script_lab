import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from kvcache_lab.catalog import load_experiment,resolve
from kvcache_lab.generation import generate

class CatalogTests(unittest.TestCase):
    def experiment(self,suffix='dp16ep16'):
        return ROOT/f'experiments/examples/spark300b_l4_{suffix}.json'

    def test_two_topologies_match_legacy_bytes(self):
        for suffix,decode in [('dp16ep16','decode_2node'),('dp16ep32','decode_4node')]:
            with tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)/'new'
                report=generate(self.experiment(suffix),out)
                self.assertEqual(set(report['files']),{'master','store','prefill','decode','router'})
                for role in report['files']:
                    old=decode if role=='decode' else role
                    self.assertEqual((out/f'{role}.sh').read_bytes(),
                        (ROOT/f'artifacts/legacy/v0_1/output/300b_preview/{old}.sh').read_bytes())

    def test_idempotent_new_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/'a',Path(tmp)/'b'
            generate(self.experiment(),a);generate(self.experiment(),b)
            self.assertEqual({p.name:p.read_bytes() for p in a.iterdir()},
                             {p.name:p.read_bytes() for p in b.iterdir()})
            with self.assertRaises(ValueError): generate(self.experiment(),a)

    def test_bad_reference(self):
        with self.assertRaises(ValueError): resolve(ROOT,'missing.json')
        with self.assertRaises(ValueError): resolve(ROOT,'../outside.json')

    def test_model_and_mode_validation(self):
        exp=json.loads(self.experiment().read_text())
        for key,value in [('model','other'),('mode','execute')]:
            bad=copy.deepcopy(exp);bad[key]=value
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/'exp.json';p.write_text(json.dumps(bad))
                with self.assertRaises(ValueError): load_experiment(p)

    def test_missing_and_multiple_decode_rejected(self):
        from unittest.mock import patch
        import kvcache_lab.catalog as catalog
        exp=json.loads(self.experiment().read_text())
        deployment=catalog.read_json(resolve(ROOT,exp['deployment']))
        for roles in [dict(deployment['scripts'],decode_extra='decode_4node'),
                      {k:v for k,v in deployment['scripts'].items() if k!='decode'}]:
            bad=copy.deepcopy(deployment);bad['scripts']=roles
            original=catalog.read_json
            def reader(path):
                if Path(path).name==Path(exp['deployment']).name:return bad
                return original(path)
            with patch.object(catalog,'read_json',side_effect=reader):
                with self.assertRaises(ValueError): load_experiment(self.experiment())

if __name__=='__main__': unittest.main(verbosity=2)
