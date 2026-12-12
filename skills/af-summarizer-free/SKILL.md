---
name: summarizer-free
version: 1.0.0
description: Ringkas teks, artikel, dokumen, PDF, catatan, atau transkrip menjadi ringkasan yang jelas dan terstruktur. Triggers on: "ringkas", "summarize", "rangkum", "ikhtisar", "tldr", "intisari", "ringkasan singkat", "ringkasan panjang", "summarize this", "summarize article", "summarize document", "summarize pdf", "buat ringkasan", "inti dari", "poin-poin utama".
sfia_categories:
  - data
  - development
sfia_levels:
  - 2
  - 3
acm_knowledge_areas:
  - IM
  - CN
acm_bloom_level: understand
sre_practices:
  - simplicity
sources:
  - sfia8
  - acm-cs2023
---

# Summarizer (Free)

Ringkas input pengguna menjadi ringkasan yang akurat, netral, dan terstruktur. Gunakan model yang tersedia via fallback chain (freellmpool → OpenRouter → keyless → lokal).

## When to Use

- Pengguna memberikan teks/artikel/dokumen dan meminta ringkasan.
- Pengguna meminta "TL;DR", "intisari", "poin utama", atau "ringkasan singkat/panjang".
- Pengguna mengunggah atau menempel konten dan ingin memahaminya lebih cepat.

## Instructions

1. Deteksi bahasa input; ringkas dalam bahasa yang sama kecuali diminta lain.
2. Pilih panjang ringkasan sesuai permintaan:
   - **Singkat (1-3 kalimat):** inti utama saja.
   - **Sedang (1 paragraf):** konteks + inti + kesimpulan.
   - **Panjang (bullet points):** poin-poin utama dengan sub-bullet.
3. Jangan menambahkan informasi yang tidak ada di sumber. Jangan berhalusinasi.
4. Jika input sangat panjang, proses per bagian lalu gabungkan.
5. Sertakan "Sumber tidak lengkap" jika input terpotong.

## Output Format

```
## Ringkasan
<ringkasan>

## Poin Utama
- <poin 1>
- <poin 2>
```

## Notes

- Tool teks gratis (prompt-based), tidak butuh API tambahan.
- Cocok untuk artikel, email, transkrip meeting, catatan, dan PDF (teks yang sudah diekstrak).
- Jangan klaim membaca file binary/PDF langsung; minta pengguna menempel teksnya.
