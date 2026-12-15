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

# Include Zygisk/NeoZygisk headers from local include directory
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/include)

# Sources - only what we have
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

# Link only essential libraries
target_link_libraries(xpl-spoof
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