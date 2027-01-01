import os
import unittest
from unittest.mock import patch
from slife_engine import llm
from slife_engine import router_integration


class RouterIntegrationTests(unittest.TestCase):
    def test_opt_in_adapter_returns_existing_call_shape(self):
        original = llm.call
        try:
            with patch.dict(os.environ, {'GROQ_API_KEY': 'placeholder'}, clear=True):
                with patch.object(router_integration, 'load_settings', return_value={}):
                    routes = router_integration.install()
                self.assertTrue(routes)
                with patch.object(router_integration.free_router, 'generate', return_value=('hello', 'groq', 'model')) as fake:
                    self.assertEqual(llm.call('system', 'prompt'), ('hello', 0.0))
                    fake.assert_called_once()
        finally:
            llm.call = original


if __name__ == '__main__':
    unittest.main()
