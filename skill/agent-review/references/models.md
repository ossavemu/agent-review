# Models

Prices are list prices per million tokens at the time of writing; check the provider before quoting them.

## Recommended (what the production setup uses)

| Role | Model | Why |
|---|---|---|
| Investigators and adjudicator | Claude Haiku 5.5 (`claude-haiku-5-5`), effort `medium` | $0.10 input / $0.50 output (prompts up to 100K tokens). Tool use, web search, image input for screenshots, 1M context |
| Decision model (probes, GRAY triage) | Microsoft Decision-1.1 on Azure AI Foundry | A probability per yes/no probe from a different model than the one that wrote it; it can misread negations, so the adjudicator verifies borderline cases |

Measured on a small seeded PR: a full review with 8 findings took 41 s and about USD 0.013 of Haiku tokens and web search, excluding the decision model (priced separately) and runner minutes; a follow-up, 36 s and USD 0.015. Larger reviews take minutes and are capped at 15. The quoted Haiku price holds for prompts up to 100K tokens.

## Cheaper for the same job

Haiku 5.5 is already the cheapest Claude model, so savings come from levers, not from a smaller model:

| Lever | Saving | Cost |
|---|---|---|
| Prompt caching on the system prompt, criteria and language guide (stable prefix) | cached input billed at about 0.1x | none if the prefix is byte-stable |
| Effort `low` for investigators | fewer and shorter turns | slightly fewer probes on subtle bugs; keep `medium` for the adjudicator |
| Single vendor: Haiku 5.5 also answers the probes (structured output with a probability field) | removes the second provider and its billing | probabilities are self-reported by the same vendor; the "independent judge" property is weaker |
| Size triage and deterministic checks (already in the design) | no model tokens for refused or mechanically decided cases | none |

Avoid older small models: Claude Haiku 4.5 costs $1 / $5, ten times Haiku 5.5, for a weaker result.
