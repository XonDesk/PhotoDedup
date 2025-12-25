#!/usr/bin/env python3
"""
Phase 3: Content Classification using CLIP
Identifies screenshots, whiteboards, memes, and low-quality images.

Usage:
    python phase3_classify.py /path/to/photos
    python phase3_classify.py /path/to/photos --organize ./review
    python phase3_classify.py /path/to/photos --confidence 0.30
"""

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict

try:
    from PIL import Image
    from sentence_transformers import SentenceTransformer
    from sklearn.metrics.pairwise import cosine_similarity
    from tqdm import tqdm
    import numpy as np
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Run 'python setup.py' first to install required packages.")
    sys.exit(1)


# Supported image extensions
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic", ".heif"}

# Classification categories
CATEGORIES = {
    "screenshot": [
        "a screenshot of a phone screen",
        "a screenshot of a computer screen",
        "a screenshot of a mobile app",
        "a screenshot of a website",
        "a screen capture with user interface elements",
    ],
    "whiteboard": [
        "a photo of a whiteboard with writing",
        "a photo of a blackboard with chalk writing",
        "handwritten notes on a board",
        "a meeting room whiteboard with diagrams",
    ],
    "document": [
        "a photo of a document or paper",
        "a photo of a receipt",
        "a scanned document",
        "a photo of printed text",
    ],
    "meme": [
        "an internet meme with text overlay",
        "a funny image with caption text",
        "a reaction image or meme",
    ],
    "blurry": [
        "a blurry out of focus photograph",
        "an unfocused blurry image",
        "a motion blurred photograph",
    ],
    "dark": [
        "a very dark underexposed photograph",
        "an extremely dark image where you can barely see anything",
        "a nighttime photo that is too dark",
    ],
    "keep": [
        "a clear photograph of people",
        "a landscape or nature photograph",
        "a well-lit photograph of a scene",
        "a portrait photograph",
        "a travel or vacation photo",
        "a photograph of food",
        "a photograph of an event or celebration",
    ],
}


def get_image_files(directory: Path) -> List[Path]:
    """Find all image files in directory."""
    files = []
    for ext in IMAGE_EXTENSIONS:
        files.extend(directory.glob(f"**/*{ext}"))
        files.extend(directory.glob(f"**/*{ext.upper()}"))
    return sorted(set(files))


def classify_images(
    image_files: List[Path],
    model: SentenceTransformer,
    confidence_threshold: float = 0.28
) -> Dict[str, Dict]:
    """Classify images into categories using CLIP."""
    
    # Pre-encode all category prompts
    print("Encoding category descriptions...")
    category_embeddings = {}
    for category, prompts in CATEGORIES.items():
        embeddings = model.encode(prompts)
        # Use average of all prompts for the category
        category_embeddings[category] = np.mean(embeddings, axis=0)
    
    category_names = list(category_embeddings.keys())
    category_vectors = np.array([category_embeddings[c] for c in category_names])
    
    results = {}
    
    print("Classifying images...")
    for img_path in tqdm(image_files, desc="Classifying"):
        try:
            img = Image.open(img_path).convert("RGB")
            img_embedding = model.encode(img)
            
            # Compare to all categories
            similarities = cosine_similarity([img_embedding], category_vectors)[0]
            
            best_idx = np.argmax(similarities)
            best_category = category_names[best_idx]
            best_score = float(similarities[best_idx])
            
            # If confidence is below threshold or "keep" wins, mark as keep
            if best_score < confidence_threshold or best_category == "keep":
                final_category = "keep"
            else:
                final_category = best_category
            
            results[str(img_path)] = {
                "category": final_category,
                "confidence": best_score,
                "all_scores": {
                    cat: float(similarities[i]) 
                    for i, cat in enumerate(category_names)
                }
            }
            
        except Exception as e:
            results[str(img_path)] = {
                "category": "error",
                "confidence": 0.0,
                "error": str(e)
            }
    
    return results


def organize_by_category(
    results: Dict[str, Dict],
    output_dir: Path,
    use_symlinks: bool = True
) -> None:
    """Organize images into folders by category for review."""
    
    # Group by category
    by_category = defaultdict(list)
    for path, info in results.items():
        by_category[info["category"]].append((path, info["confidence"]))
    
    # Create category folders
    for category, files in by_category.items():
        cat_dir = output_dir / category
        cat_dir.mkdir(parents=True, exist_ok=True)
        
        # Sort by confidence (highest first)
        files.sort(key=lambda x: x[1], reverse=True)
        
        for path, confidence in files:
            src = Path(path)
            # Prefix with confidence score for easy sorting
            dst = cat_dir / f"{confidence:.2f}_{src.name}"
            
            # Handle collisions
            counter = 1
            while dst.exists():
                dst = cat_dir / f"{confidence:.2f}_{src.stem}_{counter}{src.suffix}"
                counter += 1
            
            try:
                if use_symlinks:
                    dst.symlink_to(src.resolve())
                else:
                    shutil.copy2(src, dst)
            except OSError:
                # Fallback to copy if symlinks fail
                shutil.copy2(src, dst)


def print_summary(results: Dict[str, Dict]) -> None:
    """Print classification summary."""
    
    # Count by category
    counts = defaultdict(int)
    for info in results.values():
        counts[info["category"]] += 1
    
    total = len(results)
    
    print("\n" + "=" * 60)
    print("  Classification Summary")
    print("=" * 60)
    print(f"{'Category':<15} {'Count':>8} {'Percent':>10}")
    print("-" * 35)
    
    # Sort: keep last, others by count
    sorted_cats = sorted(
        counts.items(),
        key=lambda x: (x[0] == "keep", x[1]),
        reverse=True
    )
    
    for category, count in sorted_cats:
        pct = count / total * 100
        marker = "  ←" if category != "keep" else ""
        print(f"{category:<15} {count:>8} {pct:>9.1f}%{marker}")
    
    print("-" * 35)
    print(f"{'TOTAL':<15} {total:>8}")
    
    # Flagged for review
    flagged = sum(c for cat, c in counts.items() if cat not in ("keep", "error"))
    print(f"\n⚠ Flagged for review: {flagged} images ({flagged/total*100:.1f}%)")


def main():
    parser = argparse.ArgumentParser(
        description="Classify images to identify screenshots, whiteboards, and low-quality photos"
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="Directory containing images to classify"
    )
    parser.add_argument(
        "--confidence",
        type=float,
        default=0.28,
        help="Minimum confidence to flag an image. Lower = more aggressive. Default: 0.28"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("phase3_results.json"),
        help="Output JSON file with classifications"
    )
    parser.add_argument(
        "--organize",
        type=Path,
        default=None,
        help="Create folder structure organized by category for review"
    )
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Copy files instead of creating symlinks when organizing"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="clip-ViT-B-32",
        help="CLIP model to use. Default: clip-ViT-B-32"
    )
    
    args = parser.parse_args()
    
    if not args.directory.exists():
        print(f"Error: Directory not found: {args.directory}")
        sys.exit(1)
    
    print("=" * 60)
    print("  Phase 3: Content Classification")
    print("=" * 60)
    print(f"Directory: {args.directory}")
    print(f"Confidence threshold: {args.confidence}")
    print()
    
    print("Categories to detect:")
    for cat in CATEGORIES:
        if cat != "keep":
            print(f"  • {cat}")
    print()
    
    # Find images
    print("Scanning for images...")
    image_files = get_image_files(args.directory)
    print(f"Found {len(image_files)} images")
    
    if not image_files:
        print("No images found!")
        sys.exit(0)
    
    # Load model
    print(f"\nLoading CLIP model ({args.model})...")
    model = SentenceTransformer(args.model)
    
    # Classify
    results = classify_images(image_files, model, args.confidence)
    
    # Print summary
    print_summary(results)
    
    # Save results
    output_data = {
        "confidence_threshold": args.confidence,
        "total_images": len(image_files),
        "classifications": results
    }
    
    with open(args.output, "w") as f:
        json.dump(output_data, f, indent=2)
    print(f"\nResults saved to: {args.output}")
    
    # Organize if requested
    if args.organize:
        print(f"\nOrganizing images by category into: {args.organize}")
        organize_by_category(results, args.organize, use_symlinks=not args.copy)
        print("Review the category folders, then delete unwanted images.")
    
    print("\n" + "-" * 60)
    print("Next steps:")
    print("  1. Review flagged categories (screenshot, whiteboard, etc.)")
    print("  2. Delete unwanted images from those categories")
    print("  3. Upload remaining 'keep' images to Google Photos")
    print("-" * 60)


if __name__ == "__main__":
    main()
