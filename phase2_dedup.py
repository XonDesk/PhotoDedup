#!/usr/bin/env python3
"""
Phase 2: Semantic Deduplication using CLIP
Finds near-duplicate images (bursts, resizes, edits) using AI embeddings.

Usage:
    python phase2_dedup.py /path/to/photos
    python phase2_dedup.py /path/to/photos --threshold 0.95
    python phase2_dedup.py /path/to/photos --output duplicates.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple
import hashlib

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

# Cache for embeddings
CACHE_FILE = "embeddings_cache.json"


def get_image_files(directory: Path) -> List[Path]:
    """Find all image files in directory."""
    files = []
    for ext in IMAGE_EXTENSIONS:
        files.extend(directory.glob(f"**/*{ext}"))
        files.extend(directory.glob(f"**/*{ext.upper()}"))
    return sorted(set(files))


def file_hash(path: Path) -> str:
    """Quick hash for cache invalidation."""
    stat = path.stat()
    return hashlib.md5(f"{path}:{stat.st_size}:{stat.st_mtime}".encode()).hexdigest()[:16]


def load_cache(cache_path: Path) -> Dict:
    """Load embedding cache from disk."""
    if cache_path.exists():
        try:
            with open(cache_path, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_cache(cache: Dict, cache_path: Path) -> None:
    """Save embedding cache to disk."""
    with open(cache_path, "w") as f:
        json.dump(cache, f)


def generate_embeddings(
    image_files: List[Path],
    model: SentenceTransformer,
    cache_path: Path,
    batch_size: int = 32
) -> Dict[str, List[float]]:
    """Generate CLIP embeddings for all images with caching."""
    
    cache = load_cache(cache_path)
    embeddings = {}
    to_process = []
    
    # Check which files need processing
    for img_path in image_files:
        key = str(img_path)
        fhash = file_hash(img_path)
        
        if key in cache and cache[key].get("hash") == fhash:
            embeddings[key] = cache[key]["embedding"]
        else:
            to_process.append(img_path)
    
    print(f"Found {len(embeddings)} cached embeddings, {len(to_process)} need processing")
    
    if to_process:
        print("Generating embeddings (this may take a while)...")
        
        for i in tqdm(range(0, len(to_process), batch_size), desc="Processing batches"):
            batch_paths = to_process[i:i + batch_size]
            batch_images = []
            valid_paths = []
            
            for img_path in batch_paths:
                try:
                    img = Image.open(img_path).convert("RGB")
                    batch_images.append(img)
                    valid_paths.append(img_path)
                except Exception as e:
                    print(f"\n  ⚠ Skipping {img_path.name}: {e}")
            
            if batch_images:
                batch_embeddings = model.encode(batch_images, show_progress_bar=False)
                
                for path, emb in zip(valid_paths, batch_embeddings):
                    key = str(path)
                    emb_list = emb.tolist()
                    embeddings[key] = emb_list
                    cache[key] = {"hash": file_hash(path), "embedding": emb_list}
        
        # Save updated cache
        save_cache(cache, cache_path)
        print(f"Cache saved to {cache_path}")
    
    return embeddings


def find_duplicates(
    embeddings: Dict[str, List[float]],
    threshold: float = 0.95
) -> List[List[str]]:
    """Find groups of similar images based on embedding similarity."""
    
    paths = list(embeddings.keys())
    vectors = np.array([embeddings[p] for p in paths])
    
    print(f"Computing similarity matrix for {len(paths)} images...")
    similarity_matrix = cosine_similarity(vectors)
    
    # Find duplicate groups using Union-Find
    parent = list(range(len(paths)))
    
    def find(x):
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]
    
    def union(x, y):
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py
    
    # Group similar images
    print(f"Finding duplicates with threshold {threshold}...")
    for i in tqdm(range(len(paths)), desc="Grouping"):
        for j in range(i + 1, len(paths)):
            if similarity_matrix[i][j] >= threshold:
                union(i, j)
    
    # Collect groups
    groups: Dict[int, List[str]] = {}
    for i, path in enumerate(paths):
        root = find(i)
        if root not in groups:
            groups[root] = []
        groups[root].append(path)
    
    # Filter to only groups with duplicates
    duplicate_groups = [g for g in groups.values() if len(g) > 1]
    
    return duplicate_groups


def organize_duplicates(
    duplicate_groups: List[List[str]],
    output_dir: Path
) -> None:
    """Create folder structure with duplicate groups for review."""
    
    dupes_dir = output_dir / "duplicates"
    dupes_dir.mkdir(parents=True, exist_ok=True)
    
    for i, group in enumerate(duplicate_groups, 1):
        group_dir = dupes_dir / f"group_{i:04d}"
        group_dir.mkdir(exist_ok=True)
        
        # Create symlinks to original files
        for path in group:
            src = Path(path)
            dst = group_dir / src.name
            
            # Handle name collisions
            counter = 1
            while dst.exists():
                dst = group_dir / f"{src.stem}_{counter}{src.suffix}"
                counter += 1
            
            try:
                dst.symlink_to(src.resolve())
            except OSError:
                # Windows may require admin for symlinks, copy instead
                import shutil
                shutil.copy2(src, dst)


def main():
    parser = argparse.ArgumentParser(
        description="Find near-duplicate images using CLIP embeddings"
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="Directory containing images to scan"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.95,
        help="Similarity threshold (0.0-1.0). Higher = stricter. Default: 0.95"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("phase2_results.json"),
        help="Output JSON file for duplicate groups"
    )
    parser.add_argument(
        "--organize",
        type=Path,
        default=None,
        help="Create folder structure with duplicate groups for review"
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
    print("  Phase 2: Semantic Deduplication")
    print("=" * 60)
    print(f"Directory: {args.directory}")
    print(f"Threshold: {args.threshold}")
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
    print("(First run downloads ~350MB model)")
    model = SentenceTransformer(args.model)
    
    # Generate embeddings
    cache_path = args.directory / CACHE_FILE
    embeddings = generate_embeddings(image_files, model, cache_path)
    
    # Find duplicates
    duplicate_groups = find_duplicates(embeddings, args.threshold)
    
    # Results
    print("\n" + "=" * 60)
    print("  Results")
    print("=" * 60)
    print(f"Total images scanned: {len(image_files)}")
    print(f"Duplicate groups found: {len(duplicate_groups)}")
    
    total_dupes = sum(len(g) - 1 for g in duplicate_groups)  # -1 to keep one per group
    print(f"Images that could be removed: {total_dupes}")
    
    # Save results
    results = {
        "threshold": args.threshold,
        "total_images": len(image_files),
        "duplicate_groups": len(duplicate_groups),
        "removable_images": total_dupes,
        "groups": duplicate_groups
    }
    
    with open(args.output, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {args.output}")
    
    # Organize if requested
    if args.organize:
        print(f"\nOrganizing duplicates into: {args.organize}")
        organize_duplicates(duplicate_groups, args.organize)
        print(f"Review duplicates in: {args.organize}/duplicates/")
    
    print("\n" + "-" * 60)
    print("Next steps:")
    print("  1. Review the duplicate groups in the JSON or organized folders")
    print("  2. Delete unwanted duplicates (keep highest quality)")
    print("  3. Run Phase 3: python phase3_classify.py --help")
    print("-" * 60)


if __name__ == "__main__":
    main()
