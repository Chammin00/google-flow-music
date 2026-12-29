# YouTube Music Creation & Channel Production Training Guide

> **Workspace:** `G:\My Drive\Antigravity\Projects\Google Flow-music`  
> **Connected Channels:** `@chaseham00` (Gaming Shorts, 3D ROM Studio, *DEAD CHANNEL 13*) & `@CartoonWhiteNoise` (Dedicated 1–8h Sleep/Study Channel)

---

## 1. Live Readiness Audit (Where Your Channel Stands Today)

Before making another track, here is the exact gap between your current vault and a **100% monetization-safe YouTube pipeline**:

| Asset Pool | Current Count | Monetization Status | Role in Your Workflow |
| :--- | :---: | :--- | :--- |
| **Vault Reference Mashups** (`rom01–03`, `sa01`, `yyh01–02`, `chill01–03`, `hit01–03`, `sonic23`) | `13` (with audio) | `synthIdVerified: false` (**NOT** Content-ID safe) | Personal listening, offline 3D ROM Studio, pacing prototypes & sonic reference blueprints |
| **Vault Original Flow Music Briefs** (`yyh-dandadan-*`) | `2` (`0` with audio) | `synthIdVerified: true` (ready to generate) | Needs `master.wav` + stems generated in Google Flow Music Studio |
| **Unscaffolded Monetization Beat Pack** (`packs/youtube-monetization-beats/pack.json`) | `6` ready briefs | `synthIdVerified: true` when generated | Core monetization-safe beats for Shorts, long-form commentary, highlights & sleep beds |
| **`youtube channels/assets/licensed/music/flow_music/`** | **`0` MP3s** | Empty (only `LICENSE.json`) | Target folder that automatically feeds `audio_manifest.json` & Highlight Studio |
| **Kevin MacLeod CC-BY 4.0 Studio Pool** (`chill`, `hype`, `tension`, `playful`) | `19` MP3s | Safe with CC-BY attribution | Fallback licensed music until `flow_music/` is stocked with your signature originals |

**Priority #1:** Stock `youtube channels\assets\licensed\music\flow_music\` with **6 original, `synthIdVerified: true` tracks** so your channel gets your signature 90s neo-soul / JP jazz fusion / Dreamcast funk / anime vibe with **zero Content ID claims**.

---

## 2. Module 1 — How to Create Original Music That Doesn't Sound Generic

### The 7-Part Music Prompt Formula
Generic prompts (*"chill gaming music"*) produce flat, forgettable AI loops. Every prompt you write in Google Flow Music Studio (or `gemini-api music -m lyria-3.5`) should explicitly lock all seven dimensions:

1. **Specific Era + Sub-Genre:** e.g., *"1999 Dreamcast late-night jazz fusion and slap-bass arcade funk"* or *"1990s Tokyo acid-jazz & neo-soul"*
2. **Exact BPM + Musical Key + Meter:** e.g., *"at 114 BPM in A major / F# minor, 4/4"*
3. **Unbroken Rhythm Spine (Drums + Bass):** e.g., *"unquantized J Dilla swing drums, tight ghost-note snare, punchy melodic slap bass"*
4. **Lead & Chord Palette:** e.g., *"warm Fender Rhodes seventh chords, clean Stratocaster sixteenth-note funk chop, mellow sax stabs"*
5. **Voiceover / Mix Headroom Rule:** e.g., *"instrumental only, zero vocals, open midrange space (1–4 kHz) for spoken voiceovers"*
6. **Arrangement & Loop Geometry:** e.g., *"seamless 32-bar evolving groove resolving cleanly back into Bar 1"*
7. **Negative Constraints:** e.g., *"zero vocals, zero harsh EDM risers, zero abrupt silence drops, zero metallic clipping"*

### The 3-Pass Producer Workflow (Stop Settling for Take 1)
- **Pass 1 — Lock the Groove Spine:** Listen ONLY to the drums + bass pocket. If the groove feels stiff, muddy, or drifts off beat, regenerate before worrying about melody.
- **Pass 2 — Section Replace / Energy Shaping:** Keep the drum/bass pocket unbroken and refine only the lead instrument or bridge energy so sections feel like **one connected band**, never song-to-song cuts.
- **Pass 3 — Extend & Export Stems:**
  - **YouTube Shorts Hooks:** `45–60s` (`100–134 BPM`, fast energy from Beat 1).
  - **Long-Form Commentary / Highlights:** `2:30–4:00` circular loop (`75–114 BPM`, calm midrange).
  - **Anime Ending Credits (*DEAD CHANNEL 13*):** `48–90s` warm nostalgic build with clean dissolve tail.
  - **Sleep / White Noise Beds:** Use **Extend** to generate `4–8 min` evolving variations (`68–75 BPM`, zero harsh transients) so 1–8h videos avoid YouTube's "Repetitious Content" policy.
  - Always download **`master.wav`** plus split **4 stems** (`stems/drums.wav`, `stems/bass.wav`, `stems/instruments.wav`, `stems/vocals.wav`).

### Two Paths in Your Local Hub
- **Path A — Monetization-Safe Originals (For Public YouTube Uploads):** Generate in Google Flow Music Studio -> drop into `vault/<slug>/` -> verify `synthIdVerified: true` -> run `Sync-FlowMusicVault.ps1`.
- **Path B — Connected Reference Blends (For Prototyping & Offline 3D ROM Studio):** Use your Python + FFmpeg `rubberband` + `flow_music_dsp.py` builders (`Build-RomStudioYoutubeSuite.py`, `Build-SonicMidnightFunkBlend.py`) to test BPM pockets, 3-band bass-swap transitions, and mood before writing a Path A original from the generated `prompt.md`.

---

## 3. Module 2 — YouTube Audio Engineering & Mixing Standards

| Delivery Target | Loudness Target | True Peak Ceiling | Sample Rate / Format | Sidechain Ducking Under Speech / SFX |
| :--- | :---: | :---: | :---: | :---: |
| **YouTube Long-Form & Shorts (`youtube_channels`)** | `-14.0 LUFS` | `<= -1.0 dBTP` | `44.1` or `48 kHz` / `320k MP3` (or `48 kHz AAC` in MP4) | `-11 dB` (Shorts/anime) to `-18 / -20 dB` (gaming commentary) |
| **DEAD CHANNEL 13 Broadcast Stems (`dead_channel_13`)** | `-16.0 LUFS` | `<= -1.0 dBTP` | `48 kHz` `pcm_s16le` WAV + aligned stems | `-11 dB` (`BUS_DIALOGUE -> BUS_MUSIC`, `20 ms` attack / `380 ms` release) |
| **3D ROM Studio BGM (`rom_studio_3d`)** | `-14.5 LUFS` | `<= -1.0 dBTP` | `48 kHz` `320k MP3` (`120 ms` circular loop) | Auto-ducked on emulator launch |
| **Sleep / Ambient / Planetarium** | `-18.0 LUFS` | `<= -1.0 dBTP` | `44.1` or `48 kHz` OGG/MP3 | Low-pass filtered soundbytes `-14 dB` below peak |

### 5 Non-Negotiable Mixing Rules (`invideo-media` + `invideo-timeline`)
1. **One Lead at a Time:** Never stack a vocal song underneath spoken commentary or anime dialogue. Strip vocals (`instruments.wav`) or use pure instrumental beats.
2. **Quiet Makes Loud:** Plan `0.20–0.25s` silence/vacuum drops right before major clutch hits, sakuga clashes, or punchlines—contrast beats constant loudness.
3. **No Cold Cuts Between Tracks:** Ease incoming tracks in low-passed (`420 Hz -> 1400 Hz -> dry`), execute a clean 2-bar `<210 Hz` bass swap on a downbeat, and roll outgoing tracks down warmly.
4. **Seamless Loop Verification:** Always test the `end -> 0:00` wrap using **Test Loop Seam (-4s)** in the local Audition Dashboard (`Start-FlowMusicDashboard.ps1`).
5. **Preserve Stem Balance:** Measure loudness on `master.wav` once and apply the exact same gain offset to all 4 stems (`Sync-FlowMusicVault.ps1` does this automatically).

---

## 4. Module 3 — What Your YouTube Channel Actually Needs to Grow & Monetize

### 1. Keep Active vs. Passive Channels Strictly Separate
- **Active Channel (`@chaseham00` — Gaming Shorts, 3D ROM Studio, *DEAD CHANNEL 13*):** Active clickers expecting fast hooks, crisp soundbytes, and episodic payoffs.
- **Passive Channel (`@CartoonWhiteNoise` — 1–8h Sleep/Study):** Overnight autoplay viewers. Never mix passive sleep uploads into an active gaming/anime channel or CTR collapses.

### 2. Packaging & Retention Essentials (`youtube-master-strategist`)
- **Titles (`< 60` chars):** Mobile-safe, curiosity/loss-aversion/contrarian angle—never truncated.
- **Thumbnails (`2–4` words max, Zero Title Echo):** The thumbnail text must *complement* the title, never repeat it (e.g., Title: `He Broke Time at 13.001 Seconds (Anime Pilot)` -> Thumbnail: `TIME BROKE.`).
- **0–30s Hook (Long-Form) / Frame-1 Hook (Shorts):** Zero *"Hey guys, welcome back!"* greetings. Validate the thumbnail visually + sonically inside the first `1–4` seconds.
- **9:16 Shorts Rules:** Zero harsh black letterbox bars (use blurred ambient vertical fill), top/middle safe-zone typography clear of YouTube's bottom title & right-side button cluster.
- **The 2-Upload Funnel (`Short -> Long-Form`):** Link every `9:16` Short directly to its full `16:9` upload via YouTube Studio's **Related Video** pill + pinned comment. Never send viewers off-platform to GitHub or external social sites.
- **Verbal/Visual Outro Bridge:** Never say *"Thanks for watching!"* (triggers instant click-off). Bridge straight into the next episode/video inside the final `12–15` seconds over your ending credits beat.

### 3. Monetization Policy Guardrails
- **Swap Copyrighted OSTs Before Monetizing:** Replace `synthIdVerified: false` reference tracks (`yyh01`, `rom01`, `sa01`) with your Flow Music Originals before turning on YouTube Partner Program monetization.
- **Keep `LICENSE.json` + Attribution Clean:** `Build-AudioManifest.ps1` automatically writes attribution strings for Kevin MacLeod CC-BY 4.0 and Flow Music Originals.
- **Avoid "Repetitious Content" Flags on Long Loops:** Always pair ambient/sleep loops with moving visual elements (CRT grain, animated waveform, shifting ambient light) and multi-minute evolving music stems.

---

## 5. Module 4 — Your 4-Command Production Loop (Hands-On)

Run these commands in PowerShell whenever creating and shipping original music for your YouTube channel:

```powershell
# 1. Scaffold all 6 monetization-safe YouTube beat briefs into vault/
Set-Location "g:\My Drive\Antigravity\Projects\Google Flow-music"
.\scripts\Initialize-SoundtrackPack.ps1 -PackName youtube-monetization-beats

# 2. Generate master.wav (+ optional stems/) in Google Flow Music Studio using each vault/<slug>/prompt.md
#    Drop files into vault/<slug>/master.wav and verify "synthIdVerified": true in vault/<slug>/track.json

# 3. Normalize (-14 LUFS), export 320k MP3s to youtube channels + youtube_remaster, & rebuild audio_manifest.json
Set-Location "g:\My Drive\Antigravity\Projects\Google Flow-music"
.\scripts\Sync-FlowMusicVault.ps1

# 4. Audition LUFS, -11 dB voiceover ducking, and -4s circular loop seams in your local console
Set-Location "g:\My Drive\Antigravity\Projects\Google Flow-music"
.\scripts\Start-FlowMusicDashboard.ps1
```

### Optional: CLI Music Generation (`gemini-api` / `lyria-3.5`)
`gemini-api` is not currently installed on this PC. If you want to generate original `lyria-3.5` tracks directly from the terminal later, install `gemini-api`, authenticate (`gemini-api configure --api-key "<KEY>"`), and run:
```powershell
gemini-api music -f ".\vault\yt-neosoul-rhodes-swing\prompt.md" -m lyria-3.5 --out ".\vault\yt-neosoul-rhodes-swing\master.wav"
```
*(After saving `master.wav`, run `.\scripts\Sync-FlowMusicVault.ps1` to master and push straight to your YouTube channel assets.)*
