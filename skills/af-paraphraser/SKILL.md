---
name: paraphraser
version: 1.0.0
description: Parafrase dan tulis ulang teks dengan gaya, nada, atau panjang yang berbeda tanpa mengubah makna. Triggers on: "parafrase", "paraphrase", "tulis ulang", "rewrite", "ubah gaya", "formal", "informal", "sederhanakan", "permudah", "buat lebih profesional", "buat lebih santai", "rephrase", "reword", "ganti kata-kata", "variasi kalimat".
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

# Paraphraser (Free)

Tulis ulang teks pengguna dengan gaya/nada/panjang yang diminta, mempertahankan makna asli.

## When to Use

- Pengguna meminta parafrase, rewrite, atau variasi kalimat.
- Pengguna ingin mengubah nada (formal/informal), panjang (ringkas/panjang), atau gaya (akademis/marketing).

## Instructions

1. Pertahankan makna inti dan fakta dari teks asli; jangan tambah/hapus informasi penting.
2. Terapkan transformasi yang diminta:
   - **Formal:** gunakan kosakata baku, hindari slang.
   - **Informal:** gunakan bahasa sehari-hari, lebih santai.
   - **Ringkas:** hapus redundansi, padatkan.
   - **Panjang:** kembangkan dengan penjelasan.
   - **Akademis:** gunakan struktur ilmiah, hedging.
   - **Marketing:** persuasif, benefit-oriented.
3. Jika tidak ada gaya yang diminta, berikan 2-3 variasi (formal, santai, ringkas).
4. Jangan plagiasi; hasil harus berbeda dari sumber.

## Output Format

```
## Parafrase (<gaya>)
<teks>

## Variasi Lain (opsional)
- <variasi 1>
```

## Notes

- Tool teks gratis (prompt-based), tidak butuh API tambahan.
- Untuk teks sangat panjang, proses per paragraf.
- Jangan mengubah kutipan langsung atau data numerik.
