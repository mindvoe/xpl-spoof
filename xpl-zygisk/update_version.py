#!/usr/bin/env python3
"""
Update module.prop version from git tag
"""
import re
import sys
from pathlib import Path

def update_version(tag: str):
    """Update module.prop with version from tag"""
    module_prop = Path("module.prop")
    if not module_prop.exists():
        print("module.prop not found")
        return False
    
    content = module_prop.read_text()
    
    # Extract version from tag (v1.0.0 -> 1.0.0)
    version = tag.lstrip('v')
    
    # Update version and versionCode
    content = re.sub(r'version=.*', f'version={version}', content)
    # Increment versionCode based on version
    version_parts = list(map(int, version.split('.')))
    version_code = version_parts[0] * 10000 + version_parts[1] * 100 + version_parts[2]
    content = re.sub(r'versionCode=.*', f'versionCode={version_code}', content)
    
    module_prop.write_text(content)
    print(f"Updated module.prop: version={version}, versionCode={version_code}")
    return True

if __name__ == "__main__":
    if len(sys.argv) > 1:
        update_version(sys.argv[1])
    else:
        # Try to get from git
        import subprocess
        try:
            tag = subprocess.check_output(["git", "describe", "--tags", "--abbrev=0"], text=True).strip()
            update_version(tag)
        except:
            print("Usage: python update_version.py <tag>")
            sys.exit(1)