# Free-model router (experimental, opt-in)

The original `python app.py` remains unchanged. An **optional** desktop launcher now connects the free router to the existing LLM call interface. Do not merge this experimental branch until a real manuscript smoke test passes. Free tiers have quotas; this is not unlimited usage.

## Providers and keys

- Groq: create a key at https://<scrubbed-url-domain>.
- OpenRouter: create a key at https://<scrubbed-url-domain>.
- Existing locally saved Groq/OpenRouter keys can be used by the optional launcher. No keys are committed or printed.
- Gemini is not yet connected.

## Windows PowerShell quick start

From `slife_src`:

```powershell
python free_router_cli.py --check
python launch_free_router.py
```

The first command checks **environment** keys only. The desktop launcher can additionally read your existing local app settings. For a CLI-only smoke test, set `GROQ_API_KEY` or `OPENROUTER_API_KEY` in your current PowerShell session using your preferred secure environment-key workflow, then run:

```powershell
python free_router_cli.py --prompt 'Give me three original mystery plot ideas'
```

Offline tests:

```powershell
python -m unittest discover -s tests -p 'test_free_router*.py'
python -m unittest discover -s tests -p 'test_router_integration.py'
```

## Safeguards and limitations

- Only allowlisted free endpoints are attempted; no paid-model fallback.
- Tries Groq GPT-OSS 120B, Qwen 3.8 27B, GPT-OSS 20B, then OpenRouter free router if configured.
- On 429/5xx/timeouts, tries the next route. Authentication or bad-request errors stop routing.
- Events exclude prompts and credentials.
- The optional launcher swaps the in-process LLM call function before loading the app; it does **not** modify saved manuscripts or source files.
- The current legacy generation engine still has short-chapter/word-count problems. Router integration alone does not solve them.
- Model switches can change writing style. Continuity and length validation remain essential.
- Live provider compatibility and a full generation test have not been verified.
