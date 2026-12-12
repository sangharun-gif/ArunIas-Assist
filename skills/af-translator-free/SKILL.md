---
name: translator-free
version: 1.0.0
description: Terjemahkan teks antar bahasa (Indonesia, Inggris, dan bahasa lain). Triggers on: "terjemahkan", "translate", "terjemahan", "translate to", "translate into", "bahasa inggris", "bahasa indonesia", "terjemahkan ke", "convert to", "dalam bahasa", "translate this", "terjemahkan teks ini", "terjemahkan artikel ini".
sfia_categories:
  - development
  - data
sfia_levels:
  - 2
  - 3
acm_knowledge_areas:
  - HCI
  - CN
acm_bloom_level: apply
sre_practices:
  - simplicity
sources:
  - sfia8
  - acm-cs2023
---

# Translator (Free)

Terjemahkan input pengguna ke bahasa target dengan akurat, mempertahankan makna, nada, dan format asli.

## When to Use

- Pengguna meminta terjemahan teks ke/dari bahasa tertentu.
- Pengguna menyebut "terjemahkan", "translate", atau "dalam bahasa X".

## Instructions

1. Deteksi bahasa sumber secara otomatis jika tidak disebutkan.
2. Bahasa target default: jika pengguna berbahasa Indonesia, target default Inggris, dan sebaliknya. Jika disebutkan eksplisit, gunakan itu.
3. Pertahankan format (bullet, numbering, markdown, kode) dan istilah teknis (kecuali diminta diterjemahkan).
4. Untuk teks panjang, terjemahkan per paragraf agar tidak kehilangan konteks.
5. Jika ada ambiguitas makna, berikan 1 alternatif di catatan.

## Output Format

```
## Terjemahan (<bahasa target>)
<teks terjemahan>

## Catatan (opsional)
- <catatan>
```

## Notes

- Tool teks gratis (prompt-based), tidak butuh API tambahan.
- Untuk istilah teknis/code, pertahankan aslinya kecuali diminta diterjemahkan.
- Jangan menambah/mengurangi informasi dari sumber.
