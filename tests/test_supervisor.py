"""Ownership guards mocked on Windows; real Linux /proc integration remains pending."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from kvcache_lab import supervisor as s

class SupervisorTests(unittest.TestCase):
 def file(self,p):
  p.write_text(json.dumps({'pid':100,'pgid':100,'starttime':'50','token':'expected'}));return str(p)
 def test_pid_reuse_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p=self.file(Path(t)/'pid.json')
   with patch.object(s,'identity',return_value={'pid':100,'pgid':100,'starttime':'51'}):
    with self.assertRaises(ValueError):s.verify(p)
 def test_leader_missing_with_children_refused(self):
  with tempfile.TemporaryDirectory() as t:
   p=self.file(Path(t)/'pid.json')
   with patch.object(s,'members',return_value=[101]),patch.object(s,'verify',side_effect=FileNotFoundError):
    with self.assertRaises(RuntimeError):s.stop(p,0)
 def test_token_mismatch_never_signals(self):
  with tempfile.TemporaryDirectory() as t:
   p=self.file(Path(t)/'pid.json')
   with patch.object(s,'members',return_value=[100]),patch.object(s,'verify',side_effect=ValueError('token mismatch')),patch.object(s.os,'killpg',create=True) as kill:
    with self.assertRaises(ValueError):s.stop(p,0)
    kill.assert_not_called()
 def test_unterminated_group_blocks(self):
  with tempfile.TemporaryDirectory() as t:
   p=self.file(Path(t)/'pid.json')
   with patch.object(s,'members',return_value=[100]),patch.object(s,'verify',return_value={'pid':100,'pgid':100}),patch.object(s.os,'killpg',create=True) as kill:
    with self.assertRaises(TimeoutError):s.stop(p,0)
    kill.assert_called_once()

if __name__=='__main__':unittest.main(verbosity=2)
