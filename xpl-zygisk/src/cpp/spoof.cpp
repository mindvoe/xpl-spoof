#include "spoof.hpp"
#include "utils.hpp"
#include <random>
#include <chrono>
#include <iomanip>
#include <sstream>
#include <fstream>
#include <android/log.h>
#include <sys/stat.h>
#include <dirent.h>
#include <cstring>

#define LOG_TAG "XPL-Spoof"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

// Simple JSON implementation (minimal subset for our needs)
namespace json {
    class value {
    public:
        enum Type { Null, Bool, Number, String, Array, Object };
        Type type = Null;
        bool b = false;
        double n = 0;
        std::string s;
        std::vector<value> arr;
        std::map<std::string, value> obj;
        
        value() {}
        value(bool v) : type(Bool), b(v) {}
        value(double v) : type(Number), n(v) {}
        value(const char* v) : type(String), s(v) {}
        value(const std::string& v) : type(String), s(v) {}
        value(std::nullptr_t) : type(Null) {}
        
        value& operator[](const std::string& key) { type = Object; return obj[key]; }
        value& operator[](size_t idx) { type = Array; if (idx >= arr.size()) arr.resize(idx + 1); return arr[idx]; }
        
        template<typename T> value& operator=(const T& v) { *this = value(v); return *this; }
        
        std::string dump(int indent = 0) const {
            std::stringstream ss;
            dump_impl(ss, indent);
            return ss.str();
        }
        
        static value parse(const std::string& str) {
            // Simplified parser - not full implementation
            value v;
            return v;
        }
        
    private:
        void dump_impl(std::stringstream& ss, int indent) const {
            std::string pad(indent, ' ');
            switch (type) {
                case Null: ss << "null"; break;
                case Bool: ss << (b ? "true" : "false"); break;
                case Number: ss << n; break;
                case String: ss << "\"" << s << "\""; break;
                case Array: {
                    ss << "[";
                    for (size_t i = 0; i < arr.size(); ++i) {
                        if (i) ss << ",";
                        arr[i].dump_impl(ss, indent + 2);
                    }
                    ss << "]";
                    break;
                }
                case Object: {
                    ss << "{\n";
                    bool first = true;
                    for (const auto& [k, v] : obj) {
                        if (!first) ss << ",\n";
                        first = false;
                        ss << pad << "  \"" << k << "\": ";
                        v.dump_impl(ss, indent + 2);
                    }
                    ss << "\n" << pad << "}";
                    break;
                }
            }
        }
    };
}

using json::value;

#include "spoof.hpp"
#include "utils.hpp"
#include <random>
#include <chrono>
#include <iomanip>
#include <sstream>
#include <fstream>
#include <android/log.h>
#include <sys/stat.h>
#include <dirent.h>
#include <cstring>

#define LOG_TAG "XPL-Spoof"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

using json::value;

SpoofManager::SpoofManager(JNIEnv* env) : env_(env) {
    profiles_dir_ = get_profiles_dir_from_env(env);
    mkdir(profiles_dir_.c_str(), 0755);
    LOGI("Profiles directory: %s", profiles_dir_.c_str());
}

SpoofManager::~SpoofManager() = default;

std::string SpoofManager::get_profiles_dir_from_env(JNIEnv* env) {
    jclass activity_thread = env->FindClass("android/app/ActivityThread");
    jmethodID current_thread = env->GetStaticMethodID(activity_thread, "currentActivityThread", "()Landroid/app/ActivityThread;");
    jobject thread = env->CallStaticObjectMethod(activity_thread, current_thread);
    jmethodID get_application = env->GetMethodID(activity_thread, "getApplication", "()Landroid/app/Application;");
    jobject app = env->CallObjectMethod(thread, get_application);
    
    jclass context = env->FindClass("android/content/Context");
    jmethodID get_files_dir = env->GetMethodID(context, "getFilesDir", "()Ljava/io/File;");
    jobject files_dir = env->CallObjectMethod(app, get_files_dir);
    
    jclass file_class = env->FindClass("java/io/File");
    jmethodID get_abs_path = env->GetMethodID(file_class, "getAbsolutePath", "()Ljava/lang/String;");
    jstring path_str = (jstring)env->CallObjectMethod(files_dir, get_abs_path);
    const char* path_cstr = env->GetStringUTFChars(path_str, nullptr);
    std::string result = std::string(path_cstr) + "/xpl_profiles";
    env->ReleaseStringUTFChars(path_str, path_cstr);
    return result;
}

void SpoofManager::load_profiles() {
    std::lock_guard<std::mutex> lock(mutex_);
    profiles_.clear();
    
    struct dirent* entry;
    DIR* dir = opendir(profiles_dir_.c_str());
    if (!dir) return;
    
    while ((entry = readdir(dir)) != nullptr) {
        std::string name = entry->d_name;
        if (name.size() > 5 && name.substr(name.size() - 5) == ".json") {
            std::string base_name = name.substr(0, name.size() - 5);
            std::unordered_map<std::string, std::string> settings;
            if (load_profile(base_name, settings)) {
                profiles_[base_name] = std::move(settings);
                LOGI("Loaded profile: %s", base_name.c_str());
            }
        }
    }
    closedir(dir);
}

bool SpoofManager::should_spoof(const std::string& package_name) const {
    std::lock_guard<std::mutex> lock(mutex_);
    return active_profile_.count("target_package") && 
           active_profile_.at("target_package") == package_name;
}

void SpoofManager::apply_profile(const std::string& profile_name, const std::string& package_name) {
    std::lock_guard<std::mutex> lock(mutex_);
    auto it = profiles_.find(profile_name);
    if (it == profiles_.end()) {
        LOGE("Profile not found: %s", profile_name.c_str());
        return;
    }
    
    active_profile_ = it->second;
    active_profile_["target_package"] = package_name;
    active_profile_["applied_at"] = std::to_string(
        std::chrono::duration_cast<std::chrono::seconds>(
            std::chrono::system_clock::now().time_since_epoch()
        ).count()
    );
    LOGI("Applied profile %s to package %s", profile_name.c_str(), package_name.c_str());
}

std::string SpoofManager::generate_profile(const std::string& device_id) {
    std::lock_guard<std::mutex> lock(mutex_);
    
    std::unordered_map<std::string, std::string> settings;
    
    settings["unique.android.id"] = get_random_android_id();
    settings["unique.drm.id"] = get_random_drm_id();
    settings["unique.google.advertising.id"] = get_random_advertising_id();
    settings["unique.open.anon.advertising.id"] = get_random_uuid();
    settings["cell.unique.imei.1"] = get_random_imei();
    settings["cell.unique.meid.1"] = get_random_imei().substr(0, 14);
    settings["unique.serial.no"] = get_random_serial();
    settings["unique.boot.id"] = get_random_uuid();
    settings["unique.guid.uuid"] = get_random_uuid();
    settings["unique.gsf.id"] = get_random_android_id();
    settings["unique.bluetooth.address"] = get_random_mac();
    settings["unique.bluetooth.name"] = "Device-" + get_random_serial().substr(0, 4);
    settings["unique.network.mac.address"] = get_random_mac();
    settings["network.gateway"] = "192.168." + std::to_string(rand() % 256) + ".1";
    settings["network.dns"] = "1.1.1.1";
    settings["network.host.address"] = "192.168." + std::to_string(rand() % 256) + "." + std::to_string(rand() % 256);
    
    settings["device.manufacturer"] = "Google";
    settings["device.brand"] = "google";
    settings["device.model"] = "Pixel 8";
    settings["device.codename"] = "shiba";
    settings["android.build.version"] = "14";
    settings["android.build.version.sdk"] = "34";
    settings["android.build.fingerprint"] = "google/shiba/shiba:14/AP1A.240305.019.A1/11445699:user/release-keys";
    settings["android.build.id"] = "AP1A.240305.019.A1";
    settings["android.build.display.id"] = "AP1A.240305.019.A1";
    settings["android.build.description"] = "shiba-user 14 AP1A.240305.019.A1 11445699 release-keys";
    settings["android.build.flavor"] = "shiba-user";
    settings["android.build.codename"] = "shiba";
    
    settings["soc.board.manufacturer"] = "Google";
    settings["soc.board.model"] = "Tensor G3";
    settings["soc.cpu.architecture"] = "aarch64";
    settings["soc.cpu.processor.count"] = "9";
    settings["soc.cpu.abi"] = "arm64-v8a";
    settings["soc.cpu.abi.list"] = "arm64-v8a,armeabi-v7a,armeabi";
    settings["soc.board.config.code.name"] = "ripcurrent";
    settings["soc.board.manufacturer.id"] = "zuma";
    settings["soc.gpu.open.gles.renderer"] = "Mali-G715";
    settings["hardware.memory.total"] = "12";
    settings["hardware.memory.available"] = "7";
    settings["display.width"] = "1400";
    settings["display.height"] = "3100";
    settings["display.refresh.rate.hz"] = "120";
    settings["display.density.dpi"] = "560";
    settings["hardware.camera.count"] = "4";
    settings["battery.capacity.mah"] = "5000";
    
    settings["zone.timezone.id"] = "Atlantic/Reykjavik";
    settings["zone.country.code"] = "ISL";
    settings["zone.language.tag"] = "is-IS";
    
    std::string name = "profile_" + std::to_string(
        std::chrono::duration_cast<std::chrono::seconds>(
            std::chrono::system_clock::now().time_since_epoch()
        ).count()
    );
    save_profile(name, settings);
    profiles_[name] = settings;
    
    LOGI("Generated profile: %s", name.c_str());
    return name;
}

bool SpoofManager::delete_profile(const std::string& profile_name) {
    std::lock_guard<std::mutex> lock(mutex_);
    std::string path = profiles_dir_ + "/" + profile_name + ".json";
    if (std::remove(path.c_str()) == 0) {
        profiles_.erase(profile_name);
        LOGI("Deleted profile: %s", profile_name.c_str());
        return true;
    }
    return false;
}

bool SpoofManager::export_all(const std::string& output_path) const {
    std::lock_guard<std::mutex> lock(mutex_);
    // Simplified export
    try {
        std::ofstream ofs(output_path);
        ofs << "{\n  \"version\": \"1.0\",\n  \"profiles\": {\n";
        bool first = true;
        for (const auto& [name, settings] : profiles_) {
            if (!first) ofs << ",\n";
            first = false;
            ofs << "    \"" << name << "\": {\n";
            bool first_s = true;
            for (const auto& [key, value] : settings) {
                if (!first_s) ofs << ",\n";
                first_s = false;
                ofs << "      \"" << key << "\": \"" << value << "\"";
            }
            ofs << "\n    }";
        }
        ofs << "\n  }\n}\n";
        LOGI("Exported all profiles to: %s", output_path.c_str());
        return true;
    } catch (...) {
        LOGE("Export failed");
        return false;
    }
}

bool SpoofManager::import_all(const std::string& input_path) {
    // Simplified - would need proper JSON parser
    return false;
}

std::string SpoofManager::get_current_settings(const std::string& package_name) const {
    std::lock_guard<std::mutex> lock(mutex_);
    std::stringstream ss;
    ss << "{\n";
    ss << "  \"package\": \"" << package_name << "\",\n";
    ss << "  \"is_spoofed\": " << (should_spoof(package_name) ? "true" : "false") << ",\n";
    ss << "  \"profiles_count\": " << profiles_.size();
    
    if (should_spoof(package_name)) {
        ss << ",\n  \"active_settings\": {\n";
        bool first = true;
        for (const auto& [key, value] : active_profile_) {
            if (!first) ss << ",\n";
            first = false;
            ss << "    \"" << key << "\": \"" << value << "\"";
        }
        ss << "\n  }";
    }
    ss << "\n}";
    return ss.str();
}

std::vector<std::string> SpoofManager::list_profiles() const {
    std::lock_guard<std::mutex> lock(mutex_);
    std::vector<std::string> result;
    for (const auto& [name, _] : profiles_) {
        result.push_back(name);
    }
    return result;
}

std::unordered_map<std::string, std::string> SpoofManager::get_spoof_values(const std::string& package_name) const {
    std::lock_guard<std::mutex> lock(mutex_);
    if (should_spoof(package_name)) {
        return active_profile_;
    }
    return {};
}

void SpoofManager::save_profile(const std::string& name, const std::unordered_map<std::string, std::string>& settings) {
    std::ofstream ofs(profiles_dir_ + "/" + name + ".json");
    ofs << "{\n";
    bool first = true;
    for (const auto& [key, value] : settings) {
        if (!first) ofs << ",\n";
        first = false;
        ofs << "  \"" << key << "\": \"" << value << "\"";
    }
    ofs << "\n}\n";
}

bool SpoofManager::load_profile(const std::string& name, std::unordered_map<std::string, std::string>& settings) {
    std::ifstream ifs(profiles_dir_ + "/" + name + ".json");
    if (!ifs) return false;
    
    std::string content((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
    // Very simple JSON parsing for our format
    size_t pos = 0;
    while (pos < content.size()) {
        pos = content.find('"', pos);
        if (pos == std::string::npos) break;
        pos++;
        size_t end_key = content.find('"', pos);
        if (end_key == std::string::npos) break;
        std::string key = content.substr(pos, end_key - pos);
        
        pos = content.find(':', end_key);
        if (pos == std::string::npos) break;
        pos = content.find('"', pos);
        if (pos == std::string::npos) break;
        pos++;
        size_t end_val = content.find('"', pos);
        if (end_val == std::string::npos) break;
        std::string value = content.substr(pos, end_val - pos);
        
        settings[key] = value;
        pos = end_val + 1;
    }
    return !settings.empty();
}

std::string SpoofManager::get_random_android_id() {
    static std::random_device rd;
    static std::mt19937 gen(rd());
    static std::uniform_int_distribution<> dis(0, 15);
    std::stringstream ss;
    for (int i = 0; i < 16; ++i) ss << std::hex << dis(gen);
    return ss.str();
}

std::string SpoofManager::get_random_drm_id() {
    static std::random_device rd;
    static std::mt19937 gen(rd());
    static std::uniform_int_distribution<> dis(0, 15);
    std::stringstream ss;
    for (int i = 0; i < 64; ++i) ss << std::hex << dis(gen);
    return ss.str();
}

std::string SpoofManager::get_random_advertising_id() {
    static std::random_device rd;
    static std::mt19937 gen(rd());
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

std::string SpoofManager::get_random_imei() {
    static std::random_device rd;
    static std::mt19937 gen(rd());
    static std::uniform_int_distribution<> dis(0, 9);
    std::stringstream ss;
    for (int i = 0; i < 15; ++i) ss << dis(gen);
    return ss.str();
}

std::string SpoofManager::get_random_serial() {
    static std::random_device rd;
    static std::mt19937 gen(rd());
    static std::uniform_int_distribution<> dis(0, 35);
    static const char* chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    std::stringstream ss;
    for (int i = 0; i < 12; ++i) ss << chars[dis(gen)];
    return ss.str();
}

std::string SpoofManager::get_random_mac() {
    static std::random_device rd;
    static std::mt19937 gen(rd());
    static std::uniform_int_distribution<> dis(0, 255);
    std::stringstream ss;
    for (int i = 0; i < 6; ++i) {
        if (i > 0) ss << ":";
        ss << std::hex << std::setw(2) << std::setfill('0') << (dis(gen) & 0xFF);
    }
    return ss.str();
}

std::string SpoofManager::get_random_uuid() {
    return get_random_advertising_id();
}