#!/bin/bash
# Build script for XPL Zygisk Module

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${PROJECT_DIR}/build"
ANDROID_NDK="${ANDROID_NDK_HOME:-$HOME/Android/Sdk/ndk/25.2.9519653}"

echo "Building XPL Zygisk Module..."
echo "Project: ${PROJECT_DIR}"
echo "NDK: ${ANDROID_NDK}"

# Clean and create build directory
rm -rf "${BUILD_DIR}"
mkdir -p "${BUILD_DIR}"
cd "${BUILD_DIR}"

# Configure with CMake
cmake \
    -DCMAKE_TOOLCHAIN_FILE="${ANDROID_NDK}/build/cmake/android.toolchain.cmake" \
    -DANDROID_ABI=arm64-v8a \
    -DANDROID_PLATFORM=android-26 \
    -DCMAKE_BUILD_TYPE=Release \
    "${PROJECT_DIR}/src/cpp"

# Build
cmake --build . --config Release -- -j$(nproc)

echo ""
echo "Build complete!"
echo "Library: ${BUILD_DIR}/libxpl-spoof.so"
echo ""
echo "To install:"
echo "  1. Copy libxpl-spoof.so to Magisk module: /data/adb/modules/xpl-spoof/lib/arm64-v8a/libxpl-spoof.so"
echo "  2. Copy module.prop to /data/adb/modules/xpl-spoof/module.prop"
echo "  3. Reboot or restart Zygisk in Magisk app"