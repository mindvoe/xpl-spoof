#pragma once
// Minimal Zygisk/NeoZygisk API header
// Compatible with both Zygisk and NeoZygisk

#include <jni.h>
#include <stdint.h>
#include <string>
#include <vector>

namespace zygisk {

struct Api {
    // Version
    int version;
    
    // Module lifecycle
    void (*onLoad)(Api* api, JNIEnv* env);
    void (*onUnload)(Api* api);
    
    // App specialization
    void (*onAppSpecialize)(Api* api, const AppSpecializeArgs* args);
    void (*onServerSpecialize)(Api* api, const ServerSpecializeArgs* args);
    
    // JNI hooking
    bool (*hookJniNativeMethods)(JNIEnv* env, const char* className, 
                                  const char* methodName, const char* signature,
                                  void* newFunc, void** oldFunc);
    
    // Inline hooking
    bool (*inlineHook)(void* address, void* replacement, void** original);
    
    // PLT hooking
    bool (*pltHook)(const char* libraryName, const char* symbolName, 
                     void* replacement, void** original);
    
    // Get JNIEnv for current thread
    JNIEnv* (*getEnv)();
    
    // Find class
    jclass (*findClass)(const char* name);
    
    // Get method ID
    jmethodID (*getMethodID)(jclass clazz, const char* name, const char* sig);
    
    // Get field ID
    jfieldID (*getFieldID)(jclass clazz, const char* name, const char* sig);
    
    // Call static void method
    void (*callStaticVoidMethod)(jclass clazz, jmethodID methodID, ...);
    
    // Call static object method
    jobject (*callStaticObjectMethod)(jclass clazz, jmethodID methodID, ...);
    
    // Call static boolean method
    jboolean (*callStaticBooleanMethod)(jclass clazz, jmethodID methodID, ...);
    
    // Call static int method
    jint (*callStaticIntMethod)(jclass clazz, jmethodID methodID, ...);
    
    // Call static long method
    jlong (*callStaticLongMethod)(jclass clazz, jmethodID methodID, ...);
    
    // New string
    jstring (*newStringUTF)(const char* utf);
    
    // Get string UTF chars
    const char* (*getStringUTFChars)(jstring string, jboolean* isCopy);
    
    // Release string UTF chars
    void (*releaseStringUTFChars)(jstring string, const char* utf);
    
    // Get string length
    jsize (*getStringUTFLength)(jstring string);
    
    // New object
    jobject (*newObject)(jclass clazz, jmethodID methodID, ...);
    
    // Get object class
    jclass (*getObjectClass)(jobject obj);
    
    // Is same object
    jboolean (*isSameObject)(jobject obj1, jobject obj2);
    
    // Exception handling
    jthrowable (*exceptionOccurred)();
    void (*exceptionClear)();
    void (*exceptionDescribe)();
    
    // Global ref
    jobject (*newGlobalRef)(jobject obj);
    void (*deleteGlobalRef)(jobject obj);
    
    // Local ref
    jobject (*newLocalRef)(jobject obj);
    void (*deleteLocalRef)(jobject obj);
};

struct AppSpecializeArgs {
    int uid;
    const char* nice_name;
    const char* instruction_set;
    int api_level;
};

struct ServerSpecializeArgs {
    int uid;
    const char* nice_name;
    const char* instruction_set;
    int api_level;
};

// Global API instance (set by Zygisk on load)
extern Api* g_api;

// Helper functions
inline JNIEnv* getEnv() {
    return g_api ? g_api->getEnv() : nullptr;
}

inline jclass findClass(const char* name) {
    return g_api ? g_api->findClass(name) : nullptr;
}

inline jmethodID getMethodID(jclass clazz, const char* name, const char* sig) {
    return g_api ? g_api->getMethodID(clazz, name, sig) : nullptr;
}

inline jstring newStringUTF(const char* utf) {
    return g_api ? g_api->newStringUTF(utf) : nullptr;
}

inline const char* getStringUTFChars(jstring str, jboolean* isCopy = nullptr) {
    return g_api ? g_api->getStringUTFChars(str, isCopy) : nullptr;
}

inline void releaseStringUTFChars(jstring str, const char* utf) {
    if (g_api) g_api->releaseStringUTFChars(str, utf);
}

inline bool hookJniNativeMethods(JNIEnv* env, const char* className, 
                                  const char* methodName, const char* signature,
                                  void* newFunc, void** oldFunc) {
    return g_api && g_api->hookJniNativeMethods(env, className, methodName, signature, newFunc, oldFunc);
}

inline bool inlineHook(void* address, void* replacement, void** original) {
    return g_api && g_api->inlineHook(address, replacement, original);
}

inline bool pltHook(const char* libraryName, const char* symbolName, 
                     void* replacement, void** original) {
    return g_api && g_api->pltHook(libraryName, symbolName, replacement, original);
}

} // namespace zygisk