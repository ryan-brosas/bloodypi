# Models Configuration

<!-- Generated from Blood source (pi_coding_agent.core.schemas.references). Do not edit manually; run packages/coding-agent/scripts/generate-references.sh. -->

This reference lists the fields of `models.json` accepted by BloodyPi.

Add `"$schema": "https://bloodypi.dev/schemas/models.schema.json"` to `models.json` for editor validation and completion.

## Top-level

Root fields of `models.json`.

| Field | Type | Default | Description |
|---|---|---|---|
| `$schema` | string |  |  |
| `providers` | [object](#providers) |  | Providers keyed by name. Fields set here are defaults for each model in the provider. |
| `virtualModels` | [`object[] \| object`](#virtual-models) |  | Virtual models: a name that routes to the first available candidate. |

## Providers

Each key under `providers` is a provider ID. Fields set on the provider act as defaults for each model in that provider.

| Field | Type | Default | Description |
|---|---|---|---|
| `api` | `"anthropic-messages" \| "openai-responses" \| "openai-codex-responses" \| "azure-openai-responses" \| "openai-completions" \| "google-generative-ai" \| "google-vertex" \| "pi-messages" \| "google-interactions" \| "mistral-conversations" \| "bedrock-converse-stream" \| "openrouter-images" \| "openrouter-chat-images" \| "pi-image" \| "openai-decisions" \| "pi-decision" \| "llama-cpp-classify" \| "cloudflare-workers-ai-system-one" \| "typesafe-system-one"` |  | API for the provider's chat models. Image and classifier models set their own. |
| `baseUrl` | string |  | API base URL. Also applies to the provider's built-in models. |
| `apiKey` | string |  | Literal key, $VAR, bare environment variable name, or !command. |
| `headers` | object |  | Request headers. Values resolve like apiKey. |
| `compat` | [object](#compatibility) |  | Compatibility settings for custom providers and models. |
| `modelOverrides` | object |  | Overrides keyed by chat model ID. Each entry may set compat, contextWindow and maxTokens. |
| `models` | [`object[]`](#models) |  | Models this provider adds. An entry replaces a built-in model of the same id. |

## Models

Each `models` entry adds or overrides a model under the provider. `type` selects `"chat"` (default), `"image"`, or `"classifier"`. Image and classifier models require a recognized `api`; chat models fall back to `openai-completions` when omitted or unknown.

| Field | Type | Default | Description |
|---|---|---|---|
| `id` | string |  | Required. Model ID sent to the API. |
| `name` | string |  | Display name, also matched by --model patterns. Defaults to id. |
| `type` | `"chat" \| "image" \| "classifier"` | `"chat"` | What the model is for: conversations, image generation or decision classification. |
| `provider` | string |  | Provider the model is listed under. Defaults to the enclosing provider key. |
| `api` | `"anthropic-messages" \| "openai-responses" \| "openai-codex-responses" \| "azure-openai-responses" \| "openai-completions" \| "google-generative-ai" \| "google-vertex" \| "pi-messages" \| "google-interactions" \| "mistral-conversations" \| "bedrock-converse-stream" \| "openrouter-images" \| "openrouter-chat-images" \| "pi-image" \| "openai-decisions" \| "pi-decision" \| "llama-cpp-classify" \| "cloudflare-workers-ai-system-one" \| "typesafe-system-one"` |  | Overrides the provider api. Image and classifier models require a recognized value. |
| `baseUrl` | string |  | Overrides the provider baseUrl. |
| `apiKey` | string |  | Literal key, $VAR, bare environment variable name, or !command. |
| `headers` | object |  | Request headers merged over the provider headers. Values resolve like apiKey. |
| `reasoning` | boolean | `false` | Whether the model supports thinking. |
| `input` | `("text" \| "image")[]` |  | Accepted input modalities. Omitting the field accepts images. |
| `output` | `("text" \| "image")[]` |  | Image models: output modalities. |
| `outputText` | boolean |  | Image models: whether the model also returns text. Overrides output. |
| `contextWindow` | integer | `128000` | Context window in tokens. |
| `maxTokens` | integer | `16384` | Maximum output tokens. |
| `cost` | [object](#cost) |  |  |
| `inputLimits` | [object](#input-limits) |  | Request and image input limits for this model. |
| `promptCache` | [object](#prompt-cache) |  | Best-effort prompt cache lifetime in seconds for the short and long retention tiers. |
| `compat` | [object](#compatibility) |  | Compatibility settings for custom providers and models. |

## Cost

Token pricing in USD per million tokens.

| Field | Type | Default | Description |
|---|---|---|---|
| `input` | number | `0` | Input cost in USD per million tokens. |
| `output` | number | `0` | Output cost in USD per million tokens. |
| `cacheRead` | number | `0` | Cache-read cost in USD per million tokens. |
| `cacheWrite` | number | `0` | Cache-write cost in USD per million tokens. |
| `imageOutput` | number |  | Image output cost in USD per million tokens, for models that generate images. |
| `tiers` | `object[]` |  | Request-wide pricing tiers. The highest matching input threshold applies to the full request. |
| `tiers[].inputTokensAbove` | number |  | Required. Use this tier when total request input exceeds this token count. |
| `tiers[].input` | number | `0` | Input cost in USD per million tokens. |
| `tiers[].output` | number | `0` | Output cost in USD per million tokens. |
| `tiers[].cacheRead` | number | `0` | Cache-read cost in USD per million tokens. |
| `tiers[].cacheWrite` | number | `0` | Cache-write cost in USD per million tokens. |

## Input limits

Request and image input limits for a model.

| Field | Type | Default | Description |
|---|---|---|---|
| `maxRequestBytes` | integer |  | Maximum serialized provider request size in bytes. |
| `images` | object |  | Image input limits and resize profile. |
| `images.resize` | object |  | Cache-safe resize profile applied before a new image enters conversation history. |
| `images.resize.maxWidth` | integer |  | Maximum resized image width in pixels. |
| `images.resize.maxHeight` | integer |  | Maximum resized image height in pixels. |
| `images.resize.maxBytes` | integer |  | Maximum base64-encoded payload size in bytes. |
| `images.resize.jpegQuality` | integer |  | JPEG compression quality (1-100). |
| `images.maxPerMessage` | integer |  | Maximum images accepted in one provider message. |
| `images.maxPerRequest` | integer |  | Maximum images accepted across one provider request. |

## Prompt cache

Best-effort prompt cache retention lifetimes in seconds.

| Field | Type | Default | Description |
|---|---|---|---|
| `short` | number |  | Best-effort short retention prompt cache lifetime in seconds. |
| `long` | number |  | Best-effort long retention prompt cache lifetime in seconds. |

## Compatibility

Compatibility overrides for custom providers and models.

| Field | Type | Default | Description |
|---|---|---|---|
| `supportsStore` | boolean |  | Whether the provider supports the store field. |
| `supportsDeveloperRole` | boolean |  | Whether the provider supports the developer role instead of system. |
| `supportsReasoningEffort` | boolean |  | Whether the provider supports reasoning_effort. |
| `supportsUsageInStreaming` | boolean |  | Whether the provider supports stream_options.include_usage. |
| `supportsMaxOutputTokens` | boolean |  | Whether the Responses model accepts max_output_tokens. |
| `supportsFinishReason` | boolean |  | Whether streamed completions include finish_reason. Disable to infer the stop reason at the end of the stream. |
| `forceAdaptiveThinking` | boolean |  | Override detection of Anthropic models that require adaptive thinking and output_config.effort. |
| `supportsTemperature` | boolean |  | Whether the Anthropic model accepts a temperature parameter. |
| `supportsStrictMode` | boolean |  | Whether the provider supports strict JSON-schema function tools. |
| `supportsMidConvoSystemMessages` | boolean |  | Whether the model accepts system or developer messages after the conversation has started. |
| `supportsLongCacheRetention` | boolean |  | Whether the provider supports long prompt cache retention. |
| `maxTokensField` | `"max_completion_tokens" \| "max_tokens"` |  | Request field name used for maximum output tokens. |
| `thinkingFormat` | `"openai" \| "openrouter" \| "deepseek" \| "ant-ling" \| "together" \| "baseten" \| "zai" \| "qwen" \| "chat-template" \| "qwen-chat-template" \| "string-thinking"` |  | Format for reasoning or thinking parameters. |
| `thinkingTokenBudgetField` | `"thinking_token_budget" \| "thinking_budget" \| "thinking_budget_tokens"` |  | Top-level request field name used to cap reasoning tokens. |
| `promptCacheKeyMode` | `"auto" \| "enabled" \| "disabled"` |  | Controls the prompt_cache_key request field. |
| `sessionAffinityFormat` | `"openai" \| "openai-nosession" \| "openrouter"` |  | Session-affinity header format. |
| `requiresToolResultName` | boolean |  | Whether tool results require the name field. |
| `requiresAssistantAfterToolResult` | boolean |  | Whether an assistant message is required after tool results before a user message. |
| `requiresThinkingAsText` | boolean |  | Whether thinking blocks must be converted to text blocks with &lt;thinking> delimiters. |

## Virtual models

`virtualModels` accepts either an array of named entries described below or an object keyed by virtual model name whose value is a candidate array or an object with `candidates`/`targets` and optional `description`.

| Field | Type | Default | Description |
|---|---|---|---|
| `candidates` | [`(string \| object)[]`](#virtual-model-candidates) |  | Ordered candidates: "provider/model[:thinking]" patterns or objects. |
| `targets` | [`(string \| object)[]`](#virtual-model-candidates) |  | Alias of candidates. |
| `description` | string |  | Shown next to the virtual model in pickers. |
| `name` | string |  | Required. Name used to select the virtual model. |

## Virtual model candidates

Each candidate entry is either a non-empty `"provider/model[:thinking]"` string or an object with the fields below.

| Field | Type | Default | Description |
|---|---|---|---|
| `pattern` | string |  | "provider/model[:thinking]" pattern. |
| `provider` | string |  | Provider id; combine with id or model. |
| `id` | string |  | Model id within provider. |
| `model` | string |  | Alias of id. |
| `thinking` | `"off" \| "minimal" \| "low" \| "medium" \| "high" \| "xhigh" \| "max"` |  | Thinking level to request from this candidate. |
