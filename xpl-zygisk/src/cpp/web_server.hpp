#pragma once

#include "spoof.hpp"
#include <civetweb.h>
#include <string>
#include <functional>

class WebServer {
public:
    explicit WebServer(SpoofManager* manager);
    ~WebServer();
    
    void start(int port);
    void stop();
    
private:
    SpoofManager* manager_;
    struct mg_context* ctx_ = nullptr;
    int port_ = 8080;
    bool running_ = false;
    
    static int handle_request(struct mg_connection* conn, void* cbdata);
    static std::string get_mime_type(const std::string& path);
    std::string serve_index();
    std::string serve_api(const std::string& uri, const std::string& method, const std::string& body);
    std::string api_profiles(const std::string& method, const std::string& body);
    std::string api_apply(const std::string& body);
    std::string api_regen();
    std::string api_export();
    std::string api_status(const std::string& query);
    std::string api_delete_profile(const std::string& name);
};