cmake_minimum_required(VERSION 3.18.1)
project("xpl-spoof" LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -fPIC -O2 -Wall -Wextra -Wno-unused-parameter")

include_directories(${CMAKE_CURRENT_SOURCE_DIR})

# Use local headers only - no FetchContent
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/include)

# nlohmann/json - use FetchContent (header-only, usually works)
include(FetchContent)
FetchContent_Declare(
    nlohmann_json
    GIT_REPOSITORY https://github.com/nlohmann/json
    GIT_TAG v3.11.2
    GIT_SHALLOW 1
)
FetchContent_MakeAvailable(nlohmann_json)

# Sources - only our code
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
    ${CMAKE_CURRENT_SOURCE_DIR}/include
)

target_link_libraries(xpl-spoof
    nlohmann_json::nlohmann_json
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