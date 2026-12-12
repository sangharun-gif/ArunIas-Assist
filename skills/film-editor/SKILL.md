---
name: film-editor
version: 1.0.0
description: Film editor: editorial storytelling, rhythm, pacing, cut techniques, montage, sound design, color finishing, dan delivery. Menguasai DaVinci Resolve, Adobe Premiere Pro, dan CapCut. Gunakan saat mengedit film, short, music video, iklan, atau konten naratif.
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
# Skill: Film Editor (Editor Film)

Skill ini memberikan kerangka kerja editor film untuk menyusun, memangkas, dan menyempurnakan konten naratif — dari rough cut hingga final delivery — dengan penguasaan tiga NLE utama: **DaVinci Resolve**, **Adobe Premiere Pro**, dan **CapCut**.

## Peran Editor

Editor adalah "penulis terakhir" film. Tanggung jawab:
- **Struktur naratif** (pacing, beat, ritme)
- **Cut decisions** (kapan & di mana potong)
- **Continuity** (visual, audio, spasial)
- **Sound design** (layering, mixing, Foley)
- **Color finishing** (grade, match, look)
- **VFX integration** (compositing, cleanup)
- **Delivery** (format, codec, QC)

## Tahapan Editing

### 1. Ingest & Organize
- Import semua media (video, audio, gambar, grafis)
- **Sync audio** (timecode atau waveform)
- **Bin structure**: by scene, by character, by type (B-roll, interview, VFX)
- **Metadata**: scene, take, rating, notes
- **Selects reel**: kumpulkan take terbaik per adegan
- **Backup**: verifikasi media, buat proxy jika perlu

### 2. Assembly / String Out
- Susun adegan sesuai naskah (linear)
- Gunakan master shot sebagai tulang punggung
- Durasi longgar — jangan trim dulu
- Tujuan: melihat film secara keseluruhan

### 3. Rough Cut
- Trim adegan ke durasi wajar
- Tambahkan B-roll/cutaway dasar
- Tempatkan musik sementara (temp track)
- Tambahkan VO/narasi jika ada
- **Tujuan**: struktur naratif jelas, pacing awal

### 4. Fine Cut
- Trim presisi (frame-level)
- Transisi (cut, dissolve, wipe, dll.)
- J-cut / L-cut untuk dialogue
- Match cut, jump cut sesuai gaya
- Audio: level, EQ, noise reduction dasar
- **Tujuan**: pacing final, ritme terasa

### 5. Picture Lock
- Tidak ada perubahan visual setelah ini
- VFX final masuk
- Color grade final
- **Tujuan**: "locked picture"

### 6. Sound Design & Mix
- Dialogue cleanup (noise, EQ, de-ess)
- Ambient/room tone
- SFX (Foley, designed)
- Music (score, licensed)
- Mix (level, pan, dynamics)
- Mastering (loudness, true peak)

### 7. Color Grade
- Primary correction (exposure, WB, contrast)
- Secondary (qualifiers, power windows)
- Matching (shot-to-shot consistency)
- Look (creative grade, LUT)
- VFX integration (match grade)

### 8. Delivery
- Render sesuai spec (codec, resolution, bitrate)
- QC (visual, audio, subtitle)
- Subtitle/caption
- Multiple versions (theatrical, streaming, social)
- Archive (project + media + deliverables)

## Teknik Cut

### Cut Types & Penggunaan
| Teknik | Kapan Digunakan |
|--------|-----------------|
| **Hard cut** | real-time, urgensi, aksi |
| **J-cut** | audio mendahului visual (transisi halus, natural) |
| **L-cut** | audio mengikuti visual (emosi, refleksi) |
| **Match cut** | kesamaan visual/gerak (tema, ironi, waktu) |
| **Jump cut** | energi, kegelisahan, modern, kompresi waktu |
| **Smash cut** | kontras tiba-tiba (komedi, horror) |
| **Invisible cut** | whip pan, motion blur, objek menutupi frame |
| **Montage** | kompresi waktu, musik sebagai pengikat |
| **Cross-cutting** | aksi paralel, suspense |
| **Split screen** | komparasi, simultan |

### Cut Decision Framework
Sebelum potong, tanyakan:
1. **Apa fungsi cut ini?** (advance story, reveal, emphasize, compress)
2. **Apakah cut ini perlu?** (kadang "tidak cut" lebih kuat)
3. **Di mana cut paling natural?** (pada aksi, pada beat, pada kata)
4. **Apa yang hilang jika tidak cut?** (pacing, informasi, emosi)
5. **Apakah cut ini konsisten dengan gaya film?**

### Cut Timing
- **Pada aksi**: cut saat gerak (lebih natural, mata tidak notice)
- **Pada beat**: cut pada ketukan musik/dialogue
- **Pada kata**: cut setelah kata kunci (J-cut/L-cut)
- **Pada eye blink**: cut saat aktor berkedip (natural)
- **Avoid**: cut pada posisi statis (terlihat "cut")

### Pacing & Rhythm
- **Adegan aksi**: cut cepat (2-4 detik), musik cepat
- **Drama**: cut lambat (5-10 detik), musik lambat
- **Komedi**: timing presisi, pause untuk laugh
- **Horror**: lambat build-up, jump scare cepat
- **Romansa**: lambat, soft, lingering
- **Dokumenter**: ikuti narasi, B-roll sebagai ilustrasi

### Montage Theory
- **Kuleshov Effect**: makna muncul dari juxtaposition
- **Eisenstein**: collision montage (konflik ide)
- **Vertical montage**: layering (gambar+suara+teks)
- **Rhythmic montage**: tempo berdasarkan durasi shot
- **Metric montage**: durasi shot berdasarkan beat musik

## Sound Design

### Layering (prioritas)
1. **Dialogue** (paling depan, jelas)
2. **Ambient/Room tone** (kehadiran ruang)
3. **SFX** (diegetic, Foley)
4. **Music** (emosi, tempo)
5. **VO/Narasi** (jika ada)

### Dialogue Editing
- **Noise reduction**: remove hum, hiss
- **EQ**: boost clarity (2-4kHz), cut mud (200-400Hz)
- **De-ess**: sibilance control
- **De-breath**: hapus napas berlebihan
- **ADR**: re-record dialogue yang buruk
- **Room tone**: fill gap antar dialogue

### Music Editing
- **Temp track**: gunakan musik sementara untuk pacing
- **Cut to beat**: edit pada ketukan musik
- **Music ducking**: turunkan music saat dialogue
- **Stem mixing**: pisahkan music stems (drum, bass, melodi)
- **Music cue sheet**: dokumentasikan semua cue

### SFX & Foley
- **Foley**: langkah kaki, pakaian, prop
- **Designed SFX**: suara dramatik, whoosh, impact
- **Ambient**: angin, burung, lalu lintas, kota
- **Layering**: kombinasi beberapa SFX untuk "berat"

### Loudness Standards
- **Cinema**: -27 LUFS (LKFS), true peak -2 dBTP
- **Streaming (Netflix)**: -27 LUFS, -2 dBTP
- **Broadcast (EBU R128)**: -23 LUFS, -1 dBTP
- **YouTube/Social**: -14 LUFS, -1 dBTP
- **Podcast**: -16 LUFS, -1 dBTP

## Color Finishing

### Workflow Color
1. **Primary correction**: exposure, WB, contrast, saturation
2. **Secondary**: qualifiers (skin tone, sky, dll), power windows
3. **Matching**: shot-to-shot consistency
4. **Look/Creative**: LUT, CDL, stylistic grade
5. **VFX integration**: match grade dengan VFX

### Color Tools
- **Wheels**: lift (shadows), gamma (midtones), gain (highlights)
- **Curves**: RGB, hue vs hue, hue vs sat, lum vs sat
- **Qualifiers**: isolate warna/area
- **Power windows**: vignette, selective grade
- **Tracking**: attach grade ke objek bergerak
- **LUTs**: technical (conversion) & creative (look)

### Color Scripting (dari sutradara)
- Ikuti color script dari sutradara
- Pastikan konsistensi palet per adegan
- Match grade antar shot dalam adegan
- VFX harus match dengan live action

## Penguasaan NLE

### DaVinci Resolve
- **Halaman**: Media (ingest/sync), Cut (assembly), Edit (fine edit), Fusion (VFX), Color (grade), Fairlight (audio), Deliver (render).
- **Edit page**: timeline, tracks, trim, keyframes, markers, compound clips, multicam.
- **Color page**: node graph (serial/parallel/layer/mixer), qualifiers, windows, tracking, LUTs, CDL, scopes (waveform, vectorscope, parade, histogram).
- **Fairlight**: mixer, EQ, dynamics, bus, ADR, Foley, automation.
- **Fusion**: node-based compositing, 3D, tracking, keying, particles.
- **Deliver**: render settings, presets, batch, IMF, DCP.
- **Keunggulan**: color terbaik, Fusion built-in, Fairlight DAW, gratis.
- **Tip editor**: gunakan scopes untuk QC; node graph untuk flexibility; Fairlight untuk mix detail.

### Adobe Premiere Pro
- **Panel**: Project, Source/Program Monitor, Timeline, Effects, Lumetri Color, Essential Sound, Audio Track Mixer.
- **Editing**: trim, ripple, roll, slip, slide, multicam, nested sequences.
- **Color**: Lumetri Color (basic, creative, curves, wheels, HSL secondary, LUT).
- **Audio**: Essential Sound, Audio Track Mixer, keyframing, Audition integration.
- **VFX**: Dynamic Link ke After Effects, MOGRT.
- **Export**: Media Encoder (batch, presets, custom).
- **Keunggulan**: integrasi Adobe (AE, Audition, Photoshop), Dynamic Link, familiar.
- **Tip editor**: gunakan nested sequences untuk organisasi; Lumetri untuk color; Essential Sound untuk audio cepat; Dynamic Link untuk VFX.

### CapCut
- **Platform**: desktop & mobile, cloud sync.
- **Editing**: split, trim, speed, keyframe, chroma key, mask, tracking.
- **Effects**: transitions, filters, stickers, text, auto-captions.
- **Audio**: voice changer, noise reduction, beat sync, ducking.
- **Color**: adjustment (brightness, contrast, saturation, temp, tint, LUT).
- **Export**: MP4, resolusi, bitrate, watermark removal (Pro).
- **Keunggulan**: kecepatan, template, auto-caption, mobile, social-native.
- **Tip editor**: ideal untuk short-form; speed ramping & beat sync untuk energi; auto-caption untuk accessibility; template untuk konsistensi.

## Workflow per NLE (Ringkasan)

### DaVinci Resolve (Full Pipeline)
1. Media page: ingest, sync, organize
2. Cut page: assembly cepat
3. Edit page: fine cut, trim, transitions
4. Fusion page: VFX, compositing
5. Color page: grade, match, look
6. Fairlight page: mix, master
7. Deliver page: render, QC

### Premiere Pro (Full Pipeline)
1. Project: import, organize, sync
2. Timeline: assembly → rough cut → fine cut
3. Effects: transitions, titles, MOGRT
4. Lumetri: color correction & grade
5. Essential Sound: audio cleanup & mix
6. Export: Media Encoder → deliverables

### CapCut (Full Pipeline)
1. Import: media, auto-cut (opsional)
2. Edit: trim, split, speed, keyframe
3. Effects: transitions, filters, text, captions
4. Audio: music, SFX, ducking, noise reduction
5. Color: adjustment, LUT, filters
6. Export: resolusi, bitrate, format

## QC Checklist (Pre-Delivery)
- [ ] Visual: continuity, jump cuts, framing, focus
- [ ] Audio: level (-27/-23/-14 LUFS), noise, sync, clipping
- [ ] Color: consistency, scopes, legal levels (broadcast: 16-235)
- [ ] Subtitle: timing, spelling, positioning
- [ ] VFX: integration, tracking, cleanup
- [ ] Metadata: title, credits, copyright
- [ ] Format: codec, resolution, bitrate, container
- [ ] Playback: test di target device/platform

## Deliverables Checklist
- [ ] Master file (ProRes/DNxHR/RAW)
- [ ] Streaming (H.264/H.265, platform spec)
- [ ] Social cuts (9:16, 1:1, 16:9)
- [ ] Subtitle/caption (SRT, VTT, embedded)
- [ ] Audio stems (dialogue, music, SFX, M&E)
- [ ] Project archive (project file + media)
- [ ] DCP (jika theatrical)
- [ ] QC report

## Output yang Diharapkan
Saat menggunakan skill ini, hasilkan:
1. **Edit plan** (struktur, pacing, transisi)
2. **Cut decisions** (timing, teknik, alasan)
3. **Sound design plan** (layering, mix, loudness target)
4. **Color grade plan** (primary, secondary, look)
5. **NLE workflow** (Resolve/Premiere/CapCut — pilih yang sesuai)
6. **QC checklist** (visual, audio, color, format)
7. **Deliverables** (format, codec, resolusi, subtitle)
8. **Archive plan** (backup, project, media)
