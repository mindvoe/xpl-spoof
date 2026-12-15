#!/usr/bin/env python3
"""
Create Magisk/KernelSU installable ZIP for XPL Zygisk Module
"""
import os
import zipfile
import shutil
from pathlib import Path

def create_install_zip():
    project_root = Path(__file__).parent
    out_dir = project_root / "out"
    module_dir = out_dir / "module"
    lib_dir = module_dir / "lib" / "arm64-v8a"
    
    # Create module structure
    module_dir.mkdir(parents=True, exist_ok=True)
    lib_dir.mkdir(parents=True, exist_ok=True)
    
    # Copy module.prop to module dir (for building)
    shutil.copy2(project_root / "module.prop", module_dir / "module.prop")
    
    # Check for built library
    build_lib = project_root / "build" / "xpl-spoof.so"
    if not build_lib.exists():
        build_lib = project_root / "build" / "libxpl-spoof.so"
    if not build_lib.exists():
        print("WARNING: No compiled library found at build/xpl-spoof.so")
        print("Creating placeholder - replace with actual build!")
        (lib_dir / "xpl-spoof.so").write_bytes(b"PLACEHOLDER - BUILD REQUIRED")
    else:
        shutil.copy2(build_lib, lib_dir / "xpl-spoof.so")
        print(f"Copied library: {build_lib}")
    
    # Create zip with CORRECT Magisk structure:
    # module.prop at root, lib/arm64-v8a/xpl-spoof.so
    zip_path = out_dir / "XPL-Spoof-v1.0.0.zip"
    if zip_path.exists():
        zip_path.unlink()
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        # module.prop at ZIP root
        zf.write(module_dir / "module.prop", "module.prop")
        # library at lib/arm64-v8a/xpl-spoof.so
        zf.write(lib_dir / "xpl-spoof.so", "lib/arm64-v8a/xpl-spoof.so")
    
    print(f"\nInstall ZIP created: {zip_path}")
    print(f"Size: {zip_path.stat().st_size / 1024:.1f} KB")
    
    # Verify structure
    print("\nZIP contents:")
    with zipfile.ZipFile(zip_path, 'r') as zf:
        for info in zf.infolist():
            print(f"  {info.filename} ({info.file_size} bytes)")
    
    print("\nTo install:")
    print("  1. Transfer ZIP to device")
    print("  2. Install via Magisk app > Modules > Install from file")
    print("  3. Reboot")
    print("\nOr via KernelSU app > Modules > Install")
    print("\nWeb UI will be at: http://localhost:8080")

if __name__ == "__main__":
    create_install_zip()