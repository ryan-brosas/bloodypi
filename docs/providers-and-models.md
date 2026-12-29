# Providers and models

`bloodypi` resolves credentials from explicit CLI flags, environment variables, and `~/.bloodypi/agent/auth.json`. It supports 44 built-in providers, API keys, 10 OAuth flows, remote catalog refresh, custom `models.json` providers, and virtual model aliases.

## API keys and environment variables

Credentials are checked in this order:

1. Explicit `--api-key <key>` flag.
2. Provider environment variables.
3. `~/.bloodypi/agent/auth.json` (or `$BLOODYPI_AGENT_DIR/auth.json`).

| Provider | Environment variables |
| --- | --- |
| `anthropic` | `ANTHROPIC_API_KEY`, `ANTHROPIC_OAUTH_TOKEN` |
| `openai` | `OPENAI_API_KEY` |
| `google` | `GEMINI_API_KEY`, `GOOGLE_API_KEY` |
| `google-vertex` | `GOOGLE_CLOUD_API_KEY`, `GOOGLE_API_KEY` |
| `openrouter` | `OPENROUTER_API_KEY` |
| `groq` | `GROQ_API_KEY` |
| `xai` | `XAI_API_KEY` |
| `deepseek` | `DEEPSEEK_API_KEY` |
| `mistral` | `MISTRAL_API_KEY` |
| `cerebras` | `CEREBRAS_API_KEY` |
| `azure`, `azure-openai-responses` | `AZURE_OPENAI_API_KEY` |
| `github-copilot` | `COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN` |

Anthropic tokens starting with `sk-ant-oat` are treated as OAuth tokens automatically.

## Auth CLI subcommands

Manage stored credentials with `bloodypi auth`:

- `bloodypi auth status`: List known providers and whether each is configured via `explicit`, `env`, or `auth.json`.
- `bloodypi auth check`: Same as `status`, but exits with code `1` if no provider is configured.
- `bloodypi auth login <provider> [--api-key <key>] [--no-browser]`: Run OAuth login for supported providers, or store an API key with `--api-key`. Refreshes the provider's remote model catalog on success.
- `bloodypi auth logout <provider>`: Remove a provider entry from `auth.json`.

In the interactive TUI, use `/login` and `/logout` to perform the same actions via overlays.

## OAuth providers

`bloodypi` implements OAuth PKCE browser loopback and device-code flows for 10 providers:

| Provider | Display name | Flow | Redirect / device endpoint |
| --- | --- | --- | --- |
| `github-copilot` | GitHub Copilot | Device code | `https://github.com/login/device/code` |
| `openai-codex` | OpenAI Codex | PKCE browser | `http://localhost:1455/auth/callback` |
| `anthropic` | Anthropic (Claude Pro/Max) | PKCE browser | `http://localhost:53692/callback` |
| `openrouter` | OpenRouter | PKCE browser | `/oauth/callback` |
| `google-ai-ultra` | Google AI Ultra | PKCE browser | `/oauth2callback` |
| `openai-chatgpt` | OpenAI ChatGPT | PKCE browser | `http://localhost:1455/auth/callback` |
| `xai` | xAI | Device code | `https://auth.x.ai/oauth2/device/code` |
| `kimi-coding` | Kimi Code | Device code | `https://auth.kimi.com/api/oauth/device_authorization` |
| `meta` | Meta | Device code | `https://auth.meta.com/oidc/device/authorization/` |
| `radius` | Radius | PKCE browser | `http://localhost:1456/oauth/callback` |

Expired OAuth tokens are refreshed automatically using the stored `refresh` token before requests are sent.

### OpenAI Codex ChatGPT OAuth

`openai-codex` uses `https://auth.openai.com/oauth/authorize` with `id_token_add_organizations=true`, `codex_cli_simplified_flow=true`, and `originator=bloodypi`. After token exchange, `bloodypi` decodes the JWT access token payload, extracts `chatgpt_account_id` from the `https://api.openai.com/auth` claim, and stores it as `accountId` in `auth.json`. Token refresh for `auth.openai.com` uses form-encoded `application/x-www-form-urlencoded` requests.

## Remote catalog refresh (`models-store.json`)

When online (without `--offline`), `bloodypi` caches provider model catalogs in `~/.bloodypi/agent/models-store.json` by fetching `https://pi.dev/api/models/providers/<provider>?types=chat,image,classifier`.

- Cached catalogs use a 4-hour (`14_400_000` ms) TTL tracked by `checkedAt`.
- Conditional requests send `If-None-Match` with the stored `etag` and update `checkedAt` on HTTP `304`.
- Non-chat models (where `type` is present and not `"chat"`) are skipped when loading chat models.

## Auth-only `--list-models`

`bloodypi --list-models [search]` filters the merged catalog (built-in catalog, `models.json`, and `models-store.json`) to providers that currently have valid credentials. If `search` is given, it matches case-insensitively against `provider/model` and model display names.

## Custom providers (`models.json`)

Define custom providers and models in `~/.bloodypi/agent/models.json` under a top-level `"providers"` object:

```json
{
	"providers": {
		"local-vllm": {
			"api": "openai-completions",
			"baseUrl": "http://localhost:8000/v1",
			"apiKey": "optional-key",
			"headers": {
				"X-Custom-Header": "value"
			},
			"models": [
				{
					"id": "qwen-coder",
					"name": "Qwen Coder",
					"reasoning": true,
					"contextWindow": 131072,
					"maxTokens": 8192
				}
			]
		}
	}
}
```

Supported `api` values:

- `anthropic-messages`
- `openai-responses` (aliases: `openai-codex-responses`, `azure-openai-responses`)
- `openai-completions`
- `google-generative-ai` (alias: `google-vertex`)
- `pi-messages`
- `google-interactions`
- `mistral-conversations`
- `bedrock-converse-stream`

## Virtual models

`models.json` can also define virtual model aliases under `"virtualModels"` (either as an array of `{ "name", "targets" }` objects or as a `{ "<name>": ["provider/model", ...] }` map). When you pass a virtual model name to `--model`, `bloodypi` resolves the first target in `targets` that exists in the catalog. A thinking suffix on the virtual model name (such as `fast:low`) is applied if the matched target does not already specify one.

## Flagship default model selection

When no `--model` flag or `defaultModel` setting is given, `packages/coding-agent/src/model_defaults.blood` selects a flagship default for the active provider:

- `openai-codex`: `gpt-6.3-astra`
- `openai`: `gpt-6.2-sol`
- `anthropic`: `claude-sonnet-5-6`
- `google`: `gemini-3.1-pro-preview`
- `google-ai-ultra`: `gemini-4-neon`
- `google-vertex`: `gemini-4-argon`
- `amazon-bedrock`: `us.anthropic.claude-opus-5-5`
- `deepseek`: `deepseek-v4-pro`
- `github-copilot`: `gpt-6.1-sol`
- `openrouter`: `moonshotai/kimi-k2.7-code`
- `xai`: `grok-4.7`
- `groq`: `openai/gpt-oss-120b`
- `cerebras`: `gpt-oss-120b`
- `mistral`: `mistral-medium-latest`
- `kimi-coding`: `kimi-for-coding`
- `radius`: `deepseek-v4.1-flash`
- `meta`: `muse-spark-1.3`

If no `--provider` or `defaultProvider` is set, `bloodypi` checks the table above against authenticated models in order, falling back to the first available model or `anthropic/claude-sonnet-5-6`.
