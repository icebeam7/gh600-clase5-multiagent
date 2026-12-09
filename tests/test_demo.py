import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import demo

class TestLab(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(demo.parse('```json\n{"x":1}\n```'), {'x':1})

    def test_invalid(self):
        with self.assertRaises(ValueError): demo.parse('[]')
        with self.assertRaises(ValueError): demo.require({'x':''},['x'])

    def test_call_combines_prompt_and_response(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            
            completed = demo.subprocess.CompletedProcess(
                args=['copilot'],
                returncode=0,
                stdout='{"requirements":"cerrar una vez"}',
                stderr='',
            )

            with patch.object(demo.subprocess, 'run', return_value=completed):
                result = demo.call(out, 'analista', 'Identifica criterios')
            
            artifacts = list(out.glob('analista-*.json'))
            
            self.assertEqual(len(artifacts), 1)
            
            record = demo.load(artifacts[0])
            
            self.assertIn('prompt', record)
            
            self.assertEqual(record['stdout'], '{"requirements":"cerrar una vez"}')
            
            self.assertEqual(record['stderr'], '')
            
            self.assertEqual(record['exit_code'], 0)
            
            self.assertEqual(record['prompt'], demo.load(artifacts[0])['prompt'])
            
            self.assertEqual(result['span'], artifacts[0].stem.removeprefix('analista-'))
    
    def test_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); demo.conflict(p,True)
            self.assertEqual(demo.load(p/'decision.json')['winner'],'agent-a')
            r=demo.load(p/'conflict.json')
            self.assertTrue(r['tests']['agent-a']['passed']); self.assertFalse(r['tests']['agent-b']['passed']); self.assertIn('UU tickets.py',r['status'])
            self.assertEqual((p/'git-sandbox'/'tickets.py').read_text(),demo.GOOD)
if __name__=='__main__': unittest.main()
