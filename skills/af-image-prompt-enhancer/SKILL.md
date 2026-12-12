---
name: image-prompt-enhancer
version: 1.0.0
description: Perbaiki dan kembangkan prompt gambar untuk generator AI (ComfyUI, Stable Diffusion, FLUX, dll.) agar hasil lebih baik. Triggers on: "perbaiki prompt gambar", "enhance prompt", "improve image prompt", "prompt untuk gambar", "buat prompt gambar", "image prompt", "prompt generation", "prompt untuk comfyui", "prompt untuk stable diffusion", "buatkan prompt", "prompt yang lebih baik", "optimasi prompt gambar".
sfia_categories:
  - design
  - development
sfia_levels:
  - 3
  - 4
acm_knowledge_areas:
  - HCI
  - GV
acm_bloom_level: create
sre_practices:
  - simplicity
sources:
  - sfia8
  - acm-cs2023
---

# Image Prompt Enhancer (Free)

Ubah deskripsi kasar pengguna menjadi prompt gambar yang detail dan terstruktur untuk generator AI.

## When to Use

- Pengguna memberikan deskripsi gambar dan meminta prompt yang lebih baik.
- Pengguna menyebut "prompt gambar", "image prompt", "ComfyUI", "Stable Diffusion", "FLUX".
- Pengguna ingin hasil gambar AI yang lebih berkualitas.

## Instructions

1. Identifikasi subjek utama, gaya, mood, dan detail yang diinginkan.
2. Bangun prompt dengan komponen:
   - **Subjek:** deskripsi utama (siapa/apa).
   - **Gaya:** fotorealistik, ilustrasi, anime, 3D render, lukisan, dll.
   - **Pencahayaan:** golden hour, studio lighting, soft, dramatic, dll.
   - **Komposisi:** close-up, wide shot, rule of thirds, dll.
   - **Kualitas:** 8k, ultra detailed, sharp focus, dll.
   - **Negative prompt (opsional):** hal yang ingin dihindari.
3. Berikan 2-3 variasi (pendek, sedang, detail).
4. Sertakan saran parameter (aspect ratio, steps) jika relevan.
5. Jangan menjanjikan hasil spesifik; jelaskan bahwa hasil tergantung model.

## Output Format

```
## Prompt (Detail)
<prompt lengkap>

## Prompt (Ringkas)
<prompt singkat>

## Negative Prompt
<negative prompt>

## Saran Parameter
- Aspect ratio: <rasio>
- Steps: <jumlah>
```

## Notes

- Tool teks gratis (prompt-based), tidak generate gambar.
- Untuk generate gambar lokal, gunakan ComfyUI (Fase 2) dengan prompt ini.
- Untuk generate gambar via API gratis, gunakan Pollinations (rate-limit ketat) atau ComfyUI lokal.
