#!/usr/bin/env python3
"""Generate English AI Voiceover Audio for OmniManuscript Studio 3-Minute Pitch Video."""

import subprocess
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Scene narration texts
SCENES = [
    {
        "id": "scene1_the_dilemma",
        "title": "Scene 1: The Critical Dilemma (0:00 - 0:35)",
        "text": (
            "Generative large language models write brilliantly. "
            "But in peer-reviewed scientific publishing or patent applications, "
            "a single fabricated number, an unnoticed data leakage bug, "
            "or uploading confidential clinical data means immediate rejection or lost intellectual property. "
            "Researchers do not need an A I that hallucinates plausible drafts. "
            "They need an active evidence-grounding engine that audits every claim against raw tables, Python code, and primary literature. "
            "Introducing OmniManuscript Studio."
        )
    },
    {
        "id": "scene2_table_and_code_audit",
        "title": "Scene 2: Table Studio & Code Inspector (0:35 - 1:20)",
        "text": (
            "Simply open O M S Table Studio to generate publication-grade Booktabs with automated H T M L, LaTeX, and Markdown. "
            "Its Numerical Cross-Audit engine verifies that every metric in the table matches the manuscript text with one hundred percent fidelity. "
            "Next, the Code Inspector performs Python A S T static analysis to catch subtle data leakage before cross-validation, "
            "verifies deterministic random seeds, and reconciles Methods text parameters with the underlying code."
        )
    },
    {
        "id": "scene3_asset_swapping",
        "title": "Scene 3: Arbitrary Asset Swapping (1:20 - 2:05)",
        "text": (
            "Revising manuscripts upon reviewer comments often requires swapping figures or tables, a tedious and error-prone task. "
            "With O M S's Arbitrary Asset Swapping modal, swapping Table 1 and Table 2 is achieved in one click. "
            "In-text citations, markdown headings, image tags, H T M L anchors, and even document blocks are atomically synchronized. "
            "Combined with our streamlined, clutter-free academic U I, researchers can maintain absolute focus."
        )
    },
    {
        "id": "scene4_export_and_zerotrust",
        "title": "Scene 4: Multi-format Export & Zero-Trust (2:05 - 2:40)",
        "text": (
            "When ready, export directly to Microsoft Word. "
            "High-resolution figures, three-line tables, and A M A formatted citations are natively embedded with standard academic margins. "
            "O M S also generates an Evidence Grounding Certificate stamped with primary literature verification findings and S H A two-fifty-six hashes. "
            "Our zero-trust, client-first architecture guarantees that sensitive clinical data and unpatented intellectual property never leave your machine."
        )
    },
    {
        "id": "scene5_cloudrun_and_closing",
        "title": "Scene 5: 100% Reproducibility & Closing (2:40 - 3:00)",
        "text": (
            "O M S includes an end-to-end demo using the open U C I Heart Disease dataset, "
            "enabling anyone to reproduce every single step in under one minute for free. "
            "Backed by a rock-solid codebase passing all forty-five automated tests with zero bugs, "
            "O M S is live on Google Cloud Run and open source on GitHub. "
            "Empower your scientific rigor and computational reproducibility with OmniManuscript Studio."
        )
    }
]


def generate_audio():
    print("=" * 65)
    print("🎙️ Generating English AI Voiceover for 3-Min Pitch Video")
    print("=" * 65)

    full_texts = []
    for sc in SCENES:
        aiff_file = AUDIO_DIR / f"{sc['id']}.aiff"
        m4a_file = AUDIO_DIR / f"{sc['id']}.m4a"
        print(f"\n▶ Generating {sc['title']}...")
        
        # 1. Generate AIFF using macOS Speech Synthesis
        cmd_say = ["say", "-v", "Samantha", "-r", "175", sc["text"], "-o", str(aiff_file)]
        subprocess.run(cmd_say, check=True)
        
        # 2. Convert to compressed standard AAC m4a
        cmd_conv = ["afconvert", "-f", "m4af", "-d", "aac", str(aiff_file), str(m4a_file)]
        subprocess.run(cmd_conv, check=True)
        
        # Clean up temporary AIFF
        if aiff_file.exists():
            aiff_file.unlink()

        print(f"  ✓ Saved AAC: {m4a_file.name} ({m4a_file.stat().st_size} bytes)")
        full_texts.append(sc["text"])

    # Also generate single concatenated audio
    full_aiff = AUDIO_DIR / "full_pitch_voiceover.aiff"
    full_m4a = AUDIO_DIR / "full_pitch_voiceover.m4a"
    print("\n▶ Generating Full Combined Voiceover (full_pitch_voiceover.m4a)...")
    full_combined_text = "\n\n[[slnc 1000]]\n\n".join(full_texts)
    cmd_say = ["say", "-v", "Samantha", "-r", "175", full_combined_text, "-o", str(full_aiff)]
    subprocess.run(cmd_say, check=True)
    cmd_conv = ["afconvert", "-f", "m4af", "-d", "aac", str(full_aiff), str(full_m4a)]
    subprocess.run(cmd_conv, check=True)
    if full_aiff.exists():
        full_aiff.unlink()
    print(f"  ✓ Saved Full AAC: {full_m4a.name} ({full_m4a.stat().st_size} bytes)")

    print("\n" + "=" * 65)
    print("🎉 All AI Audio Files Successfully Generated in demo/pitch_video/audio/")
    print("=" * 65)


if __name__ == "__main__":
    generate_audio()
