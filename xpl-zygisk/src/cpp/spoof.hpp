#pragma once

#include <jni.h>
#include <string>
#include <vector>
#include <unordered_map>
#include <mutex>
#include <filesystem>
#include <nlohmann/json.hpp>

using json = nlohmann::json;

class SpoofManager {
public:
    explicit SpoofManager(JNIEnv* env);
    ~SpoofManager();
    
    void load_profiles();
    bool should_spoof(const std::string& package_name) const;
    void apply_profile(const std::string& profile_name, const std::string& package_name);
    std::string generate_profile(const std::string& device_id);
    bool delete_profile(const std::string& profile_name);
    bool export_all(const std::string& output_path) const;
    bool import_all(const std::string& input_path);
    std::string get_current_settings(const std::string& package_name) const;
    std::vector<std::string> list_profiles() const;
    std::unordered_map<std::string, std::string> get_spoof_values(const std::string& package_name) const;
    
    // Get profiles directory
    const std::string& get_profiles_dir() const { return profiles_dir_; }
    
private:
    JNIEnv* env_;
    std::string profiles_dir_;
    std::unordered_map<std::string, std::unordered_map<std::string, std::string>> profiles_;
    std::unordered_map<std::string, std::string> active_profile_;
    mutable std::mutex mutex_;
    
    std::string get_random_android_id();
    std::string get_random_drm_id();
    std::string get_random_advertising_id();
    std::string get_random_imei();
    std::string get_random_serial();
    std::string get_random_mac();
    std::string get_random_uuid();
    std::string get_device_profile_values(const std::string& device_id);
    
    void save_profile(const std::string& name, const std::unordered_map<std::string, std::string>& settings);
    bool load_profile(const std::string& name, std::unordered_map<std::string, std::string>& settings);
    
    std::string get_profiles_dir_from_env(JNIEnv* env);
};