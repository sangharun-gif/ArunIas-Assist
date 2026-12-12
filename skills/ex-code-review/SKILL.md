---
name: ex-code-review
description: Review kode untuk bug, keamanan, dan gaya. Triggers on: "review code", "code review", "audit kode", "cek kode".
tags: [code, review, security]
---

# Code Review (Example)

Tinjau kode yang diberikan dan laporkan masalah.

## When to Use

- Pengguna memberikan kode dan meminta review.
- Pengguna meminta "audit kode" atau "cek bug".

## Instructions

1. Baca kode.
2. Cari bug, masalah keamanan, dan gaya.
3. Beri saran perbaikan singkat.
4. Jangan mengubah kode tanpa diminta.

## Output Format

```
## Temuan
- <temuan>

## Saran
- <saran>
```
