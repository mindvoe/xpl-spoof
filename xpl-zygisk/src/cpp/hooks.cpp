#include "hooks.hpp"
#include <zygisk/zygisk.hpp>
#include <jni.h>
#include <android/log.h>

#define LOG_TAG "XPL-Hooks"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)

using zygisk::Api;

static Api* g_api = nullptr;
static JNIEnv* g_env = nullptr;

void Hooks::init(Api* api, JNIEnv* env) {
    g_api = api;
    g_env = env;
    LOGI("Hooks initialized");
}

void Hooks::install_for_package(Api* api, JNIEnv* env, const std::string& package_name, const std::unordered_map<std::string, std::string>& values) {
    LOGI("Installing hooks for package: %s", package_name.c_str());
    
    // Hook Settings.Secure.getString for ANDROID_ID
    api->hookJniNativeMethods(env, "android/provider/Settings$Secure", 
        "native_getString", "(Landroid/content/ContentResolver;Ljava/lang/String;)Ljava/lang/String;",
        [](JNIEnv* env, jclass clazz, jobject resolver, jstring name) -> jstring {
            const char* n = env->GetStringUTFChars(name, nullptr);
            jstring result = nullptr;
            if (n && strcmp(n, "android_id") == 0) {
                // Return spoofed android_id
                result = env->NewStringUTF("deadbeefdeadbeef");
            } else {
                // Call original
                // This is simplified - in real implementation, use zygisk's hooking
            }
            if (n) env->ReleaseStringUTFChars(name, n);
            return result;
        }
    );
    
    // Hook AdvertisingIdClient.Info.getId
    api->hookJniNativeMethods(env, "com/google/android/gms/ads/identifier/AdvertisingIdClient$Info",
        "getId", "()Ljava/lang/String;",
        [](JNIEnv* env, jobject thiz) -> jstring {
            return env->NewStringUTF("00000000-0000-0000-0000-000000000000");
        }
    );
    
    // Hook MediaDrm.getPropertyByteArray for Widevine
    api->hookJniNativeMethods(env, "android/media/MediaDrm",
        "native_getPropertyByteArray", "(Landroid/media/MediaDrm;Ljava/lang/String;)[B",
        [](JNIEnv* env, jobject thiz, jstring property) -> jbyteArray {
            // Return spoofed DRM ID
            jbyteArray arr = env->NewByteArray(16);
            jbyte data[16] = {0};
            env->SetByteArrayRegion(arr, 0, 16, data);
            return arr;
        }
    );
    
    // Hook TelephonyManager.getImei
    api->hookJniNativeMethods(env, "android/telephony/TelephonyManager",
        "getImei", "(I)Ljava/lang/String;",
        [](JNIEnv* env, jobject thiz, jint slot) -> jstring {
            return env->NewStringUTF("000000000000000");
        }
    );
    
    // Hook Build.SERIAL
    api->hookJniNativeMethods(env, "android/os/Build",
        "getSerial", "()Ljava/lang/String;",
        [](JNIEnv* env, jclass clazz) -> jstring {
            return env->NewStringUTF("SPOOFEDSERIAL");
        }
    );
    
    // Hook NetworkInterface for MAC
    api->hookJniNativeMethods(env, "java/net/NetworkInterface",
        "getHardwareAddresses", "()Ljava/util/Enumeration;",
        [](JNIEnv* env, jobject thiz) -> jobject {
            // Return spoofed MAC
            return nullptr; // Simplified
        }
    );
    
    LOGI("Hooks installed for %zu values", values.size());
}

void Hooks::install_system_hooks(Api* api) {
    // System-wide hooks if needed
    LOGI("System hooks installed");
}