#include "web_server.hpp"
#include "spoof.hpp"
#include <civetweb.h>
#include <nlohmann/json.hpp>
#include <android/log.h>
#include <sstream>
#include <cstring>

#define LOG_TAG "XPL-WebServer"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

using json = nlohmann::json;

WebServer::WebServer(SpoofManager* manager) : manager_(manager) {}

WebServer::~WebServer() {
    stop();
}

void WebServer::start(int port) {
    if (running_) return;
    
    port_ = port;
    const char* options[] = {
        "listening_ports", std::to_string(port).c_str(),
        "document_root", "",  // We handle all routes manually
        "enable_directory_listing", "no",
        "num_threads", "4",
        "request_timeout_ms", "30000",
        nullptr
    };
    
    struct mg_callbacks callbacks = {0};
    callbacks.begin_request = handle_request;
    
    ctx_ = mg_start(&callbacks, this, options);
    if (ctx_) {
        running_ = true;
        LOGI("Web server started on port %d", port);
    } else {
        LOGE("Failed to start web server");
    }
}

void WebServer::stop() {
    if (ctx_) {
        mg_stop(ctx_);
        ctx_ = nullptr;
        running_ = false;
        LOGI("Web server stopped");
    }
}

int WebServer::handle_request(struct mg_connection* conn, void* cbdata) {
    WebServer* self = static_cast<WebServer*>(cbdata);
    if (!self) return 0;
    
    const struct mg_request_info* ri = mg_get_request_info(conn);
    if (!ri) return 0;
    
    std::string uri(ri->request_uri ? ri->request_uri : "/");
    std::string method(ri->request_method ? ri->request_method : "GET");
    
    // Read body for POST
    std::string body;
    if (method == "POST" || method == "PUT") {
        char buf[1024];
        int len;
        while ((len = mg_read(conn, buf, sizeof(buf))) > 0) {
            body.append(buf, len);
        }
    }
    
    std::string response;
    int status = 200;
    
    try {
        if (uri == "/" || uri == "/index.html") {
            response = self->serve_index();
            mg_printf(conn, "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: %zu\r\n\r\n%s", 
                     response.size(), response.c_str());
        } else if (uri.find("/api/") == 0) {
            response = self->serve_api(uri, method, body);
            mg_printf(conn, "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %zu\r\n\r\n%s", 
                     response.size(), response.c_str());
        } else {
            mg_printf(conn, "HTTP/1.1 404 Not Found\r\nContent-Type: application/json\r\nContent-Length: 21\r\n\r\n{\"error\":\"Not found\"}");
        }
    } catch (const std::exception& e) {
        LOGE("Request error: %s", e.what());
        mg_printf(conn, "HTTP/1.1 500 Internal Server Error\r\nContent-Type: application/json\r\nContent-Length: 0\r\n\r\n");
    }
    
    return 1; // Handled
}

std::string WebServer::serve_index() {
    // Embedded HTML - in production, read from asset
    return R"rawliteral(
<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>XPL Spoof Manager</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}
body{background:#0d1117;color:#e6edf3;min-height:100vh;padding:16px}
.container{max-width:600px;margin:0 auto}
header{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;padding-bottom:12px;border-bottom:1px solid #30363d}
h1{font-size:1.25rem;font-weight:600}
.status{display:flex;align-items:center;gap:8px;font-size:.75rem}
.dot{width:8px;height:8px;border-radius:50%;background:#3fb950}
.dot.off{background:#f85149}
.card{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:16px;margin-bottom:12px}
.card h2{font-size:.875rem;font-weight:600;margin-bottom:12px}
.list{display:flex;flex-direction:column;gap:8px}
.item{display:flex;justify-content:space-between;align-items:center;padding:12px;background:#0d1117;border:1px solid #30363d;border-radius:6px}
.item:hover{border-color:#58a6ff}
.item-info{flex:1}
.item-name{font-weight:500}
.item-meta{font-size:.7rem;color:#8b949e;margin-top:2px}
.actions{display:flex;gap:8px}
.btn{padding:8px 12px;border:none;border-radius:6px;font-size:.75rem;font-weight:500;cursor:pointer}
.btn-primary{background:#238636;color:#fff}
.btn-danger{background:#da3633;color:#fff}
.btn-ghost{background:#21262d;color:#e6edf3;border:1px solid #30363d}
.input{width:100%;padding:10px;background:#0d1117;border:1px solid #30363d;border-radius:6px;color:#e6edf3;font-size:.875rem;margin-bottom:8px}
.row{display:flex;gap:8px;flex-wrap:wrap}
</style></head><body>
<div class="container">
<header><h1>XPL Spoof</h1><div class="status"><span class="dot" id="dot"></span><span id="st">Connecting...</span></div></header>
<div class="card"><h2>Profiles</h2>
<div class="row" style="margin-bottom:12px"><input class="input" id="dev" placeholder="Device (pixel_8, galaxy_s24...)" value="pixel_8"><button class="btn btn-primary" onclick="gen()">Generate</button></div>
<div class="list" id="list"><div style="text-align:center;color:#8b949e;padding:20px">Loading...</div></div></div>
<div class="card"><h2>Actions</h2>
<div class="row"><button class="btn btn-primary" onclick="regen()">Full Regen</button><button class="btn btn-ghost" onclick="exp()">Export All</button><button class="btn btn-ghost" onclick="location.reload()">Refresh</button></div></div>
<div class="card"><h2>Status</h2><pre id="out" style="background:#0d1117;padding:12px;border-radius:6px;font-size:.7rem;max-height:200px;overflow:auto;color:#8b949e">Loading...</pre></div>
</div>
<script>
let dot=document.getElementById('dot'),st=document.getElementById('st'),list=document.getElementById('list'),out=document.getElementById('out');
async function api(p,o={}){const r=await fetch(p,{...o,headers:{'Content-Type':'application/json',...o.headers}});if(!r.ok)throw await r.text();return r.json()}
function esc(s){return s.replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]))}
async function load(){try{const d=await api('/api/profiles');render(d.profiles)}catch(e){list.innerHTML='<div style="text-align:center;color:#8b949e;padding:20px">Error</div>'}}
function render(ps){if(!ps.length){list.innerHTML='<div style="text-align:center;color:#8b949e;padding:20px">No profiles. Generate one.</div>';return}
list.innerHTML=ps.map(p=>`<div class="item"><div class="item-info"><div class="item-name">${esc(p)}</div><div class="item-meta">Tap Apply</div></div><div class="actions"><button class="btn btn-primary" onclick="app('${esc(p)}')">Apply</button><button class="btn btn-danger" onclick="del('${esc(p)}')">Del</button></div></div>`).join('')}
async function gen(){try{await api('/api/profiles',{method:'POST',body:JSON.stringify({device:document.getElementById('dev').value||'pixel_8'})});load()}catch(e){alert(e)}}
async function app(n){try{const d=await api('/api/apply',{method:'POST',body:JSON.stringify({profile:n})});if(d.success){load();status()}}catch(e){alert(e)}}
async function del(n){if(!confirm('Delete '+n+'?'))return;try{await api('/api/profiles/'+n,{method:'DELETE'});load()}catch(e){alert(e)}}
async function regen(){if(!confirm('Full regen?'))return;try{const d=await api('/api/regen',{method:'POST'});if(d.success){load();status()}}catch(e){alert(e)}}
async function exp(){try{const d=await api('/api/export');alert('Exported: '+d.path)}catch(e){alert(e)}}
async function status(){try{const d=await api('/api/status');out.textContent=JSON.stringify(d,null,2)}catch(e){out.textContent='Error: '+e}}
function chk(){fetch('/api/status',{method:'HEAD'}).then(()=>{dot.classList.remove('off');st.textContent='Connected'}).catch(()=>{dot.classList.add('off');st.textContent='Offline'})}
load();status();setInterval(chk,30000);chk();
</script>
</body></html>
)rawliteral";
}

std::string WebServer::serve_api(const std::string& uri, const std::string& method, const std::string& body) {
    if (uri == "/api/profiles" && method == "GET") return api_profiles(method, body);
    if (uri == "/api/profiles" && method == "POST") return api_profiles(method, body);
    if (uri == "/api/apply" && method == "POST") return api_apply(body);
    if (uri == "/api/regen" && method == "POST") return api_regen();
    if (uri == "/api/export" && method == "GET") return api_export();
    if (uri == "/api/status" && method == "GET") return api_status("");
    if (uri.find("/api/profiles/") == 0 && method == "DELETE") {
        std::string name = uri.substr(strlen("/api/profiles/"));
        return api_delete_profile(name);
    }
    return "{\"error\":\"Not found\"}";
}

std::string WebServer::api_profiles(const std::string& method, const std::string& body) {
    using json = nlohmann::json;
    if (method == "GET") {
        auto profiles = manager_->list_profiles();
        json j; j["profiles"] = profiles;
        return j.dump();
    } else if (method == "POST") {
        json req = json::parse(body);
        std::string device = req.value("device", "pixel_8");
        std::string name = manager_->generate_profile(device);
        json resp; resp["profile"] = name;
        return resp.dump();
    }
    return "{\"error\":\"Method not allowed\"}";
}

std::string WebServer::api_apply(const std::string& body) {
    using json = nlohmann::json;
    json req = json::parse(body);
    std::string profile = req.value("profile", "");
    if (profile.empty()) return "{\"success\":false,\"error\":\"Missing profile\"}";
    
    // Get target package from active profile or use default
    auto profiles = manager_->list_profiles();
    std::string target_package = "com.ggv.roworldsea.website";
    for (const auto& p : profiles) {
        if (p == profile) {
            auto settings = manager_->get_spoof_values(target_package);
            if (settings.count("target_package")) target_package = settings["target_package"];
            break;
        }
    }
    
    manager_->apply_profile(profile, target_package);
    json resp; resp["success"] = true;
    return resp.dump();
}

std::string WebServer::api_regen() {
    std::string name = manager_->generate_profile("pixel_8");
    // Get target package
    auto profiles = manager_->list_profiles();
    std::string target_package = "com.ggv.roworldsea.website";
    for (const auto& p : profiles) {
        if (p == name) {
            auto settings = manager_->get_spoof_values(target_package);
            if (settings.count("target_package")) target_package = settings["target_package"];
            break;
        }
    }
    manager_->apply_profile(name, target_package);
    json resp; resp["success"] = true; resp["profile"] = name;
    return resp.dump();
}

std::string WebServer::api_export() {
    std::string path = manager_->get_profiles_dir() + "/xpl_export_" + 
                       std::to_string(time(nullptr)) + ".json";
    bool ok = manager_->export_all(path);
    json resp; resp["success"] = ok; resp["path"] = path;
    return resp.dump();
}

std::string WebServer::api_status(const std::string& query) {
    // Get current package from query or default
    std::string pkg = "com.ggv.roworldsea.website";
    return manager_->get_current_settings(pkg);
}

std::string WebServer::api_delete_profile(const std::string& name) {
    bool ok = manager_->delete_profile(name);
    json resp; resp["success"] = ok;
    return resp.dump();
}