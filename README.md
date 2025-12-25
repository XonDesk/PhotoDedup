# Photo Deduplication Pipeline

A cross-platform toolkit for cleaning up photo libraries before migrating to Google Photos.

## Quick Start

```bash
# 1. Install dependencies
python setup.py

# 2. Run Phase 1 (binary dedup) - see PHASE1_CZKAWKA_GUIDE.md

# 3. Run Phase 2 (semantic dedup)
python phase2_dedup.py /path/to/photos --organize ./review

# 4. Run Phase 3 (content classification)  
python phase3_classify.py /path/to/photos --organize ./review
```

## What Each Phase Does

| Phase | Tool | Purpose | Time (100K photos) |
|-------|------|---------|-------------------|
| 1 | Czkawka | Remove exact duplicates | 10-30 min |
| 2 | `phase2_dedup.py` | Find near-dupes (bursts, edits) | 1-3 hr (CPU) |
| 3 | `phase3_classify.py` | Flag screenshots/whiteboards | 30-60 min |

## Files

- `setup.py` - Interactive dependency installer
- `PHASE1_CZKAWKA_GUIDE.md` - Step-by-step Czkawka usage
- `phase2_dedup.py` - CLIP-based semantic deduplication
- `phase3_classify.py` - Content classification

## Requirements

- Python 3.8+
- ~4GB RAM (8GB+ recommended)
- GPU optional but speeds up Phases 2-3 by 10x

---

## Phase 2: Semantic Deduplication

Finds near-duplicate images using CLIP AI embeddings—catches bursts, resizes, crops, and edits that hash-based tools miss.

### Options

| Option | Default | Effect | When to Change |
|--------|---------|--------|----------------|
| `--threshold` | `0.95` | Similarity required to flag as duplicate (0.0-1.0) | ↓ Lower to 0.90 if missing obvious dupes; ↑ Higher to 0.98 for burst photos only |
| `--organize` | *(none)* | Creates `./duplicates/group_NNNN/` folders with symlinks | Always recommended for easy review |
| `--output` | `phase2_results.json` | JSON file with all duplicate groups | Change if running multiple scans |
| `--model` | `clip-ViT-B-32` | CLIP model variant | Use `clip-ViT-L-14` for higher accuracy (slower) |

### Understanding Threshold

```
0.99  Very strict   — Only nearly-identical images (same photo, minor crop)
0.95  Default       — Catches burst photos, resizes, light edits
0.90  Lenient       — May group similar-but-different photos
0.85  Aggressive    — Will have false positives, review carefully
```

### Example

```bash
# Standard run with review folders
python phase2_dedup.py ~/Photos --threshold 0.95 --organize ./review

# Strict mode for burst detection only
python phase2_dedup.py ~/Photos --threshold 0.98 --organize ./review
```

---

## Phase 3: Content Classification

Automatically identifies and flags "uninteresting" content using CLIP zero-shot classification.

### Detection Categories

| Category | What It Detects |
|----------|-----------------|
| `screenshot` | Phone/computer screenshots, app UIs, web captures |
| `whiteboard` | Whiteboards, blackboards, meeting notes |
| `document` | Paper documents, receipts, scanned text |
| `meme` | Internet memes, images with text overlays |
| `blurry` | Out-of-focus, motion-blurred photos |
| `dark` | Severely underexposed, nearly-black images |
| `keep` | Real photos: people, landscapes, events, food, travel |

### Options

| Option | Default | Effect | When to Change |
|--------|---------|--------|----------------|
| `--confidence` | `0.28` | Minimum score to flag (0.0-1.0) | ↓ Lower to 0.20 to flag more aggressively; ↑ Higher to 0.35 for fewer flags |
| `--organize` | *(none)* | Creates category folders with symlinks | Always recommended for review |
| `--copy` | *(off)* | Copy files instead of symlinks | Use on Windows or for portable review |
| `--output` | `phase3_results.json` | JSON with all classifications | Change if running multiple scans |
| `--model` | `clip-ViT-B-32` | CLIP model variant | Use `clip-ViT-L-14` for higher accuracy |

### Understanding Confidence

The `--confidence` threshold works **inversely** to Phase 2's threshold:

```
0.20  Aggressive  — Flags more images, more false positives
0.28  Default     — Balanced detection
0.35  Conservative — Only high-confidence flags, may miss some
0.40  Minimal     — Very few flags, only obvious cases
```

### Example

```bash
# Standard classification with review folders
python phase3_classify.py ~/Photos --organize ./review

# Aggressive flagging (flag more, review more)
python phase3_classify.py ~/Photos --confidence 0.22 --organize ./review

# Windows-friendly (copies instead of symlinks)
python phase3_classify.py ~/Photos --organize ./review --copy
```

---

## Customization

### Using a Different CLIP Model

Both scripts support `--model` to change the AI model. Trade-offs:

| Model | Speed | Accuracy | Memory |
|-------|-------|----------|--------|
| `clip-ViT-B-32` (default) | Fast | Good | ~1GB |
| `clip-ViT-B-16` | Medium | Better | ~1.5GB |
| `clip-ViT-L-14` | Slow | Best | ~2.5GB |

```bash
python phase2_dedup.py ~/Photos --model clip-ViT-L-14
```

### Adding Custom Categories (Phase 3)

Edit `phase3_classify.py` and modify the `CATEGORIES` dictionary (around line 36):

```python
CATEGORIES = {
    # Add your own category
    "receipt": [
        "a photo of a receipt",
        "a photo of a bill or invoice",
        "a paper receipt from a store",
    ],
    # ... existing categories ...
}
```

Each category needs 2-5 descriptive prompts that CLIP uses for zero-shot classification.

### Adjusting Batch Size (Memory Issues)

If you run out of memory, edit `phase2_dedup.py` line 74:

```python
batch_size: int = 32  # Lower to 8 or 16 for less RAM usage
```

---

## Example Workflow

```bash
# After exporting from Amazon Photos to ~/AmazonPhotos

# Phase 1: Binary dedup with Czkawka GUI (see guide)
# Result: Removes exact copies → ~70K files remain

# Phase 2: Find near-duplicates
python phase2_dedup.py ~/AmazonPhotos --threshold 0.95 --organize ./review

# Phase 3: Classify content  
python phase3_classify.py ~/AmazonPhotos --organize ./review

# Review ./review folders, delete unwanted files
# Upload remaining photos to Google Photos
```
