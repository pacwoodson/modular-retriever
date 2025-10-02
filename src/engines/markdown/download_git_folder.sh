#!/bin/bash

# Simple script to download a specific folder from a Git repository
# Usage: ./download_git_folder.sh <repository_url> <folder_path> [local_directory]

set -e

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Show usage
if [ $# -lt 2 ]; then
    echo "Usage: $0 <repository_url> <folder_path> [local_directory]"
    echo ""
    echo "Example:"
    echo "  $0 https://github.com/betaflight/betaflight.com docs/wiki/guides/current ./data/markdown"
    exit 1
fi

REPO_URL="$1"
FOLDER_PATH="$2"
LOCAL_DIR="${3:-./downloaded_files}"

print_info "Downloading $FOLDER_PATH from $REPO_URL to $LOCAL_DIR"

# Create temporary directory
TEMP_DIR="./temp_$(date +%s)"
mkdir -p "$TEMP_DIR"
cd "$TEMP_DIR"

# Clone with sparse checkout
print_info "Cloning repository..."
git clone --no-checkout --depth 1 "$REPO_URL" .

# Enable sparse checkout
print_info "Setting up sparse checkout for: $FOLDER_PATH"
git sparse-checkout init --cone
git sparse-checkout set "$FOLDER_PATH"

# Checkout the files
print_info "Checking out files..."
git checkout

# Check if folder exists and copy files
if [ -d "$FOLDER_PATH" ]; then
    print_info "Found folder: $FOLDER_PATH"
    
    # Create local directory
    mkdir -p "../$LOCAL_DIR"
    
    # Copy files
    print_info "Copying files..."
    cp -r "$FOLDER_PATH"/* "../$LOCAL_DIR/" 2>/dev/null || cp -r "$FOLDER_PATH"/. "../$LOCAL_DIR/" 2>/dev/null || true
    
    # Count and show files
    FILE_COUNT=$(find "../$LOCAL_DIR" -type f | wc -l)
    print_success "Downloaded $FILE_COUNT files to $LOCAL_DIR"
    
    # Show first few files
    if [ "$FILE_COUNT" -gt 0 ]; then
        print_info "Files downloaded:"
        find "../$LOCAL_DIR" -type f | head -10 | while read -r file; do
            echo "  $(basename "$file")"
        done
        if [ "$FILE_COUNT" -gt 10 ]; then
            echo "  ... and $((FILE_COUNT - 10)) more files"
        fi
    fi
else
    print_error "Folder '$FOLDER_PATH' not found"
    print_info "Available folders:"
    ls -la
    exit 1
fi

# Cleanup
cd ..
rm -rf "$TEMP_DIR"

print_success "Download completed! Files are in: $LOCAL_DIR" 
