cmake_minimum_required(VERSION 3.18.1)
project("xpl-spoof" LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# Build type
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

# C++ flags
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -fPIC -O2 -Wall -Wextra -Wno-unused-parameter")

# Include directories
include_directories(${CMAKE_CURRENT_SOURCE_DIR})

# Find/Download dependencies
include(FetchContent)

# nlohmann/json
FetchContent_Declare(
    nlohmann_json
    GIT_REPOSITORY https://github.com/nlohmann/json
    GIT_TAG v3.11.2
)
FetchContent_MakeAvailable(nlohmann_json)

# civetweb
FetchContent_Declare(
    civetweb
    GIT_REPOSITORY https://github.com/civetweb/civetweb
    GIT_TAG v1.16
    GIT_SHALLOW 1
)
FetchContent_MakeAvailable(civetweb)

# Zygisk headers
FetchContent_Declare(
    zygisk
    GIT_REPOSITORY https://github.com/Dr-TSNG/Zygisk
    GIT_TAG master
    GIT_SHALLOW 1
)
FetchContent_MakeAvailable(zygisk)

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
    ${zygisk_SOURCE_DIR}/include
)

target_link_libraries(xpl-spoof
    civetweb
    nlohmann_json::nlohmann_json
    zygisk::zygisk
    log
    android
    ssl
    crypto
    dl
)

# Zygisk module properties
set_target_properties(xpl-spoof PROPERTIES
    ANDROID_EXTRACT_NATIVE_LIBS_ONLY true
    PREFIX ""
    SUFFIX ".so"
    CXX_STANDARD 20
    CXX_STANDARD_REQUIRED ON
    POSITION_INDEPENDENT_CODE ON
)