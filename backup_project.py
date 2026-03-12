import shutil
import os
import sys

# Source is the parent directory of the current project
# C:\Users\benja\OneDrive\Documents\Python
SOURCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Destination
DEST_ROOT = r"D:\Python"

def ignore_patterns(path, names):
    # Ignore venv, .git, and __pycache__ to save space and time
    ignore_list = []
    if 'venv' in names:
        ignore_list.append('venv')
    if '.git' in names:
        ignore_list.append('.git')
    if '.idea' in names:
        ignore_list.append('.idea')
    if 'node_modules' in names:
        ignore_list.append('node_modules')
    
    # Also ignore compiled python files
    ignore_list.extend([n for n in names if n == '__pycache__' or n.endswith('.pyc')])
    
    return ignore_list

def main():
    print(f"Backing up ALL projects from: {SOURCE_ROOT}")
    print(f"To Destination: {DEST_ROOT}")
    
    if not os.path.exists(DEST_ROOT):
        try:
            os.makedirs(DEST_ROOT)
            print(f"Created root directory: {DEST_ROOT}")
        except Exception as e:
            print(f"Error creating destination root: {e}")
            return

    # List all items in the source root
    try:
        items = os.listdir(SOURCE_ROOT)
    except Exception as e:
        print(f"Error listing source directory: {e}")
        return

    for item in items:
        source_item = os.path.join(SOURCE_ROOT, item)
        dest_item = os.path.join(DEST_ROOT, item)
        
        # Skip files in the root Python folder, only copy directories (projects)
        if not os.path.isdir(source_item):
            continue
            
        print(f"\nProcessing project: {item}...")
        
        if os.path.exists(dest_item):
            print(f"  - Removing existing backup at {dest_item}...")
            try:
                shutil.rmtree(dest_item)
            except Exception as e:
                print(f"  - Error removing existing backup: {e}")
                continue

        print(f"  - Copying to {dest_item}...")
        try:
            shutil.copytree(source_item, dest_item, ignore=ignore_patterns)
            print(f"  - Success!")
        except Exception as e:
            print(f"  - Error copying {item}: {e}")

    print("\nAll backups complete!")

if __name__ == "__main__":
    main()
