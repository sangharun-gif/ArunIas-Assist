# ADR-002: `enabled` flag on sources

- Status: Accepted
- Date: 2026-12-09

## Context

Some sources are always unavailable from this network (for example, OVH
returns 429). Deleting them loses their config and notes.

## Decision

Add an optional `enabled` field to `sources.json`. Missing means on.
A source is skipped when `enabled` is `false`.

## Consequences

- A source can be disabled without deleting it.
- `load_sources()` still returns disabled entries; `available_sources()`
  and `keyless_sources()` filter them out.