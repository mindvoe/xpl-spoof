#pragma once

#include <zygisk/zygisk.hpp>
#include <jni.h>
#include <string>
#include <unordered_map>

class Hooks {
public:
    static void init(zygisk::Api* api, JNIEnv* env);
    static void install_for_package(zygisk::Api* api, JNIEnv* env, const std::string& package_name, const std::unordered_map<std::string, std::string>& values);
    static void install_system_hooks(zygisk::Api* api);
};