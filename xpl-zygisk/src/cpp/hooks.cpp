#include "hooks.hpp"
#include "spoof.hpp"
#include <zygisk/zygisk.hpp>
#include <jni.h>
#include <android/log.h>
#include <string>
#include <unordered_map>

#define LOG_TAG "XPL-Hooks"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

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
    static void* orig_getString = nullptr;
    api->hookJniNativeMethods(env, "android/provider/Settings$Secure", 
        "native_getString", "(Landroid/content/ContentResolver;Ljava/lang/String;)Ljava/lang/String;",
        [](JNIEnv* env, jclass clazz, jobject resolver, jstring name) -> jstring {
            const char* n = env->GetStringUTFChars(name, nullptr);
            jstring result = nullptr;
            if (n && strcmp(n, "android_id") == 0) {
                result = env->NewStringUTF("deadbeefdeadbeef");
            }
            if (n) env->ReleaseStringUTFChars(name, n);
            return result;
        }, &orig_getString
    );
    
    // Hook AdvertisingIdClient.Info.getId
    static void* orig_getAdId = nullptr;
    api->hookJniNativeMethods(env, "com/google/android/gms/ads/identifier/AdvertisingIdClient$Info",
        "getId", "()Ljava/lang/String;",
        [](JNIEnv* env, jobject thiz) -> jstring {
            return env->NewStringUTF("00000000-0000-0000-0000-000000000000");
        }, &orig_getAdId
    );
    
    // Hook MediaDrm.getPropertyByteArray for Widevine
    static void* orig_getDrm = nullptr;
    api->hookJniNativeMethods(env, "android/media/MediaDrm",
        "native_getPropertyByteArray", "(Landroid/media/MediaDrm;Ljava/lang/String;)[B",
        [](JNIEnv* env, jobject thiz, jstring property) -> jbyteArray {
            jbyteArray arr = env->NewByteArray(16);
            jbyte data[16] = {0};
            env->SetByteArrayRegion(arr, 0, 16, data);
            return arr;
        }, &orig_getDrm
    );
    
    // Hook TelephonyManager.getImei
    static void* orig_getImei = nullptr;
    api->hookJniNativeMethods(env, "android/telephony/TelephonyManager",
        "getImei", "(I)Ljava/lang/String;",
        [](JNIEnv* env, jobject thiz, jint slot) -> jstring {
            return env->NewStringUTF("000000000000000");
        }, &orig_getImei
    );
    
    // Hook Build.SERIAL
    static void* orig_getSerial = nullptr;
    api->hookJniNativeMethods(env, "android/os/Build",
        "getSerial", "()Ljava/lang/String;",
        [](JNIEnv* env, jclass clazz) -> jstring {
            return env->NewStringUTF("SPOOFEDSERIAL");
        }, &orig_getSerial
    );
    
    // Hook NetworkInterface for MAC
    static void* orig_getMac = nullptr;
    api->hookJniNativeMethods(env, "java/net/NetworkInterface",
        "getHardwareAddresses", "()Ljava/util/Enumeration;",
        [](JNIEnv* env, jobject thiz) -> jobject {
            return nullptr; // Simplified
        }, &orig_getMac
    );
    
    LOGI("Hooks installed for package: %s", package_name.c_str());
}

void Hooks::install_system_hooks(Api* api) {
    LOGI("System hooks installed");
}