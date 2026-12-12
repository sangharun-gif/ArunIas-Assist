# Pipeline Full AI — 100% Gratis

> Folder: `/Users/mac/.agents/skills/ts-ai-content-monetization/`

---

## Stack Gratis (Rp 0/bulan)

| Step | Tool | Gratis? | Catatan |
|---|---|---|---|
| Script | Claude free tier / Gemini free | ✅ | 20-50 request/hari |
| Voice | Kokoro TTS (open source) | ✅ | Kualitas bagus, self-hosted |
| Voice alt | CapCut TTS | ✅ | Langsung di app, bahasa ID |
| Voice alt | Google TTS (gTTS) | ✅ | Python library, cukup natural |
| Visual | CapCut (free) | ✅ | Template, stock, auto-caption |
| Visual alt | Canva (free tier) | ✅ | Template, stock, 9:16 |
| Visual alt | Pexels/Pixabay | ✅ | Stock video & image gratis |
| Caption | Whisper (open source) | ✅ | Word-by-word, akurat |
| Caption alt | CapCut auto-caption | ✅ | Built-in, styling |
| Render | FFmpeg | ✅ | Command line, powerful |
| Automation | n8n self-hosted | ✅ | Docker, gratis selamanya |
| Automation alt | Python + cron | ✅ | Script sederhana |
| Upload | YouTube API | ✅ | Gratis, quota 10K unit/hari |
| Upload alt | TikTok API | ✅ | Gratis tapi approval needed |
| Analytics | YouTube Studio | ✅ | Built-in, gratis |

---

## Setup (Sekali, ~30 menit)

### 1. Install tools (Mac)

```bash
# FFmpeg (render)
brew install ffmpeg

# Python (automation)
brew install python3

# n8n (automation, optional)
docker run -d --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n n8nio/n8n

# Whisper (caption)
pip install openai-whisper

# Kokoro TTS (voice)
pip install kokoro

# gTTS (voice alt)
pip install gTTS
```

### 2. API Keys (Semua Gratis)

| Service | Cara dapat | Limit gratis |
|---|---|---|
| Google Gemini | aistudio.google.com | 15 RPM, 1500 RPD |
| Claude (Anthropic) | console.anthropic.com | $5 credit (cukup ~500 script) |
| YouTube Data API | console.cloud.google.com | 10.000 unit/hari |
| Pexels | pexels.com/api | 200 request/jam |
| Pixabay | pixabay.com/api | 5000 request/jam |

---

## Pipeline Step-by-Step (Manual, ~15 menit/video)

### Step 1 — Generate Script (Gemini/Claude gratis)

Buka Gemini (aistudio.google.com) atau Claude (claude.ai), paste prompt:

```
Tulis script YouTube Short 60 detik (150 kata) tentang [TOPIK].
Format:
- Hook (2 detik): pattern interrupt, mengejutkan
- Body (50 detik): 3 poin utama, cepat
- CTA (8 detik): "Subscribe untuk lebih banyak"

Tambahkan [VISUAL: deskripsi] di setiap paragraf.
Bahasa Indonesia natural, tidak kaku, tidak formal.
```

Output: script + visual cues

### Step 2 — Generate Voice (Kokoro gratis)

```python
# voice.py
from kokoro import KPipeline
import soundfile as sf

pipeline = KPipeline(lang_code='id')  # Indonesia
text = """[paste script tanpa visual cues]"""
generator = pipeline(text, voice='if_sara', speed=1.1)
for i, (gs, ps, audio) in enumerate(generator):
    sf.write(f'voice_{i}.wav', audio, 24000)
```

Atau pakai CapCut TTS (lebih mudah):
1. Buka CapCut (gratis)
2. Paste script → Text to Speech → pilih voice Indonesia
3. Export audio

### Step 3 — Kumpulkan Visual (Pexels/Pixabay gratis)

```python
# visual.py
import requests

PEXELS_KEY = "your_free_key"
query = "keyword dari script"

url = f"https://api.pexels.com/videos/search?query={query}&per_page=5&orientation=portrait"
headers = {"Authorization": PEXELS_KEY}
r = requests.get(url, headers=headers)
videos = r.json()["videos"]

for v in videos:
    video_url = v["video_files"][0]["link"]
    print(video_url)  # download manual atau otomatis
```

Atau cari manual di pexels.com/videos (gratis, no attribution needed)

### Step 4 — Render dengan FFmpeg (gratis)

```bash
# Gabungkan voice + visual + caption
# 1. Potong video ke 9:16 (1080x1920)
ffmpeg -i input.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2" -c:a copy output_916.mp4

# 2. Gabungkan audio voiceover
ffmpeg -i output_916.mp4 -i voice.wav -c:v copy -c:a aac -shortest final.mp4

# 3. Burn caption (dari SRT file)
ffmpeg -i final.mp4 -vf "subtitles=captions.srt:force_style='Fontsize=24,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Outline=2'" -c:a copy captioned.mp4
```

### Step 5 — Generate Caption (Whisper gratis)

```bash
# Generate SRT dari audio
whisper voice.wav --model base --language id --output_format srt --output_dir ./captions
```

Output: `captions/voice.srt` → langsung dipakai di FFmpeg

### Step 6 — Upload (YouTube API gratis)

```python
# upload.py
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow

scopes = ["https://www.googleapis.com/auth/youtube.upload"]
flow = InstalledAppFlow.from_client_secrets_file("client_secrets.json", scopes)
credentials = flow.run_local_server(port=0)
youtube = build("youtube", "v3", credentials=credentials)

request = youtube.videos().insert(
    part="snippet,status",
    body={
        "snippet": {
            "title": "Judul Short",
            "description": "Deskripsi #shorts",
            "tags": ["shorts", "ai", "indonesia"],
            "categoryId": "22"
        },
        "status": {"privacyStatus": "public"}
    },
    media_body=MediaFileUpload("captioned.mp4", chunksize=-1, resumable=True)
)
response = request.execute()
print(f"Uploaded: https://youtube.com/shorts/{response['id']}")
```

---

## Pipeline Otomasi Penuh (n8n, Gratis)

### Setup n8n

```bash
docker run -d --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n n8nio/n8n
# Buka http://localhost:5678
```

### Workflow n8n (drag & drop)

```
1. Schedule Trigger (cron: 0 8 * * *)  → setiap hari jam 8 pagi
2. HTTP Request → Gemini API (generate script dari topik)
3. HTTP Request → ElevenLabs/Kokoro API (generate voice)
4. HTTP Request → Pexels API (cari visual)
5. Execute Command → FFmpeg (render video)
6. Execute Command → Whisper (burn caption)
7. HTTP Request → YouTube API (upload)
8. HTTP Request → Telegram (notifikasi "video uploaded")
```

Biaya: $0 (semua gratis, hanya bayar VPS ~$5/mo jika tidak self-host di laptop)

---

## Pipeline Otomasi Sederhana (Python + Cron, Gratis)

```python
# pipeline.py — jalankan dengan: python3 pipeline.py
import subprocess, requests, json, os, schedule, time

GEMINI_KEY = "your_free_key"
PEXELS_KEY = "your_free_key"
TOPIC = "fakta unik Indonesia"

def generate_script(topic):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_KEY}"
    payload = {
        "contents": [{"parts": [{"text": f"Tulis script YouTube Short 60 detik (150 kata) tentang {topic}. Format: Hook 2s, Body 50s, CTA 8s. Tambahkan [VISUAL: deskripsi] tiap paragraf. Bahasa Indonesia natural."}]}]
    }
    r = requests.post(url, json=payload)
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]

def get_visual(keyword):
    url = f"https://api.pexels.com/videos/search?query={keyword}&per_page=1&orientation=portrait"
    r = requests.get(url, headers={"Authorization": PEXELS_KEY})
    return r.json()["videos"][0]["video_files"][0]["link"]

def render_video(script, voice_file, visual_file, output):
    # 1. Download visual
    os.system(f"wget -O visual.mp4 '{visual_file}'")
    # 2. Resize to 9:16
    os.system("ffmpeg -i visual.mp4 -vf 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2' -c:a copy visual_916.mp4 -y")
    # 3. Combine with voice
    os.system(f"ffmpeg -i visual_916.mp4 -i {voice_file} -c:v copy -c:a aac -shortest {output} -y")

def generate_voice(script, output):
    # Pakai gTTS (gratis)
    from gtts import gTTS
    tts = gTTS(text=script, lang='id')
    tts.save(output)

def main():
    script = generate_script(TOPIC)
    print("Script generated")
    
    # Extract visual keyword (simplified)
    visual_url = get_visual(TOPIC)
    print(f"Visual: {visual_url}")
    
    # Generate voice
    generate_voice(script, "voice.mp3")
    print("Voice generated")
    
    # Render
    render_video(script, "voice.mp3", visual_url, "final.mp4")
    print("Video rendered: final.mp4")
    
    # Generate caption
    os.system("whisper voice.mp3 --model base --language id --output_format srt --output_dir ./captions")
    print("Caption generated")

# Jalankan setiap hari jam 8 pagi
schedule.every().day.at("08:00").do(main)
while True:
    schedule.run_pending()
    time.sleep(60)
```

---

## Workflow Harian (Manual, ~15 menit)

| Waktu | Aksi | Tool | Durasi |
|---|---|---|---|
| 08:00 | Generate script | Gemini (gratis) | 2 menit |
| 08:02 | Generate voice | CapCut TTS / Kokoro | 2 menit |
| 08:04 | Cari visual | Pexels (gratis) | 3 menit |
| 08:07 | Render + caption | FFmpeg + Whisper | 5 menit |
| 08:12 | Review & upload | YouTube Studio | 3 menit |
| **Total** | | | **~15 menit** |

7 video/minggu = ~1.75 jam/minggu

---

## Biaya Total (Gratis)

| Komponen | Biaya |
|---|---|
| Script (Gemini free) | Rp 0 |
| Voice (Kokoro/CapCut TTS) | Rp 0 |
| Visual (Pexels/Pixabay) | Rp 0 |
| Caption (Whisper) | Rp 0 |
| Render (FFmpeg) | Rp 0 |
| Upload (YouTube API) | Rp 0 |
| Automation (Python + cron) | Rp 0 |
| **TOTAL** | **Rp 0/bulan** |

---

## Keterbatasan Gratis

| Limitasi | Solusi |
|---|---|
| Gemini 15 RPM / 1500 RPD | Cukup untuk 1-7 video/hari |
| Claude $5 credit | ~500 script, lalu ganti ke Gemini |
| Pexels 200 req/jam | Cukup, batch download |
| Whisper base model | Akurasi ~85%, cukup untuk caption |
| Kokoro voice | 1-2 voice pilihan, kurang variasi |
| n8n self-hosted | Butuh laptop/VPS nyala 24/7 |

---

## Upgrade Path (Jika Mau Berbayar Nanti)

| Dari (gratis) | Ke (berbayar) | Biaya | Benefit |
|---|---|---|---|
| Gemini free | Claude Pro | $20/mo | Script lebih bagus |
| Kokoro | ElevenLabs | $5-22/mo | Voice lebih natural |
| Pexels manual | InVideo AI | $10-20/mo | Visual otomatis |
| Whisper base | Submagic | $12-20/mo | Caption animasi |
| Python manual | AutoShorts.ai | $19/mo | Full automation |

Mulai gratis → validasi niche & format → upgrade komponen yang bottleneck.

---

**Ringkasan: Dengan stack gratis ini, kamu bisa buat 1 video/hari dalam ~15 menit, 7 video/minggu, 30 video/bulan, dengan biaya Rp 0.**

Semua detail ini sudah saya tambahkan ke REFERENCES.md di folder skill. Mau saya buat juga file step-by-step checklist (Markdown) yang bisa dicetak/dibuka offline?