#!/usr/bin/env python3
"""
Grab-SonicAdventureCrate.py

Stages all local Sonic Adventure 1 & 2 soundtracks into inbox/sonic-adventure-1-2/,
optionally fetches missing classic jazz/lounge/funk/DnB/hip-hop SA1 & SA2 OST tracks
via yt-dlp with strict OST-only filtering & bot-gate compliance, and computes
BPM, musical key (Krumhansl-Schmuckler), LUFS loudness, and vibe buckets using
pure NumPy + FFmpeg/FFprobe.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

HUB_ROOT = Path(__file__).resolve().parent.parent
CRATE_DIR = HUB_ROOT / "inbox" / "sonic-adventure-1-2"
SA1_DIR = CRATE_DIR / "sa1"
SA2_DIR = CRATE_DIR / "sa2"
MANIFEST_PATH = CRATE_DIR / "crate_manifest.json"
GUIDE_PATH = CRATE_DIR / "MIX_PREP_GUIDE.md"

ONEDRIVE_SONIC = Path(r"C:\Users\chase\OneDrive\Music\sonic")
ONEDRIVE_MIXUP = Path(r"C:\Users\chase\OneDrive\Music\music mixup")
GDRIVE_SONIC_OST = Path(r"G:\My Drive\Gaming & Development\Music & Audio\Background_Sonic_OST")
AUTO_YT_MUSIC = Path(r"G:\My Drive\Antigravity\Projects\automate my day\modules\youtube\music")

# 33 Verified Local SA1 (20) & SA2 (13) Tracks
LOCAL_TRACK_SPECS: List[Dict[str, Any]] = [
    # --- Sonic Adventure 1 (20) ---
    {
        "slug": "sa1_emerald_coast_azure_blue_world",
        "game": "sa1",
        "title": "Azure Blue World (Emerald Coast)",
        "vibe": "rock_action",
        "sources": [GDRIVE_SONIC_OST / "Sonic Adventure - Emerald Coast Azure Blue World.mp3"],
    },
    {
        "slug": "sa1_open_your_heart",
        "game": "sa1",
        "title": "Open Your Heart (Main Theme of Sonic Adventure)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_MIXUP / "Open Your Heart by Crush 40 (Main Theme of Sonic Adventure).mp3"],
    },
    {
        "slug": "sa1_it_doesnt_matter",
        "game": "sa1",
        "title": "It Doesn't Matter (SA1 Theme of Sonic)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_MIXUP / "It Doesn't Matter (Sonic Adventure) by Tony Harnell (Theme of Sonic).mp3"],
    },
    {
        "slug": "sa1_believe_in_myself",
        "game": "sa1",
        "title": "Believe In Myself (SA1 Theme of Tails)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_MIXUP / "Believe In Myself (Sonic Adventure) by Karen Brake (Theme of Tails).mp3"],
    },
    {
        "slug": "sa1_unknown_from_me",
        "game": "sa1",
        "title": "Unknown From M.E. (SA1 Theme of Knuckles)",
        "vibe": "hiphop_boom_bap",
        "sources": [ONEDRIVE_MIXUP / "Unknown From M. E. by Marlon Saunders (Theme of Knuckles).mp3"],
    },
    {
        "slug": "sa1_speed_highway_at_dawn",
        "game": "sa1",
        "title": "At Dawn (Speed Highway)",
        "vibe": "chill_jazz_lounge",
        "sources": [ONEDRIVE_SONIC / "At Dawn (Speed Highway) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_hot_shelter_bad_taste_aquarium",
        "game": "sa1",
        "title": "Bad Taste Aquarium (Hot Shelter)",
        "vibe": "funk_groove",
        "sources": [ONEDRIVE_SONIC / "Bad Taste Aquarium (Hot Shelter) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_icecap_be_cool_be_wild_be_groovy",
        "game": "sa1",
        "title": "Be Cool, Be Wild and Be Groovy (Icecap)",
        "vibe": "funk_groove",
        "sources": [ONEDRIVE_SONIC / "Be Cool, Be Wild and Be Groovy (Icecap) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_choose_your_buddy_finger_bass",
        "game": "sa1",
        "title": "Choose Your Buddy (Finger Bass Version)",
        "vibe": "funk_groove",
        "sources": [ONEDRIVE_SONIC / "Choose Your Buddy (Finger Bass Version) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_crazy_robo_e101_beta",
        "game": "sa1",
        "title": "Crazy Robo (E-101 Beta)",
        "vibe": "dnb_electronic",
        "sources": [
            ONEDRIVE_SONIC / "Crazy Robo (E-101\u03b2) - Sonic Adventure [OST].mp3",
            AUTO_YT_MUSIC / "sonic_adventure_e101_beta_crazy_robo.mp3",
        ],
    },
    {
        "slug": "sa1_fight_for_my_own_way",
        "game": "sa1",
        "title": "Fight for My Own Way (Boss Theme)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_SONIC / "Fight for My Own Way - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_options_funky_groove_makes_u_hot",
        "game": "sa1",
        "title": "Funky Groove Makes U Hot! (Options)",
        "vibe": "funk_groove",
        "sources": [ONEDRIVE_SONIC / "Funky Groove Makes U Hot!_ (Options) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_goodbye",
        "game": "sa1",
        "title": "Good-bye (Ending / Credits)",
        "vibe": "chill_jazz_lounge",
        "sources": [ONEDRIVE_SONIC / "Good-bye - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_final_egg_mechanical_resonance",
        "game": "sa1",
        "title": "Mechanical Resonance (Final Egg)",
        "vibe": "dnb_electronic",
        "sources": [ONEDRIVE_SONIC / "Mechanical Resonance (Final Egg) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_red_mountain_red_hot_skull",
        "game": "sa1",
        "title": "Red Hot Skull (Red Mountain)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_SONIC / "Red Hot Skull (Red Mountain) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_theme_of_dr_eggman",
        "game": "sa1",
        "title": "Theme of Dr. Eggman (SA1)",
        "vibe": "funk_groove",
        "sources": [ONEDRIVE_SONIC / "Theme of Dr. Eggman - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_theme_of_e102_gamma",
        "game": "sa1",
        "title": "Theme of E-102 Gamma",
        "vibe": "dnb_electronic",
        "sources": [
            ONEDRIVE_SONIC / "Theme of E-102\u0263 - Sonic Adventure [OST].mp3",
            ONEDRIVE_SONIC / "Theme of E-102\u03b3 - Sonic Adventure [OST].mp3",
            AUTO_YT_MUSIC / "sonic_adventure_theme_of_e102_gamma.mp3",
        ],
    },
    {
        "slug": "sa1_sky_chase_tornado_scramble",
        "game": "sa1",
        "title": "Tornado Scramble (Sky Chase)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_SONIC / "Tornado Scramble (Sky Chase) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_lost_world_tricky_maze",
        "game": "sa1",
        "title": "Tricky Maze (Lost World)",
        "vibe": "chill_jazz_lounge",
        "sources": [ONEDRIVE_SONIC / "Tricky Maze (Lost World) - Sonic Adventure [OST].mp3"],
    },
    {
        "slug": "sa1_zero_the_chase_master",
        "game": "sa1",
        "title": "Zero the Chase-Master (Eggman Robot Zero)",
        "vibe": "dnb_electronic",
        "sources": [ONEDRIVE_SONIC / "Zero the Chase-Master (Eggman Robot Zero) - Sonic Adventure [OST].mp3"],
    },
    # --- Sonic Adventure 2 (13) ---
    {
        "slug": "sa2_live_and_learn",
        "game": "sa2",
        "title": "Live and Learn (Main Theme of SA2)",
        "vibe": "rock_action",
        "sources": [
            AUTO_YT_MUSIC / "sonic_live_and_learn_rock.mp3",
            ONEDRIVE_MIXUP / "Live and Learn by Crush 40 (Main Theme of SA2).mp3",
        ],
    },
    {
        "slug": "sa2_city_escape",
        "game": "sa2",
        "title": "Escape From The City (City Escape)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_SONIC / "Escape From The City by Ted Poley and Tony Harnell (City Escape Theme).mp3"],
    },
    {
        "slug": "sa2_it_doesnt_matter",
        "game": "sa2",
        "title": "It Doesn't Matter (SA2 Theme of Sonic)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_SONIC / "It Doesn't Matter (SA2) by Tony Harnell (Theme of Sonic).mp3"],
    },
    {
        "slug": "sa2_unknown_from_me",
        "game": "sa2",
        "title": "Unknown From M.E. (SA2 Theme of Knuckles)",
        "vibe": "hiphop_boom_bap",
        "sources": [ONEDRIVE_SONIC / "Unknown From M. E. by Marlon Saunders and Hunnid-P (Theme of Knuckles).mp3"],
    },
    {
        "slug": "sa2_wild_canyon_kick_the_rock",
        "game": "sa2",
        "title": "Kick The Rock! (Wild Canyon)",
        "vibe": "hiphop_boom_bap",
        "sources": [ONEDRIVE_SONIC / "Kick The Rock! (feat. Hunnid-P) - Wild Canyon Theme from Sonic Adventure 2.mp3"],
    },
    {
        "slug": "sa2_pumpkin_hill_a_ghosts_pumpkin_soup",
        "game": "sa2",
        "title": "A Ghost's Pumpkin Soup (Pumpkin Hill)",
        "vibe": "hiphop_boom_bap",
        "sources": [ONEDRIVE_SONIC / "A Ghost's Pumpkin Soup (feat. Hunnid-P) - Pumpkin Hill Theme from Sonic Adventure 2.mp3"],
    },
    {
        "slug": "sa2_aquatic_mine_dive_into_the_mellow",
        "game": "sa2",
        "title": "Dive Into The Mellow (Aquatic Mine)",
        "vibe": "hiphop_boom_bap",
        "sources": [ONEDRIVE_SONIC / "Dive Into The Mellow (feat. Hunnid-P) - Aquatic Mine Theme from Sonic Adventure 2.mp3"],
    },
    {
        "slug": "sa2_death_chamber_deeper",
        "game": "sa2",
        "title": "Deeper (Death Chamber)",
        "vibe": "hiphop_boom_bap",
        "sources": [ONEDRIVE_SONIC / "Deeper (feat. Hunnid-P) - Death Chamber Theme from Sonic Adventure 2.mp3"],
    },
    {
        "slug": "sa2_meteor_herd_space_trip_steps",
        "game": "sa2",
        "title": "Space Trip Steps (Meteor Herd)",
        "vibe": "hiphop_boom_bap",
        "sources": [ONEDRIVE_SONIC / "Space Trip Steps (feat. Hunnid-P) - Meteor Herd Theme from Sonic Adventure 2.mp3"],
    },
    {
        "slug": "sa2_green_forest_wont_stop_just_go",
        "game": "sa2",
        "title": "Won't Stop, Just Go! (Green Forest)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_SONIC / "Won't Stop, Just Go! by Jun Senoue - Green Forest Theme from Sonic Adventure 2.mp3"],
    },
    {
        "slug": "sa2_final_rush_highway_in_the_sky",
        "game": "sa2",
        "title": "Highway In The Sky (Final Rush)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_SONIC / "Highway In The Sky by Jun Senoue - Final Rush Theme from Sonic Adventure 2.mp3"],
    },
    {
        "slug": "sa2_for_true_story",
        "game": "sa2",
        "title": "For True Story (Sonic vs Shadow 2)",
        "vibe": "dnb_electronic",
        "sources": [ONEDRIVE_SONIC / "For True Story (feat. Everett Bradley) - Second Sonic vs. Shadow Battle Theme from Sonic Adventure 2.mp3"],
    },
    {
        "slug": "sa2_eggman",
        "game": "sa2",
        "title": "E.G.G.M.A.N. (SA2 Theme of Dr. Eggman)",
        "vibe": "rock_action",
        "sources": [ONEDRIVE_SONIC / "E.G.G.M.A.N. by Paul Shortino (Theme of Dr. Eggman).mp3"],
    },
]

# 14 Classic Missing SA1 (6) & SA2 (8) Jazz/Lounge/Funk/DnB Tracks
DOWNLOAD_TRACK_SPECS: List[Dict[str, Any]] = [
    # --- Missing SA1 (6) ---
    {
        "slug": "sa1_station_square",
        "game": "sa1",
        "title": "Welcome to Station Square",
        "vibe": "chill_jazz_lounge",
        "query": "Welcome to Station Square Sonic Adventure OST",
        "keywords": ["station square"],
    },
    {
        "slug": "sa1_casinopolis_blue_star",
        "game": "sa1",
        "title": "Blue Star (Casinopolis)",
        "vibe": "chill_jazz_lounge",
        "query": "Blue Star Casinopolis Sonic Adventure OST",
        "keywords": ["blue star", "casinopolis"],
    },
    {
        "slug": "sa1_casinopolis_dilapidated_way",
        "game": "sa1",
        "title": "Dilapidated Way (Casinopolis Sewer)",
        "vibe": "funk_groove",
        "query": "Dilapidated Way Casinopolis Sonic Adventure OST",
        "keywords": ["dilapidated way", "casinopolis"],
    },
    {
        "slug": "sa1_mystic_ruins",
        "game": "sa1",
        "title": "Mystic Ruins",
        "vibe": "chill_jazz_lounge",
        "query": "Mystic Ruins Sonic Adventure OST",
        "keywords": ["mystic ruins"],
    },
    {
        "slug": "sa1_twinkle_cart",
        "game": "sa1",
        "title": "Twinkle Cart (Twinkle Park)",
        "vibe": "funk_groove",
        "query": "Twinkle Cart Twinkle Park Sonic Adventure OST",
        "keywords": ["twinkle cart", "twinkle park"],
    },
    {
        "slug": "sa1_emerald_coast_windy_and_ripply",
        "game": "sa1",
        "title": "Windy and Ripply (Emerald Coast Pt. 2)",
        "vibe": "chill_jazz_lounge",
        "query": "Windy and Ripply Emerald Coast Sonic Adventure OST",
        "keywords": ["windy and ripply", "emerald coast"],
    },
    # --- Missing SA2 (8) ---
    {
        "slug": "sa2_dry_lagoon_bright_sound",
        "game": "sa2",
        "title": "Bright Sound (Dry Lagoon)",
        "vibe": "chill_jazz_lounge",
        "query": "Bright Sound Dry Lagoon Sonic Adventure 2 OST",
        "keywords": ["bright sound", "dry lagoon"],
    },
    {
        "slug": "sa2_security_hall_im_a_spy",
        "game": "sa2",
        "title": "I'm a Spy (Security Hall)",
        "vibe": "chill_jazz_lounge",
        "query": "I'm a Spy Security Hall Sonic Adventure 2 OST",
        "keywords": ["spy", "security hall"],
    },
    {
        "slug": "sa2_fly_in_the_freedom",
        "game": "sa2",
        "title": "Fly in the Freedom (Theme of Rouge)",
        "vibe": "chill_jazz_lounge",
        "query": "Fly in the Freedom Theme of Rouge Sonic Adventure 2 OST",
        "keywords": ["fly in the freedom", "rouge"],
    },
    {
        "slug": "sa2_white_jungle_rhythm_and_balance",
        "game": "sa2",
        "title": "Rhythm and Balance (White Jungle)",
        "vibe": "dnb_electronic",
        "query": "Rhythm and Balance White Jungle Sonic Adventure 2 OST",
        "keywords": ["rhythm and balance", "white jungle"],
    },
    {
        "slug": "sa2_metal_harbor_thats_the_way",
        "game": "sa2",
        "title": "That's the Way I Like It (Metal Harbor)",
        "vibe": "funk_groove",
        "query": "That's the Way I Like It Metal Harbor Sonic Adventure 2 OST",
        "keywords": ["metal harbor", "way i like it"],
    },
    {
        "slug": "sa2_chao_garden_neutral",
        "game": "sa2",
        "title": "Chao Garden (Neutral)",
        "vibe": "chill_jazz_lounge",
        "query": "Chao Garden Neutral Sonic Adventure 2 OST",
        "keywords": ["chao garden"],
    },
    {
        "slug": "sa2_pyramid_cave_keys_the_ruin",
        "game": "sa2",
        "title": "Keys the Ruin (Pyramid Cave)",
        "vibe": "rock_action",
        "query": "Keys the Ruin Pyramid Cave Sonic Adventure 2 OST",
        "keywords": ["keys the ruin", "pyramid cave"],
    },
    {
        "slug": "sa2_radical_highway_vengeance_is_mine",
        "game": "sa2",
        "title": "Vengeance is Mine (Radical Highway)",
        "vibe": "dnb_electronic",
        "query": "Vengeance is Mine Radical Highway Sonic Adventure 2 OST",
        "keywords": ["vengeance is mine", "radical highway"],
    },
]

BANNED_COMMON_PATTERNS = [
    re.compile(r"\bremix(ed|es)?\b", re.IGNORECASE),
    re.compile(r"\bcover\b", re.IGNORECASE),
    re.compile(r"\bguitar\b", re.IGNORECASE),
    re.compile(r"\blo[\-\s]?fi\b", re.IGNORECASE),
    re.compile(r"\bslowed\b", re.IGNORECASE),
    re.compile(r"\breverb\b", re.IGNORECASE),
    re.compile(r"\bnightcore\b", re.IGNORECASE),
    re.compile(r"\bkaraoke\b", re.IGNORECASE),
    re.compile(r"\bsi+[lv]agunner\b", re.IGNORECASE),
    re.compile(r"\bgameplay\b", re.IGNORECASE),
    re.compile(r"\bwalkthrough\b", re.IGNORECASE),
    re.compile(r"\bplaythrough\b", re.IGNORECASE),
    re.compile(r"\blet'?s\s+play\b", re.IGNORECASE),
    re.compile(r"\blongplay\b", re.IGNORECASE),
    re.compile(r"\borchestr(a|al)\b", re.IGNORECASE),
    re.compile(r"\bpiano\b", re.IGNORECASE),
    re.compile(r"\bviolin\b", re.IGNORECASE),
    re.compile(r"\bacoustic\b", re.IGNORECASE),
    re.compile(r"\bfan[\-\s]?(made|remix|arrange)\b", re.IGNORECASE),
    re.compile(r"\barrang(e|ed|ement)\b", re.IGNORECASE),
    re.compile(r"\bsynthwave\b", re.IGNORECASE),
    re.compile(r"\bmashup\b", re.IGNORECASE),
    re.compile(r"\bmedley\b", re.IGNORECASE),
    re.compile(r"\bcompilation\b", re.IGNORECASE),
    re.compile(r"\b(extended|1\s*hour|30\s*min|15\s*min)\b", re.IGNORECASE),
    re.compile(r"\b8d\b", re.IGNORECASE),
    re.compile(r"\bmidi\b", re.IGNORECASE),
    re.compile(r"\bsoundfont\b", re.IGNORECASE),
    re.compile(r"\bfnf\b", re.IGNORECASE),
    re.compile(r"\bgenerations\b", re.IGNORECASE),
    re.compile(r"\bsymphony\b", re.IGNORECASE),
    re.compile(r"\bremake\b", re.IGNORECASE),
    re.compile(r"\bremaster(ed)?\b", re.IGNORECASE),
]
METAL_PATTERN = re.compile(r"\bmetal\b", re.IGNORECASE)
BANNED_UPLOADERS = {"siivagunner", "silvagunner", "thelegendofrenegade", "bansheeplant", "turret 3471"}
BOT_GATE_TERMS = (
    "sign in to confirm",
    "not a bot",
    "captcha",
    "http error 429",
    "too many requests",
    "confirm your age",
)

PITCH_CLASSES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88], dtype=np.float64)
MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17], dtype=np.float64)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def write_utf8_no_bom(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8"))


def stage_local_tracks() -> Dict[str, Any]:
    results: List[Dict[str, Any]] = []
    copied = 0
    up_to_date = 0
    missing: List[str] = []

    for spec in LOCAL_TRACK_SPECS:
        dest_dir = SA1_DIR if spec["game"] == "sa1" else SA2_DIR
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_mp3 = dest_dir / f"{spec['slug']}.mp3"

        src_mp3: Optional[Path] = None
        for cand in spec["sources"]:
            if cand.is_file() and cand.stat().st_size > 10000:
                src_mp3 = cand
                break

        if src_mp3 is None:
            missing.append(spec["slug"])
            results.append({
                "slug": spec["slug"],
                "game": spec["game"],
                "title": spec["title"],
                "vibe": spec["vibe"],
                "origin": "local",
                "status": "missing_source",
                "dest_path": str(dest_mp3),
            })
            continue

        src_sha = sha256_file(src_mp3)
        if dest_mp3.is_file() and sha256_file(dest_mp3) == src_sha:
            status = "up_to_date"
            up_to_date += 1
        else:
            shutil.copy2(src_mp3, dest_mp3)
            status = "copied"
            copied += 1

        results.append({
            "slug": spec["slug"],
            "game": spec["game"],
            "title": spec["title"],
            "vibe": spec["vibe"],
            "origin": "local",
            "source_path": str(src_mp3),
            "dest_path": str(dest_mp3),
            "sha256": src_sha,
            "status": status,
        })

    return {
        "copied": copied,
        "up_to_date": up_to_date,
        "missing": missing,
        "items": results,
    }


def is_valid_ost_candidate(entry: Dict[str, Any], spec: Dict[str, Any]) -> Tuple[bool, int, str]:
    if not entry or entry.get("is_live"):
        return False, -1, "live_or_empty"
    dur = entry.get("duration")
    if dur is None or not (45 <= float(dur) <= 360):
        return False, -1, f"bad_duration ({dur})"

    title = (entry.get("title") or "").strip()
    if not title:
        return False, -1, "empty_title"
    t_low = title.lower()

    for pat in BANNED_COMMON_PATTERNS:
        if pat.search(title):
            return False, -1, f"banned_title ({pat.pattern})"

    if spec["slug"] != "sa2_metal_harbor_thats_the_way" and METAL_PATTERN.search(title):
        return False, -1, "banned_title (metal)"

    uploader = (entry.get("uploader") or entry.get("channel") or "").strip().lower()
    if any(b in uploader for b in BANNED_UPLOADERS):
        return False, -1, f"banned_uploader ({uploader})"

    # Require at least one keyword hit so unrelated uploads don't slip through
    kw_hits = sum(1 for kw in spec["keywords"] if kw in t_low)
    if kw_hits == 0:
        return False, -1, "keyword_mismatch"

    score = kw_hits * 20
    if "ost" in t_low or "soundtrack" in t_low:
        score += 12
    if "sonic adventure 2" in t_low and spec["game"] == "sa2":
        score += 10
    elif "sonic adventure" in t_low and spec["game"] == "sa1":
        score += 10
    views = int(entry.get("view_count") or 0)
    score += min(15, int(math.log10(max(10, views)) * 2))
    return True, score, "ok"


def _is_bot_gate_error(msg: str) -> bool:
    low = msg.lower()
    return any(term in low for term in BOT_GATE_TERMS)


def download_missing_tracks(skip_download: bool = False) -> Dict[str, Any]:
    import yt_dlp

    results: List[Dict[str, Any]] = []
    downloaded = 0
    cached = 0
    failed: List[Dict[str, str]] = []
    bot_gate_hit = False
    bot_gate_error = ""

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        for spec in DOWNLOAD_TRACK_SPECS:
            dest_dir = SA1_DIR if spec["game"] == "sa1" else SA2_DIR
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_mp3 = dest_dir / f"{spec['slug']}.mp3"

            if dest_mp3.is_file() and dest_mp3.stat().st_size > 50000:
                cached += 1
                results.append({
                    "slug": spec["slug"],
                    "game": spec["game"],
                    "title": spec["title"],
                    "vibe": spec["vibe"],
                    "origin": "yt_dlp",
                    "dest_path": str(dest_mp3),
                    "sha256": sha256_file(dest_mp3),
                    "status": "cached",
                })
                continue

            if skip_download or bot_gate_hit:
                status = "blocked_bot_gate" if bot_gate_hit else "skipped"
                results.append({
                    "slug": spec["slug"],
                    "game": spec["game"],
                    "title": spec["title"],
                    "vibe": spec["vibe"],
                    "origin": "yt_dlp",
                    "dest_path": str(dest_mp3),
                    "status": status,
                })
                continue

            search_opts = {
                "quiet": True,
                "no_warnings": True,
                "extract_flat": False,
                "noplaylist": True,
            }
            chosen_url: Optional[str] = None
            chosen_title = ""
            best_score = -1

            try:
                with yt_dlp.YoutubeDL(search_opts) as ydl:
                    info = ydl.extract_info(f"ytsearch8:{spec['query']}", download=False)
                entries = (info or {}).get("entries") or []
                candidates: List[Tuple[int, str, str]] = []
                for entry in entries:
                    ok, sc, _reason = is_valid_ost_candidate(entry, spec)
                    if ok:
                        url = entry.get("webpage_url") or (f"https://www.youtube.com/watch?v={entry['id']}" if entry.get("id") else None)
                        if url:
                            candidates.append((sc, str(url), str(entry.get("title") or "")))
                candidates.sort(key=lambda x: x[0], reverse=True)
                if candidates:
                    best_score, chosen_url, chosen_title = candidates[0]
            except Exception as exc:
                msg = str(exc)
                if _is_bot_gate_error(msg):
                    bot_gate_hit = True
                    bot_gate_error = msg
                    failed.append({"slug": spec["slug"], "error": f"BOT_GATE: {msg}"})
                    results.append({
                        "slug": spec["slug"],
                        "game": spec["game"],
                        "title": spec["title"],
                        "vibe": spec["vibe"],
                        "origin": "yt_dlp",
                        "dest_path": str(dest_mp3),
                        "status": "blocked_bot_gate",
                        "error": msg,
                    })
                    continue
                failed.append({"slug": spec["slug"], "error": msg})
                results.append({
                    "slug": spec["slug"],
                    "game": spec["game"],
                    "title": spec["title"],
                    "vibe": spec["vibe"],
                    "origin": "yt_dlp",
                    "dest_path": str(dest_mp3),
                    "status": "search_failed",
                    "error": msg,
                })
                continue

            if not chosen_url:
                failed.append({"slug": spec["slug"], "error": "no_valid_ost_candidate"})
                results.append({
                    "slug": spec["slug"],
                    "game": spec["game"],
                    "title": spec["title"],
                    "vibe": spec["vibe"],
                    "origin": "yt_dlp",
                    "dest_path": str(dest_mp3),
                    "status": "no_valid_ost_candidate",
                })
                continue

            dl_tmpl = str(tmp_path / f"{spec['slug']}.%(ext)s")
            dl_opts = {
                "format": "bestaudio/best",
                "outtmpl": dl_tmpl,
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
            }
            try:
                with yt_dlp.YoutubeDL(dl_opts) as ydl:
                    ydl.download([chosen_url])

                raw_files = sorted(tmp_path.glob(f"{spec['slug']}.*"), key=lambda p: p.stat().st_size, reverse=True)
                if not raw_files:
                    raise RuntimeError("yt_dlp produced no file")

                subprocess.run(
                    [
                        "ffmpeg",
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-y",
                        "-i",
                        str(raw_files[0]),
                        "-ar",
                        "48000",
                        "-ac",
                        "2",
                        "-c:a",
                        "libmp3lame",
                        "-b:a",
                        "256k",
                        str(dest_mp3),
                    ],
                    check=True,
                )
                for rf in raw_files:
                    rf.unlink(missing_ok=True)

                downloaded += 1
                results.append({
                    "slug": spec["slug"],
                    "game": spec["game"],
                    "title": spec["title"],
                    "vibe": spec["vibe"],
                    "origin": "yt_dlp",
                    "youtube_url": chosen_url,
                    "youtube_title": chosen_title,
                    "candidate_score": best_score,
                    "dest_path": str(dest_mp3),
                    "sha256": sha256_file(dest_mp3),
                    "status": "downloaded",
                })
            except Exception as exc:
                msg = str(exc)
                if _is_bot_gate_error(msg):
                    bot_gate_hit = True
                    bot_gate_error = msg
                failed.append({"slug": spec["slug"], "error": msg})
                results.append({
                    "slug": spec["slug"],
                    "game": spec["game"],
                    "title": spec["title"],
                    "vibe": spec["vibe"],
                    "origin": "yt_dlp",
                    "youtube_url": chosen_url,
                    "dest_path": str(dest_mp3),
                    "status": "blocked_bot_gate" if _is_bot_gate_error(msg) else "download_failed",
                    "error": msg,
                })

    return {
        "downloaded": downloaded,
        "cached": cached,
        "failed": failed,
        "bot_gate_hit": bot_gate_hit,
        "bot_gate_error": bot_gate_error,
        "items": results,
    }


def probe_mp3(path: Path) -> Dict[str, Any]:
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=sample_rate,channels,bit_rate:format=duration,size,bit_rate",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    info = json.loads(raw)
    stream = info["streams"][0]
    fmt = info["format"]
    return {
        "duration_sec": round(float(fmt["duration"]), 2),
        "size_bytes": int(fmt["size"]),
        "sample_rate": int(stream.get("sample_rate") or 44100),
        "channels": int(stream.get("channels") or 2),
        "bit_rate": int(stream.get("bit_rate") or fmt.get("bit_rate") or 192000),
    }


def measure_loudness(path: Path) -> Dict[str, float]:
    res = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-af",
            "loudnorm=I=-14.5:TP=-1:LRA=11:print_format=json",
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
        return {"integrated_lufs": -14.5, "true_peak_db": -1.0}
    ln = json.loads(matches[-1])
    return {
        "integrated_lufs": round(float(ln["input_i"]), 2),
        "true_peak_db": round(float(ln["input_tp"]), 2),
    }


def estimate_bpm_and_key(mp3_path: Path) -> Tuple[float, str, float]:
    """Pure-NumPy onset-autocorrelation BPM ([72, 156]) + Krumhansl-Schmuckler key detection."""
    sr = 11025
    res = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-t",
            "90",
            "-i",
            str(mp3_path),
            "-ac",
            "1",
            "-ar",
            str(sr),
            "-f",
            "s16le",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    pcm = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    if len(pcm) < sr * 8:
        return 110.0, "C major", 0.0

    # --- 1. Onset Strength Autocorrelation BPM (72..156) ---
    win = 512
    hop = 128
    n_frames = (len(pcm) - win) // hop + 1
    idx = np.arange(win)[None, :] + np.arange(n_frames)[:, None] * hop
    hann = np.hanning(win).astype(np.float32)
    frames = pcm[idx] * hann[None, :]
    mag = np.abs(np.fft.rfft(frames, axis=1))
    log_mag = np.log1p(10.0 * mag)
    flux = np.sum(np.maximum(0.0, log_mag[1:] - log_mag[:-1]), axis=1).astype(np.float64)
    flux -= np.mean(flux)

    fps = sr / float(hop)  # ~86.1328 Hz
    n_fft = 1 << int(math.ceil(math.log2(len(flux) * 2)))
    acf_raw = np.fft.irfft(np.abs(np.fft.rfft(flux, n=n_fft)) ** 2, n=n_fft)[: len(flux)]
    lags = np.arange(len(flux), dtype=np.float64)
    acf = acf_raw / np.maximum(1.0, len(flux) - lags)
    if acf[0] > 1e-12:
        acf /= acf[0]

    lag_min = max(2, int(math.floor(60.0 * fps / 156.0)))
    lag_max = min(len(acf) - 2, int(math.ceil(60.0 * fps / 72.0)))

    best_bpm = 110.0
    best_score = -1e9
    for lag in range(lag_min, lag_max + 1):
        bpm = 60.0 * fps / float(lag)
        comb = acf[lag]
        if lag * 2 < len(acf):
            comb += 0.45 * acf[lag * 2]
        half_lag = int(round(lag / 2.0))
        if half_lag >= 4:
            comb += 0.30 * acf[half_lag]
        # Gentle prior favoring typical game/dance pocket [88..140] for exact octave ambiguity
        octave_prior = 1.0 - 0.08 * abs(bpm - 114.0) / 42.0
        sc = comb * octave_prior
        if sc > best_score:
            best_score = sc
            # Parabolic peak refinement
            y0, y1, y2 = acf[lag - 1], acf[lag], acf[lag + 1]
            denom = y0 - 2.0 * y1 + y2
            delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-12 else 0.0
            delta = max(-0.5, min(0.5, delta))
            best_bpm = 60.0 * fps / float(lag + delta)

    # --- 2. 12-Pitch Chromagram Key Detection ---
    k_win = 4096
    k_hop = 2048
    k_frames = (len(pcm) - k_win) // k_hop + 1
    k_idx = np.arange(k_win)[None, :] + np.arange(k_frames)[:, None] * k_hop
    k_hann = np.hanning(k_win).astype(np.float32)
    spec = np.abs(np.fft.rfft(pcm[k_idx] * k_hann[None, :], axis=1)) ** 2

    freqs = np.fft.rfftfreq(k_win, d=1.0 / float(sr))
    valid_bins = np.where((freqs >= 65.0) & (freqs <= 2100.0))[0]
    bin_pcs = np.round(69.0 + 12.0 * np.log2(freqs[valid_bins] / 440.0)).astype(int) % 12

    power_sum = np.sum(spec[:, valid_bins], axis=0)
    chroma = np.zeros(12, dtype=np.float64)
    np.add.at(chroma, bin_pcs, power_sum)
    chroma /= np.sum(chroma) + 1e-12

    best_key = "C major"
    best_corr = -1e9
    for shift in range(12):
        rot = np.roll(chroma, -shift)
        maj_c = float(np.corrcoef(rot, MAJOR_PROFILE)[0, 1])
        min_c = float(np.corrcoef(rot, MINOR_PROFILE)[0, 1])
        if maj_c > best_corr:
            best_corr = maj_c
            best_key = f"{PITCH_CLASSES[shift]} major"
        if min_c > best_corr:
            best_corr = min_c
            best_key = f"{PITCH_CLASSES[shift]} minor"

    return round(float(best_bpm), 1), best_key, round(float(best_corr), 3)


def analyze_crate(stage_items: List[Dict[str, Any]], dl_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    combined = stage_items + dl_items
    analyzed: List[Dict[str, Any]] = []

    for item in combined:
        dest = Path(item["dest_path"])
        if not dest.is_file() or dest.stat().st_size < 10000:
            analyzed.append({**item, "available": False})
            continue

        probe = probe_mp3(dest)
        loud = measure_loudness(dest)
        bpm, key, key_conf = estimate_bpm_and_key(dest)

        analyzed.append({
            "slug": item["slug"],
            "game": item["game"],
            "title": item["title"],
            "vibe": item["vibe"],
            "origin": item["origin"],
            "available": True,
            "file_path": str(dest),
            "file_name": dest.name,
            "sha256": item.get("sha256") or sha256_file(dest),
            "duration_sec": probe["duration_sec"],
            "sample_rate": probe["sample_rate"],
            "channels": probe["channels"],
            "bit_rate": probe["bit_rate"],
            "size_bytes": probe["size_bytes"],
            "integrated_lufs": loud["integrated_lufs"],
            "true_peak_db": loud["true_peak_db"],
            "estimated_bpm": bpm,
            "estimated_key": key,
            "key_confidence": key_conf,
            "source_path": item.get("source_path", item.get("youtube_url", "")),
        })

    return analyzed


def write_mix_prep_guide(tracks: List[Dict[str, Any]], dl_res: Dict[str, Any]) -> None:
    avail = [t for t in tracks if t.get("available")]
    sa1_tracks = [t for t in avail if t["game"] == "sa1"]
    sa2_tracks = [t for t in avail if t["game"] == "sa2"]

    vibe_labels = {
        "chill_jazz_lounge": "Chill Jazz & Coastal Lounge (City Pop / Night Lounge Mixes)",
        "hiphop_boom_bap": "Hip-Hop Boom-Bap & Knuckles Rhymes (Hunnid-P / Groovy Pockets)",
        "funk_groove": "Funk, Slap Bass & Options Groove (Arcade / Menus)",
        "dnb_electronic": "DnB, Electronic Breakbeats & Boss Synth",
        "rock_action": "Crush 40 / Jun Senoue Rock & High-Speed Stage Themes",
    }

    lines: List[str] = [
        "# Sonic Adventure 1 & 2 Mix-Prep Crate",
        "",
        f"- **Crate Directory:** `{CRATE_DIR}`",
        f"- **Total Ready Tracks:** `{len(avail)}` (`SA1`: `{len(sa1_tracks)}`, `SA2`: `{len(sa2_tracks)}`)",
        f"- **Newly Fetched (yt-dlp):** `{dl_res['downloaded']}` downloaded, `{dl_res['cached']}` cached, `{len(dl_res['failed'])}` failed/blocked",
        "",
        "> **BPM / Key Note:** `estimated_bpm` and `estimated_key` are automated pure-NumPy estimates across the first 90s (`[72, 156]` BPM window); half-time/double-time pairs (e.g. `80 <-> 160` BPM) mix seamlessly across `Demucs` stem isolation.",
        "",
    ]

    for game_code, game_name, subset in (("sa1", "Sonic Adventure (SA1)", sa1_tracks), ("sa2", "Sonic Adventure 2 (SA2)", sa2_tracks)):
        lines.extend([
            f"## {game_name} ({len(subset)} Tracks)",
            "",
            "| Slug | Title | Vibe | BPM (est) | Key (est) | LUFS | Dur | Source |",
            "| :--- | :--- | :--- | :-: | :--- | :-: | :-: | :--- |",
        ])
        for t in sorted(subset, key=lambda x: x["slug"]):
            mm = int(t["duration_sec"] // 60)
            ss = int(t["duration_sec"] % 60)
            lines.append(
                f"| `{t['slug']}` | {t['title']} | `{t['vibe']}` | `{t['estimated_bpm']}` | `{t['estimated_key']}` | `{t['integrated_lufs']}` | `{mm}:{ss:02d}` | `{t['origin']}` |"
            )
        lines.append("")

    lines.extend(["## Grouped by Mix Vibe Pocket", ""])
    for vibe_key, label in vibe_labels.items():
        group = [t for t in avail if t["vibe"] == vibe_key]
        lines.append(f"### {label} ({len(group)} tracks)")
        for t in sorted(group, key=lambda x: (x["estimated_bpm"], x["slug"])):
            lines.append(
                f"- `{t['slug']}` (`{t['game'].upper()}`) — **{t['estimated_bpm']} BPM**, **{t['estimated_key']}**, `{t['integrated_lufs']} LUFS`"
            )
        lines.append("")

    def pick_desc(slug: str) -> str:
        for t in avail:
            if t["slug"] == slug:
                return f"`{slug}` ({t['estimated_bpm']} BPM, {t['estimated_key']})"
        return f"`{slug}` (not staged)"

    lines.extend([
        "## 4 Ready-to-Build SA1 x SA2 Blend Recipes",
        "",
        "1. **Station Square After-Hours Lounge (Chill Hip-Hop / Neo-Soul Blend)**",
        f"   - **Pocket (`~92–100 BPM`):** {pick_desc('sa1_station_square')} + {pick_desc('sa1_emerald_coast_windy_and_ripply')} + {pick_desc('sa2_dry_lagoon_bright_sound')} + {pick_desc('sa2_fly_in_the_freedom')}",
        "   - **Mix Plan:** Strip vocals via `htdemucs`, anchor drums + upright/electric bass from `Fly in the Freedom` or `Wild Canyon`, weave Rhodes/sax/flute phrases on 8-bar stems for a smooth 3D ROM Studio rotunda or YouTube chill mix.",
        "",
        "2. **Knuckles & Rouge Velvet Boom-Bap Crate (Zero-Choppy Hip-Hop / Jazz Blend)**",
        f"   - **Pocket (`~96–105 BPM`):** {pick_desc('sa2_wild_canyon_kick_the_rock')} + {pick_desc('sa2_aquatic_mine_dive_into_the_mellow')} + {pick_desc('sa2_security_hall_im_a_spy')} + {pick_desc('sa1_casinopolis_blue_star')}",
        "   - **Mix Plan:** Instrumentalize `Hunnid-P` beats so vocals never sound choppy, layer `Blue Star` lounge Rhodes + `Aquatic Mine` guitar chords high-passed above `210 Hz` over an unbroken boom-bap `drums + bass` spine.",
        "",
        "3. **Casinopolis & Speed Highway Midnight Jazz Fusion (`110–128 BPM`)**",
        f"   - **Pocket (`~110–128 BPM`):** {pick_desc('sa1_speed_highway_at_dawn')} + {pick_desc('sa1_icecap_be_cool_be_wild_be_groovy')} + {pick_desc('sa1_options_funky_groove_makes_u_hot')} + {pick_desc('sa2_metal_harbor_thats_the_way')}",
        "   - **Mix Plan:** Sync `Be Cool, Be Wild and Be Groovy` funk drums + `Options` slap bass into `At Dawn` sax/synth leads for an energetic anime credits / racing menu blend.",
        "",
        "4. **Shadow vs Zero Liquid DnB / Breakbeat Sakuga Suite (`135–155 BPM`)**",
        f"   - **Pocket (`~135+ BPM`):** {pick_desc('sa2_white_jungle_rhythm_and_balance')} + {pick_desc('sa2_for_true_story')} + {pick_desc('sa1_crazy_robo_e101_beta')} + {pick_desc('sa1_final_egg_mechanical_resonance')}",
        "   - **Mix Plan:** Combine `White Jungle` breakbeats with `For True Story` guitars and `Final Egg` synth arps (`12 fps` sakuga action cut / Dead Channel 13 fight sequence bed).",
        "",
    ])

    write_utf8_no_bom(GUIDE_PATH, "\n".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser(description="Grab & analyze Sonic Adventure 1 & 2 soundtracks for mixing.")
    parser.add_argument("--skip-download", action="store_true", help="Only stage existing local files and analyze")
    args = parser.parse_args()

    CRATE_DIR.mkdir(parents=True, exist_ok=True)
    SA1_DIR.mkdir(parents=True, exist_ok=True)
    SA2_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/3] Staging local SA1 & SA2 tracks into inbox/sonic-adventure-1-2/...", flush=True)
    stage_res = stage_local_tracks()
    print(f"      copied={stage_res['copied']}, up_to_date={stage_res['up_to_date']}, missing={len(stage_res['missing'])}", flush=True)

    print("[2/3] Resolving & fetching missing SA1 & SA2 OST tracks via yt_dlp...", flush=True)
    dl_res = download_missing_tracks(skip_download=args.skip_download)
    print(f"      downloaded={dl_res['downloaded']}, cached={dl_res['cached']}, failed={len(dl_res['failed'])}, bot_gate={dl_res['bot_gate_hit']}", flush=True)

    print("[3/3] Probing duration, LUFS, BPM, and key for every track...", flush=True)
    tracks = analyze_crate(stage_res["items"], dl_res["items"])
    avail = [t for t in tracks if t.get("available")]

    manifest = {
        "schema": "sonic-adventure-mix-crate/1.0",
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "crate_dir": str(CRATE_DIR),
        "totals": {
            "ready_tracks": len(avail),
            "sa1_count": sum(1 for t in avail if t["game"] == "sa1"),
            "sa2_count": sum(1 for t in avail if t["game"] == "sa2"),
            "local_copied": stage_res["copied"],
            "local_up_to_date": stage_res["up_to_date"],
            "local_missing": stage_res["missing"],
            "yt_downloaded": dl_res["downloaded"],
            "yt_cached": dl_res["cached"],
            "yt_failed": dl_res["failed"],
            "bot_gate_hit": dl_res["bot_gate_hit"],
            "bot_gate_error": dl_res["bot_gate_error"],
        },
        "tracks": tracks,
    }
    write_utf8_no_bom(MANIFEST_PATH, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    write_mix_prep_guide(tracks, dl_res)

    print(json.dumps({"status": "ok", "totals": manifest["totals"], "manifest": str(MANIFEST_PATH), "guide": str(GUIDE_PATH)}, indent=2))


if __name__ == "__main__":
    main()
