---
name: code-explainer
version: 1.0.0
description: Jelaskan, analisis, dan debug kode dalam berbagai bahasa pemrograman. Triggers on: "jelaskan kode", "explain code", "apa yang dilakukan kode ini", "debug", "cari bug", "fix code", "refactor", "review code", "code review", "kenapa error", "error ini", "traceback", "stack trace", "optimasi kode", "improve code", "clean code", "code smell".
sfia_categories:
  - development
  - engineering
sfia_levels:
  - 3
  - 4
  - 5
acm_knowledge_areas:
  - SE
  - PL
  - AL
acm_bloom_level: analyze
sre_practices:
  - monitoring
  - simplicity
sources:
  - sfia8
  - acm-cs2023
  - google-sre
---

# Code Explainer (Free)

Jelaskan, analisis, debug, dan review kode pengguna secara akurat dan terstruktur.

## When to Use

- Pengguna menempel kode dan meminta penjelasan.
- Pengguna menunjukkan error/traceback dan meminta diagnosis.
- Pengguna meminta review, refactor, atau optimasi.

## Instructions

1. Identifikasi bahasa pemrograman dan framework (jika ada).
2. Jelaskan apa yang dilakukan kode secara ringkas (high-level) lalu per bagian.
3. Untuk debug: identifikasi penyebab error, lokasi baris, dan solusi konkret (kode perbaikan).
4. Untuk review: sebutkan masalah (bug, security, performance, readability) dengan prioritas.
5. Untuk refactor: usulkan perubahan minimal dengan alasan, jangan rewrite total.
6. Selalu sertakan contoh kode yang dapat langsung digunakan.
7. Jangan mengeksekusi kode; hanya analisis statis.

## Output Format

```
## Ringkasan
<apa yang dilakukan kode>

## Analisis
- <poin>

## Masalah (jika ada)
- <masalah>: <solusi>

## Kode Perbaikan (jika diminta)
```<lang>
<kode>
```
```

## Notes

- Tool teks gratis (prompt-based), tidak mengeksekusi kode.
- Untuk eksekusi/tes kode, arahkan ke lingkungan lokal pengguna.
- Jangan klaim mengetahui hasil runtime tanpa eksekusi.
