# pi_ai

LLM wire protocols, SSE stream decoders, 44-provider model catalog, OAuth authentication, and cross-provider message transforms.

## Purpose and layer

`pi_ai` sits in the provider and protocol layer of the 15-package workspace (`workspace.blood`). It depends only on Blood stdlib packages and is used by `pi_mcp`, `pi_agent`, `pi_tui`, `pi_bloodmode`, `pi_durable`, `pi_coding_agent`, and `pi_evals`.

## Dependencies and capability grants

`packages/ai/package.blood` declares four Blood stdlib dependencies:

- `fuzzy` (`source: .Blood`)
- `http` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `http.tls` (`source: .Blood`, `caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler]`)
- `schedule` (`source: .Blood`, `caps: [.Clock]`)

Functions in `src/*.blood` declare the following `needs` capabilities:

- `http.Client`
- `std.sys.Clock`
- `std.sys.Env`
- `std.sys.Fs`
- `std.sys.Net`
- `std.sys.Poll`
- `std.sys.Random`
- `std.tasks.Tasks`

## Source files and exports

- `src/lib.blood`: Shared stream types and helpers `ready`, `HttpRequestSpec`, `StreamOptions`, `thinking_budget_for_level`, `thinking_effort_str`, `compute_usage_cost`, `join_url`, `push_copilot_headers`, JSON helpers, and `post_json_sync`.
- `src/types.blood`: Core message types `Role`, `ThinkingLevel`, `StopReason`, `UsageCost`, `Usage`, `combine_usage`, `ContentBlock`, `Message`, `ModelType`, `ModelInfo`, `ToolSpec` (with optional `output_schema_json`), `ToolResult` (with optional `structured_content_json` and `usage`), `ModelContext`, `MessageUpdateDelta`, and JSON codecs (`message_to_json`, `parse_message_value`, `model_info_to_json`, `tool_result_to_json_into`).
- `src/models.blood`: Model catalog types and resolution `ApiKind`, `ModelCostRates`, `ModelSpec`, `ResolvedModel`, `default_base_url`, `builtin_catalog`, `load_models_json`, `load_models_store`, `filter_available_models`, `refresh_provider_catalog`, `merge_catalogs`, `split_thinking_suffix`, `resolve_model`, plus multi-type catalog re-exports (`builtin_image_catalog`, `builtin_classifier_catalog`, `get_models_of_type`, `get_available_of_type`, `get_model_of_type`, `find_*_model`, `detect_model_type`).
- `src/non_chat_catalog.blood`: Multi-type `ModelCatalog`, image/classifier store & `models.json` loaders, catalog merging, `ModelInfo` projections, and typed catalog queries.
- `src/catalog_generated.blood`: Generated built-in model catalogs `catalog_models`, `builtin_image_models`, and `builtin_classifier_models`.
- `src/client.blood`: Streaming HTTP client `stream_cancellable` and `stream`.
- `src/sse.blood`: SSE parser `Event`, `Parser`, `Parser.new`, `Parser.cancel`, `Parser.is_cancelled`, `Parser.feed_bytes`, and `Parser.feed_str`.
- `src/anthropic.blood`: Anthropic Messages API `build_request` and `Decoder`.
- `src/openai_completions.blood`: OpenAI Chat Completions, Mistral, and Copilot `build_request` and `Decoder`.
- `src/openai_responses.blood`: OpenAI Responses, Azure OpenAI Responses, and Codex `build_request` and `Decoder`.
- `src/bedrock.blood`: AWS Bedrock Converse `AwsCredentials`, `SigV4Params`, `SigV4Scope`, `sign_request_sigv4`, `build_request`, and `Decoder`.
- `src/google.blood`: Google Generative AI and Vertex AI `build_request` and `Decoder`.
- `src/google_interactions.blood`: Google Interactions API `build_request` and `Decoder`.
- `src/mistral.blood`: Mistral Conversations API `ToolCallIdNormalizer`, `normalize_tool_call_id`, `build_request`, and `Decoder`.
- `src/pi_messages.blood`: Pi Messages API `build_request` and `Decoder`.
- `src/images.blood`: Image generation client `ImageApiKind`, `parse_image_api_kind`, `ImageModelSpec`, `ImagesContext`, `ImagesOptions`, `AssistantImages`, and `generate_images`.
- `src/classifiers.blood`: Classifier client `ClassifierApiKind`, `parse_classifier_api_kind`, `ClassifierModelSpec` (with `supports_images` enforcement), `ClassifierQuestion`, `ClassifierContext`, `ClassifierOptions`, `ClassifierAnswer`, `ClassifierResult`, and `classify`.
- `src/oauth.blood`: OAuth PKCE and device-code flow `OAuthError`, `PkcePair`, `DeviceCodeResponse`, `OAuthCallbackResult`, `OAuthToken`, `OAuthFlowKind`, `OAuthProviderConfig`, `generate_pkce`, `generate_random_pkce`, `start_device_code`, `await_oauth_callback`, `exchange_authorization_code`, `refresh_oauth_token`, `provider_config`, and `all_oauth_providers`.
- `src/auth.blood`: Credential resolution `AuthSource`, `ResolvedAuth`, `redact_secret`, `provider_env_vars`, `default_auth_path`, `resolve_auth`, `resolve_api_key`, `has_provider_auth`, `list_auth_file_providers`, `save_oauth_credential`, and `resolve_or_refresh_credential`.
- `src/transform_messages.blood`: Cross-provider normalization `transform_for_model`.
- `src/ai_tests.blood` and `src/oauth_tests.blood`: Unit and loopback HTTP tests for wire codecs, auth, transforms, and OAuth flows.

## Check and test

```bash
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) check packages/ai/src/lib.blood
TMPDIR=/var/tmp blood --db $(mktemp -d /var/tmp/blood-XXXX) test -k pi_ai
```
