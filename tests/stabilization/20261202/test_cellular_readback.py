import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('cellular', Path(__file__).resolve().parents[3] / 'services/nuxel-bridge/src/cellular.py')
cellular = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cellular)

class ReadbackTests(unittest.TestCase):
    def test_busctl_quoted_fields(self):
        output = 'a{ss} 3 "registration" "REGISTERED_HOME" "phase" "ACTIVE" "detail" "two words"'
        self.assertEqual(cellular._match_dict(output)['detail'], 'two words')
        with patch.object(cellular,'_run', return_value=subprocess.CompletedProcess([],0,output,'')):
            self.assertEqual(cellular._cp_data_state()['registration'],'REGISTERED_HOME')
    def test_failed_or_malformed_readback(self):
        self.assertEqual(cellular._match_dict('a{ss} 1 "unfinished'),{})
        with patch.object(cellular,'_run', return_value=subprocess.CompletedProcess([],1,'','failed')):
            self.assertEqual(cellular._cp_data_state(),{})

if __name__ == '__main__': unittest.main()
