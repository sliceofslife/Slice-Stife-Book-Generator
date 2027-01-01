# Security notes (private development)

- Never commit `slife_src/data/settings.json`, API keys, tokens, generated manuscripts, or personal project data.
- The current API wizard stores keys as plaintext JSON locally. Treat that file as sensitive until secure OS credential storage is implemented.
- If a key was pasted into a chat or committed to Git, revoke it at the provider and issue a new one. Removing the file in a later commit does not remove it from Git history.
- Do not share replacement keys in chat. Enter them locally in the application.
- Before testing real providers, run offline tests with dummy credentials and confirm logs do not reveal secrets.
- Future improvement: use Windows Credential Manager via a supported Python credential-store library, with nonsecret preferences kept separately.
