# Provider Pricing Registry

Pricing data for LLM providers. The system loads these automatically — users only configure `provider: openai` in their plan.

## Structure

Each file: `{provider}.yaml`

```yaml
provider: openai
currency: USD
updated_at: "2025-03-01"
models:
  gpt-4o:
    input_per_million: 2.50
    output_per_million: 10.00
  gpt-3.5-turbo:
    input_per_million: 0.50
    output_per_million: 1.50
```

- **input_per_million**: USD per 1M input tokens
- **output_per_million**: USD per 1M output tokens

## Updating

1. Edit the YAML file for the provider
2. Add new models or update rates
3. Restart the API to reload
4. Set `updated_at` when you change values

## Supported Providers

| Provider         | Models                                           |
|------------------|--------------------------------------------------|
| `openai`         | GPT-4o, GPT-4o-mini, GPT-4, GPT-3.5-turbo      |
| `anthropic`      | Claude Sonnet, Haiku, Opus                      |
| `google`         | Gemini 2.5 Pro/Flash, Gemini 1.5 Pro/Flash      |
| `mistral`        | Mistral Large, Medium, Small, Nemo, Codestral    |
| `cohere`         | Command R/R+, Command R7B, Embed                 |
| `deepseek`       | DeepSeek Chat, Coder, Reasoner, V3, R1          |
| `xai`            | Grok 4, Grok 3, Grok Fast                       |
| `groq`           | Llama 3.3/3.1 70B, Llama 3.1 8B, Mixtral        |
| `together`       | Llama 4, DeepSeek-V3, Mistral 7B                 |
| `azure_openai`   | GPT-4o, GPT-4, o1 (same as OpenAI)             |
| `perplexity`     | Sonar, Sonar Pro, Sonar Reasoning Pro           |
| `meta`           | Llama 4 Maverick/Scout, Llama 3.x               |

Add new providers by creating `{provider}.yaml` in this directory.
