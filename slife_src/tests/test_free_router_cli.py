import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import free_router_cli


class RouterCLITests(unittest.TestCase):
    def test_check_without_keys(self):
        with patch.dict('os.environ', {}, clear=True):
            output = io.StringIO()
            with redirect_stdout(output):
                status = free_router_cli.main(['--check'])
        self.assertEqual(status, 2)
        self.assertIn('"count": 0', output.getvalue())


if __name__ == '__main__':
    unittest.main()
