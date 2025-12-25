#!/usr/bin/env python3
"""
Setup Script for Photo Deduplication Pipeline
Installs all required dependencies with user prompts.

Usage:
    python setup.py
"""

import subprocess
import sys
import platform


def print_header(text: str) -> None:
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")


def prompt_yes_no(question: str, default: bool = True) -> bool:
    """Prompt user for yes/no response."""
    default_str = "Y/n" if default else "y/N"
    response = input(f"{question} [{default_str}]: ").strip().lower()
    if not response:
        return default
    return response in ("y", "yes")


def check_python_version() -> bool:
    """Verify Python version is 3.8+."""
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro} detected")
        return True
    else:
        print(f"✗ Python 3.8+ required, found {version.major}.{version.minor}")
        return False


def install_package(package: str, description: str) -> bool:
    """Install a pip package with user confirmation."""
    print(f"\n📦 {package}")
    print(f"   {description}")
    
    if not prompt_yes_no("   Install this package?"):
        print("   Skipped.")
        return False
    
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", package],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT
        )
        print(f"   ✓ {package} installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ✗ Failed to install {package}: {e}")
        return False


def main():
    print_header("Photo Deduplication Pipeline - Setup")
    
    print("This script will install the Python packages needed for:")
    print("  • Phase 2: Semantic deduplication (finding near-duplicates)")
    print("  • Phase 3: Content classification (detecting screenshots, etc.)")
    print()
    print(f"Platform: {platform.system()} {platform.release()}")
    
    # Check Python version
    if not check_python_version():
        print("\nPlease install Python 3.8 or later and try again.")
        sys.exit(1)
    
    print_header("Required Packages")
    
    packages = [
        ("Pillow", "Image loading and processing"),
        ("sentence-transformers", "CLIP model for semantic image understanding"),
        ("scikit-learn", "Similarity calculations (cosine distance)"),
        ("tqdm", "Progress bars for long operations"),
    ]
    
    installed = []
    skipped = []
    
    for package, description in packages:
        if install_package(package, description):
            installed.append(package)
        else:
            skipped.append(package)
    
    # Optional: imagededup (alternative to CLIP)
    print_header("Optional Packages")
    
    print("📦 imagededup")
    print("   Alternative deduplication using MobileNet CNN.")
    print("   Faster but less accurate than CLIP for semantic similarity.")
    print("   Note: Requires TensorFlow (large download, ~500MB)")
    
    if prompt_yes_no("   Install imagededup? (optional)", default=False):
        if install_package("imagededup", "CNN-based image deduplication"):
            installed.append("imagededup")
    else:
        print("   Skipped (you can install later with: pip install imagededup)")
    
    # Summary
    print_header("Setup Complete")
    
    if installed:
        print("✓ Installed packages:")
        for pkg in installed:
            print(f"    • {pkg}")
    
    if skipped:
        print("\n⚠ Skipped packages (required for full functionality):")
        for pkg in skipped:
            print(f"    • {pkg}")
        print("\n  To install later: pip install " + " ".join(skipped))
    
    print("\n" + "-" * 60)
    print("Next steps:")
    print("  1. Run Phase 1: Use Czkawka (see PHASE1_CZKAWKA_GUIDE.md)")
    print("  2. Run Phase 2: python phase2_dedup.py --help")
    print("  3. Run Phase 3: python phase3_classify.py --help")
    print("-" * 60 + "\n")


if __name__ == "__main__":
    main()
