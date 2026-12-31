# pi_ai

LLM wire protocols, SSE stream decoders, 44-provider model catalog, catalog generator, credential storage, OAuth authentication, and cross-provider message transforms.

## Purpose and layer

`pi_ai` sits in the provider and protocol layer of the 15-package workspace (`workspace.blood`). It depends on `pi_schema` and four Blood libraries. Downstream packages `pi_mcp`, `pi_agent`, `pi_tui`, `pi_bloodmode`, `pi_durable`, `pi_repomap`, `pi_coding_agent`, and `pi_evals` build on `pi_ai`.

## Dependencies and capability grants

`packages/ai/package.blood` declares three batches (`pi_ai`, `catalog`, and `tests`), the workspace dependency `pi_schema`, and four Blood libraries.

- `fuzzy` (`source: .Blood`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `http.tls` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `schedule` (`source: .Blood`, `caps: [.Clock]`)

Runtime functions declare the capabilities they use through `needs`.

- `http.Client`
- `std.sys.Clock`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Net`
- `std.sys.Poll`
- `std.sys.Random`
- `std.tasks.Tasks`

## Source files and exports

The layout mirrors the [upstream package](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/ai) across catalog generation, wire protocols, provider metadata, credentials, shared utilities, and test scripts. Public `pi_ai` namespaces remain stable across directory changes.

| Directory | Responsibility |
| --- | --- |
| `catalog/` | Four-stage model catalog pipeline, family rules, source parsers, 44 provider definitions, and Blood code generator |
| `src/` | Core message and model types, provider-indexed `Models` catalog, persistent `ModelsStore`, generated catalog data, cache warming, session resources, image and classifier clients, and streaming HTTP client |
| `src/api/` | Wire protocol request encoders, SSE stream decoders, constrained sampling, Azure OpenAI configuration, output clamping, and transcript transforms |
| `src/providers/` | Canonical 44-provider registry, header transforms, model and compat JSON Schemas, Radius config, OpenRouter personalization, and loopback `FauxServer` |
| `src/auth/` | Credential store, OAuth PKCE and device-code flows, JWT helpers, and stored-owns-provider credential resolution |
| `src/utils/` | SSE parsing, transcript token estimation, header merging, client identity, retry classification, overflow detection, Unicode sanitization, streaming JSON, and tool schema validation |
| `scripts/` | Shell entry points to regenerate and verify `src/catalog_generated.blood` |
| `scripts/test/` | Test-only batch with loopback fixtures and unit and protocol regression suites |

### Catalog pipeline (`catalog/`)

- `catalog/define.blood`: Provider definition contracts, compatibility and thinking-level merge helpers, input-limit helpers, and `models.dev` mappers (`pi_ai.catalog.define`).
- `catalog/reasoning.blood`: Shared reasoning effort, token budget, and thinking-level mapping rules (`pi_ai.catalog.reasoning`).
- `catalog/families/`: Family rule passes for `anthropic.blood`, `deepseek.blood`, `google.blood`, `kimi.blood`, and `openai.blood`.
- `catalog/sources/`: JSON parsers and HTTP fetchers for `models_dev.blood`, `openrouter.blood`, and `vercel_ai_gateway.blood`.
- `catalog/providers/`: Provider definitions split across `core.blood`, `cloud.blood`, `routers.blood`, `open_weights.blood`, and `registry.blood` covering all 44 upstream `KnownProvider` IDs.
- `catalog/build.blood`: Four-stage build pipeline and structural invariant validator (`pi_ai.catalog.build`).
- `catalog/generate.blood`: Deterministic code generator and CLI supporting `--check` and `--write` for `src/catalog_generated.blood` (`pi_ai.catalog.generate`).

### Core runtime (`src/`)

- `src/lib.blood`: Shared stream types and helpers including `ready`, `HttpRequestSpec`, `StreamOptions`, `thinking_budget_for_level`, `thinking_effort_str`, `compute_usage_cost`, `join_url`, `push_copilot_headers`, JSON helpers, and `post_json_sync`.
- `src/types.blood`: Core message and model types `Role`, `ThinkingLevel`, `StopReason`, `UsageCost`, `Usage`, `combine_usage`, `ContentBlock`, `Message`, `ModelType`, `ModelInfo`, `ToolSpec`, `ToolResult`, `ModelContext`, `MessageUpdateDelta`, and JSON codecs.
- `src/models.blood`: Model catalog types (`ApiKind`, `ModelCostRates`, `ModelCostTier`, `ModelInputLimits`, `ModelPromptCache`, `ThinkingLevelMap`, `ModelCompat`, `ModelSpec`, `ResolvedModel`), endpoint defaults, `models.json` and store loaders, catalog merging, and fuzzy model resolution.
- `src/model_catalog.blood`: Provider-indexed `Models` and `ProviderEntry` collection with `Models.from_builtin`, `Models.from_catalog`, provider and typed model lookups, chat filtering, dynamic provider registration, chat model upserts, and three-layer header precedence (`pi_ai.model_catalog`).
- `src/non_chat_catalog.blood`: Multi-type `ModelCatalog`, image and classifier store and `models.json` loaders, catalog merging, `ModelInfo` projections, and typed catalog queries.
- `src/models_store.blood`: Persistent provider-keyed `models-store.json` storage with `DEFAULT_TTL_MS`, ETag freshness checks, source-origin pinning, and atomic writes (`pi_ai.models_store`).
- `src/catalog_generated.blood`: Generated built-in catalogs `catalog_models`, `builtin_image_models`, and `builtin_classifier_models`.
- `src/cache_warming.blood`: Prompt cache warming policy, `break_even_turns`, `evaluate_cache_warming`, TTL delay math, and Anthropic replayability checks (`pi_ai.cache_warming`).
- `src/session_resources.blood`: Thread-safe `SessionResourceRegistry` tracking session-scoped `SessionResourceEntry` records for disposal on session end (`pi_ai.session_resources`).
- `src/client.blood`: Streaming HTTP client `stream_cancellable` and `stream` with credential resolution, retry classification, structured error extraction, and default `User-Agent` headers.
- `src/images.blood`: Image generation client `ImageApiKind`, `ImageModelSpec`, `ImagesContext`, `ImagesOptions`, `AssistantImages`, and `generate_images`.
- `src/classifiers.blood`: Classifier client `ClassifierApiKind`, `ClassifierModelSpec`, `ClassifierQuestion`, `ClassifierContext`, `ClassifierOptions`, `ClassifierAnswer`, `ClassifierResult`, and `classify`.

### Wire protocols (`src/api/`)

- `src/api/anthropic.blood`: Anthropic Messages API `build_request` and `Decoder`.
- `src/api/azure_openai_config.blood`: Azure OpenAI deployment mapping, endpoint normalization, and Responses URL builder (`pi_ai.api.azure_openai_config`).
- `src/api/bedrock.blood`: AWS Bedrock Converse `AwsCredentials`, `SigV4Params`, `SigV4Scope`, `sign_request_sigv4`, `build_request`, and `Decoder`.
- `src/api/constrained_sampling.blood`: Constrained sampling validation, strict JSON Schema support checks, and OpenAI grammar tool encoding (`pi_ai.api.constrained_sampling`).
- `src/api/google.blood`: Google Generative AI and Vertex AI `build_request` and `Decoder`.
- `src/api/google_interactions.blood`: Google Interactions API `build_request` and `Decoder`.
- `src/api/mistral.blood`: Mistral Conversations API `ToolCallIdNormalizer`, `normalize_tool_call_id`, `build_request`, and `Decoder`.
- `src/api/openai_completions.blood`: OpenAI Chat Completions, Mistral, OpenRouter, and Copilot `build_request` and `Decoder`.
- `src/api/openai_responses.blood`: OpenAI Responses, Azure OpenAI Responses, and Codex `build_request` and `Decoder`.
- `src/api/pi_messages.blood`: Pi Messages API `build_request` and `Decoder`.
- `src/api/simple_options.blood`: Output token clamping against context windows and safety margins.
- `src/api/transform_messages.blood`: Cross-provider message normalization `transform_for_model`.

### Providers (`src/providers/`)

- `src/providers/all.blood`: `ProviderAuthKind`, `ProviderDescriptor`, `all_known_providers` covering all 44 upstream `KnownProvider` IDs, `find_provider_descriptor`, `known_provider_ids`, and `transform_provider_headers` (`pi_ai.providers.all`).
- `src/providers/compat_schema.blood`: API-specific and merged compatibility JSON Schemas (`pi_ai.providers.compat_schema`).
- `src/providers/model_schema.blood`: Single-source JSON Schema definitions for model costs, input limits, prompt cache lifetimes, provider compatibility, thinking levels, and API IDs (`pi_ai.model_schema`).
- `src/providers/schema_builders.blood`: Shared `pi_schema` helpers for model metadata and compatibility schemas (`pi_ai.providers.schema_builders`).
- `src/providers/openrouter_user_models.blood`: OpenRouter `/models/user` parser, per-token pricing conversion, and catalog personalization (`pi_ai.providers.openrouter_user_models`).
- `src/providers/radius_config.blood`: Radius gateway `/v1/config` parser, model conversion, and gateway origin pinning (`pi_ai.providers.radius_config`).
- `src/providers/faux.blood`: Scripted loopback HTTP server `FauxServer` replaying queued OpenAI Responses and Chat Completions SSE transcripts (`pi_ai.faux`).

### Authentication (`src/auth/`)

- `src/auth/types.blood`: `StoredCredential`, `CredentialKind`, `CredentialInfo`, `RefreshPolicy`, and `CredentialError` (`pi_ai.auth.types`).
- `src/auth/helpers.blood`: Token expiry skew checks, JWT claim extraction, lossless `auth.json` encoding and decoding, and atomic `0600` file writes (`pi_ai.auth.helpers`).
- `src/auth/credential_store.blood`: Serialized, mutex-backed `CredentialStore` with atomic persistence and locked single-flight OAuth refresh (`pi_ai.auth.credential_store`).
- `src/auth/context.blood`: `AuthContext` combining credential store, redacted explicit keys, environment overrides, and tilde path checks (`pi_ai.auth.context`).
- `src/auth/resolve.blood`: Stored-owns-provider credential resolution plus Anthropic workload identity federation and Google Vertex ADC detection (`pi_ai.auth.resolve`).
- `src/auth/oauth.blood`: OAuth PKCE and device-code flow, loopback callback server, token refresh, and provider configurations (`pi_ai.oauth`).
- `src/auth/auth.blood`: Top-level credential helpers `AuthSource`, `ResolvedAuth`, `redact_secret`, `provider_env_vars`, `default_auth_path`, `resolve_auth`, `resolve_api_key`, `has_provider_auth`, `list_auth_file_providers`, `save_oauth_credential`, and `resolve_or_refresh_credential` (`pi_ai.auth`).

### Utilities (`src/utils/`)

- `src/utils/sse.blood`: Server-Sent Events parser wrapping `http.SseParser` (`pi_ai.sse`).
- `src/utils/estimate.blood`: Transcript token estimation using the last valid assistant usage while ignoring pre-compaction measurements (`pi_ai.estimate`).
- `src/utils/headers.blood`: Case-insensitive header lookup, merging, and sensitive header redaction (`pi_ai.utils.headers`).
- `src/utils/identity.blood`: `ClientIdentity` merging and `User-Agent` formatting (`pi_ai.utils.identity`).
- `src/utils/hash.blood`: Deterministic 64-bit FNV-1a hashing and compact hex formatting (`pi_ai.utils.hash`).
- `src/utils/error_body.blood`: Structured HTTP error body extraction across providers (`pi_ai.utils.error_body`).
- `src/utils/models_error.blood`: Typed `ModelsError` enum and descriptions for catalog operations (`pi_ai.utils.models_error`).
- `src/utils/openrouter_cost.blood`: OpenRouter usage cost reconciliation (`pi_ai.utils.openrouter_cost`).
- `src/utils/openrouter_finish_reason.blood`: OpenRouter finish reason normalization (`pi_ai.utils.openrouter_finish_reason`).
- `src/utils/overflow.blood`: Context window and request-size overflow detection (`pi_ai.utils.overflow`).
- `src/utils/retry.blood`: Retry policy configuration, `Retry-After` parsing, and exponential backoff delay (`pi_ai.utils.retry`).
- `src/utils/provider_retry.blood`: HTTP status, header, and provider error text retry classification (`pi_ai.utils.provider_retry`).
- `src/utils/sanitize_unicode.blood`: Unicode text sanitization stripping NUL and disallowed C0 controls while preserving literal escape notation, plus raw-JSON lone-surrogate escape cleaning (`pi_ai.utils.sanitize_unicode`).
- `src/utils/streaming_json.blood`: Incremental and tolerant parser for partial streamed JSON (`pi_ai.utils.streaming_json`).
- `src/utils/validation.blood`: Tool call JSON argument coercion and JSON Schema validation (`pi_ai.utils.validation`).

### Catalog scripts (`scripts/`)

Run catalog generation and drift checks from the workspace root.

```bash
bash packages/ai/scripts/generate-catalog.sh --write
bash packages/ai/scripts/check-model-data.sh
```

## Regression tests

Run test suites from the workspace root. All network fixtures bind loopback addresses.

```bash
./test.sh blood test packages/ai/scripts/test
./test.sh blood test packages/ai/scripts/test/provider_registry_tests.blood
./test.sh blood test packages/ai/scripts/test/catalog_tests.blood
./test.sh blood test packages/ai/scripts/test/wire_compat_tests.blood
./test.sh scripts/test-suite.sh coding-agent -k "provider stream"
```

| Pi test area | Blood regression files under `scripts/test/` |
| --- | --- |
| `openai-responses-terminal-event.test.ts` | `openai_responses_terminal_event_tests.blood` checks early EOF, partial and parallel calls, final status, usage, and nested errors. |
| `openai-responses-compat.test.ts`, `openai-responses-chatgpt-sign-in.test.ts`, `openai-codex-stream.test.ts` | `openai_responses_compat_tests.blood` and `wire_compat_tests.blood` check minimum token counts, compat omissions, Azure deployment routing, and grammar tools. |
| `openai-completions-raw-stop-reason.test.ts` | `openai_completions_stop_reason_tests.blood` checks normalized and raw stop reasons and error events. |
| `openai-completions-empty-tools.test.ts` | `openai_completions_options_tests.blood`, `clamp_max_tokens_tests.blood`, and `wire_compat_tests.blood` check compatibility fields, defaults, and token limits. |
| `clamp-max-tokens.test.ts`, `context-estimate.test.ts` | `clamp_max_tokens_tests.blood` and `context_estimate_tests.blood` check output margins, usage after compaction, and request fields. |
| `google-stop-reason-continuation.test.ts`, `google-raw-stop-reason.test.ts` | `google_stop_reason_continuation_tests.blood` checks Gemini and Vertex termination. |
| `anthropic-thinking-disable.test.ts` | `anthropic_thinking_disable_tests.blood` checks disabled, budgeted, and adaptive thinking against local request bodies. |
| Mistral Conversations | `mistral_tests.blood` checks request encoding, 9-character tool-call ID normalization, and SSE decoding. |
| Provider registry, `Models`, cache warming, session resources | `provider_registry_tests.blood` checks all 44 known providers, `Models.from_builtin`, header transforms, break-even and TTL math, and concurrent resource draining. |
| Catalog pipeline and model data | `catalog_tests.blood`, `models_tests.blood`, `model_schema_tests.blood`, `compat_parse_tests.blood`, and `models_store_tests.blood` check family passes, source parsers, schemas, and store persistence. |
| Credentials, OAuth, and utilities | `auth_tests.blood`, `oauth_tests.blood`, `credential_store_tests.blood`, and `utils_tests.blood` check credential storage, single-flight refresh, and all utility modules. |

The [coding-agent integration tests](../coding-agent/scripts/test/suite/regressions/provider_stream_tests.blood) verify tool dispatch and retry decisions using a live session. They stay in the calling package so `pi_ai` has no dependency on `pi_coding_agent`.
