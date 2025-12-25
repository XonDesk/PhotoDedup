# Phase 1: Czkawka Binary Deduplication Guide

> Fast removal of exact duplicate files using Czkawka

## Installation

| Platform | Method |
|----------|--------|
| **Windows** | [Download `.exe`](https://github.com/qarmin/czkawka/releases) → Run `czkawka_gui.exe` |
| **macOS** | `brew install czkawka` or download `.dmg` from releases |
| **Linux** | `flatpak install flathub com.github.qarmin.czkawka` |

## Step-by-Step Usage

### 1. Launch Czkawka GUI
- Windows: Run the `.exe`
- macOS: Run from Applications or `czkawka_gui` in terminal
- Linux: Launch from applications menu

### 2. Configure Search
1. Click **"Duplicate Files"** tab (left sidebar)
2. Click **"Add"** under "Included Directories" → Select your Amazon Photos export folder
3. Under "Excluded Directories" → Add any system folders you want to skip

### 3. Set Options
| Option | Recommended Setting |
|--------|---------------------|
| **Minimal File Size** | 10 KB (skips tiny thumbnails) |
| **Hash Type** | XXHash (faster) or Blake3 |
| **Check Method** | Hash |

### 4. Run Scan
1. Click **"Search"** (bottom toolbar)
2. Wait for scan to complete (10-30 min for 100K files)

### 5. Review Results
Results show groups of identical files. For each group:
- **Green** = The file Czkawka suggests keeping
- **Red** = Suggested for deletion

### 6. Select Files to Delete
Use these toolbar buttons:
| Button | What it does |
|--------|--------------|
| **Select All Except Oldest** | Keeps oldest by date, deletes rest |
| **Select All Except Newest** | Keeps newest, deletes rest |
| **Select One in Each Group** | Keeps one random per group |

> ⚠️ **Recommendation**: Use "Select All Except Oldest" to preserve original files

### 7. Delete
1. Review selections (red = will be deleted)
2. Click **"Delete"** in toolbar
3. Choose: **Move to Trash** (safer) or **Delete permanently**

## Post-Cleanup

After Czkawka finishes:
- Note how many files were removed
- Your remaining files are ready for **Phase 2** (semantic deduplication)

## Expected Results

| Metric | Typical Value |
|--------|---------------|
| **Scan time** | 10-30 minutes |
| **Duplicates found** | 20-30% of library |
| **Files remaining** | 70-80K (from 100K) |
