cmake_minimum_required(VERSION 3.18.1)
project("xpl-spoof" LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -fPIC -O2 -Wall -Wextra -Wno-unused-parameter")

# Disable FetchContent for problematic deps, use system packages instead
# We'll use minimal deps: only zygisk headers (header-only) and civetweb (single file)

include_directories(${CMAKE_CURRENT_SOURCE_DIR})

# Zygisk headers (fetch from GitHub)
include(FetchContent)
FetchContent_Declare(
    zygisk
    GIT_REPOSITORY https://github.com/Dr-TSNG/Zygisk
    GIT_TAG master
    GIT_SHALLOW 1
)
FetchContent_MakeAvailable(zygisk)

# civetweb - use single header approach, disable SSL for simpler build
set(CIVETWEB_ENABLE_SSL OFF)
set(CIVETWEB_ENABLE_WEBSOCKETS OFF)
set(CIVETWEB_ENABLE_IPV6 ON)
set(CIVETWEB_BUILD_TESTING OFF)
FetchContent_Declare(
    civetweb
    GIT_REPOSITORY https://github.com/civetweb/civetweb
    GIT_TAG v1.16
    GIT_SHALLOW 1
)
FetchContent_MakeAvailable(civetweb)

# nlohmann/json
FetchContent_Declare(
    nlohmann_json
    GIT_REPOSITORY https://github.com/nlohmann/json
    GIT_TAG v3.11.2
    GIT_SHALLOW 1
)
FetchContent_MakeAvailable(nlohmann_json)

# Sources
set(SOURCES
    src/cpp/xpl_module.cpp
    src/cpp/spoof.cpp
    src/cpp/hooks.cpp
    src/cpp/web_server.cpp
    src/cpp/utils.cpp
)

add_library(xpl-spoof SHARED ${SOURCES})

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
    dl
)

set_target_properties(xpl-spoof PROPERTIES
    ANDROID_EXTRACT_NATIVE_LIBS_ONLY true
    PREFIX ""
    SUFFIX ".so"
    CXX_STANDARD 20
    CXX_STANDARD_REQUIRED ON
    POSITION_INDEPENDENT_CODE ON
)