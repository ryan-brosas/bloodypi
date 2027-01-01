# Providers and models

`bloodypi` resolves `std.Redacted<str>` credentials through `CredentialService` from explicit CLI flags, environment variables, and `~/.bloodypi/agent/auth.json`. It supports 44 built-in providers, API keys, 10 OAuth flows, multi-type model catalogs (`chat`, `image`, `classifier`), remote catalog refresh, custom `models.json` providers, and ordered virtual model fallback routing.

## API keys and environment variables

`FileCredentialService` (`packages/coding-agent/src/core/runtime/auth_service.blood`) checks credentials in this order:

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

Anthropic tokens starting with `sk-ant-oat` are treated as OAuth tokens automatically. `packages/ai/src/auth/resolve.blood` stays free of `std.sys.Process` and rejects `!cmd` strings instead of returning them as literal keys. `packages/coding-agent/src/core/model_catalog.blood` resolves `!cmd` entries in `auth.json` through `packages/coding-agent/src/core/config_value.blood`.

## Auth CLI subcommands and `auth_guidance`

Manage stored credentials with `bloodypi auth`:

- `bloodypi auth status` lists known providers and whether each is configured via `explicit`, `env`, or `auth.json`.
- `bloodypi auth check` matches `status`, and exits with code `1` if no provider is configured.
- `bloodypi auth login <provider> [--api-key <key>] [--no-browser]` runs OAuth login for supported providers, or stores an API key with `--api-key`, refreshing the remote model catalog on success.
- `bloodypi auth logout <provider>` removes a provider entry from `auth.json`.

When credentials are missing, expired, or rejected, `packages/coding-agent/src/core/auth_guidance.blood` (`guidance_for_provider`, `AuthProblem`, `AuthMethodHint`) formats secret-free remediation steps matched to each provider's auth type (`ApiKeyOnly`, `OAuthOnly`, or `OAuthOrApiKey`). For OAuth-only providers, guidance explicitly distinguishes key-based siblings (for example, `OPENAI_API_KEY` authenticates `openai` rather than `openai-codex`, and `GEMINI_API_KEY` authenticates `google` rather than `google-ai-ultra`).

In the interactive TUI, use `/login` and `/logout` to perform the same actions via overlays.

## OAuth providers

`bloodypi` implements OAuth PKCE browser loopback and device-code flows for 10 providers:

| Provider | Display name | Flow | Redirect or device endpoint |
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

## Multi-type model catalog (`chat`, `image`, `classifier`)

`pi_ai.non_chat_catalog.ModelCatalog` and `pi_coding_agent.core.model_catalog.ModelCatalogSnapshot` load three typed model pools (`ModelType`: `chat`, `image`, `classifier`) by merging built-in catalogs (`catalog_generated.blood`), cached remote catalogs (`models-store.json`), and custom definitions (`models.json`):

- `chat` holds conversation and coding models used by the CLI, TUI, RPC, and `--list-models`.
- `image` holds image generation models (`openrouter-images`, `openrouter-chat-images`, `pi-image`) queried and invoked via `pi_ai.images.generate_images` and `bloodmode`'s `models.generateImages`.
- `classifier` holds classification and decision models (`openai-decisions`, `pi-decision`, `llama-cpp-classify`, `cloudflare-workers-ai-system-one`, `typesafe-system-one`) queried and invoked via `pi_ai.classifiers.classify` and `bloodmode`'s `models.classify`.

### Outbound identity headers (`Config.headers`)

`SessionRuntime` populates `pi_agent.loop.Config.headers` (`packages/agent/src/types.blood`) from `packages/coding-agent/src/core/client_identity.blood` (`default_request_headers`, `ClientIdentity`, `UserAgentMode`, `ClientAttribution`). Requests carry a formatted `User-Agent` (appending the client token only for first-party `pi.dev` hosts) and provider attribution headers for OpenRouter, NVIDIA NIM, and OpenCode.

### Remote catalog refresh (`models-store.json`)

When online (without `--offline`), `bloodypi` caches provider model catalogs in `~/.bloodypi/agent/models-store.json` by fetching `https://pi.dev/api/models/providers/<provider>?types=chat,image,classifier`.

- Cached catalogs use a 4-hour (`14,400,000` ms) TTL tracked by `checkedAt`.
- Conditional requests send `If-None-Match` with the stored `etag` and update `checkedAt` on HTTP `304`.
- Models are routed into the `chat`, `image`, or `classifier` pool based on their `type` field.

## Auth-only `--list-models`

`bloodypi --list-models [search]` filters the merged chat and virtual model catalog to providers that currently have valid credentials. If `search` is given, it matches case-insensitively against `provider/model` and model display names.

## Custom providers (`models.json`)

See the generated [Models Configuration](models-configuration.md) reference for the complete field table built from `packages/ai/src/providers/model_schema.blood` (`pi_ai.model_schema`, exporting `model_cost_schema`, `model_input_limits_schema`, `model_prompt_cache_schema`, `provider_compat_schema`, `thinking_level_schema`, and `api_id_schema`) and `packages/coding-agent/src/core/schemas/{models,settings,references}.blood`. Validate a file with `bloodypi schemas validate models <path>`, and regenerate or drift-check the reference with `packages/coding-agent/scripts/generate-references.sh [--check]` (or `bloodypi schemas references [--out <path>] [--check]`).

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

### Request limits and compatibility

Chat adapters reserve room for the input before sending an output limit. They use the last successful usage report that still describes the transcript and estimate newer text at 3.5 characters per token. A newly inserted summary invalidates older usage. The safety margin is at least 4,096 tokens. For larger windows it grows to 15% of the estimated input when that still leaves room for 32,768 output tokens.

Set `compat` on a provider, a model, or a specific `modelOverrides` entry. The most specific setting wins for each field. OpenAI Completions honors `maxTokensField` and `supportsUsageInStreaming`. Set `supportsFinishReason` to `false` only for compatible servers that omit `finish_reason`. OpenAI and Codex Responses raise smaller limits to their minimum of 16 tokens. Set `supportsMaxOutputTokens` to `false` for models that reject the field. Direct OpenAI requests with a ChatGPT sign-in token omit both the output limit and temperature. Anthropic uses `forceAdaptiveThinking` and `supportsTemperature` to override model defaults. For example, Opus 4.8 uses summarized adaptive thinking with an effort level when enabled and sends an explicit disabled setting when off.

### Stream termination

Assistant messages preserve `rawStopReason` and `responseId` when provided by the adapter. OpenAI Responses requires a terminal event and a completed item for every executable tool call. An interrupted stream produces an error. Only `max_output_tokens` maps an incomplete response to `length`. Gemini and Vertex also report `length` for `CONTINUATION`. The agent can retry transient errors within its retry budget. Content filters and unknown incomplete reasons end the turn.

## Virtual models and fallback routing

`models.json` can define virtual model aliases under `"virtualModels"` (either as an array of `{ "name", "targets", "description" }` objects or as a `{ "<name>": ["provider/model", ...] }` map). `packages/coding-agent/src/core/virtual_models.blood` (`route_virtual_model`, `VirtualModelState`) provides ordered fallback routing:

- Resolves the first candidate in `targets` that exists in the available catalog.
- Applies a thinking suffix on the virtual model name (such as `fast:low`) when the matched candidate does not specify one.
- Classifies failures into `FallbackErrorKind` (`Transient`, `RateLimit`, `Auth`, `ModelUnavailable`, `NonRetryable`) and advances to the next candidate on retryable errors (`is_retryable_fallback_error`).
- Persists sticky active-target state along the session branch as `custom` entry `pi.virtual-model-state` so continuations keep the active candidate without flapping. Runtime failover and branch restoration run in `packages/coding-agent/src/core/runtime/virtual_routing.blood` (`ensure_virtual_route_ready`, `try_advance_virtual_fallback`, `load_branch_virtual_state`, `restore_virtual_state_from_session`).

## Flagship default model selection

When no `--model` flag or `defaultModel` setting is given, `packages/coding-agent/src/core/model_defaults.blood` (`pick_default_model`) selects a flagship default for the active provider:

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
