#!/usr/bin/env python3
"""
Build-SonicMidnightFunkBlend.py

Creates `sa01-midnight-funk-jazz-fusion` — a 104-bar (218.95s) 114.00 BPM
continuously connected 3-band DJ blend fusing 5 Sonic Adventure 1 & 2 funk,
coastal lounge, and fusion OST gems (0 semitones natural pitch) with a
120ms circular-loop wrap for infinite playback:

  Bars   0 -  20 (  0.00s -  42.11s): SA1 Speed Highway — At Dawn
  Bars  16 -  24 ( 33.68s -  50.53s): Bridge #1 (At Dawn -> Blue Star)
  Bars  20 -  40 ( 42.11s -  84.21s): SA1 Casinopolis — Blue Star
  Bars  36 -  44 ( 75.79s -  92.63s): Bridge #2 (Blue Star -> Dry Lagoon)
  Bars  40 -  64 ( 84.21s - 134.74s): SA2 Dry Lagoon — Bright Sound
  Bars  60 -  68 (126.32s - 143.16s): Bridge #3 (Dry Lagoon -> Funky Groove)
  Bars  64 -  84 (134.74s - 176.84s): SA1 Options — Funky Groove Makes U Hot!
  Bars  80 -  88 (168.42s - 185.26s): Bridge #4 (Funky Groove -> Metal Harbor)
  Bars  84 - 100 (176.84s - 210.53s): SA2 Metal Harbor — That's the Way I Like It
  Bars  96 - 104 (202.11s - 218.95s): Return Bridge #5 (Metal Harbor -> At Dawn Bar-0 Reprise)
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Tuple
import wave

import numpy as np

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
import flow_music_dsp as dsp

SAMPLE_RATE = 48000
CHANNELS = 2
TARGET_BPM = 114.0
TARGET_LUFS = -14.5
BODY_TARGET_RMS = 0.19
BAR_SEC = (60.0 * 4.0) / TARGET_BPM  # 2.105263158s
LOOP_WRAP_SEC = 0.120
TOTAL_BARS = 104

HUB_ROOT = Path(__file__).resolve().parent.parent
SA1_DIR = HUB_ROOT / "inbox" / "sonic-adventure-1-2" / "sa1"
SA2_DIR = HUB_ROOT / "inbox" / "sonic-adventure-1-2" / "sa2"
CACHE_DIR = HUB_ROOT / "exports" / "stems_cache" / "sa01_midnight_funk"
VAULT_DIR = HUB_ROOT / "vault" / "sa01-midnight-funk-jazz-fusion"
HITS_DIR = HUB_ROOT / "exports" / "hits"

SLUG = "sa01-midnight-funk-jazz-fusion"
TITLE = "Sonic Adventure Midnight Funk & Jazz Fusion (SA1 x SA2 114 BPM Connected Mix)"

TRACK_SPECS: List[Dict[str, Any]] = [
    {
        "key": "at_dawn",
        "label": "SA1 Speed Highway — At Dawn",
        "path": SA1_DIR / "sa1_speed_highway_at_dawn.mp3",
        "raw_bpm": 120.05,
        "min_start_sec": 0.0,
        "extra_af": "",
    },
    {
        "key": "blue_star",
        "label": "SA1 Casinopolis — Blue Star",
        "path": SA1_DIR / "sa1_casinopolis_blue_star.mp3",
        "raw_bpm": 121.18,
        "min_start_sec": 0.0,
        "extra_af": "",
    },
    {
        "key": "dry_lagoon",
        "label": "SA2 Dry Lagoon — Bright Sound",
        "path": SA2_DIR / "sa2_dry_lagoon_bright_sound.mp3",
        "raw_bpm": 113.01,
        "min_start_sec": 0.0,
        "extra_af": "",
    },
    {
        "key": "funky_groove",
        "label": "SA1 Options — Funky Groove Makes U Hot!",
        "path": SA1_DIR / "sa1_options_funky_groove_makes_u_hot.mp3",
        "raw_bpm": 111.97,
        "min_start_sec": 0.0,
        "extra_af": "",
    },
    {
        "key": "metal_harbor",
        "label": "SA2 Metal Harbor — That's the Way I Like It",
        "path": SA2_DIR / "sa2_metal_harbor_thats_the_way.mp3",
        "raw_bpm": 104.99,
        "min_start_sec": 4.5,
        "extra_af": ",highshelf=f=5500:g=-1.8",
    },
]


def read_wav_f32(wav_path: Path) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        if wf.getframerate() != SAMPLE_RATE:
            raise ValueError(f"Expected {SAMPLE_RATE} Hz WAV, got {wf.getframerate()} in {wav_path}")
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        arr = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Unsupported WAV width {sw}")
    arr = arr.reshape(-1, ch)
    if ch == 1:
        arr = np.column_stack([arr, arr])
    return arr[:, :CHANNELS].copy()


def write_wav_pcm(audio: np.ndarray, wav_path: Path, sampwidth: int = 2) -> None:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(audio[:, :CHANNELS], -0.999999, 0.999999)
    if sampwidth == 2:
        pcm = (clipped * 32767.0).astype("<i2")
    elif sampwidth == 4:
        pcm = (clipped * 2147483647.0).astype("<i4")
    else:
        raise ValueError(f"Unsupported sampwidth={sampwidth}")
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(sampwidth)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def render_stretched_cache(spec: Dict[str, Any], force: bool = False) -> Path:
    src: Path = spec["path"]
    if not src.is_file():
        raise FileNotFoundError(f"Missing crate file: {src}")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out_wav = CACHE_DIR / f"{spec['key']}_114.wav"
    if not force and out_wav.is_file() and out_wav.stat().st_size > 100000:
        return out_wav

    tempo = TARGET_BPM / float(spec["raw_bpm"])
    af = f"rubberband=tempo={tempo:.6f}:pitch=1.0:transients=crisp:phase=laminar,highpass=f=28{spec['extra_af']}"
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(src),
            "-af",
            af,
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            str(CHANNELS),
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
    )
    return out_wav


def normalize_body(audio: np.ndarray, target_rms: float = BODY_TARGET_RMS) -> Tuple[np.ndarray, float]:
    n_secs = max(1, len(audio) // SAMPLE_RATE)
    sec_rms = np.array([
        float(np.sqrt(np.mean(audio[s * SAMPLE_RATE : (s + 1) * SAMPLE_RATE] ** 2) + 1e-12))
        for s in range(n_secs)
    ])
    peak = float(np.max(sec_rms)) if len(sec_rms) else 0.05
    active = sec_rms[sec_rms >= 0.30 * peak]
    cur = float(np.median(active)) if len(active) else peak
    scale = min(4.0, target_rms / max(0.01, cur))
    return (audio * scale).astype(np.float32), round(scale, 4)


def choose_loop_bars(anchor_sec: float, dur_sec: float) -> int:
    avail = dur_sec - anchor_sec - 0.15
    for cand in (32, 24, 16, 12, 8):
        if cand * BAR_SEC <= avail:
            return cand
    return max(4, int(avail // BAR_SEC))


def extract_bar_loop(
    audio: np.ndarray,
    start_sec: float,
    loop_start_sec: float,
    loop_end_sec: float,
    needed_samples: int,
) -> np.ndarray:
    out = np.zeros((needed_samples, CHANNELS), dtype=np.float32)
    s0 = max(0, int(round(start_sec * SAMPLE_RATE)))
    l0 = max(0, int(round(loop_start_sec * SAMPLE_RATE)))
    l1 = min(len(audio), int(round(loop_end_sec * SAMPLE_RATE)))
    period = max(SAMPLE_RATE // 2, l1 - l0)
    xf = min(int(0.035 * SAMPLE_RATE), period // 8)

    head_end = min(len(audio), l1)
    head_len = max(0, min(needed_samples, head_end - s0))
    if head_len > 0:
        out[:head_len] = audio[s0 : s0 + head_len]

    pos = head_len
    prev_tail = l1
    while pos < needed_samples:
        take = min(period, needed_samples - pos)
        out[pos : pos + take] = audio[l0 : l0 + take]
        if xf > 0 and prev_tail + xf <= len(audio) and take >= xf:
            tail_over = audio[prev_tail : prev_tail + xf]
            out[pos : pos + xf] = tail_over * dsp.eq_out(xf) + out[pos : pos + xf] * dsp.eq_in(xf)
        pos += take
        prev_tail = l0 + take
    return out


def ramp_cosine(n: int, v0: float, v1: float) -> np.ndarray:
    if n <= 0:
        return np.zeros((0, 1), dtype=np.float32)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)[:, None]
    s = 0.5 * (1.0 - np.cos(math.pi * u))
    return v0 + (v1 - v0) * s


def weave_dj_bridge(ext_a: np.ndarray, ext_b: np.ndarray, pad: int, n_br: int) -> np.ndarray:
    """
    8-bar connected 3-band zero-phase DJ bridge with padding context on both sides:
      - Bars 0-4: A holds 100% sub-bass + full->88% highs; B eases highs in 420->1400 Hz (0->0.60)
      - Bars 3-5: 2-bar equal-power bass swap (<210 Hz) centered cleanly on Bar 4
      - Bars 4-8: B opens 1400 Hz -> full dry (0.60->1.00); A rolls down dry->1200->420 Hz & fades to 0
    """
    a_low = dsp.zero_phase_filter(ext_a, pad, pad + n_br, cutoff_hz=210.0, mode="lowpass", sr=SAMPLE_RATE)
    a_core = ext_a[pad : pad + n_br]
    a_high_ext = ext_a - dsp.zero_phase_filter(ext_a, 0, len(ext_a), cutoff_hz=210.0, mode="lowpass", sr=SAMPLE_RATE)
    a_high = a_core - a_low
    a_lp1200 = dsp.zero_phase_filter(a_high_ext, pad, pad + n_br, cutoff_hz=1200.0, mode="lowpass", sr=SAMPLE_RATE)
    a_lp420 = dsp.zero_phase_filter(a_high_ext, pad, pad + n_br, cutoff_hz=420.0, mode="lowpass", sr=SAMPLE_RATE)

    b_low = dsp.zero_phase_filter(ext_b, pad, pad + n_br, cutoff_hz=210.0, mode="lowpass", sr=SAMPLE_RATE)
    b_core = ext_b[pad : pad + n_br]
    b_high_ext = ext_b - dsp.zero_phase_filter(ext_b, 0, len(ext_b), cutoff_hz=210.0, mode="lowpass", sr=SAMPLE_RATE)
    b_high = b_core - b_low
    b_lp420 = dsp.zero_phase_filter(b_high_ext, pad, pad + n_br, cutoff_hz=420.0, mode="lowpass", sr=SAMPLE_RATE)
    b_lp1400 = dsp.zero_phase_filter(b_high_ext, pad, pad + n_br, cutoff_hz=1400.0, mode="lowpass", sr=SAMPLE_RATE)

    bars_axis = np.linspace(0.0, 8.0, n_br, endpoint=False, dtype=np.float32)[:, None]

    # Bass swap centered at Bar 4 [3.0 .. 5.0]
    bass_u = np.clip((bars_axis - 3.0) / 2.0, 0.0, 1.0)
    a_bass_g = np.cos(bass_u * (math.pi * 0.5))
    b_bass_g = np.sin(bass_u * (math.pi * 0.5))
    low_mix = a_low * a_bass_g + b_low * b_bass_g

    # Outgoing highs: Bars 0..4 hold 1.0->0.88 dry, Bars 4..6 dry->1200Hz, Bars 6..8 1200Hz->420Hz & fade 0.88->0
    a_hi_g = dsp.eval_bar_curve(n_br, [(0.0, 1.0), (4.0, 0.88), (6.5, 0.42), (8.0, 0.0)], 8.0)
    a_t1 = np.clip((bars_axis - 4.0) / 2.0, 0.0, 1.0)
    a_t2 = np.clip((bars_axis - 6.0) / 2.0, 0.0, 1.0)
    a_tone = np.where(bars_axis <= 4.0, a_high, np.where(bars_axis <= 6.0, a_high * (1.0 - a_t1) + a_lp1200 * a_t1, a_lp1200 * (1.0 - a_t2) + a_lp420 * a_t2))

    # Incoming highs: Bars 0..4 420Hz->1400Hz (0->0.60), Bars 4..8 1400Hz->dry (0.60->1.0)
    b_hi_g = dsp.eval_bar_curve(n_br, [(0.0, 0.0), (1.5, 0.28), (4.0, 0.60), (6.5, 0.88), (8.0, 1.0)], 8.0)
    b_t1 = np.clip(bars_axis / 4.0, 0.0, 1.0)
    b_t2 = np.clip((bars_axis - 4.0) / 4.0, 0.0, 1.0)
    b_tone = np.where(bars_axis <= 4.0, b_lp420 * (1.0 - b_t1) + b_lp1400 * b_t1, b_lp1400 * (1.0 - b_t2) + b_high * b_t2)

    return (low_mix + a_tone * a_hi_g + b_tone * b_hi_g).astype(np.float32)


def measure_wav_loudness(wav_path: Path, target_lufs: float = TARGET_LUFS) -> Tuple[float, float, float]:
    res = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(wav_path),
            "-af",
            f"loudnorm=I={target_lufs}:TP=-1.0:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    matches = re.findall(r'\{\s*"input_i"[\s\S]*?\}', res.stderr)
    if not matches:
        raise RuntimeError(f"loudnorm JSON missing for {wav_path}")
    ln = json.loads(matches[-1])
    inp_i = float(ln["input_i"])
    inp_tp = float(ln["input_tp"])
    return round(inp_i, 2), round(inp_tp, 2), round(target_lufs - inp_i, 3)


def apply_loop_safe_ffmpeg_filter(audio: np.ndarray, af_filter: str, tmpdir: Path, tag: str) -> np.ndarray:
    p = min(SAMPLE_RATE // 2, len(audio) // 2)
    rolled = np.concatenate([audio[-p:], audio, audio[:p]], axis=0)
    in_wav = tmpdir / f"{tag}_in.wav"
    out_wav = tmpdir / f"{tag}_out.wav"
    write_wav_pcm(rolled, in_wav, sampwidth=4)
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(in_wav),
            "-af",
            af_filter,
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            str(CHANNELS),
            "-c:a",
            "pcm_s32le",
            str(out_wav),
        ],
        check=True,
    )
    processed = read_wav_f32(out_wav)
    n_ref = min(len(rolled), len(processed))
    lag, _, _ = dsp.compute_stem_phase_lag(rolled[:n_ref], processed[:n_ref], sample_rate=SAMPLE_RATE, max_lag=600)
    shifted = np.zeros_like(rolled)
    src_s = max(0, lag)
    dst_s = max(0, -lag)
    cp = min(len(processed) - src_s, len(rolled) - dst_s)
    if cp > 0:
        shifted[dst_s : dst_s + cp] = processed[src_s : src_s + cp]
    return shifted[p : p + len(audio)].copy()


def build_blend(force: bool = False) -> Dict[str, Any]:
    def bar_idx(b: int) -> int:
        return int(round(float(b) * BAR_SEC * SAMPLE_RATE))

    total_samples = bar_idx(TOTAL_BARS)
    wrap_samples = int(round(LOOP_WRAP_SEC * SAMPLE_RATE))
    ext_len = total_samples + wrap_samples
    pad = SAMPLE_RATE // 2  # 0.5s filter guard context

    # 1. Stretch/cache all 5 sources to 114.00 BPM & normalize active body RMS
    prep: Dict[str, Dict[str, Any]] = {}
    for spec in TRACK_SPECS:
        wav_path = render_stretched_cache(spec, force=force)
        raw = read_wav_f32(wav_path)
        norm_audio, scale = normalize_body(raw, BODY_TARGET_RMS)
        dur_sec = len(norm_audio) / float(SAMPLE_RATE)
        # Use <200 Hz low-passed signal for tight kick/bass groove downbeat detection
        low_band = dsp.zero_phase_filter(norm_audio, 0, len(norm_audio), cutoff_hz=200.0, mode="lowpass", sr=SAMPLE_RATE)
        detected = dsp.detect_spine_downbeat(
            low_band,
            low_band,
            bar_sec=BAR_SEC,
            sample_rate=SAMPLE_RATE,
            min_start_sec=float(spec["min_start_sec"]),
        )
        # Snap cleanly to lowest-energy zero-crossing ~8-28ms before Beat-1 peak for click-free Bar-0 wrap
        if spec["key"] == "at_dawn":
            z0 = max(int(round(spec["min_start_sec"] * SAMPLE_RATE)) + 1, int(round((detected - 0.028) * SAMPLE_RATE)))
            z1 = max(z0 + 1, int(round((detected - 0.006) * SAMPLE_RATE)))
            seg = norm_audio[z0:z1]
            diff = np.abs(norm_audio[z0:z1] - norm_audio[z0 - 1 : z1 - 1])
            cost = np.sum(np.abs(seg), axis=1) + 2.0 * np.sum(diff, axis=1)
            raw_anchor = round((z0 + int(np.argmin(cost))) / float(SAMPLE_RATE), 5)
        else:
            raw_anchor = max(float(spec["min_start_sec"]), round(detected - 0.015, 4))
        loop_bars = choose_loop_bars(raw_anchor, dur_sec)
        prep[spec["key"]] = {
            "spec": spec,
            "audio": norm_audio,
            "low_band": low_band,
            "scale": scale,
            "dur_sec": round(dur_sec, 3),
            "raw_anchor": raw_anchor,
            "loop_bars": loop_bars,
        }

    # 2. Extract phase-locked timelines per section (exact sample boundaries via bar_idx)
    sections = [
        ("at_dawn", 0, 24),
        ("blue_star", 16, 44),
        ("dry_lagoon", 36, 68),
        ("funky_groove", 60, 88),
        ("metal_harbor", 80, 104),
    ]

    sec_bufs: Dict[str, Tuple[np.ndarray, int, int]] = {}
    phase_reports: List[Dict[str, Any]] = []

    for idx, (key, b_start, b_end) in enumerate(sections):
        info = prep[key]
        raw_audio = info["audio"]
        raw_anchor = info["raw_anchor"]
        loop_bars = info["loop_bars"]

        if idx == 0:
            locked_anchor = raw_anchor
            lag_ms = 0.0
            corr = 1.0
        else:
            prev_key, prev_b0, _ = sections[idx - 1]
            prev_buf, prev_offset, _ = sec_bufs[prev_key]
            prev_br_start_idx = (bar_idx(b_start) - bar_idx(prev_b0)) + prev_offset
            n_prev_br = bar_idx(b_start + 8) - bar_idx(b_start)
            prev_br_low = dsp.zero_phase_filter(
                prev_buf, prev_br_start_idx, prev_br_start_idx + n_prev_br, cutoff_hz=200.0, mode="lowpass", sr=SAMPLE_RATE
            )
            lag_sec, corr = dsp.find_best_drum_phase_offset(
                prev_br_low,
                0.0,
                info["low_band"],
                raw_anchor,
                window_bars=3.0,
                bar_sec=BAR_SEC,
                max_shift_sec=0.080,
                sample_rate=SAMPLE_RATE,
            )
            locked_anchor = max(0.0, round(raw_anchor + lag_sec, 4))
            lag_ms = round(lag_sec * 1000.0, 2)

        need_samples = (bar_idx(b_end) - bar_idx(b_start)) + pad
        a_idx = int(round(locked_anchor * SAMPLE_RATE))
        pre_avail = min(pad, a_idx)
        pre_slice = np.zeros((pad, CHANNELS), dtype=np.float32)
        if pre_avail > 0:
            pre_slice[pad - pre_avail :] = raw_audio[a_idx - pre_avail : a_idx]
        if pre_avail < pad:
            l_end_i = int(round((locked_anchor + loop_bars * BAR_SEC) * SAMPLE_RATE))
            miss = pad - pre_avail
            if l_end_i - miss >= 0:
                pre_slice[:miss] = raw_audio[l_end_i - miss : l_end_i]

        body_and_post = extract_bar_loop(
            raw_audio,
            start_sec=locked_anchor,
            loop_start_sec=locked_anchor,
            loop_end_sec=locked_anchor + loop_bars * BAR_SEC,
            needed_samples=need_samples,
        )
        full_padded = np.concatenate([pre_slice, body_and_post], axis=0)
        sec_bufs[key] = (full_padded, pad, b_start)
        phase_reports.append({
            "key": key,
            "section_bars": f"{b_start}..{b_end}",
            "locked_anchor_sec": locked_anchor,
            "loop_bars": loop_bars,
            "phase_lock_ms": lag_ms,
            "drum_corr": corr,
        })

    # Return Bridge #5 buffer: at_dawn aligned strictly back to Bar-0 (`anchor_0`) so 104 -> 0 has 0ms drift
    dawn_info = prep["at_dawn"]
    dawn_a0 = dawn_info["raw_anchor"]
    dawn_loop_bars = dawn_info["loop_bars"]
    ret_br_len = total_samples - bar_idx(96)
    ret_start_sec = dawn_a0 + max(0, dawn_loop_bars - 8) * BAR_SEC
    ret_pre_idx = int(round(ret_start_sec * SAMPLE_RATE))
    ret_pre = dawn_info["audio"][max(0, ret_pre_idx - pad) : ret_pre_idx]
    if len(ret_pre) < pad:
        ret_pre = np.pad(ret_pre, ((pad - len(ret_pre), 0), (0, 0)))
    ret_body = extract_bar_loop(
        dawn_info["audio"],
        start_sec=ret_start_sec,
        loop_start_sec=dawn_a0,
        loop_end_sec=dawn_a0 + dawn_loop_bars * BAR_SEC,
        needed_samples=ret_br_len + wrap_samples + pad,
    )
    ret_padded = np.concatenate([ret_pre, ret_body], axis=0)

    # Diagnostic check: Return phase alignment against Metal Harbor at Bar 96
    mh_buf, mh_pad, mh_b0 = sec_bufs["metal_harbor"]
    mh_96_idx = (bar_idx(96) - bar_idx(mh_b0)) + mh_pad
    mh_low_96 = dsp.zero_phase_filter(mh_buf, mh_96_idx, mh_96_idx + ret_br_len, cutoff_hz=200.0, mode="lowpass", sr=SAMPLE_RATE)
    ret_lag_s, ret_corr = dsp.find_best_drum_phase_offset(
        mh_low_96,
        0.0,
        dawn_info["low_band"],
        dawn_a0,
        window_bars=3.0,
        bar_sec=BAR_SEC,
        max_shift_sec=0.080,
        sample_rate=SAMPLE_RATE,
    )

    # 3. Assemble final 104-bar + wrap_samples timeline cleanly
    mix_ext = np.zeros((ext_len, CHANNELS), dtype=np.float32)

    def get_clean(buf_tuple: Tuple[np.ndarray, int, int], bar0: int, bar1: int) -> np.ndarray:
        buf, offset, s_b0 = buf_tuple
        i0 = (bar_idx(bar0) - bar_idx(s_b0)) + offset
        i1 = (bar_idx(bar1) - bar_idx(s_b0)) + offset
        return buf[i0:i1]

    def get_bridge_padded(buf_tuple: Tuple[np.ndarray, int, int], bar0: int, n_samples: int) -> np.ndarray:
        buf, offset, s_b0 = buf_tuple
        i0 = (bar_idx(bar0) - bar_idx(s_b0)) + offset
        return buf[i0 - pad : i0 + n_samples + pad]

    def put_tl(bar0: int, arr: np.ndarray) -> None:
        p0 = bar_idx(bar0)
        p1 = min(ext_len, p0 + len(arr))
        mix_ext[p0:p1] = arr[: p1 - p0]

    # Solo bodies
    put_tl(0, get_clean(sec_bufs["at_dawn"], 0, 16))
    put_tl(24, get_clean(sec_bufs["blue_star"], 24, 36))
    put_tl(44, get_clean(sec_bufs["dry_lagoon"], 44, 60))
    put_tl(68, get_clean(sec_bufs["funky_groove"], 68, 80))
    put_tl(88, get_clean(sec_bufs["metal_harbor"], 88, 96))

    # Bridges 1..4 (each 8 bars exact sample count)
    bridge_pairs = [
        (16, "at_dawn", "blue_star"),
        (36, "blue_star", "dry_lagoon"),
        (60, "dry_lagoon", "funky_groove"),
        (80, "funky_groove", "metal_harbor"),
    ]
    for b0, key_a, key_b in bridge_pairs:
        n_br_i = bar_idx(b0 + 8) - bar_idx(b0)
        ext_a = get_bridge_padded(sec_bufs[key_a], b0, n_br_i)
        ext_b = get_bridge_padded(sec_bufs[key_b], b0, n_br_i)
        put_tl(b0, weave_dj_bridge(ext_a, ext_b, pad=pad, n_br=n_br_i))

    # Return Bridge #5 (Bars 96..104 + wrap_samples continuous back into Bar 0 of at_dawn)
    ext_mh_ret = mh_buf[mh_96_idx - pad : mh_96_idx + ret_br_len + pad]
    ext_dawn_ret = ret_padded[0 : pad + ret_br_len + pad]
    put_tl(96, weave_dj_bridge(ext_mh_ret, ext_dawn_ret, pad=pad, n_br=ret_br_len))
    # Fill trailing 120ms wrap overshoot seamlessly from ret_body directly after Bar 104
    mix_ext[total_samples : ext_len] = ret_body[ret_br_len : ret_br_len + wrap_samples]

    # 4. Circular wrap + loop-safe FFmpeg glue + -14.5 LUFS mastering
    wrapped = dsp.apply_circular_loop_wrap(mix_ext, total_samples, wrap_samples)

    VAULT_DIR.mkdir(parents=True, exist_ok=True)
    (VAULT_DIR / "stems").mkdir(parents=True, exist_ok=True)
    HITS_DIR.mkdir(parents=True, exist_ok=True)

    master_wav = VAULT_DIR / "master.wav"
    inst_wav = VAULT_DIR / "stems" / "instruments.wav"
    out_mp3 = HITS_DIR / f"{SLUG}.mp3"

    with tempfile.TemporaryDirectory() as tmpdir_s:
        tmpdir = Path(tmpdir_s)
        glued = apply_loop_safe_ffmpeg_filter(
            wrapped,
            "acompressor=threshold=-16dB:ratio=1.6:attack=25:release=180:makeup=1.1",
            tmpdir,
            "glue",
        )
        pk = float(np.max(np.abs(glued)) + 1e-9)
        if pk > 0.90:
            glued *= 0.90 / pk

        glued_tmp = tmpdir / "glued_measure.wav"
        write_wav_pcm(glued, glued_tmp, sampwidth=4)
        raw_i, raw_tp, gain_db = measure_wav_loudness(glued_tmp, TARGET_LUFS)

        mastered = apply_loop_safe_ffmpeg_filter(
            glued,
            f"volume={gain_db:.3f}dB,alimiter=limit=0.83:level=false",
            tmpdir,
            "limit",
        )

        # Seam & continuity diagnostics
        seam_jump = round(float(np.max(np.abs(mastered[-1] - mastered[0]))), 4)
        sec_rms = [
            float(np.sqrt(np.mean(mastered[s * SAMPLE_RATE : (s + 1) * SAMPLE_RATE] ** 2)))
            for s in range(1, max(2, (len(mastered) // SAMPLE_RATE) - 1))
        ]
        min_body_1s_rms = round(min(sec_rms), 4) if sec_rms else 0.0
        assert seam_jump < 0.03, f"Circular loop seam discontinuity too high: {seam_jump}"
        assert min_body_1s_rms > 0.05, f"Minimum 1s body RMS dipped too low: {min_body_1s_rms}"

        final_s32 = tmpdir / "final_s32.wav"
        write_wav_pcm(mastered, final_s32, sampwidth=4)

        for dst_w in (master_wav, inst_wav):
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-i", str(final_s32), "-ar", str(SAMPLE_RATE), "-ac", str(CHANNELS),
                    "-c:a", "pcm_s16le", str(dst_w),
                ],
                check=True,
            )

        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(final_s32), "-ar", str(SAMPLE_RATE), "-ac", str(CHANNELS),
                "-c:a", "libmp3lame", "-b:a", "320k", str(out_mp3),
            ],
            check=True,
        )

    final_i, final_tp, _ = measure_wav_loudness(out_mp3, TARGET_LUFS)
    dur_final = round(total_samples / float(SAMPLE_RATE), 3)

    track_obj = {
        "slug": SLUG,
        "title": TITLE,
        "artist": "Chase (@chaseham00) / Google Flow Music",
        "bpm": TARGET_BPM,
        "key": "A major / F# minor / D major",
        "timeSignature": "4/4",
        "moods": ["funk", "jazz-fusion", "midnight", "groove", "sonic-adventure", "loopable"],
        "genre": "90s Dreamcast Jazz-Fusion, Slap Bass & Midnight Arcade Funk Mix",
        "instrumental": True,
        "loopable": True,
        "licenseTier": "Personal Mashup Reference (Generate Original in Flow Music for Commercial Use)",
        "synthIdVerified": False,
        "flowSessionUrl": "",
        "targets": ["rom_studio_3d", "youtube_remaster"],
        "masterFile": "master.wav",
        "stems": {"instruments": "stems/instruments.wav"},
        "cueNotes": (
            f"Continuous {TARGET_BPM:.2f} BPM (0 st) 104-bar circular blend ({dur_final:.2f}s): "
            "0:00-0:42 SA1 At Dawn -> 0:33-0:50 Bridge #1 -> 0:42-1:24 SA1 Blue Star -> "
            "1:15-1:32 Bridge #2 -> 1:24-2:14 SA2 Dry Lagoon -> 2:06-2:23 Bridge #3 -> "
            "2:14-2:56 SA1 Funky Groove -> 2:48-3:05 Bridge #4 -> 2:56-3:30 SA2 Metal Harbor -> "
            "3:22-3:38 Return Bridge #5 into Bar 0 At Dawn."
        ),
        "createdAt": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    (VAULT_DIR / "track.json").write_bytes((json.dumps(track_obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))

    prompt_md = f"""# Google Flow Music Brief — {TITLE}

- **Slug:** `{SLUG}`
- **BPM / Key / Meter:** 114 BPM | A major / F# minor / D major | 4/4
- **Genre:** 90s Dreamcast Jazz-Fusion, Slap Bass & Midnight Arcade Funk
- **Loopable:** true | **Instrumental:** true

## 1. Initial Flow Music Studio Prompt (Commercial-Safe Original Recreation)
> Instrumental 1999 Dreamcast late-night jazz-fusion and slap-bass arcade funk at 114 BPM in A major / F# minor. Punchy live acoustic drum pocket with crisp ghost-note snare and tight syncopated slap bass underneath warm Fender Rhodes chords, bright brass stabs, saxophone lead phrases, and silky electric guitar licks. Seamless 104-bar groove evolving through glowing neon city highway, midnight velvet lounge, coastal dusk synth-keys, and upbeat funky bass solo breakdown before wrapping seamlessly back into Bar 1. Zero vocals, analog tape warmth, clean low-end punch.

## 2. Export Status
- Reference connected mix exported to `master.wav`, `stems/instruments.wav`, and `exports/hits/{SLUG}.mp3`.
- Generate an original SynthID-verified render using Section 1 above before monetized commercial YouTube release.
"""
    (VAULT_DIR / "prompt.md").write_bytes(prompt_md.encode("utf-8"))

    return {
        "status": "ok",
        "slug": SLUG,
        "bpm": TARGET_BPM,
        "total_bars": TOTAL_BARS,
        "duration_sec": dur_final,
        "measured_lufs": final_i,
        "true_peak_db": final_tp,
        "seam_jump": seam_jump,
        "min_body_1s_rms": min_body_1s_rms,
        "return_bridge_phase_ms": round(ret_lag_s * 1000.0, 2),
        "return_bridge_corr": ret_corr,
        "phase_reports": phase_reports,
        "outputs": {
            "mp3": str(out_mp3),
            "master_wav": str(master_wav),
            "instruments_wav": str(inst_wav),
            "track_json": str(VAULT_DIR / "track.json"),
            "prompt_md": str(VAULT_DIR / "prompt.md"),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Sonic Adventure 1 & 2 Midnight Funk & Jazz Fusion Mix")
    parser.add_argument("--force", action="store_true", help="Re-stretch cached WAVs")
    args = parser.parse_args()
    res = build_blend(force=args.force)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
