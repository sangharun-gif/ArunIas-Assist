# Resource List & ADR Awal — AI Agent Kolaborasi

Referensi model gambar dan keputusan awal, disimpan di eksternal `/Volumes/SangHarun05/drawthings/models`.

## Lingkungan penyimpanan

- Model gambar tersimpan di eksternal: `/Volumes/SangHarun05/drawthings/models`
- Output gambar: `/Volumes/SangHarun05/drawthings/images`
- `DRAWTHINGS_MODELS_DIR` diatur di `~/.ai-agent-kolaborasi/env` dan wrapper CLI `dt.sh` selalu pakai nilai itu.
- Model tidak masuk ke penyimpanan internal karena ruang internal hampir habis.

## Model sudah masuk list --downloaded-only (terakhir dicek)

Sumber: `dt.sh models list --downloaded-only --models-dir /Volumes/SangHarun05/drawthings/models`

- `sd_xl_base_1.0_q6p_q8p.ckpt` — SDXL Base v1.0 (8-bit), official
- `flux_2_klein_4b_q8p.ckpt` — FLUX.2 [klein] 4B, official
- `ernie_image_q8p.ckpt` — ERNIE Image Base 1.0, official
- `chroma_v47_detail_calibrated_q8p.ckpt` — Chroma v47 Detail Calibrated, community
- `chroma_v48_detail_calibrated_q8p.ckpt` — Chroma v48 Detail Calibrated, community
- `realvisxl_v4.0_q6p_q8p.ckpt` — RealVisXL v4.0 (8-bit), community
- `realistic_vision_v5.1_q6p_q8p.ckpt` — Realistic Vision v5.1 (8-bit), community

## Model gambar utama

### SDXL Base v1.0 (8-bit)

- Nama file: `sd_xl_base_1.0_q6p_q8p.ckpt`
- Fungsi: gambar statik umum, cepat, cocok untuk prompt biasa.
- Status: sudah masuk list --downloaded-only.

### FLUX.2 [klein] 4B

- Nama file: `flux_2_klein_4b_q8p.ckpt`
- Fungsi: gambar dengan konten lebih kuat, komposisi lebih konsisten, cocok untuk prompt yang butuh perbedaan nuansa atau bentuk lebih terarah.
- Status: sudah masuk list --downloaded-only.

## Model katalog lain yang relevan

Pilihannya dari daftar `draw-things-cli models list`. Tidak semua perlu didownload. Model ini ditambahkan karena fungsi atau perbedaan gaya.

### Varian dasar tambahan

- Chroma1 HD: `chroma_1_hd_r0.1_q8p.ckpt` — dihentikan (pemeriksaan stopped; tidak ada di list --downloaded-only saat daftar terakhir)
- Chroma v47 Detail Calibrated: `chroma_v47_detail_calibrated_q8p.ckpt` — sudah masuk list
- Chroma v48 Detail Calibrated: `chroma_v48_detail_calibrated_q8p.ckpt` — sudah masuk list

Fungsi: dasar gambar dengan gaya dan detail berbeda dari SDXL.

### Varian realistis dan ilmiah/visual

- Realistic Vision v5.1 (8-bit): `realistic_vision_v5.1_q6p_q8p.ckpt` — sudah masuk list
- RealVisXL v4.0 (8-bit): `realvisxl_v4.0_q6p_q8p.ckpt` — sudah masuk list
- ERNIE Image Base 1.0: `ernie_image_q8p.ckpt` — sudah masuk list
- ERNIE Image Turbo 1.0: `ernie_image_turbo_q8p.ckpt` — belum download
- Qwen Image 1.0: `qwen_image_1.0_q8p.ckpt` — belum download

Fungsi: gaya lebih realistis atau hasil berbasis model berbeda.

### Varian edit gambar / transformasi

- Qwen Image Edit 1.0: `qwen_image_edit_1.0_q8p.ckpt` — belum download
- Qwen Image Edit 2509: `qwen_image_edit_2509_q8p.ckpt` — belum download

Fungsi: perubahan pada gambar yang sudah ada, bukan hanya generate baru.

### Varian video / image-to-video (opsional)

- SkyReels v2 I2V 14B 720p: `skyreels_v2_i2v_14b_720p_q8p.ckpt` — belum download
- Wan 2.1 I2V 14B 720p: `wan_v2.1_14b_i2v_720p_q8p.ckpt` — belum download
- Wan 2.2 High Noise Expert I2V A14B: `wan_v2.2_a14b_hne_i2v_q8p.ckpt` — belum download

Fungsi: video pendek atau gambar ke video. Pilih sesuai kebutuhan.

## Prinsip pemilihan

- Satu model utama untuk hasil yang lebih konsisten: SDXL base atau FLUX.2 klein.
- Beberapa varian tambahan hanya jika ada fungsi berbeda yang dibutuhkan.
- Hindari download banyak hanya karena tersedia di daftar.
- Download selalu ke eksternal, dan gunakan `models ensure --include-dependencies` agar paket model lebih lengkap.

## Rencana download awal

1. Pastikan `sd_xl_base_1.0_q6p_q8p.ckpt` dan dependency-nya sudah lengkap.
2. Download `flux_2_klein_4b_q8p.ckpt` dan dependency-nya ke eksternal.
3. Tambahkan beberapa model katalog lain sesuai pilihan di atas, satu per satu.
4. Setelah tiap download, konfirmasi dengan `dt.sh models list --downloaded-only`.

## Hasil perbandingan apple (prompt sama)

Perbandingan adil antara `realvisxl_v4.0_q6p_q8p.ckpt` dan `flux_2_klein_4b_q8p.ckpt` dengan prompt, ukuran, langkah, cfg, dan seed yang sama.

- Prompt: "a single red apple on a white table, clean product photo, soft light"
- Ukuran: 512x512
- Langkah: 16 step
- CFG: 3.0
- Seed: 42

Hasil:
- RealVisXL v4.0: `/Volumes/SangHarun05/drawthings/images/compare-realvisxl.png` (exit 0)
- FLUX.2 klein 4B: `/Volumes/SangHarun05/drawthings/images/compare-flux.png` (exit 0)

Catatan visual:
- FLUX.2 klein 4B lebih cocok untuk prompt ini. Apel di latar lebih polos, kulit lebih terdefinisi, dan stem lebih jelas. Hasil lebih rapat ke foto produk yang diminta.
- RealVisXL v4.0 memberi hasil lebih glossy-studio dengan permukaan bawah lebih reflektif; untuk prompt ini terasa lebih artifisial.

Keputusan: untuk prompt apple "clean product photo, soft light", pilih `flux_2_klein_4b_q8p.ckpt`.

---

Sudah selesai dan masuk list:
1. `sd_xl_base_1.0_q6p_q8p.ckpt`
2. `flux_2_klein_4b_q8p.ckpt`
3. `realvisxl_v4.0_q6p_q8p.ckpt`
4. `realistic_vision_v5.1_q6p_q8p.ckpt`
5. `ernie_image_q8p.ckpt`
6. `chroma_v47_detail_calibrated_q8p.ckpt`
7. `chroma_v48_detail_calibrated_q8p.ckpt`

Dihentikan:
- `chroma_1_hd_r0.1_q8p.ckpt` — dihentikan; bukan prioritas sekarang. Model utama yang sudah ada sudah mencakup kebutuhan dasar.

Lanjut hanya jika dibutuhkan: model katalog lain satu per satu dengan pola hapus `.partial`/`.partial.map` jika ada → `models ensure` sekali dengan log background → `models list --downloaded-only` sekali.

## Catatan proses terbaru

- Log `models ensure` terakhir: diproses beberapa model di katalog (MOSS, LTX, ERNIE Turbo), lalu ada error `Error: --model is required` di akhir. Daftar `--downloaded-only` tetap sama.
- Model yang sudah masuk list (7 buah): `sd_xl_base_1.0_q6p_q8p.ckpt`, `flux_2_klein_4b_q8p.ckpt`, `ernie_image_q8p.ckpt`, `chroma_v47_detail_calibrated_q8p.ckpt`, `chroma_v48_detail_calibrated_q8p.ckpt`, `realvisxl_v4.0_q6p_q8p.ckpt`, `realistic_vision_v5.1_q6p_q8p.ckpt`.
- Perbandingan apple: `flux_2_klein_4b_q8p.ckpt` lebih cocok untuk prompt "clean product photo, soft light" daripada `realvisxl_v4.0_q6p_q8p.ckpt` dengan setelan yang sama.

---

## Hasil generate pertama (RealVisXL)

RealVisXL v4.0 adalah model pertama yang selesai dengan benar. Dipakai sebagai model acuan pertama.

- File: `/Volumes/SangHarun05/drawthings/images/dt_apple_realvisxl_512_s42.png`
- Tipe: PNG 512x512, 8-bit RGB
- Ukuran file: sekitar 220.304 byte
- Model: `realvisxl_v4.0_q6p_q8p.ckpt` (RealVisXL v4.0, 8-bit)
- Prompt: "a single red apple on a white table, clean product photo, soft light"
- Ukuran gambar: 512x512
- Langkah: 16
- CFG: 3.0
- Seed: 42
- Hasil: exit 0, total waktu 154,07 detik (termasuk pemuatan model)
- Waktu sampling rata-rata per langkah: 6,20 detik

Catatan: generate ini lewat Draw Things CLI (wrapper `dt.sh`). Model dipakai karena RealVisXL selesai normal, sementara FLUX, Chroma dan ERNIE Image gagal.

## Hasil generate pertama (SDXL Base)

Generate pertama selesai dan berhasil. Dipakai sebagai hasil acuan pertama.

- File: `/Volumes/SangHarun05/drawthings/images/dt_apple_sdxl_base.png`
- Tipe: PNG 512x512, 8-bit RGB
- Ukuran file: sekitar 285.527 byte
- Model: `sd_xl_base_1.0_q6p_q8p.ckpt` (SDXL Base v1.0, 8-bit)
- Prompt: "a single red apple on a white table, clean product photo, soft light"
- Ukuran gambar: 512x512
- Langkah: 16
- CFG: 3.0
- Seed: 42
- Hasil: exit 0, total waktu 199,43 detik (termasuk pemuatan model)
- Waktu sampling rata-rata per langkah: 8,90 detik

Catatan: generate ini lewat Draw Things CLI (wrapper `dt.sh`), bukan aplikasi GUI. Model dipakai karena SDXL Base selesai normal, sementara FLUX gagal.

## FLUX: isu yang masih terbuka

Status: isu terbuka. `flux_2_klein_4b_q8p.ckpt` berhenti di langkah sampling pertama dan tidak membuat file output.

Pola yang teramati:
- 512x512, 16 langkah: log berhenti di `Sampling 1 / 16`, tanpa file output.
- 256x256, 8 langkah: log berhenti di `Sampling 1 / 8`, tanpa file output.
- RealVisXL v4.0 dengan setelan yang sama juga berhenti di `Sampling 1 / 16`.
- SDXL Base dengan setelan yang sama selesai normal (exit 0).

Yang sudah disingkirkan (bukan penyebab):
- Folder model kosong: folder dan file model FLUX ada, dan model tercatat resmi di `models list --downloaded-only`.
- File model rusak atau terpotong: `flux_2_klein_4b_q8p.ckpt` (73.728 byte) adalah indeks SQLite kecil, datanya ada di file `-tensordata` 4.03 GB. Ukuran kecil itu wajar untuk struktur FLUX ini.
- File VAE atau T5 yang hilang: `flux_2_vae_f16.ckpt` dan `t5_xxl_encoder_q6p.ckpt` ada.
- File unduhan batal: hanya ada metadata `._*.partial.map`, bukan file `.partial` yang nyata.
- Ruang disk: SSD masih 1,6 TiB tersisa.
- Ukuran gambar atau jumlah langkah: percobaan 256x256/8 langkah tetap gagal di langkah pertama.
- Masalah CLI saja: aplikasi GUI Draw Things ada dan bisa dibuka, tapi GUI punya folder model sendiri kosong dan butuh klik manual, jadi belum diuji.

Kemungkinan yang belum diuji:
- Kompatibilitas atau jalur pemuatan model FLUX di Draw Things (CLI dan GUI).
- Masalah khusus model FLUX di versi CLI ini.

Langkah berikutnya hanya jika diminta: coba FLUX di GUI Draw Things dengan folder model SSD, lalu bandingkan dengan hasil CLI.

## ComfyUI: sudah dihapus

ComfyUI dihapus dari internal dan eksternal atas permintaan pengguna, 11 Desember 2026. Draw Things tidak terpengaruh.

Dihapus di internal:
- `~/ComfyUI-Installs` (instalasi dan venv, sekitar 28 GB)
- `~/ComfyUI-Shared`
- `~/Library/Application Support/Comfy Desktop`
- `~/Library/Logs/Comfy Desktop` dan `~/Library/Logs/comfyui.log`
- `/Applications/Comfy Desktop.app`
- Log dan workflow ComfyUI di `/tmp`
- `~/ai-agent/agent.py`, `COMFY_IN_STALLS_NOTE.md`, `TARGET_INSTALL_POLICY.md`, cache rencana
- Baris `COMFY_*` di `~/ai-agent/env.sh` dan blok cek ComfyUI di `~/ai-agent/prerender.sh`

Dihapus di eksternal `/Volumes/SangHarun05`:
- `ComfyUI` (1,6 GB), `ComfyUI (1)` (28 GB), `ComfyUI-Installs` (3,6 GB), `ComfyUI-Shared` (4,4 GB)
- Model ComfyUI di `ai/models`: z_image_turbo, wan2.1_t2v, flux1-schnell GGUF, qwen_3_4b, clip_l, t5/umt5 GGUF, ae.safetensors, wan_2.1_vae
- `ai/runs` (gambar hasil ComfyUI)
- Cache paket `Caches/dot-cache/uv/archive-v0`

Tetap disimpan:
- `/Volumes/SangHarun05/drawthings/models` (30 model, 66 GB)
- `/Volumes/SangHarun05/drawthings/images` (13 MB, semua gambar uji Draw Things)
- `~/ai-agent/outputs` (gambar hasil lama, 6,7 MB) — bukan program ComfyUI, jadi tidak dihapus.

Ruang bebas setelah hapus: internal 63 GiB (sebelumnya 27 GiB), SSD 1,6 TiB.

## Cek LoRA dan Image Interpreter (11 Desember 2026)

Pertanyaan: perlu unduh dan hubungkan LoRA dan Image Interpreter?

Jawaban singkat:
- LoRA: perlu, kalau ingin gaya atau subjek khusus. Didukung, tetapi hanya lewat aplikasi (import di GUI). CLI tidak mengonversi file LoRA.
- Image Interpreter: tidak wajib, tetapi berguna untuk mengubah gambar referensi jadi prompt. Hanya ada di aplikasi, tidak ada di CLI.

Kondisi sekarang:
- Belum ada file LoRA di `/Volumes/SangHarun05/drawthings/models`.
- Belum ada `custom_lora.json` di folder model aplikasi.
- Belum ada model interrogator (Moondream2 atau Qwen 3.5 4B) di SSD.
- Folder model aplikasi sudah benar: `~/Library/Containers/com.liuliu.draw-things/Data/Documents/Models/models` adalah tautan ke SSD. Jadi unduhan baru akan masuk ke SSD.
- `custom.json` hanya berisi satu entri cloud: FLUX.1 [dev] via WaveSpeedAI.
- Ada file sampah: `ernie_image_turbo_q8p.ckpt.partial` 8,3 GB dan `.map` 5 KB. Unduhan ini batal. Sudah dihapus 11 Desember 2026. ERNIE Image Base 1.0 tetap ada dan lengkap.
- Aplikasi versi 26.1123.0. File CLI melaporkan versi `dev`.

LoRA: fakta penting
- Model dasar `.flux2_4b` (FLUX.2 klein 4B) mendukung LoRA training dan export sesuai wiki resmi Draw Things. Begitu juga `.sdxlBase` dan `.qwenImage`.
- Draw Things hanya memuat LoRA dalam formatnya sendiri, `<nama>_lora_f16.ckpt`, dan harus terdaftar di `custom_lora.json`.
- Aplikasi mengonversi file `.safetensors` saat import lewat GUI. CLI tidak mengonversi. Kalau file `.safetensors` diberikan ke CLI, tidak ada error, tetapi LoRA tidak berpengaruh.
- Ukuran LoRA biasanya 50–400 MB, tergantung model dasar dan rank.
- LoRA harus cocok dengan model dasar. LoRA FLUX.1 tidak cocok untuk FLUX.2 klein.

Cara pakai LoRA yang aman:
1. Unduh LoRA yang menyebut FLUX.2 klein 4B sebagai base.
2. Di aplikasi: LoRA → Manage → Import LoRA → pilih file → isi trigger word.
3. Pilih LoRA di panel LoRA, atur strength.
4. Untuk CLI: pakai `--config-json '{"loras":[{"file":"<nama>_lora_f16.ckpt","weight":1.0}]}'` setelah LoRA terdaftar di `custom_lora.json`.

Image Interpreter: fakta penting
- Panel di kanan atas aplikasi. Fungsi: membaca gambar lalu membuat prompt dari gambar itu.
- Modelnya diunduh dari dalam aplikasi. Versi lama Moondream2, versi sekarang Qwen 3.5 4B (ditambah Mei 2026).
- Tidak ada perintahnya di `draw-things-cli`. CLI hanya punya `generate` dengan `--image` untuk img2img atau gambar referensi.
- Perlu RAM lumayan karena memuat model bahasa penglihatan.

Hasil pasang (11 Desember 2026):
- Model Image Interpreter `qwen_3.5_4b_i8x.ckpt` sudah diunduh dari aplikasi.
- Lokasi: `/Volumes/SangHarun05/drawthings/models/qwen_3.5_4b_i8x.ckpt`
- Ukuran: 4.888.076.288 byte (4,89 GB). Satu file, tanpa `-tensordata`.
- Header file: `SQLite format 3` (format model Draw Things).
- Tidak ada sisa file `.partial`.
- Aplikasi tidak menampilkan notifikasi selesai, tetapi unduhan tuntas dan file sudah diverifikasi oleh aplikasi.

Rekomendasi:
- Pasang Image Interpreter lebih dulu. Manfaatnya langsung terasa untuk membuat prompt dari gambar referensi, dan tidak perlu cari file di internet.
- LoRA dipasang setelah ada model dasar dan gaya yang jelas. Mulai dari satu LoRA saja, uji dengan seed dan prompt yang sama.
- Hapus `ernie_image_turbo_q8p.ckpt.partial` (8,3 GB) untuk mengembalikan ruang.
- Ruang SSD masih 1,6 TiB. Tidak ada masalah ruang.

## Cara memasang LoRA lewat import GUI (11 Desember 2026)

Tujuan: memasang LoRA gaya atau subjek ke Draw Things tanpa alat luar.

### Yang harus disiapkan
1. Model dasar yang cocok, sudah ada di SSD. Contoh yang terpasang sekarang: `flux_2_klein_4b_q8p.ckpt` (FLUX.2 klein 4B), `sd_xl_base_1.0_q6p_q8p.ckpt`, `realvisxl_v4.0_q6p_q8p.ckpt`.
2. File LoRA. Paling umum `.safetensors`. Boleh juga `.ckpt` PyTorch.
3. Kecocokan base. LoRA FLUX.1 tidak jalan di FLUX.2 klein. Lihat label "Base Model" di halaman unduhan.
4. Trigger word, kalau ada. Teks ini harus masuk prompt.
5. Ruang SSD. LoRA biasanya 50-800 MB.

### Format file
- Masukan dari Anda: `.safetensors` (disarankan) atau `.ckpt` PyTorch.
- Hasil konversi aplikasi: `<nama>_lora_f16.ckpt`. Ini file SQLite, format milik Draw Things.
- Kedua file disimpan di `/Volumes/SangHarun05/drawthings/models`.
- CLI `draw-things-cli` tidak mengonversi. File `.safetensors` yang ditaruh langsung di folder model akan diabaikan tanpa pesan error. Konversi hanya lewat GUI aplikasi (atau alat pihak ketiga).

### custom_lora.json
- Lokasi: `~/Library/Containers/com.liuliu.draw-things/Data/Documents/Models/custom_lora.json` (disk internal, ukuran kecil).
- Isi: daftar entri LoRA impor. Bentuknya array JSON. Aplikasi menulis file ini saat import.
- Field penting: `name` (nama tampilan), `file` (nama file `.ckpt` di folder model), `version` (base model, mis. `flux2_4b`, `sdxlBase`), `prefix` (trigger word), `is_lo_ha` (true untuk LoHa), `sha256` (opsional).
- Contoh satu entri:

```json
[
  {
    "name": "Gaya Cat Air",
    "file": "gaya_cat_air_lora_f16.ckpt",
    "version": "flux2_4b",
    "prefix": "watercolor style",
    "is_lo_ha": false
  }
]
```

- Jangan mengedit file ini saat aplikasi terbuka. Aplikasi bisa menimpa perubahan. Tutup aplikasi dulu, lalu sunting, lalu buka lagi.
- LoRA bawaan resmi (mis. Hyper FLUX.1) tidak masuk file ini. Daftarnya ada di cache `~/Library/Containers/com.liuliu.draw-things/Data/Library/Caches/net/loras.json`.

### Langkah import di GUI
1. Pastikan model dasar yang cocok sedang dipilih di menu Model.
2. Klik menu **LoRA**, lalu pilih **Manage**.
3. Klik ikon unduh atau **Import LoRA** di jendela itu.
4. Pilih **Select from Files**, lalu pilih file `.safetensors` Anda.
5. Isi **Name**. Aplikasi biasanya mengisi otomatis.
6. Isi **Trigger Word**. Ambil dari halaman unduhan LoRA.
7. Klik tombol oranye **Import LoRA**. Tunggu konversi. File `_lora_f16.ckpt` muncul di folder model SSD.
8. Pilih LoRA itu di menu LoRA. Atur **strength** (mulai 0.6-0.8).
9. Tambah LoRA lain dengan tombol **+** di sebelah menu LoRA.

### Uji
- Pakai prompt, seed, dan langkah yang sama, dengan LoRA strength 0 dan 0.8. Bandingkan dua gambar.
- Kalau gambar sama, LoRA tidak aktif. Periksa base model dan trigger word.
- Di CLI, pakai `--config-json '{"loras":[{"file":"<nama>_lora_f16.ckpt","weight":0.8}]}'` setelah LoRA terdaftar di `custom_lora.json`.

### Kondisi sekarang (11 Desember 2026)
- `custom_lora.json` belum ada. Belum ada LoRA impor.
- Sudah ada satu LoRA resmi: `hyper_flux.1__dev__16_step_lora_f16.ckpt` (815 MB, diunduh 11 Desember 10:48). Ini untuk FLUX.1 dev.
- Model dasar FLUX.1 dev belum ada di SSD. Jadi LoRA itu belum bisa dipakai sekarang.
- Model dasar yang siap untuk LoRA: FLUX.2 klein 4B, SDXL Base, RealVisXL, Realistic Vision, Chroma, ERNIE Image.

## Hasil konversi LoRA Yarn Art (11 Desember 2026)

- Sumber: `~/Downloads/klein4b_yarn_art_lora_v1.safetensors` (92.426.608 byte, 160 tensor f16).
- Base model sumber: FLUX.2 klein 4B (`ss_base_model_version: flux2_klein_4b`).
- Trigger word: `Y4RN_ART` (dari `ss_tag_frequency`).
- Konversi: alat komunitas `kernkraft235/dt-model-helper`, biner `bundle/bin/LoRAConverter`.
- Perintah: `./LoRAConverter --file .../klein4b_yarn_art_lora_v1.safetensors --name klein4b_yarn_art_lora_v1 --version flux2_4b --output-directory /Volumes/SangHarun05/drawthings/models`
- Hasil: `klein4b_yarn_art_lora_v1_lora_f16.ckpt`, 118.386.688 byte, tabel `tensors` dengan 420 baris, `type=1`, `format=1`, `datatype=131072` (f16).
- `custom_lora.json`: entri `klein4b_yarn_art_lora_v1`, `version: flux2_4b`, `prefix: Y4RN_ART`, `is_lo_ha: false`, weight value 1, lower_bound -1,5, upper_bound 2,5. Salinan lama: `custom_lora.json.bak`.
- Perbaikan penting: import GUI sebelumnya menulis `version: flux3_5b` (FLUX.3 klein 5.6B) dan `prefix: ""`, yang membuat LoRA dibuang. Versi diperbaiki jadi `flux2_4b`.
- Catatan: Draw Things harus ditutup saat menyunting `custom_lora.json`.

### Uji A/B (strength 0 vs 1,0)

- Prompt dan seed sama untuk kedua gambar.
- Hasil: gambar berbeda. LoRA berpengaruh.
- Peringatan Metal `Compiler failed to build request` muncul 4 kali setiap mulai generate (tercatat di log). Gambar tetap keluar, jadi peringatan ini tidak memblokir.

### Uji strength 0,6 / 0,8 / 1,0 / 1,2 (11 Desember 2026)

- Metode: CLI `draw-things-cli`, model `flux_2_klein_4b_q8p.ckpt`, seed 42, 512x512, 4 langkah.
- Prompt: "a single red apple on a white table, clean product photo, soft light, Y4RN_ART"
- Baseline (strength 0, tanpa LoRA aktif): `yarn_s00.png` (230.002 byte).
- Strength 0,6: `yarn_s06.png` (236.068 byte).
- Strength 0,8: `yarn_s08.png` (241.191 byte).
- Strength 1,0: `yarn_s10.png` (245.413 byte).
- Strength 1,2: `yarn_s12.png` (249.789 byte).
- Perbedaan rata-rata piksel vs baseline: 0,6 = 6,21; 0,8 = 8,93; 1,0 = 11,74; 1,2 = 14,61. Efek LoRA meningkat seiring strength.
- Pilihan visual final: strength 0,8 (`yarn_s08.png`). Grid perbandingan: `yarn_strength_grid.png`.
- Rekomendasi pakai: 0,8 untuk hasil seimbang; naikkan ke 1,0 bila ingin gaya yarn art lebih kuat.

### Uji prompt tanpa trigger word (11 Desember 2026)

- Prompt tanpa `Y4RN_ART`, strength 0,8: `yarn_notrigger_s08.png` (239.596 byte).
- Rata-rata selisih piksel vs baseline: 9,23. Hampir sama dengan hasil strength 0,8 dengan trigger (8,93).
- Rata-rata selisih piksel vs hasil strength 0,8 dengan trigger: 12,33.
- Artinya: LoRA tetap berpengaruh tanpa trigger word, tetapi trigger word mengubah hasil. Trigger word tetap disarankan.

### Skrip sweep otomatis

- File: `/Volumes/SangHarun05/drawthings/sweep_lora_strength.sh`
- Fungsi: menjalankan generate untuk beberapa strength (default 0 0,6 0,8 1,0 1,2) dan menyimpan `yarn_s*.png`.
- Cara ubah nilai: `STRENGTHS="0 0.5 1.0" ./sweep_lora_strength.sh`

### Langkah selanjutnya
- Tambahkan trigger word `Y4RN_ART` ke prompt saat memakai LoRA.
- Uji ulang dengan strength 0,6 dan 0,8 bila hasil strength 1,0 terlalu kuat.
- Jangan edit `custom_lora.json` saat aplikasi terbuka.
