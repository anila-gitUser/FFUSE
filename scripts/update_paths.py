#!/usr/bin/env python3
"""
Update hardcoded paths from /home/anila to use portable paths
"""

import argparse
from pathlib import Path
import re


def update_python_file(file_path, project_root, dry_run=False):
    """Update hardcoded paths in Python files"""
    with open(file_path, 'r') as f:
        content = f.read()
    
    original_content = content
    changes = []
    
    # Replace hardcoded /home/anila/test_results with imports from config
    if str(get_test_results_dir()) in content:
        # Add import statement if not present
        if "from config.paths import" not in content:
            lines = content.split('\n')
            import_line = "from config.paths import get_test_results_dir, get_merged_results_path"
            
            # Insert after existing imports (docstrings, then imports)
            insert_pos = 0
            for i, line in enumerate(lines):
                if line.strip().startswith('import ') or line.strip().startswith('from '):
                    insert_pos = i + 1
                elif line.strip().startswith('"""') or line.strip().startswith('#'):
                    continue
                elif len(lines) > i + 1 and (lines[i+1].strip().startswith('import ') or lines[i+1].strip().startswith('from ')):
                    continue
                else:
                    break
            
            lines.insert(insert_pos, import_line)
            content = '\n'.join(lines)
            changes.append(f"Added import statement")
        
        # Replace function calls
        content = re.sub(
            r'"/home/anila/test_results/test_results_merged\.json"',
            'str(get_merged_results_path())',
            content
        )
        content = re.sub(
            r'str(get_test_results_dir())',
            'str(get_test_results_dir())',
            content
        )
        changes.append("Updated test_results paths")
    
    # Replace hardcoded /home/anila/fuse_mount_test
    if str(get_fuse_mount_path()) in content:
        if "from config.paths import" not in content:
            lines = content.split('\n')
            if "from config.paths import get_fuse_mount_path" not in content:
                import_line = "from config.paths import get_fuse_mount_path"
                # Find insert position after existing imports
                insert_pos = 0
                for i, line in enumerate(lines):
                    if line.strip().startswith('import ') or line.strip().startswith('from '):
                        insert_pos = i + 1
                lines.insert(insert_pos, import_line)
                content = '\n'.join(lines)
                changes.append(f"Added import for get_fuse_mount_path")
        
        content = content.replace(
            'str(get_fuse_mount_path())',
            'str(get_fuse_mount_path())'
        )
        changes.append("Updated FUSE mount path")
    
    # Replace project root references
    if str(get_project_root()) in content:
        if "from config.paths import" not in content:
            lines = content.split('\n')
            import_line = "from config.paths import get_project_root"
            insert_pos = 0
            for i, line in enumerate(lines):
                if line.strip().startswith('import ') or line.strip().startswith('from '):
                    insert_pos = i + 1
            lines.insert(insert_pos, import_line)
            content = '\n'.join(lines)
            changes.append(f"Added import for get_project_root")
        
        content = content.replace(
            'str(get_project_root())',
            'str(get_project_root())'
        )
        changes.append("Updated project root path")
    
    # Replace sys.path manipulations that use hardcoded paths
    if 'sys.path.insert(0, str(Path(str(get_project_root())).resolve())' in content:
        content = content.replace(
            'sys.path.insert(0, str(Path(str(get_project_root())).resolve())',
            'sys.path.insert(0, str(get_project_root())'
        )
        changes.append("Updated sys.path manipulation")
    
    if content != original_content:
        if dry_run:
            print(f"Would update: {file_path}")
            for change in changes:
                print(f"  - {change}")
            return True
        else:
            with open(file_path, 'w') as f:
                f.write(content)
            print(f"Updated: {file_path}")
            for change in changes:
                print(f"  - {change}")
            return True
    return False


def update_markdown_file(file_path, project_root, dry_run=False):
    """Update hardcoded paths in markdown files"""
    with open(file_path, 'r') as f:
        content = f.read()
    
    original_content = content
    changes = []
    
    # Replace file paths in code blocks and examples
    if "/home/anila" in content:
        # In markdown, we typically just update the paths to use relative paths or placeholders
        # For technical documentation, keeping absolute paths might be intentional
        
        # Replace in code blocks with environment variable suggestion
        content = re.sub(
            r'/home/anila/test_results',
            '$FAULT_INJECTION_RESULTS_DIR (default: ./test_results)',
            content
        )
        
        content = re.sub(
            r'/home/anila/fuse_mount_test',
            '$FAULT_INJECTION_MOUNT_DIR (default: /tmp/fuse_mount_test)',
            content
        )
        
        changes.append("Updated absolute paths to use environment variables")
    
    if content != original_content:
        if dry_run:
            print(f"Would update: {file_path}")
            for change in changes:
                print(f"  - {change}")
            return True
        else:
            with open(file_path, 'w') as f:
                f.write(content)
            print(f"Updated: {file_path}")
            for change in changes:
                print(f"  - {change}")
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description='Update hardcoded paths to be portable')
    parser.add_argument('--dry-run', action='store_true', help='Show changes without modifying files')
    parser.add_argument('--project-root', type=str, 
                       default=str(Path(__file__).parent.parent),
                       help='Project root directory')
    parser.add_argument('--file-types', nargs='+', 
                       default=['.py', '.md', '.sh', '.json'],
                       help='File types to update')
    
    args = parser.parse_args()
    
    project_root = Path(args.project_root)
    
    print(f"Scanning {project_root} for hardcoded /home/anila paths...")
    print(f"File types: {args.file_types}")
    if args.dry_run:
        print("(DRY RUN - no files will be modified)")
    print()
    
    total_files = 0
    updated_files = 0
    
    for file_type in args.file_types:
        pattern = f"**/*{file_type}"
        for file_path in project_root.rglob(pattern):
            # Skip .venv, .git, __pycache__, and node_modules
            if any(skip in str(file_path) for skip in ['.venv', '.git', '__pycache__', 'node_modules', '.pytest_cache']):
                continue
            
            total_files += 1
            
            if file_type == '.py':
                if update_python_file(file_path, project_root, args.dry_run):
                    updated_files += 1
            elif file_type == '.md':
                if update_markdown_file(file_path, project_root, args.dry_run):
                    updated_files += 1
            else:
                # For other file types, just mention them
                with open(file_path, 'r') as f:
                    if '/home/anila' in f.read():
                        print(f"Found hardcoded path in: {file_path}")
                        updated_files += 1
    
    print()
    print(f"Summary: Scanned {total_files} files, would update {updated_files} files" if args.dry_run else f"Summary: Updated {updated_files} out of {total_files} files")


if __name__ == '__main__':
    main()