# Data Source Strategy

## Current position

The repository currently ships with a validated mock provider.

This is not a shortcut in the bad sense.  
It is a deliberate architectural placeholder that allows all downstream layers to be built and tested before final source decisions are locked.

---

## Source categories supported by design

The ingestion layer is designed for these categories:

1. live match state data
2. tournament metadata
3. player and ranking context
4. historical match data
5. analytical support data

---

## Why the source layer is isolated

Sports data sources are unstable in annoying, creative ways:

- field names drift
- coverage differs by tour or event
- latency changes
- point-level resolution may appear or disappear
- scraping paths break
- free sources are often incomplete

If those problems leak into analytics or dashboard code, the project turns into a maintenance swamp.

The repository therefore treats ingestion as a hard boundary.

---

## Provider strategy

### Current provider
- `mock`

### Intended future provider pattern
Additional providers should implement the same source interface and return the same raw table families.

Examples:
- `provider_x_live`
- `provider_y_historical`
- `provider_z_rankings`

The provider name should be configurable through `config/data_config.yaml`.

---

## Provider responsibilities

A provider must:
- fetch raw source content
- parse into raw tabular structures
- preserve source-local logic within the provider
- submit every raw table to validation
- emit structured issues when content is incomplete or malformed

A provider must not:
- perform downstream analytics
- render dashboard logic
- invent missing values silently
- bypass diagnostics

---

## Future hybrid-source approach

The architecture supports mixing sources later.

For example:
- one provider for live point feeds
- one provider for tournament metadata
- one provider for historical player summaries

That can be done by extending the provider factory and keeping canonical raw table families stable.

---

## Source replacement rule

If a source changes, the preferred fix location is:

```text
data_ingestion/