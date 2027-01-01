import os
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from slife_engine.free_router import ROUTES, configured_routes, generate, RoutesExhausted


class FakeClient:
    calls = []
    def __init__(self, api_key, base_url):
        self.base_url = base_url
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
    def create(self, **kwargs):
        self.calls.append(kwargs['model'])
        if kwargs['model'] == ROUTES[0].model:
            exc = Exception('rate limited')
            exc.status_code = 429
            raise exc
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='working'))])


class FreeRouterTests(unittest.TestCase):
    def test_no_keys_no_routes(self):
        self.assertEqual(configured_routes({}), [])
    def test_fallback(self):
        FakeClient.calls = []
        with patch.dict(os.environ, {'GROQ_API_KEY': 'test-placeholder'}, clear=True):
            result = generate('system', 'prompt', routes=ROUTES[:2], client_factory=FakeClient)
        self.assertEqual(result[0], 'working')
        self.assertEqual(FakeClient.calls, [ROUTES[0].model, ROUTES[1].model])
    def test_no_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RoutesExhausted):
                generate('system', 'prompt')


if __name__ == '__main__':
    unittest.main()
