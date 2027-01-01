"""Standalone CLI for the experimental free-tier router; does not modify books."""
from __future__ import annotations
import argparse
import json
import os
import sys
from slife_engine.free_router import generate, configured_routes, RoutesExhausted


def main(argv=None):
    parser = argparse.ArgumentParser(description='Test the opt-in free-model router')
    parser.add_argument('--check', action='store_true', help='List configured routes without calling APIs')
    parser.add_argument('--prompt', default='Reply with exactly: router ready', help='Text prompt')
    parser.add_argument('--max-tokens', type=int, default=120)
    args = parser.parse_args(argv)
    if args.check:
        routes = configured_routes()
        print(json.dumps({'configured_routes': [{'provider': r.provider, 'model': r.model} for r in routes], 'count': len(routes)}, indent=2))
        return 0 if routes else 2
    try:
        def event(e):
            print(f"[{e['event']}] {e['provider']} / {e['model']}", file=sys.stderr)
        text, provider, model = generate('You are a concise writing and coding assistant.', args.prompt,
                                         max_tokens=args.max_tokens, on_event=event)
        print(text)
        print(f'Provider: {provider} | Model: {model}', file=sys.stderr)
        return 0
    except (RoutesExhausted, ValueError) as exc:
        print(f'Router unavailable: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
