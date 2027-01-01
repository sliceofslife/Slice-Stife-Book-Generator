"""Launch the existing Tkinter app with opt-in free-model routing.

Use `python launch_free_router.py` instead of `python app.py` to test.
The normal app.py launch remains unchanged.
"""
from __future__ import annotations

import runpy
from pathlib import Path
from slife_engine.router_integration import install


def main():
    routes = install()
    if not routes:
        raise SystemExit('No free provider keys configured. Set GROQ_API_KEY or OPENROUTER_API_KEY locally or use API Setup in the existing app first.')
    print('Free router enabled: ' + ', '.join(f'{r.provider}/{r.model}' for r in routes), flush=True)
    runpy.run_path(str(Path(__file__).with_name('app.py')), run_name='__main__')


if __name__ == '__main__':
    main()
