#include <zygisk/zygisk.hpp>
#include <jni.h>
#include <string>
#include <mutex>
#include <thread>

#include "spoof.hpp"
#include "hooks.hpp"
#include "web_server.hpp"

using zygisk::Api;
using zygisk::AppSpecializeArgs;
using zygisk::ServerSpecializeArgs;

static std::mutex g_mutex;
static SpoofManager* g_spoof_manager = nullptr;
static WebServer* g_web_server = nullptr;
static bool g_initialized = false;

extern "C" {

void zygisk_on_load(Api* api, JNIEnv* env) {
    std::lock_guard<std::mutex> lock(g_mutex);
    if (g_initialized) return;
    
    // Initialize hooks
    Hooks::init(api, env);
    
    // Initialize spoof manager
    g_spoof_manager = new SpoofManager(env);
    g_spoof_manager->load_profiles();
    
    // Start web server on localhost:8080
    g_web_server = new WebServer(g_spoof_manager);
    g_web_server->start(8080);
    
    g_initialized = true;
}

void zygisk_on_unload(Api* api) {
    std::lock_guard<std::mutex> lock(g_mutex);
    if (g_web_server) {
        g_web_server->stop();
        delete g_web_server;
        g_web_server = nullptr;
    }
    if (g_spoof_manager) {
        delete g_spoof_manager;
        g_spoof_manager = nullptr;
    }
    g_initialized = false;
}

void zygisk_on_app_specialize(Api* api, const AppSpecializeArgs* args) {
    if (!args || !g_spoof_manager) return;
    
    const char* package_name = api->getEnv()->GetStringUTFChars(args->nice_name, nullptr);
    if (!package_name) return;
    
    std::string pkg(package_name);
    api->getEnv()->ReleaseStringUTFChars(args->nice_name, package_name);
    
    // Check if this package should be spoofed
    if (g_spoof_manager->should_spoof(pkg)) {
        Hooks::install_for_package(api, api->getEnv(), pkg, g_spoof_manager->get_spoof_values(pkg));
    }
}

void zygisk_on_server_specialize(Api* api, const ServerSpecializeArgs* args) {
    // Install system-wide hooks if needed
    Hooks::install_system_hooks(api);
}

} // extern "C"