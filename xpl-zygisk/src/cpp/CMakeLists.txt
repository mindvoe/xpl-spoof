cmake_minimum_required(VERSION 3.18.1)
project("xpl-spoof" LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Download civetweb at configure time
include(FetchContent)
FetchContent_Declare(
    civetweb
    GIT_REPOSITORY https://github.com/civetweb/civetweb
    GIT_TAG v1.16
    GIT_SHALLOW 1
)
FetchContent_MakeAvailable(civetweb)

# Main module
add_library(xpl-spoof SHARED
    src/cpp/xpl_module.cpp
    src/cpp/spoof.cpp
    src/cpp/hooks.cpp
    src/cpp/web_server.cpp
    src/cpp/utils.cpp
)

target_include_directories(xpl-spoof PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}
    ${civetweb_SOURCE_DIR}/include
)

target_link_libraries(xpl-spoof
    civetweb
    log
    android
)

# Zygisk entry point
set_target_properties(xpl-spoof PROPERTIES
    ANDROID_EXTRACT_NATIVE_LIBS_ONLY true
    PREFIX ""
    SUFFIX ".so"
)