#include "utils.hpp"
#include <jni.h>
#include <random>
#include <chrono>
#include <sstream>
#include <iomanip>

namespace Utils {
    static std::random_device rd;
    static std::mt19937 gen(rd());

    std::string random_hex(size_t length) {
        static std::uniform_int_distribution<> dis(0, 15);
        std::stringstream ss;
        for (size_t i = 0; i < length; ++i) {
            ss << std::hex << dis(gen);
        }
        return ss.str();
    }

    std::string random_numeric(size_t length) {
        static std::uniform_int_distribution<> dis(0, 9);
        std::stringstream ss;
        for (size_t i = 0; i < length; ++i) {
            ss << dis(gen);
        }
        return ss.str();
    }

    std::string random_alphanumeric(size_t length) {
        static std::uniform_int_distribution<> dis(0, 35);
        static const char* chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
        std::stringstream ss;
        for (size_t i = 0; i < length; ++i) {
            ss << chars[dis(gen)];
        }
        return ss.str();
    }

    std::string random_uuid() {
        static std::uniform_int_distribution<> dis(0, 15);
        static std::uniform_int_distribution<> dis2(0, 1);
        std::stringstream ss;
        const char* fmt = "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx";
        for (int i = 0; fmt[i]; ++i) {
            if (fmt[i] == 'x') ss << std::hex << dis(gen);
            else if (fmt[i] == 'y') ss << std::hex << (dis2(gen) & 0x3 | 0x8);
            else ss << fmt[i];
        }
        return ss.str();
    }

    std::string random_mac() {
        static std::uniform_int_distribution<> dis(0, 255);
        std::stringstream ss;
        for (int i = 0; i < 6; ++i) {
            if (i > 0) ss << ":";
            ss << std::hex << std::setw(2) << std::setfill('0') << dis(gen);
        }
        return ss.str();
    }

    int64_t current_timestamp() {
        return std::chrono::duration_cast<std::chrono::seconds>(
            std::chrono::system_clock::now().time_since_epoch()
        ).count();
    }

    std::string jstring_to_string(JNIEnv* env, jstring jstr) {
        if (!jstr) return "";
        const char* cstr = env->GetStringUTFChars(jstr, nullptr);
        std::string result(cstr);
        env->ReleaseStringUTFChars(jstr, cstr);
        return result;
    }

    jstring string_to_jstring(JNIEnv* env, const std::string& str) {
        return env->NewStringUTF(str.c_str());
    }
}