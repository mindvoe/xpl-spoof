#pragma once

#include <string>
#include <vector>
#include <random>
#include <chrono>
#include <sstream>
#include <iomanip>

namespace Utils {
    // Random generators
    std::string random_hex(size_t length);
    std::string random_numeric(size_t length);
    std::string random_alphanumeric(size_t length);
    std::string random_uuid();
    std::string random_mac();
    
    // Time
    int64_t current_timestamp();
    
    // String helpers
    std::string jstring_to_string(JNIEnv* env, jstring jstr);
    jstring string_to_jstring(JNIEnv* env, const std::string& str);
}