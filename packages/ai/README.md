# pi_ai

LLM wire protocols, SSE stream decoders, 44-provider model catalog, OAuth authentication, and cross-provider message transforms.

## Purpose and layer

`pi_ai` sits in the provider and protocol layer of the 15-package workspace (`workspace.blood`). It depends on `pi_schema` and Blood libraries and is used by `pi_mcp`, `pi_agent`, `pi_tui`, `pi_bloodmode`, `pi_durable`, `pi_repomap`, `pi_coding_agent`, and `pi_evals`.

## Dependencies and capability grants

`packages/ai/package.blood` declares the workspace dependency `pi_schema` and four Blood libraries.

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

The [upstream package](https://github.com/earendil-works/pi/tree/6549fef836a13f6e9e8a073761c809616e5dd19a/packages/ai) separates protocol adapters, provider data, credentials and streaming utilities. Blood keeps the public `pi_ai` namespaces stable so a directory move does not change callers.

| Directory | Responsibility |
| --- | --- |
| `src/` | Public types, catalog, generated models, image and classifier entry points, and HTTP client |
| `src/api/` | Chat request encoders, stream decoders, transcript transforms and shared output limits |
| `src/providers/` | Model and compatibility schemas and the scripted `FauxServer` provider |
| `src/auth/` | Credential resolution and OAuth flows |
| `src/utils/` | SSE parsing and transcript token estimates |
| `scripts/test/` | Test-only batch with fixtures and regressions grouped by protocol or feature |

### Core

- `src/lib.blood`: Shared stream types and helpers `ready`, `HttpRequestSpec`, `StreamOptions`, `thinking_budget_for_level`, `thinking_effort_str`, `compute_usage_cost`, `join_url`, `push_copilot_headers`, JSON helpers, and `post_json_sync`.
- `src/types.blood`: Core message types `Role`, `ThinkingLevel`, `StopReason`, `UsageCost`, `Usage`, `combine_usage`, `ContentBlock`, `Message` (including optional tool-result `details_json` and `duration_ms`), `ModelType`, `ModelInfo`, `ToolSpec` (with optional `output_schema_json`), `ToolResult` (with `rejected` for calls refused before execution, optional `structured_content_json` and `usage`), `ModelContext`, `MessageUpdateDelta`, and JSON codecs (`message_to_json`, `parse_message_value`, `model_info_to_json`, `tool_result_to_json_into`).
- `src/models.blood`: Model catalog types and resolution `ApiKind`, `ModelCostRates`, `ModelSpec`, `ModelCompat`, `MaxTokensField`, `ResolvedModel`, `default_base_url`, `builtin_catalog`, `load_models_json`, `apply_models_json`, `load_models_store`, `filter_available_models`, `refresh_provider_catalog`, `merge_catalogs`, `split_thinking_suffix`, `resolve_model`, plus multi-type catalog re-exports (`builtin_image_catalog`, `builtin_classifier_catalog`, `get_models_of_type`, `get_available_of_type`, `get_model_of_type`, `find_*_model`, `detect_model_type`).
- `src/non_chat_catalog.blood`: Multi-type `ModelCatalog`, image/classifier store & `models.json` loaders, catalog merging, `ModelInfo` projections, and typed catalog queries.
- `src/catalog_generated.blood`: Generated built-in model catalogs `catalog_models`, `builtin_image_models`, and `builtin_classifier_models`.
- `src/client.blood`: Streaming HTTP client `stream_cancellable` and `stream`.
- `src/providers/model_schema.blood` builds the shared model and provider schemas.
- `src/providers/faux.blood` serves local HTTP responses and records requests for clients of `pi_ai`.
- `src/utils/estimate.blood` uses the last applicable assistant usage plus subsequent messages. It counts prompt text and tools separately when usage is unavailable. Retained replies marked `Message.usage_before_compaction` keep their original usage for reporting. The estimator ignores those measurements because the prefix has changed.
- `src/api/simple_options.blood` limits output using the context window and Pi's fixed and proportional safety margins.

### Wire protocols and credentials

- `src/utils/sse.blood`: SSE parser `Event`, `Parser`, `Parser.new`, `Parser.cancel`, `Parser.is_cancelled`, `Parser.feed_bytes`, and `Parser.feed_str`.
- `src/api/anthropic.blood`: Anthropic Messages API `build_request` and `Decoder`.
- `src/api/openai_completions.blood`: OpenAI Chat Completions, Mistral, and Copilot `build_request` and `Decoder`.
- `src/api/openai_responses.blood`: OpenAI Responses, Azure OpenAI Responses, and Codex `build_request` and `Decoder`.
- `src/api/bedrock.blood`: AWS Bedrock Converse `AwsCredentials`, `SigV4Params`, `SigV4Scope`, `sign_request_sigv4`, `build_request`, and `Decoder`.
- `src/api/google.blood`: Google Generative AI and Vertex AI `build_request` and `Decoder`.
- `src/api/google_interactions.blood`: Google Interactions API `build_request` and `Decoder`.
- `src/api/mistral.blood`: Mistral Conversations API `ToolCallIdNormalizer`, `normalize_tool_call_id`, `build_request`, and `Decoder`.
- `src/api/pi_messages.blood`: Pi Messages API `build_request` and `Decoder`.
- `src/images.blood`: Image generation client `ImageApiKind`, `parse_image_api_kind`, `ImageModelSpec`, `ImagesContext`, `ImagesOptions`, `AssistantImages`, and `generate_images`.
- `src/classifiers.blood`: Classifier client `ClassifierApiKind`, `parse_classifier_api_kind`, `ClassifierModelSpec` (with `supports_images` enforcement), `ClassifierQuestion`, `ClassifierContext`, `ClassifierOptions`, `ClassifierAnswer`, `ClassifierResult`, and `classify`.
- `src/auth/oauth.blood`: OAuth PKCE and device-code flow `OAuthError`, `PkcePair`, `DeviceCodeResponse`, `OAuthCallbackResult`, `OAuthToken`, `OAuthFlowKind`, `OAuthProviderConfig`, `generate_pkce`, `generate_random_pkce`, `start_device_code`, `await_oauth_callback`, `exchange_authorization_code`, `refresh_oauth_token`, `provider_config`, and `all_oauth_providers`.
- `src/auth/auth.blood`: Credential resolution `AuthSource`, `ResolvedAuth`, `redact_secret`, `provider_env_vars`, `default_auth_path`, `resolve_auth`, `resolve_api_key`, `has_provider_auth`, `list_auth_file_providers`, `save_oauth_credential`, and `resolve_or_refresh_credential`.
- `src/api/transform_messages.blood`: Cross-provider normalization `transform_for_model`.

## Regression tests

Run from the workspace root. The test batch retains existing test names and shares helpers through the `pi_ai.ai_tests` namespace. The standalone `model_schema_tests.blood` uses the schema namespace. All network fixtures use loopback servers.

```bash
./test.sh blood test packages/ai/scripts/test
./test.sh blood test packages/ai/scripts/test/openai_responses_terminal_event_tests.blood
./test.sh scripts/test-suite.sh coding-agent -k "provider stream"
```

| Pi test | Blood regression files under `scripts/test/` |
| --- | --- |
| `openai-responses-terminal-event.test.ts` | `openai_responses_terminal_event_tests.blood` checks early EOF, partial and parallel calls, final status, usage and nested errors. |
| `openai-responses-compat.test.ts`, `openai-responses-chatgpt-sign-in.test.ts`, `openai-codex-stream.test.ts` | `openai_responses_compat_tests.blood` checks minimum token counts and when request fields must be omitted. |
| `openai-completions-raw-stop-reason.test.ts` | `openai_completions_stop_reason_tests.blood` checks normalized and raw stop reasons and error events. |
| `openai-completions-empty-tools.test.ts` | `openai_completions_options_tests.blood` and `clamp_max_tokens_tests.blood` check compatibility fields, defaults and explicit token limits. |
| `clamp-max-tokens.test.ts`, `context-estimate.test.ts` | `clamp_max_tokens_tests.blood` and `context_estimate_tests.blood` check output margins, usage after compaction and request fields. |
| `google-stop-reason-continuation.test.ts`, `google-raw-stop-reason.test.ts` | `google_stop_reason_continuation_tests.blood` checks Gemini and Vertex termination. |
| `anthropic-thinking-disable.test.ts` | `anthropic_thinking_disable_tests.blood` checks disabled, budgeted and adaptive thinking against local request bodies. |

The [coding-agent integration tests](../coding-agent/scripts/test/suite/regressions/provider_stream_tests.blood) verify tool dispatch and retry decisions using a live session. They stay in the calling package so `pi_ai` has no dependency on the agent.
