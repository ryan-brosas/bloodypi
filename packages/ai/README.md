# pi_ai

LLM wire protocols, SSE and eventstream decoders, 45-provider model catalog (44 upstream + local `llama-cpp`), catalog generator, credential storage, 10-provider OAuth dispatch, unified `Models` engine, and cross-provider message transforms.

## Purpose and layer

`pi_ai` sits in the provider and protocol layer of the 15-package workspace (`workspace.blood`). It depends on `pi_schema`, `pi_telemetry`, and five Blood libraries. Downstream packages `pi_mcp`, `pi_agent`, `pi_tui`, `pi_bloodmode`, `pi_durable`, `pi_repomap`, `pi_coding_agent`, and `pi_evals` build on `pi_ai`.

## Dependencies and capability grants

`packages/ai/package.blood` declares three batches (`pi_ai`, `catalog`, and `tests`), two workspace dependencies (`pi_schema`, `pi_telemetry`), and five Blood libraries.

- `fuzzy` (`source: .Blood`)
- `html` (`source: .Blood`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `http.tls` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `schedule` (`source: .Blood`, `caps: [.Clock]`)

Runtime functions declare the capabilities they use through `needs`: `http.Client`, `http.HostLookup`, `std.sys.Clock`, `std.sys.Env`, `std.sys.Fs`, `std.sys.Net`, `std.sys.Poll`, `std.sys.Random`, `std.sys.TlsRoots`, and `std.tasks.Tasks`.

## Architecture

`packages/ai/src/` contains 95 files mapped 1:1 to `pi_ai.*` namespaces with zero SCC cycles (`sccs=0`, `mismatches=0`) across six acyclic layers:

1. **Foundation & leaf utilities**: `lib.blood` (`pi_ai.ready()`), `types.blood`, `model_types.blood`, `auth/types.blood`, and leaf utilities under `utils/` (`json`, `http`, `retry_headers`, `sse`, `estimate`, `headers`, `identity`, `hash`, `text`, `transcript`, `sanitize_unicode`, `streaming_json`, `validation`, `oauth_page`, `provider_env`, `models_error`, `model_operations`, `error_body`, `overflow`, `retry`, `provider_retry`, `openrouter_cost`, `openrouter_finish_reason`, `diagnostics`, `uuid`).
2. **Catalog data & persistence**: `catalog_generated.blood`, `models_store.blood`, `cache_warming.blood`, `session_resources.blood`, and `telemetry.blood`.
3. **Wire protocols (`src/api/`)**: 30 modules covering 11 chat, 3 image, and 5 classifier APIs plus shared codecs, constrained sampling, prompt-cache clamping, Copilot headers, and transcript transforms (`api/google.blood` does not exist; Google uses `google_generative_ai`, `google_vertex`, `google_shared`, `google_model_id`, and `google_interactions`).
4. **Providers (`src/providers/`)**: `types.blood`, `all.blood` (45 built-in providers), `behaviors.blood`, schema modules (`model_schema.blood`, `compat_schema.blood`, `schema_builders.blood`), dynamic parsers (`openrouter_user_models.blood`, `radius_config.blood`), and loopback test/example fixture `faux.blood`.
5. **Authentication (`src/auth/`)**: `helpers.blood`, `credential_store.blood`, `context.blood`, 16 modules under `auth/oauth/` routed through `auth/oauth/dispatch.blood`, and sole resolver `auth/resolve.blood`.
6. **Transport & unified engine**: `transport.blood` (exhaustive wire dispatch with retries and error formatting) and `models.blood` (thread-safe `Models` engine owning provider registry, auth resolution, generation-checked refresh, and request dispatch).

`pi_ai.providers.faux` is reported separately as a test/example fixture in `scripts/check-architecture.py` because it is imported by offline SDK examples and test suites rather than production `src/`.

## Source files and exports

The layout mirrors the [upstream package](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/ai). Every file path matches its namespace (`src/foo/bar.blood` -> `pi_ai.foo.bar`; `src/lib.blood` -> `pi_ai`).

| Directory | Responsibility |
| --- | --- |
| `catalog/` | Four-stage model catalog pipeline, family rules, source parsers, 44 upstream provider definitions, and Blood code generator |
| `src/` | Core types, `model_types`, generated catalog, persistent `ModelsStore`, cache warming, session resources, telemetry schema/observer, `transport`, and unified `Models` engine |
| `src/api/` | 30 wire-protocol request encoders, SSE/eventstream decoders, constrained sampling, Azure/Copilot helpers, output clamping, and transcript transforms |
| `src/providers/` | 45-provider registry, policy behaviors, model and compat JSON Schemas, OpenRouter and Radius parsers, and loopback `FauxServer` |
| `src/auth/` | Credential types, lossless `auth.json` helpers, serialized `CredentialStore`, `AuthContext`, sole `resolve.blood` resolver, and 16 OAuth modules |
| `src/utils/` | 25 shared utilities for JSON, HTTP, Retry-After headers, SSE, token estimation, retries, overflow, sanitization, transcripts, validation, diagnostics, and UUIDv7 |
| `scripts/` | Shell/Python entry points to regenerate `src/catalog_generated.blood`, verify model-data drift, and check architecture invariants |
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

- `src/lib.blood`: Root namespace exposing `pi_ai.ready()`.
- `src/types.blood`: Core message, content block, usage, stop reason, `ModelType`, `ModelInfo`, `ToolSpec`, `ToolResult`, `ModelContext`, `MessageUpdateDelta`, and JSON codecs (`pi_ai.types`).
- `src/model_types.blood`: Exhaustive wire API enums, `AnyModel`, `ChatModel`, `ImageModel`, `ClassifierModel`, options, result records, `thinking_budget_for_level`, `thinking_effort_str`, `compute_usage_cost`, and `model_info_from_*` helpers (`pi_ai.model_types`).
- `src/catalog_generated.blood`: Generated built-in catalogs `catalog_models`, `builtin_image_models`, and `builtin_classifier_models` (`pi_ai.catalog_generated`).
- `src/models_store.blood`: Persistent provider-keyed `models-store.json` storage with TTL freshness, ETag tracking, source-origin pinning, and atomic writes (`pi_ai.models_store`).
- `src/cache_warming.blood`: Prompt cache warming policy, break-even turns, TTL scheduling, and Anthropic replayability checks (`pi_ai.cache_warming`).
- `src/session_resources.blood`: Thread-safe `SessionResourceRegistry` tracking session-scoped resources for disposal on session end (`pi_ai.session_resources`).
- `src/telemetry.blood`: AI telemetry schema (`pi.ai.request`, `pi.ai.poll`, stream events, duration/token/cost metrics) and `RequestObserver` (`pi_ai.telemetry`).
- `src/transport.blood`: Exhaustive wire API dispatch across all 11 chat, 3 image, and 5 classifier APIs (`stream_chat_cancellable`, `generate_images_cancellable`, `classify_cancellable`) with retries and error formatting (`pi_ai.transport`).
- `src/models.blood`: Unified thread-safe `Models` engine owning provider registry, auth resolution, generation-checked `refresh`, `login`/`logout`, `stream`/`stream_cancellable`, `generate_images_cancellable`, `classify_cancellable`, `cleanup_session`, and catalog overlay/pattern helpers (`pi_ai.models`).

### Wire protocols (`src/api/`)

- Chat APIs: `anthropic.blood`, `azure_openai_responses.blood`, `bedrock.blood`, `google_generative_ai.blood`, `google_interactions.blood`, `mistral.blood`, `openai_codex_responses.blood`, `openai_completions.blood`, `openai_responses.blood`, and `pi_messages.blood`.
- Shared wire helpers: `azure_openai_config.blood`, `bedrock_eventstream.blood`, `constrained_sampling.blood`, `github_copilot_headers.blood`, `google_model_id.blood`, `google_shared.blood`, `openai_prompt_cache.blood`, `openai_responses_shared.blood`, `simple_options.blood`, and `transform_messages.blood`.
- Image APIs: `openrouter_chat_images.blood`, `openrouter_images.blood`, and `pi_image.blood`.
- Classifier APIs: `cloudflare_workers_ai_system_one.blood`, `llama_cpp_classify.blood`, `openai_decisions.blood`, `pi_decision.blood`, `system_one_shared.blood`, and `typesafe_system_one.blood`.

### Providers (`src/providers/`)

- `src/providers/types.blood`: `Provider`, `ModelFilterPolicy`, `HeaderPolicy`, `RefreshPolicyKind`, and descriptor enums shared across provider definitions, behaviors, and `Models` (`pi_ai.providers.types`).
- `src/providers/all.blood`: `builtin_providers` covering all 45 providers (44 upstream providers plus local `llama-cpp`) with policies and generated catalogs (`pi_ai.providers.all`).
- `src/providers/behaviors.blood`: Pure runtime policy functions for model filtering, header policy, classifier URL rewriting, and catalog refresh (`pi_ai.providers.behaviors`).
- `src/providers/compat_schema.blood`: API-specific and merged compatibility JSON Schemas (`pi_ai.providers.compat_schema`).
- `src/providers/model_schema.blood`: Single-source JSON Schema definitions for model costs, input limits, prompt cache lifetimes, provider compatibility, thinking levels, and API IDs (`pi_ai.providers.model_schema`).
- `src/providers/schema_builders.blood`: Shared `pi_schema` helpers for model metadata and compatibility schemas (`pi_ai.providers.schema_builders`).
- `src/providers/openrouter_user_models.blood`: OpenRouter `GET /models/user` parsing, per-token pricing conversion, and catalog personalization (`pi_ai.providers.openrouter_user_models`).
- `src/providers/radius_config.blood`: Radius gateway `/v1/config` parser, model conversion, and gateway origin pinning (`pi_ai.providers.radius_config`).
- `src/providers/faux.blood`: Scripted loopback HTTP server `FauxServer` replaying queued OpenAI Responses and Chat Completions SSE transcripts for tests and offline SDK examples (`pi_ai.providers.faux`).

### Authentication (`src/auth/` and `src/auth/oauth/`)

- `src/auth/types.blood`: `StoredCredential`, `CredentialKind`, `CredentialInfo`, `RefreshPolicy`, `CredentialError`, `OAuthFlowId`, and OAuth request/token types (`pi_ai.auth.types`).
- `src/auth/helpers.blood`: Token expiry skew checks, auth path/redaction helpers, JWT claim extraction, lossless `auth.json` codec, and atomic `0600` file writes (`pi_ai.auth.helpers`).
- `src/auth/credential_store.blood`: Serialized, mutex-backed `CredentialStore` (file-backed and in-memory) with atomic persistence and locked single-flight OAuth refresh (`pi_ai.auth.credential_store`).
- `src/auth/context.blood`: `AuthContext` combining credential store, redacted explicit keys, and environment overrides (`pi_ai.auth.context`).
- `src/auth/resolve.blood`: Sole provider credential resolver honoring stored-owns-provider semantics, single-flight OAuth refresh, Anthropic workload identity federation, and Google Vertex ADC detection (`pi_ai.auth.resolve`).
- `src/auth/oauth/` (16 files):
  - Dispatch & shared helpers: `dispatch.blood` (`pi_ai.auth.oauth.dispatch`: `all_oauth_providers`, `login`, `refresh`, `provider_config`, PKCE/device-code/callback facades), `pkce.blood`, `device_code.blood`, `callback_server.blood`, `http.blood`, and `trusted_url.blood`.
  - Provider flows (10): `anthropic.blood`, `github_copilot.blood`, `google_ai_ultra.blood`, `kimi_coding.blood`, `meta.blood`, `openai_chatgpt.blood`, `openai_codex.blood`, `openrouter.blood`, `radius.blood`, and `xai.blood`.

### Utilities (`src/utils/`)

- `src/utils/json.blood`: JSON value accessors, encoding helpers, repair, and tool-call argument parsing (`pi_ai.utils.json`).
- `src/utils/http.blood`: Leaf HTTP request spec, URL joining, env-key lookup, and JSON POST helpers (`pi_ai.utils.http`).
- `src/utils/retry_headers.blood`: Leaf `Retry-After` parser supporting delta-seconds and HTTP-date formats (`pi_ai.utils.retry_headers`).
- `src/utils/sse.blood`: Server-Sent Events parser wrapping `http.SseParser` (`pi_ai.utils.sse`).
- `src/utils/estimate.blood`: Transcript token estimation ignoring pre-compaction usage (`pi_ai.utils.estimate`).
- `src/utils/headers.blood`: Case-insensitive header lookup, merging, and sensitive header redaction (`pi_ai.utils.headers`).
- `src/utils/identity.blood`: `ClientIdentity` merging and `User-Agent` formatting (`pi_ai.utils.identity`).
- `src/utils/hash.blood`: Deterministic 64-bit FNV-1a hashing and compact hex formatting (`pi_ai.utils.hash`).
- `src/utils/error_body.blood`: Structured HTTP error body extraction across providers (`pi_ai.utils.error_body`).
- `src/utils/model_operations.blood`: Runtime model-type assertions and standardized error results for image and classifier models (`pi_ai.utils.model_operations`).
- `src/utils/models_error.blood`: Typed `ModelsError` enum and descriptions for catalog operations (`pi_ai.utils.models_error`).
- `src/utils/oauth_page.blood`: HTML-escaped OAuth browser callback landing pages using `html` (`pi_ai.utils.oauth_page`).
- `src/utils/openrouter_cost.blood`: OpenRouter usage cost reconciliation (`pi_ai.utils.openrouter_cost`).
- `src/utils/openrouter_finish_reason.blood`: OpenRouter finish reason normalization (`pi_ai.utils.openrouter_finish_reason`).
- `src/utils/overflow.blood`: Context window and request-size overflow detection (`pi_ai.utils.overflow`).
- `src/utils/provider_env.blood`: Provider-scoped environment overrides with fallback to `std.sys.Env` (`pi_ai.utils.provider_env`).
- `src/utils/provider_retry.blood`: HTTP status, header, and provider error text retry classification (`pi_ai.utils.provider_retry`).
- `src/utils/retry.blood`: Retry policy configuration, `Retry-After` parsing, and exponential backoff delay (`pi_ai.utils.retry`).
- `src/utils/sanitize_unicode.blood`: Unicode text sanitization and raw-JSON lone-surrogate escape cleaning (`pi_ai.utils.sanitize_unicode`).
- `src/utils/streaming_json.blood`: Incremental and tolerant parser for partial streamed JSON (`pi_ai.utils.streaming_json`).
- `src/utils/text.blood`: Text extraction, system prompt section rendering, and owned string slicing (`pi_ai.utils.text`).
- `src/utils/transcript.blood`: Transcript normalization, mid-conversation system message replay, and tool-declaration resolution (`pi_ai.utils.transcript`).
- `src/utils/validation.blood`: Tool call JSON argument coercion and JSON Schema validation (`pi_ai.utils.validation`).
- `src/utils/diagnostics.blood`: Structured assistant message diagnostic records and error info extraction (`pi_ai.utils.diagnostics`).
- `src/utils/uuid.blood`: RFC 9562 monotonic UUIDv7 generator preserving caller-supplied follower timestamps (`pi_ai.utils.uuid`).

### Scripts (`scripts/`)

Run catalog generation, drift checks, and architecture checks from the workspace root.

```bash
bash packages/ai/scripts/generate-catalog.sh --write
bash packages/ai/scripts/check-model-data.sh
bash packages/ai/scripts/check-architecture.sh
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
| `openai-responses-compat.test.ts`, `openai-responses-chatgpt-sign-in.test.ts`, `openai-codex-stream.test.ts` | `openai_responses_compat_tests.blood`, `codex_google_behaviors_tests.blood`, and `wire_compat_tests.blood` check minimum token counts, compat omissions, Azure/Codex routing, and grammar tools. |
| `openai-completions-raw-stop-reason.test.ts` | `openai_completions_stop_reason_tests.blood` checks normalized and raw stop reasons and error events. |
| `openai-completions-empty-tools.test.ts` | `openai_completions_options_tests.blood`, `clamp_max_tokens_tests.blood`, and `wire_compat_tests.blood` check compatibility fields, defaults, and token limits. |
| `clamp-max-tokens.test.ts`, `context-estimate.test.ts` | `clamp_max_tokens_tests.blood` and `context_estimate_tests.blood` check output margins, usage after compaction, and request fields. |
| `google-stop-reason-continuation.test.ts`, `google-raw-stop-reason.test.ts` | `google_stop_reason_continuation_tests.blood` and `google_tests.blood` check Gemini and Vertex termination and request builders. |
| `anthropic-thinking-disable.test.ts` | `anthropic_thinking_disable_tests.blood` checks disabled, budgeted, and adaptive thinking against local request bodies. |
| Mistral Conversations | `mistral_tests.blood` checks request encoding, 9-character tool-call ID normalization, and SSE decoding. |
| Provider registry, `Models`, cache warming, session resources | `provider_registry_tests.blood`, `provider_routing_tests.blood`, and `codex_google_behaviors_tests.blood` check all 45 providers, `Models.builtin`, `Models.stream_cancellable`, `Models.refresh`, header transforms, break-even and TTL math, and concurrent resource draining. |
| Catalog pipeline and model data | `catalog_tests.blood`, `models_tests.blood`, `model_schema_tests.blood`, `compat_parse_tests.blood`, and `models_store_tests.blood` check family passes, source parsers, schemas, and store persistence. |
| Credentials, OAuth, and utilities | `auth_tests.blood`, `oauth_tests.blood`, `oauth_providers_tests.blood`, `credential_store_tests.blood`, `utils_tests.blood`, and `utils_parity_tests.blood` check credential storage, single-flight refresh, all 10 OAuth flows, telemetry schema/observer, diagnostics, UUIDv7, and utility modules. |

The [coding-agent integration tests](../coding-agent/scripts/test/suite/regressions/provider_stream_tests.blood) verify tool dispatch and retry decisions using a live session. They stay in the calling package so `pi_ai` has no dependency on `pi_coding_agent`.
