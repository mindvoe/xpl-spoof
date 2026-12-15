@echo off
REM Build script for XPL Zygisk Module (Windows)

set PROJECT_DIR=%~dp0
set BUILD_DIR=%PROJECT_DIR%\build
set ANDROID_NDK=%ANDROID_NDK_HOME%

if "%ANDROID_NDK%"=="" (
    echo ERROR: ANDROID_NDK_HOME not set
    echo Set it to your NDK path, e.g.: 
    echo   set ANDROID_NDK_HOME=%LOCALAPPDATA%\Android\Sdk\ndk\25.2.9519653
    echo.
    echo Or download NDK from: https://developer.android.com/ndk/downloads
    exit /b 1
)

echo Building XPL Zygisk Module...
echo Project: %PROJECT_DIR%
echo NDK: %ANDROID_NDK%

REM Clean and create build directory
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"
mkdir "%BUILD_DIR%"
cd /d "%BUILD_DIR%"

REM Configure with CMake
cmake ^
    -DCMAKE_TOOLCHAIN_FILE="%ANDROID_NDK%\build\cmake\android.toolchain.cmake" ^
    -DANDROID_ABI=arm64-v8a ^
    -DANDROID_PLATFORM=android-26 ^
    -DCMAKE_BUILD_TYPE=Release ^
    "%PROJECT_DIR%\src\cpp"

if errorlevel 1 (
    echo CMake configure failed
    exit /b 1
)

REM Build
cmake --build . --config Release -- -j

if errorlevel 1 (
    echo Build failed
    exit /b 1
)

echo.
echo Build complete!
echo Library: %BUILD_DIR%\xpl-spoof.so
echo.
echo To install:
echo   1. Copy xpl-spoof.so to Magisk module: /data/adb/modules/xpl-spoof/lib/arm64-v8a/xpl-spoof.so
echo   2. Copy module.prop to /data/adb/modules/xpl-spoof/module.prop
echo   3. Reboot or restart Zygisk in Magisk app