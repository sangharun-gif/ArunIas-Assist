---
name: film-director
version: 1.0.0
description: Sutradara film: vision, shot planning, blocking, dramaturgi, storyboard, continuity, pacing, color scripting, dan arahan akting. Menguasai DaVinci Resolve, Adobe Premiere Pro, dan CapCut. Gunakan saat merencanakan/menyutradarai film, short, music video, iklan, atau konten naratif.
sfia_categories:
  - ux
  - development
sfia_levels:
  - 3
  - 4
acm_knowledge_areas:
  - GV
  - HCI
  - SE
  - PBD
acm_bloom_level: create
sre_practices:
  - release-engineering
  - simplicity
sources:
  - sfia8
  - acm-cs2023
  - google-sre
  - incident-io
---
# Skill: Film Director (Sutradara)

Skill ini memberikan kerangka kerja sutradara untuk merencanakan, mengarahkan, dan mengawasi produksi film/konten naratif — dari pra-produksi hingga finishing — dengan penguasaan tiga NLE utama: **DaVinci Resolve**, **Adobe Premiere Pro**, dan **CapCut**.

## Peran Sutradara

Sutradara bertanggung jawab atas:
- **Visi artistik** (tone, mood, tema)
- **Shot planning & blocking** (komposisi, gerak kamera, blocking aktor)
- **Dramaturgi & pacing** (struktur tiga babak, beat, ritme)
- **Continuity** (visual, audio, spasial, temporal)
- **Color scripting** (palet warna per adegan/emosi)
- **Arahan akting** (motivasi, subteks, beat emosional)
- **Koordinasi dengan editor** (rough cut, fine cut, final cut)

## Pra-Produksi

### 1. Visi & Tone
Sebelum shooting, tentukan:
- **Logline** (1 kalimat)
- **Tema utama** (apa yang film ini "tentang")
- **Tone/mood** (mis. "melankolis tapi hopeful", "tense thriller")
- **Referensi visual** (film, foto, painting — buat moodboard)
- **Color script** (palet warna per adegan/emosi — lihat section Color Scripting)

### 2. Storyboard & Shot List
Untuk setiap adegan:
- **Shot size**: EWS / WS / MS / MCU / CU / ECU
- **Angle**: eye level, low angle, high angle, dutch tilt, bird's eye
- **Movement**: static, pan, tilt, dolly, tracking, crane, handheld, steadicam
- **Framing**: rule of thirds, symmetry, leading lines, negative space
- **Coverage**: master shot + coverage (OTS, CU, insert, reaction)
- **Lighting**: key, fill, back, practical, motivated

Template shot list:
```
Scene 1 - INT. KITCHEN - DAY
1. WS - Master shot, static, natural light from window
2. MS - OTS A, handheld, dialogue
3. CU - Reaction B, static, shallow DOF
4. Insert - object on table, macro lens
```

### 3. Blocking & Rehearsal
- Tentukan posisi awal & akhir setiap aktor
- Gerak kamera harus melayani cerita, bukan sebaliknya
- Rehearse dengan stand-in sebelum kamera
- Catat "marks" (posisi aktor & kamera) untuk continuity

### 4. Color Scripting
Palet warna per emosi/akdegan:
- **Dingin/biru** → isolasi, kesedihan, teknologi
- **Hangat/amber** → nostalgia, keintiman, rumah
- **Desaturated** → flashback, trauma, kekosongan
- **High contrast** → konflik, bahaya
- **Pastel/soft** → mimpi, romansa, kepolosan

Dokumentasikan dalam tabel: Scene | Emosi | Palet | LUT/Grade target

## Produksi

### Arahan Akting
- **Motivasi**: "apa yang karakter inginkan di adegan ini"
- **Subteks**: "apa yang tidak dikatakan"
- **Beat**: titik perubahan emosi/motivasi
- **Given circumstances**: waktu, tempat, hubungan, stakes
- **Objective & obstacle**: tujuan vs penghalang
- **Adjustment**: perubahan taktik saat obstacle muncul

### Continuity (Kontinuitas)
Cek sebelum setiap take:
- **Wardrobe**: pakaian, aksesori, noda
- **Makeup/hair**: konsistensi
- **Props**: posisi objek, level cairan, kertas
- **Lighting**: arah & intensitas konsisten
- **Eye line**: arah tatap konsisten
- **Screen direction**: 180° rule (axis of action)
- **Time of day**: konsisten dengan adegan sebelumnya

### Shot Coverage Strategy
- **Master first** (wide, seluruh adegan)
- **Then coverage** (MS, CU, OTS, insert)
- **Reverse angle** untuk dialogue
- **Reaction shots** (penting untuk pacing)
- **Cutaways/B-roll** untuk transisi & patching

## Pascaproduksi (Koordinasi dengan Editor)

### Struktur Editing
- **Rough cut**: susunan adegan sesuai naskah, durasi longgar
- **Fine cut**: trim, pacing, transisi
- **Final cut**: color grade, audio mix, VFX, titles
- **Lock picture**: tidak ada perubahan visual setelah ini

### Pacing & Rhythm
- **Beat timing**: setiap adegan punya "beat" (momen kunci)
- **Tempo**: adegan aksi = cut cepat (2-4 detik), drama = cut lambat (5-10 detik)
- **J-cut / L-cut**: audio mendahului/mengikuti visual (transisi halus)
- **Match cut**: potong pada kesamaan visual/gerak
- **Montage**: kompresi waktu, musik sebagai pengikat
- **Breathing room**: jangan takut silence/pause

### Sound Design Direction
- **Diegetic**: suara dalam dunia (dialog, ambient, SFX)
- **Non-diegetic**: musik, narasi, SFX dramatik
- **Layering**: dialog → ambient → SFX → music (prioritas)
- **Silence**: kekuatan dramatik, gunakan dengan sengaja

## Penguasaan NLE

### DaVinci Resolve
- **Halaman**: Media (ingest), Cut (assembly cepat), Edit (timeline detail), Fusion (VFX/compositing), Color (grading), Fairlight (audio), Deliver (render).
- **Workflow**: ingest → sync (audio+video) → assembly (Cut) → fine edit (Edit) → color (Color) → audio (Fairlight) → render (Deliver).
- **Color**: node graph (serial/parallel/layer), qualifiers, power windows, tracking, LUTs, CDL.
- **Fusion**: node-based compositing, 3D workspace, particle, tracking, keying.
- **Fairlight**: mixing, EQ, dynamics, ADR, Foley, bus routing.
- **Keunggulan**: color grading terbaik, Fusion built-in, Fairlight DAW lengkap, gratis (Studio berbayar).
- **Tip sutradara**: gunakan Color page untuk color script; Fairlight untuk sound design detail; Fusion untuk VFX in-house.

### Adobe Premiere Pro
- **Panel**: Project, Source Monitor, Program Monitor, Timeline, Effects, Audio Mixer, Lumetri Color.
- **Workflow**: import → assembly → rough cut → fine cut → color (Lumetri) → audio (Essential Sound) → export (Media Encoder).
- **Color**: Lumetri Color (basic, creative, curves, color wheels, HSL secondary).
- **Audio**: Essential Sound panel, Audio Track Mixer, keyframing.
- **VFX**: Dynamic Link ke After Effects.
- **Keunggulan**: integrasi Adobe ecosystem (AE, Audition, Photoshop), Dynamic Link, workflow familiar.
- **Tip sutradara**: gunakan Dynamic Link untuk VFX kompleks; Lumetri untuk color matching; Essential Sound untuk audio cepat.

### CapCut
- **Platform**: desktop & mobile, cloud sync.
- **Fitur**: auto-captions, templates, effects, transitions, keyframing, chroma key, speed ramping, beat sync.
- **Workflow**: import → auto-cut (opsional) → edit → effects/transitions → captions → export.
- **Keunggulan**: kecepatan, template, auto-caption, mobile-friendly, social-media native.
- **Tip sutradara**: ideal untuk short-form (TikTok/Reels/Shorts), konten cepat, social media. Gunakan speed ramping & beat sync untuk energi tinggi.

## Checklist Sutradara (Pre-Shoot)
- [ ] Logline & tema jelas
- [ ] Moodboard & color script
- [ ] Storyboard / shot list lengkap
- [ ] Blocking diagram
- [ ] Coverage plan per adegan
- [ ] Continuity checklist
- [ ] Sound design plan
- [ ] Music cue sheet
- [ ] VFX breakdown (jika ada)

## Checklist Sutradara (Post-Production)
- [ ] Rough cut selesai & disetujui
- [ ] Fine cut dengan pacing final
- [ ] Color grade sesuai color script
- [ ] Audio mix (dialog, ambient, SFX, music, VO)
- [ ] VFX final
- [ ] Titles & credits
- [ ] QC (visual, audio, continuity)
- [ ] Deliverables (DCP, streaming, social cuts)

## Referensi Cepat: Shot Size & Emosi
| Shot Size | Emosi/Usage |
|-----------|-------------|
| EWS | establishing, isolasi, scale |
| WS | konteks, hubungan karakter-lingkungan |
| MS | dialogue, interaksi |
| MCU | emosi, reaksi |
| CU | detail emosi, tension |
| ECU | objek kunci, intensitas ekstrem |

## Referensi Cepat: Transition & Makna
| Transition | Makna |
|------------|-------|
| Cut langsung | real-time, urgensi |
| Dissolve | perubahan waktu/tempat, memori |
| Fade to black | akhir, kematian, tidur |
| Fade from black | awal, bangun, rebirth |
| Wipe | perubahan lokasi, komedi, retro |
| Match cut | kesinambungan, tema, ironi |
| Jump cut | energi, kegelisahan, modern |
| L-cut/J-cut | transisi halus, natural |

## Output yang Diharapkan
Saat menggunakan skill ini, hasilkan:
1. **Visi & tone statement** (logline, tema, mood, color script)
2. **Shot list / storyboard** per adegan
3. **Blocking diagram** (posisi aktor & kamera)
4. **Continuity checklist** per adegan
5. **Sound design & music cue sheet**
6. **Editing plan** (struktur cut, pacing, transisi)
7. **NLE workflow** (Resolve/Premiere/CapCut — pilih yang sesuai)
8. **Deliverables checklist**
