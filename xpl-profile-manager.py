#!/usr/bin/env python3
"""
XPrivacyLua Profile Manager for Termux (with root access via su)
Manages spoofing profiles for com.ggv.roworldsea.aos (Ragnarok New World)
Incorporates logic from regenerate.py: force-stop, cache clear, assignments table
"""

import json
import os
import sys
import random
import string
import subprocess
import shlex
import time
from datetime import datetime
from pathlib import Path

PACKAGE_NAME = "com.ggv.roworldsea.aos"
XPL_PACKAGE = "eu.faircode.xlua"
DB_PATH = "/data/misc/xplex-8691491e-0234-44b4-882a-c66097098a54/xlua.db"
PROFILES_DIR = Path("/data/data/com.termux/files/home") / ".xpl_profiles"
PROFILES_DIR.mkdir(exist_ok=True)

# Version
VERSION = "2.0.0"
APP_NAME = "XPL Profile Manager"

TERMUX_BIN = "/data/data/com.termux/files/usr/bin"
SYSTEM_BIN = "/system/bin"

# Guest cache paths (from regenerate.py)
GUEST_PREFS_TO_DELETE = [
    "RIVERSDK_LOGIN_SP_STORAGE.xml",
    "RIVERSDK_REALITIME_LOGIN_SP_STORAGE.xml",
    "RIVERSDK_GLOBAL_LOGIN_SP_STORAGE.xml",
]

GUEST_DBS_TO_DELETE = [
    "RiverSDK*",
    "WebOperations*",
]

GUEST_DIRS_TO_DELETE = [
    "app_webview",
    "river_sdk",
    "river_logs",
    "WebView",
]

# Hook mappings (from regenerate.py) - these are the XPL hook IDs
HOOK_MAPPINGS = {
    "unique.android.id": "PrivacyEx.SettingsSecure.getString/android_id",
    "unique.drm.id": "PrivacyEx.MediaDrm.getPropertyByteArray",
    "unique.google.advertising.id": "PrivacyEx.AdvertisingIdClient$Info.getId",
    "unique.open.anon.advertising.id": "PrivacyEx.AdvertisingIdClient$Info(id,scope)",
    "unique.app.set.id": "PrivacyEx.AppSetId.getId",
}

# Comprehensive hook-to-setting mapping for ALL hooks in assignments
# Maps hook name -> setting key in profile
HOOK_TO_SETTING = {
    # Android ID hooks
    "PrivacyEx.SettingsSecure.getString/android_id": "unique.android.id",
    "PrivacyEx.ID/Call/android_id": "unique.android.id",
    "PrivacyEx.ID/Query/android_id": "unique.android.id",
    "PrivacyEx.ID/Settings/Cache(ArrayMap)/android_id": "unique.android.id",
    "PrivacyEx.ID/Settings/Cache(HashMap)/android_id": "unique.android.id",
    "PrivacyEx.ID/Settings/advertising_id": "unique.android.id",
    "Setting:call:[settings]:unique.android.id": "unique.android.id",
    
    # DRM ID hooks
    "PrivacyEx.MediaDrm.getPropertyByteArray": "unique.drm.id",
    
    # Advertising ID hooks
    "PrivacyEx.AdvertisingIdClient$Info.getId": "unique.google.advertising.id",
    "PrivacyEx.AdvertisingIdClient$Info(id,scope)": "unique.open.anon.advertising.id",
    "PrivacyEx.Google/Ad/BinderProxy.transact": "unique.google.advertising.id",
    "PrivacyEx.Google/AppSetId/Binder.execTransact": "unique.app.set.id",
    "Setting:com.google.android.gms.ads.identifier.internal.IAdvertisingIdService": "unique.google.advertising.id",
    
    # OAID/VAID/AAID hooks
    "PrivacyEx.ID/Miui/Query/oaid": "unique.open.anon.advertising.id",
    "PrivacyEx.ID/Miui/Query/vaid": "unique.app.va.id",
    "PrivacyEx.ID/Miui/Query/aaid": "unique.app.anon.id",
    "PrivacyEx.ID/Settings/OAID": "unique.open.anon.advertising.id",
    "PrivacyEx.ID/Settings/VAID": "unique.app.va.id",
    "PrivacyEx.ID/Settings/AAID": "unique.app.anon.id",
    "PrivacyEx.KeyguardManager.obtainOaid": "unique.open.anon.advertising.id",
    "PrivacyEx.KeyguardManager.obtainVaid": "unique.app.va.id",
    "PrivacyEx.KeyguardManager.obtainAaid": "unique.app.anon.id",
    
    # IMEI/MEID hooks
    "PrivacyEx.TelephonyManager.getImei": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getImei/slot": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getMeid": "cell.unique.meid.1",
    "PrivacyEx.TelephonyManager.getMeid/slot": "cell.unique.meid.1",
    "PrivacyEx.TelephonyManager.getDeviceId": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getDeviceId/slot": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getDeviceIdDs": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getDeviceIdDs/slot": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getDeviceIdGemini": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getDeviceIdGemini/slot": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getPrimaryImei": "cell.unique.imei.1",
    "PrivacyEx.GSMPhone.getDeviceId": "cell.unique.imei.1",
    "PrivacyEx.GSMPhone.getDeviceId/slot": "cell.unique.imei.1",
    "PrivacyEx.PhoneProxy.getDeviceId": "cell.unique.imei.1",
    "PrivacyEx.PhoneProxy.getDeviceId/slot": "cell.unique.imei.1",
    "PrivacyEx.PhoneSubInfo.getDeviceId": "cell.unique.imei.1",
    "PrivacyEx.PhoneSubInfo.getDeviceId/slot": "cell.unique.imei.1",
    "PrivacyEx.TelephonyManager.getDeviceSoftwareVersion": "cell.unique.imei.1",
    
    # Serial/Build hooks
    "PrivacyEx.Build.SERIAL": "unique.serial.no",
    "PrivacyEx.Build.getSerial": "unique.serial.no",
    "PrivacyEx.ID/Properties/SERIALS": "unique.serial.no",
    "PrivacyEx.ID/Serial/Files": "unique.serial.no",
    "PrivacyEx.Filter/Shell/serial": "unique.serial.no",
    "PrivacyEx.Filter/Shell/boot_id": "unique.boot.id",
    
    # GSF ID hooks
    "PrivacyEx.ID/Query/gsf_id": "unique.gsf.id",
    
    # Bluetooth hooks
    "PrivacyEx.BluetoothAdapter.getAddress": "unique.bluetooth.address",
    "PrivacyEx.InputDevice.getBluetoothAddress": "unique.bluetooth.address",
    "PrivacyEx.ID/Call/bluetooth_name": "unique.bluetooth.name",
    
    # Network hooks
    "PrivacyEx.WifiManager.getConnectionInfo/Spoof": "unique.network.mac.address",
    "PrivacyEx.WifiManager.getDhcpInfo/Spoof": "network.gateway",
    "PrivacyEx.WifiInfo(WifiInfo)/Spoof": "unique.network.mac.address",
    "PrivacyEx.WifiInfo(WifiInfo, long)/Spoof": "unique.network.mac.address",
    "PrivacyEx.WifiInfo.getIpAddress/Spoof": "network.host.address",
    "PrivacyEx.WifiInfo.createFromParcel/Spoof": "unique.network.mac.address",
    "PrivacyEx.WifiInfo.writeToParcel/Spoof": "unique.network.mac.address",
    "PrivacyEx.ConnectivityManager.getLinkProperties/Spoof": "network.gateway",
    "PrivacyEx.LinkProperties(LinkProperties)/Spoof": "network.gateway",
    "PrivacyEx.LinkProperties(LinkProperties, bool)/Spoof": "network.gateway",
    "PrivacyEx.LinkProperties.createFromParcel/Spoof": "network.gateway",
    "PrivacyEx.LinkProperties.writeToParcel/Spoof": "network.gateway",
    "PrivacyEx.NetworkInterface.getInetAddresses/Spoof": "network.host.address",
    "PrivacyEx.InterfaceAddress.getAddress/Spoof": "network.host.address",
    "PrivacyEx.DhcpInfo(DhcpInfo)/Spoof": "network.gateway",
    "PrivacyEx.DhcpInfo.createFromParcel/Spoof": "network.gateway",
    "PrivacyEx.DhcpInfo.writeToParcel/Spoof": "network.gateway",
    "PrivacyEx.BlockGuardOs.open/NetworkInterfaces/IPV6": "unique.network.mac.address",
    "PrivacyEx.BlockGuardOs.getifaddrs/Spoof": "unique.network.mac.address",
    "PrivacyEx.BlockGuardOs.ioctlInetAddress/Spoof": "unique.network.mac.address",
    "PrivacyEx.ForwardingOs.getifaddrs/Spoof": "unique.network.mac.address",
    "PrivacyEx.ForwardingOs.ioctlInetAddress/Spoof": "unique.network.mac.address",
    "PrivacyEx.Linux.getifaddrs/Spoof": "unique.network.mac.address",
    "PrivacyEx.Linux.ioctlInetAddress/Spoof": "unique.network.mac.address",
    
    # SIM/Subscriber hooks
    "PrivacyEx.ID/Call/DeviceNames": "cell.unique.subscriber.id.1",
    "PrivacyEx.ID/Query/DeviceNames": "cell.unique.subscriber.id.1",
    "PrivacyEx.ID/Call/pay_session_id": "settings.unique.pay.session.id",
    "PrivacyEx.ID/Query/pay_session_id": "settings.unique.pay.session.id",
    "PrivacyEx.ID/Call/baidu_ids": "settings.unique.baidu.device.id.1",
    "PrivacyEx.ID/Query/baidu_ids": "settings.unique.baidu.device.id.1",
    "PrivacyEx.ID/Call/GUID_uuid": "unique.guid.uuid",
    "PrivacyEx.ID/Properties/VBMETA_DIGEST": "props.unique.vbmeta.digest",
    
    # Facebook/other ID hooks
    "PrivacyEx.ID/Query/Facebook": "unique.facebook.advertising.id",
    "PrivacyEx.ID/Miui/Query/uuid": "unique.guid.uuid",
    
    # Account/Other hooks
    "PrivacyEx.Spoof/Account.createFromParcel": "unique.account.email",
    "PrivacyEx.DoorDash/JSONObject.put(string)": "unique.account.email",
    "PrivacyEx.File.list/Network": "unique.network.mac.address",
    "PrivacyEx.File.listFiles/Network": "unique.network.mac.address",
    "PrivacyEx.File.list/FileNameFilter/Network": "unique.network.mac.address",
    "PrivacyEx.File.listFiles/FileNameFilter/Network": "unique.network.mac.address",
    "PrivacyEx.File.listFiles/FileFilter/Network": "unique.network.mac.address",
}

# ============================================================
# RANDOMIZER LOGIC (ported from XPrivacyLua)
# ============================================================

class RandomStringGenerator:
    NUMBERS = "0123456789"
    UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    LOWER = "abcdefghijklmnopqrstuvwxyz"
    HEX = "0123456789ABCDEF"
    
    @staticmethod
    def hex(length): return ''.join(random.choice(RandomStringGenerator.HEX) for _ in range(length))
    @staticmethod
    def num(length): return ''.join(random.choice(RandomStringGenerator.NUMBERS) for _ in range(length))
    @staticmethod
    def alphanum(length): return ''.join(random.choice(RandomStringGenerator.NUMBERS + RandomStringGenerator.UPPER + RandomStringGenerator.LOWER) for _ in range(length))

class Randomizers:
    @staticmethod
    def imei(): return RandomStringGenerator.num(15)
    @staticmethod
    def meid(): return RandomStringGenerator.hex(14).upper()
    @staticmethod
    def android_id(): return RandomStringGenerator.hex(16).lower()
    @staticmethod
    def gsf_id(): return RandomStringGenerator.hex(16).upper()
    @staticmethod
    def mac():
        raw = RandomStringGenerator.hex(12).upper()
        return ':'.join(raw[i:i+2] for i in range(0,12,2))
    @staticmethod
    def uuid(): return f"{random.randint(0,0xffffffff):08x}-{random.randint(0,0xffff):04x}-{random.randint(0,0xffff):04x}-{random.randint(0,0xffff):04x}-{random.randint(0,0xffffffffffff):012x}"
    @staticmethod
    def serial(): return RandomStringGenerator.alphanum(12)
    @staticmethod
    def iccid(): return "89" + RandomStringGenerator.num(18) + str(random.randint(0,9))
    @staticmethod
    def imsi(mcc="274", mnc="299"): return mcc + mnc + RandomStringGenerator.num(9)
    @staticmethod
    def msisdn_simple(): return RandomStringGenerator.num(10)
    @staticmethod
    def ssid(): return random.choice(["FBI","NSA","CIA","Guest","Free","Home","Office","Cafe","Hotel"]) + "-" + RandomStringGenerator.alphanum(4)
    @staticmethod
    def ipv4(): return f"{random.randint(1,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"
    @staticmethod
    def gateway(): return f"192.168.{random.randint(0,255)}.1"
    @staticmethod
    def dns(): return random.choice(["1.1.1.1","8.8.8.8","9.9.9.9","208.67.222.222"])
    @staticmethod
    def boot_id(): return Randomizers.uuid()
    @staticmethod
    def drm_id(): return ''.join(random.choice(string.hexdigits.lower()) for _ in range(64))
    @staticmethod
    def adv_id(): return Randomizers.uuid()
    @staticmethod
    def oaid(): return Randomizers.uuid()
    @staticmethod
    def vaid(): return f"{random.randint(0,0xffffffff):08x}-u4ls-k487-f35f-h37afe0pomwq"
    @staticmethod
    def aaid(): return Randomizers.vaid()
    @staticmethod
    def bt_name(): return random.choice(["Galaxy","iPhone","Pixel","OnePlus","Xiaomi","OPPO","Vivo","Moto","Nokia","Sony"]) + " " + RandomStringGenerator.alphanum(4)
    @staticmethod
    def vbmeta(): return RandomStringGenerator.hex(64).lower()

DEVICE_PROFILES = [
    {"id":"pixel_8","manufacturer":"Google","brand":"google","model":"Pixel 8","device":"shiba","product":"shiba","hardware":"zuma","board":"ripcurrent","soc":"Tensor G3","cpu":9,"arch":"aarch64","abi":"arm64-v8a","builds":{"14":"google/shiba/shiba:14/AP1A.240305.019.A1/11445699:user/release-keys","15":"google/shiba/shiba:15/AP3A.241005.015.A2/12426170:user/release-keys","16":"google/shiba/shiba:16/BP2A.250605.031.A2/13578606:user/release-keys"}},
    {"id":"pixel_8_pro","manufacturer":"Google","brand":"google","model":"Pixel 8 Pro","device":"husky","product":"husky","hardware":"zuma","board":"ripcurrent","soc":"Tensor G3","cpu":9,"arch":"aarch64","abi":"arm64-v8a","builds":{"14":"google/husky/husky:14/AP1A.240305.019.A1/11445699:user/release-keys","15":"google/husky/husky:15/AP3A.241005.015.A2/12426170:user/release-keys","16":"google/husky/husky:16/BP2A.250605.031.A2/13578606:user/release-keys"}},
    {"id":"pixel_9_pro","manufacturer":"Google","brand":"google","model":"Pixel 9 Pro","device":"caiman","product":"caiman","hardware":"zumapro","board":"caimito","soc":"Tensor G4","cpu":8,"arch":"aarch64","abi":"arm64-v8a","builds":{"14":"google/caiman/caiman:14/AD1A.240530.030.A1/12044017:user/release-keys","15":"google/caiman/caiman:15/AP3A.241005.015.A2/12426170:user/release-keys","16":"google/caiman/caiman:16/BP2A.250605.031.A2/13578606:user/release-keys"}},
    {"id":"galaxy_s24","manufacturer":"Samsung","brand":"samsung","model":"SM-S921U","device":"dm3q","product":"dm3q","hardware":"qcom","board":"bengal","soc":"Snapdragon 8 Gen 3","cpu":8,"arch":"aarch64","abi":"arm64-v8a","builds":{"14":"samsung/dm3q/dm3q:14/UP1A.231005.007/S921USQS4AXH1:user/release-keys","15":"samsung/dm3q/dm3q:15/AP3A.241005.015.A2/12426170:user/release-keys"}},
    {"id":"oneplus_12","manufacturer":"OnePlus","brand":"oneplus","model":"OnePlus 12","device":"op5n1","product":"op5n1","hardware":"qcom","board":"sm8650","soc":"Snapdragon 8 Gen 3","cpu":8,"arch":"aarch64","abi":"arm64-v8a","builds":{"14":"oneplus/op5n1/op5n1:14/UKQ1.230924.001/1705065862:user/release-keys","15":"oneplus/op5n1/op5n1:15/AP3A.241005.015.A2/12426170:user/release-keys"}},
    {"id":"xiaomi_14","manufacturer":"Xiaomi","brand":"xiaomi","model":"23113RKC6C","device":"houji","product":"houji","hardware":"qcom","board":"sm8650","soc":"Snapdragon 8 Gen 3","cpu":8,"arch":"aarch64","abi":"arm64-v8a","builds":{"14":"xiaomi/houji/houji:14/UKQ1.230924.001/1705065862:user/release-keys","15":"xiaomi/houji/houji:15/AP3A.241005.015.A2/12426170:user/release-keys"}},
]

RANDOMIZERS = {
    "unique.android.id": Randomizers.android_id,
    "unique.gsf.id": Randomizers.gsf_id,
    "unique.serial.no": Randomizers.serial,
    "unique.boot.id": Randomizers.boot_id,
    "unique.guid.uuid": Randomizers.uuid,
    "unique.drm.id": Randomizers.drm_id,
    "unique.google.advertising.id": Randomizers.adv_id,
    "unique.open.anon.advertising.id": Randomizers.oaid,
    "unique.facebook.advertising.id": Randomizers.adv_id,
    "unique.app.va.id": Randomizers.vaid,
    "unique.app.anon.id": Randomizers.aaid,
    "cell.unique.imei.1": Randomizers.imei,
    "cell.unique.imei.2": Randomizers.imei,
    "cell.unique.meid.1": Randomizers.meid,
    "cell.unique.meid.2": Randomizers.meid,
    "cell.unique.subscriber.id.1": Randomizers.imsi,
    "cell.unique.subscriber.id.2": Randomizers.imsi,
    "cell.unique.phone.number.1": lambda: RandomStringGenerator.num(10),
    "cell.unique.phone.number.2": lambda: RandomStringGenerator.num(10),
    "cell.unique.sim.icc.id.1": Randomizers.iccid,
    "cell.unique.sim.icc.id.2": Randomizers.iccid,
    "cell.unique.msin.1": lambda: RandomStringGenerator.num(9),
    "cell.unique.msin.2": lambda: RandomStringGenerator.num(9),
    "unique.network.mac.address": Randomizers.mac,
    "unique.network.bssid": Randomizers.mac,
    "unique.network.ssid": Randomizers.ssid,
    "unique.bluetooth.address": Randomizers.mac,
    "unique.bluetooth.name": Randomizers.bt_name,
    "network.gateway": Randomizers.gateway,
    "network.dns": Randomizers.dns,
    "network.host.address": Randomizers.ipv4,
    "android.build.fingerprint": lambda: list(DEVICE_PROFILES[0]["builds"].values())[-1],
    "props.unique.vbmeta.digest": Randomizers.vbmeta,
    "props.unique.persist.radio.serialno": Randomizers.serial,
    "props.unique.ril.serialnumber": Randomizers.serial,
    "settings.xiaomi.gcbooster.uuid": Randomizers.uuid,
    "settings.xiaomi.mdm.uuid": Randomizers.uuid,
    "settings.xiaomi.key.mqs.uuid": Randomizers.uuid,
    "settings.xiaomi.extm.uuid": Randomizers.uuid,
    "settings.one.plus.security.uuid": Randomizers.uuid,
    "settings.unique.pay.session.id": Randomizers.uuid,
    "device.unique.name": Randomizers.bt_name,
    "device.unique.bluetooth.name": Randomizers.bt_name,
    "unique.account.email": lambda: f"user{RandomStringGenerator.num(6)}@example.com",
}

DEVICE_SETTINGS = {
    "device.manufacturer": lambda p: p["manufacturer"],
    "device.brand": lambda p: p["brand"],
    "device.model": lambda p: p["model"],
    "device.codename": lambda p: p["device"],
    "android.build.version": lambda p: list(p["builds"].keys())[-1],
    "android.build.version.sdk": lambda p: {"14":34,"15":35,"16":36}[list(p["builds"].keys())[-1]],
    "android.build.fingerprint": lambda p: list(p["builds"].values())[-1],
    "android.build.id": lambda p: list(p["builds"].values())[-1].split("/")[2],
    "android.build.display.id": lambda p: list(p["builds"].values())[-1].split("/")[2],
    "android.build.description": lambda p: f"{p['brand']}_{p['device']}-user {list(p['builds'].keys())[-1]} {list(p['builds'].values())[-1].split('/')[2]} release-keys",
    "android.build.flavor": lambda p: f"{p['brand']}_{p['device']}-user",
    "android.build.codename": lambda p: f"{p['brand']}_{p['device']}",
    "soc.board.manufacturer": lambda p: p["manufacturer"],
    "soc.board.model": lambda p: p["soc"],
    "soc.cpu.architecture": lambda p: p["arch"],
    "soc.cpu.processor.count": lambda p: str(p["cpu"]),
    "soc.cpu.abi": lambda p: p["abi"],
    "soc.cpu.abi.list": lambda p: f"{p['abi']},armeabi-v7a,armeabi",
    "soc.board.config.code.name": lambda p: p["board"],
    "soc.board.manufacturer.id": lambda p: p["hardware"],
    "soc.gpu.open.gles.renderer": lambda p: "Adreno 750" if "Snapdragon" in p["soc"] else "Mali-G715",
    "hardware.memory.total": lambda p: "12",
    "hardware.memory.available": lambda p: "7",
    "display.width": lambda p: "1400",
    "display.height": lambda p: "3100",
    "display.refresh.rate.hz": lambda p: "120",
    "display.density.dpi": lambda p: "560",
    "hardware.camera.count": lambda p: "4",
    "battery.capacity.mah": lambda p: "5000",
}

# ============================================================
# SHELL HELPERS (from regenerate.py)
# ============================================================

def run_root(cmd: str, timeout: int = 30) -> subprocess.CompletedProcess:
    """Execute command as root via su."""
    full_cmd = ["su", "-c", cmd]
    try:
        result = subprocess.run(full_cmd, capture_output=True, text=True, timeout=timeout, shell=False)
        # Suppress DEBUG output for expected non-zero codes (pkill returns 1 if no process found)
        if result.returncode != 0 and result.returncode != 1 and result.returncode != 255:
            print(f"  [DEBUG] run_root rc={result.returncode}: {cmd[:80]}")
        return result
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Command timed out: {cmd}")

def run_adb(cmd: str, timeout: int = 30) -> subprocess.CompletedProcess:
    return run_root(f"am {cmd}", timeout=timeout)

def force_stop_game():
    run_adb(f"force-stop {PACKAGE_NAME}")
    run_root(f"pkill -9 -f {shlex.quote(PACKAGE_NAME)}")
    time.sleep(0.5)

def force_stop_xpl():
    run_adb(f"force-stop {XPL_PACKAGE}")
    time.sleep(0.5)

def clear_guest_cache():
    """Clear guest-specific cache while preserving game assets."""
    prefs_dir = f"/data/data/{PACKAGE_NAME}/shared_prefs"
    for pref in GUEST_PREFS_TO_DELETE:
        path = os.path.join(prefs_dir, pref)
        run_root(f"rm -f {shlex.quote(path)}")
    data_dir = f"/data/data/{PACKAGE_NAME}"
    for db_pattern in GUEST_DBS_TO_DELETE:
        run_root(f"find {shlex.quote(data_dir)} -name {shlex.quote(db_pattern)} -delete")
    for dir_name in GUEST_DIRS_TO_DELETE:
        path = f"{data_dir}/{dir_name}"
        run_root(f"rm -rf {shlex.quote(path)}")
    
    # Additional cache clearing for guest account (from regenerate.py analysis)
    # Clear all shared_prefs that might contain guest/login data
    run_root(f"find {shlex.quote(prefs_dir)} -name '*RIVER*' -delete")
    run_root(f"find {shlex.quote(prefs_dir)} -name '*LOGIN*' -delete")
    run_root(f"find {shlex.quote(prefs_dir)} -name '*GUEST*' -delete")
    run_root(f"find {shlex.quote(prefs_dir)} -name '*RIVERSDK*' -delete")
    run_root(f"find {shlex.quote(prefs_dir)} -name '*Auth*' -delete")
    run_root(f"find {shlex.quote(prefs_dir)} -name '*Token*' -delete")
    run_root(f"find {shlex.quote(prefs_dir)} -name '*Session*' -delete")
    run_root(f"find {shlex.quote(prefs_dir)} -name '*river*' -delete")
    
    # Clear databases
    run_root(f"find {shlex.quote(data_dir)} -name '*.db' -path '*/databases/*' -delete")
    run_root(f"find {shlex.quote(data_dir)} -name 'RiverSDK*' -delete")
    run_root(f"find {shlex.quote(data_dir)} -name 'WebOperations*' -delete")
    run_root(f"find {shlex.quote(data_dir)} -name 'River*' -delete")
    
    # Clear webview/cache directories
    for dir_name in ["app_webview", "river_sdk", "river_logs", "WebView", "cache", "code_cache", "no_backup"]:
        path = f"{data_dir}/{dir_name}"
        run_root(f"rm -rf {shlex.quote(path)}")
    
    # Clear unity/unity3d cache if exists
    run_root(f"find {shlex.quote(data_dir)} -name '*unity*' -type d -exec rm -rf {{}} + 2>/dev/null")
    run_root(f"find {shlex.quote(data_dir)} -name '*Unity*' -type d -exec rm -rf {{}} + 2>/dev/null")

def get_package_uid():
    """Get UID from Android package directory ownership."""
    result = run_root(f"stat -c %u /data/data/{PACKAGE_NAME}")
    if result.returncode != 0 or not result.stdout.strip():
        raise Exception(f"Failed to get package UID from stat")
    try:
        return int(result.stdout.strip())
    except ValueError:
        raise Exception(f"Invalid UID: {result.stdout.strip()}")

def find_xpl_db():
    """Auto-detect XPL-EX database path."""
    result = run_root("ls /data/misc/xplex-*/xlua.db 2>/dev/null | head -1")
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()
    # Fallback to known path
    return DB_PATH

def write_assignments(settings_dict, uid):
    """Write to assignments table for ALL hooks to work"""
    queries = []
    for hook, setting_key in HOOK_TO_SETTING.items():
        if setting_key in settings_dict:
            value = settings_dict[setting_key]
            v_escaped = str(value).replace("'", "''")
            queries.append(f"INSERT OR REPLACE INTO assignments(user,category,hook,installed,used,restricted,exception,old,new) VALUES(0,'{PACKAGE_NAME}','{hook}',-1,1,0,'','','{v_escaped}')")
    if queries:
        su_sqlite_many(queries)
        print(f"  Applied {len(queries)} assignment hooks")

def su_sqlite(query, *args):
    """Execute SQLite query via su"""
    # Build the SQL command
    if args:
        # Simple parameter substitution for safety
        query = query % tuple("'" + str(a).replace("'", "''") + "'" for a in args)
    cmd = f"sqlite3 {DB_PATH} {shlex.quote(query)}"
    result = subprocess.run(["su", "-c", cmd], capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"SQL error: {result.stderr}")
    return result.stdout.strip()

def su_sqlite_many(queries):
    """Execute multiple SQLite queries in one transaction via su"""
    sql = "BEGIN TRANSACTION;\n" + ";\n".join(queries) + ";\nCOMMIT;"
    cmd = f"sqlite3 {DB_PATH} {shlex.quote(sql)}"
    result = subprocess.run(["su", "-c", cmd], capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"SQL error: {result.stderr}")
    return result.stdout.strip()

class DB:
    @staticmethod
    def get_settings():
        out = su_sqlite("SELECT name,value FROM settings WHERE user=0 AND category=%s", PACKAGE_NAME)
        settings = {}
        for line in out.split('\n'):
            if '|' in line:
                k, v = line.split('|', 1)
                settings[k] = v
        return settings
    
    @staticmethod
    def apply(settings):
        queries = []
        for k, v in settings.items():
            v_escaped = str(v).replace("'", "''")
            queries.append(f"INSERT OR REPLACE INTO settings(user,category,name,value) VALUES(0,'{PACKAGE_NAME}','{k}','{v_escaped}')")
        if queries:
            for attempt in range(3):
                try:
                    su_sqlite_many(queries)
                    print(f"Applied {len(queries)} settings")
                    break
                except Exception as e:
                    if "database is locked" in str(e) and attempt < 2:
                        wait = (attempt + 1) * 2
                        print(f"  DB locked, retrying in {wait}s...")
                        time.sleep(wait)
                    else:
                        raise
        
        # Also write to assignments table for hooks
        uid = get_package_uid()
        write_assignments(settings, uid)
    
    @staticmethod
    def backup(name=None):
        s = DB.get_settings()
        if not name: name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        prof = {"name": name, "created": datetime.now().isoformat(), "package": PACKAGE_NAME, "settings": s}
        p = PROFILES_DIR / f"{name}.json"
        with open(p, 'w') as f: json.dump(prof, f, indent=2)
        print(f"Saved: {p}")
        return p
    
    @staticmethod
    def load(name):
        p = PROFILES_DIR / f"{name}.json"
        if not p.exists(): print(f"Not found: {name}"); return None
        with open(p) as f: return json.load(f)
    
    @staticmethod
    def list():
        res = []
        for f in PROFILES_DIR.glob("*.json"):
            try:
                with open(f) as pf: d = json.load(pf)
                res.append({"name": d.get("name", f.stem), "created": d.get("created","?"), "count": len(d.get("settings",{})), "device": d.get("device", "?"), "file": f.name})
            except: pass
        return res

class Gen:
    def __init__(self): self.dev = None
    def pick(self, dev_id=None):
        self.dev = next((d for d in DEVICE_PROFILES if d["id"]==dev_id), None) or random.choice(DEVICE_PROFILES)
        return self.dev
    def make(self, name=None, dev_id=None):
        d = self.pick(dev_id)
        api = list(d["builds"].keys())[-1]
        s = {}
        # Run RANDOMIZERS first, then DEVICE_SETTINGS so device profile takes precedence
        for k,fn in RANDOMIZERS.items(): s[k] = fn()
        for k,fn in DEVICE_SETTINGS.items(): s[k] = fn(d)
        s.update({"zone.timezone.id":"Atlantic/Reykjavik","zone.country.code":"ISL","zone.country.name":"Iceland","zone.language.tag":"is-IS","zone.language.iso":"is","zone.language.name":"Icelandic","zone.timezone.offset":"GMT+0","zone.timezone.display.name":"Greenwich Mean Time","network.allowed.list":"*","network.interfaces.allowed.list":"wlan0","apps.allow.list":"*","apps.block.list":"","user.agent":"Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36"})
        prof = {"name": name or f"prof_{d['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}", "created": datetime.now().isoformat(), "package": PACKAGE_NAME, "device": d["id"], "android": api, "settings": s}
        p = PROFILES_DIR / f"{prof['name']}.json"
        with open(p,'w') as f: json.dump(prof,f,indent=2)
        return prof, p

def header(t, subtitle=None):
    """Print a styled header"""
    print(f"\n{'─'*60}")
    print(f"  {t}")
    if subtitle:
        print(f"  {subtitle}")
    print(f"{'─'*60}")

def info(msg): print(f"  → {msg}")
def success(msg): print(f"  ✓ {msg}")
def error(msg): print(f"  ✗ {msg}")
def warn(msg): print(f"  ⚠ {msg}")

def get_active_profile(profiles):
    """Detect which saved profile matches current DB settings"""
    if not profiles:
        return None
    current = DB.get_settings()
    # Match by key identifiers: device model, android_id, drm_id
    for p in profiles:
        prof = DB.load(p['name'])
        if not prof or 'settings' not in prof:
            continue
        s = prof['settings']
        # Check key identifiers
        if (s.get('device.model') == current.get('device.model') and
            s.get('unique.android.id') == current.get('unique.android.id') and
            s.get('unique.drm.id') == current.get('unique.drm.id')):
            return p['name']
    return None

def cmd_list(a):
    profiles = DB().list()
    if not profiles:
        warn("No profiles found. Use 'gen' to create one.")
        return
    # Sort by created date (newest first)
    sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
    header("Profiles (sorted by date, newest first)")
    for i, p in enumerate(sorted_profiles, 1):
        created = p.get('created', '?')
        if created != '?':
            created = created[:19].replace('T', ' ')
        info(f"[{i}] {p['name']}")
        print(f"      Device: {p.get('device','?'):<12}  Created: {created}  Settings: {p['count']}")

def cmd_gen(a):
    dev = a[0] if a else None
    g = Gen()
    prof, path = g.make(dev_id=dev)
    header("Profile Generated")
    info(f"Name:     {prof['name']}")
    info(f"Device:   {prof['device']} (Android {prof['android']})")
    info(f"Settings: {len(prof['settings'])}")
    info(f"Path:     {path}")
    success("Done")

def pre_apply_workflow():
    """Run the required workflow before applying a profile (from regenerate.py)"""
    info("Stopping game...")
    force_stop_game()
    info("Stopping XPL...")
    force_stop_xpl()
    info("Clearing guest cache...")
    clear_guest_cache()
    info("Reloading XPL module...")
    reload_xpl()
    success("Pre-apply workflow complete")

def reload_xpl():
    """Force XPL to reload hooks by restarting the module"""
    run_root(f"pkill -9 -f {shlex.quote(XPL_PACKAGE)}")
    time.sleep(1)
    run_adb(f"startservice {XPL_PACKAGE}/.VXP")
    time.sleep(1)

def cmd_apply(a):
    if not a: 
        error("Usage: apply <name> [--no-confirm]")
        return
    prof = DB().load(a[0])
    if not prof: return
    
    no_confirm = "--no-confirm" in a
    
    header("Applying Profile")
    info(f"Name:     {prof['name']}")
    info(f"Settings: {len(prof.get('settings', {}))}")
    if not no_confirm and sys.stdin.isatty():
        if input("  Confirm? [y/N]: ").lower() != 'y': 
            warn("Cancelled")
            return
    pre_apply_workflow()
    DB.apply(prof["settings"])
    success("Profile applied successfully!")

def cmd_rand(a):
    warn("Randomize removed - profiles are static. Use 'regen' for new account or 'apply' to switch profiles.")

def cmd_regen(a):
    """Full regeneration: stop game/xpl, clear cache, apply random profile"""
    header("Full Account Regeneration")
    force_stop_game()
    force_stop_xpl()
    clear_guest_cache()
    success("Cache cleared")
    
    g = Gen()
    prof, _ = g.make("regen_" + datetime.now().strftime('%H%M%S'))
    info(f"Generated: {prof['name']}")
    DB.apply(prof["settings"])
    success("Regeneration complete!")
    return prof

def cmd_verify(a):
    """Verify assignments table"""
    header("Hook Assignments", f"Package: {PACKAGE_NAME}")
    out = su_sqlite("SELECT category, hook, new FROM assignments WHERE category LIKE '%roworld%';")
    count = 0
    for line in out.split('\n'):
        if '|' in line:
            cat, hook, new = line.split('|', 2)
            info(f"{hook}")
            print(f"      → {new}")
            count += 1
    success(f"Total: {count} hooks assigned")

def cmd_backup(a): DB().backup(a[0] if a else None)

def cmd_backup(a):
    name = a[0] if a else f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    header("Backup Profile")
    info(f"Name: {name}")
    DB().backup(name)
    success("Backup saved")

def cmd_current(a):
    header("Current Settings", f"Package: {PACKAGE_NAME}")
    settings = DB.get_settings()
    info(f"Total: {len(settings)} settings")
    for k in sorted(settings.keys()):
        info(f"{k} = {settings[k]}")

def cmd_switch(a):
    warn("Switch Device removed - profiles are static. Use 'apply <profile>' to switch.")

def cmd_devices(a):
    header("Available Device Profiles")
    for d in DEVICE_PROFILES:
        info(f"{d['id']}: {d['manufacturer']} {d['model']} ({d['soc']})")
        print(f"      Android: {','.join(d['builds'].keys())}")

def cmd_export(a):
    if not a:
        error("Usage: export <name> [out]")
        return
    prof = DB().load(a[0])
    if not prof: return
    out = a[1] if len(a)>1 else f"{prof['name']}_export.json"
    out_path = f"/data/data/com.termux/files/home/{out}"
    with open(out_path,'w') as f: json.dump(prof,f,indent=2)
    success(f"Exported to: {out_path}")

def cmd_import(a):
    if not a:
        error("Usage: import <file>")
        return
    with open(a[0]) as f: prof = json.load(f)
    if "settings" not in prof:
        error("Invalid profile format")
        return
    prof["name"] = prof.get("name", Path(a[0]).stem)
    prof["created"] = datetime.now().isoformat()
    with open(PROFILES_DIR / f"{prof['name']}.json",'w') as f: json.dump(prof,f,indent=2)
    success(f"Imported: {prof['name']}")

# ============================================================
# INTERACTIVE TUI MODE
# ============================================================

def cmd_tui(a):
    """Interactive TUI mode for profile management"""
    while True:
        profiles = DB.list()
        active = get_active_profile(profiles)
        header("XPL Profile Manager")
        print(f"  Target: {PACKAGE_NAME}")
        print(f"  Profiles: {len(profiles)}")
        print(f"  Active: {active if active else '(none)'}")
        print(f"  DB: {DB_PATH.split('/')[-2][:40]}")
        print()
        print("  1) List & Apply Profile")
        print("  2) Generate New Profile")
        print("  3) Full Regeneration (regen)")
        print("  4) Backup Current Profile")
        print("  5) Delete Profile(s)")
        print("  6) View Current Settings")
        print("  7) Verify Assignments")
        print("  0) Exit")
        print()
        
        try:
            choice = input("  Select [0-7]: ").strip()
        except (EOFError, KeyboardInterrupt):
            info("Goodbye!")
            break
        
        if choice == "0":
            info("Goodbye!")
            break
        elif choice == "1":
            tui_list_apply(profiles)
        elif choice == "2":
            tui_generate()
        elif choice == "3":
            cmd_regen([])
        elif choice == "4":
            tui_backup()
        elif choice == "5":
            tui_delete(profiles)
        elif choice == "6":
            cmd_current([])
        elif choice == "7":
            cmd_verify([])
        else:
            warn("Invalid option")
        
        if choice in "1234567":
            input("\n  Press Enter to continue...")

def tui_list_apply(profiles):
    if not profiles:
        warn("No profiles found. Generate one first!")
        return
    
    # Sort by created date (newest first)
    sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
    
    active = get_active_profile(profiles)
    header("Available Profiles (sorted by date, newest first)")
    for i, p in enumerate(sorted_profiles, 1):
        marker = " ★ ACTIVE" if p['name'] == active else ""
        created = p.get('created', '?')
        if created != '?':
            created = created[:19].replace('T', ' ')
        info(f"[{i}] {p['name']}{marker}")
        print(f"      Device: {p.get('device','?'):<12}  Created: {created}  Settings: {p['count']}")
    
    try:
        sel = input("\n  Select profile number to apply (Enter to cancel): ").strip()
        if not sel:
            return
        idx = int(sel) - 1
        if 0 <= idx < len(sorted_profiles):
            prof_name = sorted_profiles[idx]['name']
            info(f"Applying: {prof_name}")
            cmd_apply([prof_name])
        else:
            warn("Invalid selection")
    except (ValueError, EOFError):
        pass

def tui_generate():
    header("Available Devices")
    for i, d in enumerate(DEVICE_PROFILES, 1):
        builds = ",".join(d['builds'].keys())
        info(f"[{i}] {d['id']}: {d['manufacturer']} {d['model']} ({d['soc']})")
        print(f"      Android: {builds}")
    
    try:
        sel = input("\n  Select device [1-6] (Enter for random): ").strip()
        if not sel:
            dev_id = None
        else:
            idx = int(sel) - 1
            if 0 <= idx < len(DEVICE_PROFILES):
                dev_id = DEVICE_PROFILES[idx]['id']
            else:
                warn("Invalid selection")
                return
        cmd_gen([dev_id] if dev_id else [])
    except (ValueError, EOFError):
        pass

def tui_backup():
    name = input("\n  Backup name (Enter for auto): ").strip()
    cmd_backup([name] if name else [])

def tui_delete(profiles):
    if not profiles:
        warn("No profiles to delete")
        return
    
    header("Delete Profiles")
    for i, p in enumerate(profiles, 1):
        info(f"[{i}] {p['name']}  ({p['created'][:19]})")
    
    try:
        sel = input("\n  Select profiles to delete (space-separated, e.g. 1 3 5): ").strip()
        if not sel:
            return
        indices = [int(x)-1 for x in sel.split()]
        to_delete = [profiles[i]['name'] for i in indices if 0 <= i < len(profiles)]
        
        if not to_delete:
            warn("No valid profiles selected")
            return
        
        info(f"Will delete {len(to_delete)} profile(s):")
        for name in to_delete:
            print(f"    - {name}")
        
        if input("  Confirm? [y/N]: ").lower() == 'y':
            for name in to_delete:
                p = PROFILES_DIR / f"{name}.json"
                if p.exists():
                    p.unlink()
                    success(f"Deleted: {name}")
            success("Done!")
        else:
            info("Cancelled")
    except (ValueError, EOFError):
        pass

def cmd_alias(a):
    """Print bashrc alias for easy access"""
    header("Shell Aliases")
    alias = '''# XPL Profile Manager aliases
alias xpl='python3 ~/xpl-profile-manager.py'
alias xpl-tui='python3 ~/xpl-profile-manager.py tui'
alias xpl-tui2='python3 ~/xpl-profile-manager.py tui2'
alias xpl-regen='python3 ~/xpl-profile-manager.py regen'
alias xpl-list='python3 ~/xpl-profile-manager.py list'
alias xpl-current='python3 ~/xpl-profile-manager.py current'
'''
    print(alias)
    info("Add to ~/.bashrc:")
    print("  echo 'alias xpl=\"python3 ~/xpl-profile-manager.py\"' >> ~/.bashrc")
    print("  source ~/.bashrc")

# ============================================================
# CURSES-BASED TUI (arrow key navigation)
# ============================================================

def cmd_tui_curses(a):
    """Interactive curses-based TUI with arrow key navigation"""
    try:
        import curses
    except ImportError:
        print("curses not available. Install with: pkg install python3-curses")
        return
    
    def main(stdscr):
        curses.curs_set(0)  # Hide cursor
        stdscr.keypad(True)  # Enable arrow keys
        curses.start_color()
        # Professional color scheme
        curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)     # Primary accent
        curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_CYAN)     # Selected (inverted)
        curses.init_pair(3, curses.COLOR_WHITE, curses.COLOR_BLACK)    # Normal text
        curses.init_pair(4, curses.COLOR_RED, curses.COLOR_BLACK)      # Error/Delete
        curses.init_pair(5, curses.COLOR_GREEN, curses.COLOR_BLACK)    # Success/Active
        curses.init_pair(6, curses.COLOR_MAGENTA, curses.COLOR_BLACK)  # Highlight
        curses.init_pair(7, curses.COLOR_BLACK, curses.COLOR_WHITE)    # Header bar
        curses.init_pair(8, curses.COLOR_YELLOW, curses.COLOR_BLACK)   # Warning/Info
        
        # Enable default colors for transparency
        curses.use_default_colors()
        
        current_menu = "main"
        selected_idx = 0
        profiles = []
        selected_profiles = set()  # For multi-select in delete mode
        message = ""
        message_color = 3
        message_time = 0  # timestamp when message was set
        
        def load_profiles():
            nonlocal profiles
            profiles = DB.list()
        
        def set_message(msg, color=3):
            nonlocal message, message_color, message_time
            message = msg
            message_color = color
            message_time = time.time()
        
        def clear_message_if_expired():
            nonlocal message, message_time
            if message and time.time() - message_time > 2.0:  # 2 second timeout
                message = ""
                message_time = 0
        
        def confirm_delete_dialog(stdscr, profiles_to_delete):
            """Show curses confirmation dialog for deletion"""
            h, w = stdscr.getmaxyx()
            dialog_h = min(8 + len(profiles_to_delete), h - 4)
            dialog_w = min(60, w - 4)
            start_y = (h - dialog_h) // 2
            start_x = (w - dialog_w) // 2
            
            # Clear dialog area first (fill with spaces)
            for i in range(dialog_h + 1):
                stdscr.addstr(start_y + i, start_x, " " * dialog_w)
            
            # Draw dialog box with border
            # Top border
            stdscr.addstr(start_y, start_x, "┌" + "─" * (dialog_w - 2) + "┐")
            # Title
            stdscr.attron(curses.color_pair(8) | curses.A_BOLD)
            stdscr.addstr(start_y, start_x + 2, " CONFIRM DELETION ")
            stdscr.attroff(curses.color_pair(8) | curses.A_BOLD)
            # Separator
            stdscr.addstr(start_y + 1, start_x, "├" + "─" * (dialog_w - 2) + "┤")
            # Content
            stdscr.addstr(start_y + 2, start_x + 2, f"Delete {len(profiles_to_delete)} profile(s):")
            
            for i, name in enumerate(profiles_to_delete):
                if start_y + 3 + i < start_y + dialog_h - 2:
                    stdscr.addstr(start_y + 3 + i, start_x + 4, f"• {name}"[:dialog_w-4])
            
            # Bottom separator
            stdscr.addstr(start_y + dialog_h - 2, start_x, "├" + "─" * (dialog_w - 2) + "┤")
            # Footer
            stdscr.attron(curses.color_pair(2))
            stdscr.addstr(start_y + dialog_h - 1, start_x + 2, " [y] Yes  [n] No ")
            stdscr.attroff(curses.color_pair(2))
            # Bottom border
            stdscr.addstr(start_y + dialog_h, start_x, "└" + "─" * (dialog_w - 2) + "┘")
            stdscr.refresh()
            
            # Wait for y/n
            while True:
                key = stdscr.getch()
                if key in (ord('y'), ord('Y')):
                    return True
                elif key in (ord('n'), ord('N'), 27, ord('q'), ord('Q')):  # ESC, q, n
                    return False
        
        def draw_header(stdscr, title):
            h, w = stdscr.getmaxyx()
            # Header bar
            stdscr.attron(curses.color_pair(7))
            stdscr.addstr(0, 0, " " * (w - 1))
            stdscr.addstr(0, 2, f" {title} "[:w-4])
            stdscr.attroff(curses.color_pair(7))
            stdscr.addstr(1, 0, "─" * (w - 1))
        
        def draw_footer(stdscr, msg="", color=3):
            clear_message_if_expired()
            h, w = stdscr.getmaxyx()
            stdscr.addstr(h-2, 0, "─" * (w - 1))
            if msg:
                stdscr.attron(curses.color_pair(color))
                stdscr.addstr(h-1, 2, msg[:w-4])
                stdscr.attroff(curses.color_pair(color))
            else:
                stdscr.addstr(h-1, 2, "↑/↓: Navigate  Enter: Select  q: Back/Quit  r: Refresh")
        
        def draw_main_menu(stdscr):
            h, w = stdscr.getmaxyx()
            load_profiles()
            active = get_active_profile(profiles)
            menu_items = [
                ("1", "List & Apply Profile", f"({len(profiles)} profiles)"),
                ("2", "Generate New Profile", "Pick device"),
                ("3", "Full Regeneration (regen)", "New account"),
                ("4", "Backup Current Profile", "Custom name"),
                ("5", "Delete Profile(s)", "Multi-select"),
                ("6", "View Current Settings", ""),
                ("7", "Verify Assignments", ""),
                ("0", "Exit", ""),
            ]
            
            draw_header(stdscr, f"XPL Profile Manager v{VERSION} - {PACKAGE_NAME}")
            
            # Status panel
            status_y = 3
            stdscr.attron(curses.color_pair(8))
            stdscr.addstr(status_y, 2, f"Profiles: {len(profiles)}")
            stdscr.attroff(curses.color_pair(8))
            status_y += 1
            stdscr.attron(curses.color_pair(5))
            stdscr.addstr(status_y, 2, f"Active: {active if active else '(none)'}")
            stdscr.attroff(curses.color_pair(5))
            status_y += 1
            db_short = DB_PATH.split('/')[-2][:40]
            stdscr.addstr(status_y, 2, f"DB: {db_short}")
            status_y += 1
            stdscr.addstr(status_y, 0, "─" * (w - 1))
            
            start_y = status_y + 1
            for i, (key, desc, info) in enumerate(menu_items):
                y = start_y + i
                if y >= h - 3: break
                
                if i == selected_idx:
                    stdscr.attron(curses.color_pair(2))
                    stdscr.addstr(y, 2, f"  {key}  {desc}")
                    if info:
                        stdscr.attron(curses.color_pair(8))
                        stdscr.addstr(y, w - len(info) - 4, info)
                        stdscr.attroff(curses.color_pair(8))
                    stdscr.attroff(curses.color_pair(2))
                else:
                    stdscr.addstr(y, 4, f"  {key}  {desc}")
                    if info:
                        stdscr.attron(curses.color_pair(3))
                        stdscr.addstr(y, w - len(info) - 4, info)
                        stdscr.attroff(curses.color_pair(3))
                    if info:
                        stdscr.attron(curses.color_pair(3))
                        stdscr.addstr(y, w - len(info) - 4, info)
                        stdscr.attroff(curses.color_pair(3))
                        stdscr.addstr(y, w - len(info) - 4, info)
                        stdscr.attroff(curses.color_pair(3))
            
            draw_footer(stdscr, message, message_color)
        
        def draw_profile_list(stdscr):
                    load_profiles()
                    h, w = stdscr.getmaxyx()
                    is_delete_mode = current_menu == "profile_delete"
                    title = "Select Profiles to Delete (Space: toggle)" if is_delete_mode else "Select Profile to Apply"
                    draw_header(stdscr, title)
            
                    if not profiles:
                        stdscr.addstr(5, 4, "No profiles found. Generate one first!")
                        draw_footer(stdscr, "Press q/ESC to return...", 3)
                        return
            
                    # Get active profile
                    active_profile = get_active_profile(profiles)
            
                    # Sort profiles by created date (newest first)
                    sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
            
                    start_y = 5
                    max_visible = (h - start_y - 4) // 2
                    if max_visible < 1: max_visible = 1
            
                    scroll_offset = 0
                    if selected_idx >= max_visible:
                        scroll_offset = selected_idx - max_visible + 1
            
                    for i, p in enumerate(sorted_profiles):
                        if i < scroll_offset: continue
                        display_idx = i - scroll_offset
                        y = start_y + display_idx * 2
                        if y >= h - 3: break
                
                        try:
                            prof = DB.load(p['name'])
                            device = prof.get('device', '?') if prof else '?'
                        except:
                            device = '?'
                
                        is_selected = p['name'] in selected_profiles
                        is_active = p['name'] == active_profile
                        prefix = "✓ " if is_selected else "  "
                        active_marker = "★ " if is_active else "  "
                        cursor = "► " if i == selected_idx else "  "
                
                        # Format date nicely
                        created = p.get('created', '?')
                        if created != '?':
                            created = created[:19].replace('T', ' ')
                
                        # Build lines with fixed-width columns
                        name_part = f"{prefix}{active_marker}{p['name']}"
                        info_part = f"Device: {device:<12}  Created: {created}  Settings: {p['count']}"
                        if is_active:
                            info_part += "  [ACTIVE]"
                
                        if i == selected_idx:
                            stdscr.attron(curses.color_pair(2))
                            stdscr.addstr(y, 2, f"{cursor}{name_part}"[:w-2])
                            stdscr.addstr(y+1, 4, info_part[:w-4])
                            stdscr.attroff(curses.color_pair(2))
                        elif is_selected:
                            stdscr.attron(curses.color_pair(4))
                            stdscr.addstr(y, 2, name_part[:w-2])
                            stdscr.addstr(y+1, 4, info_part[:w-4])
                            stdscr.attroff(curses.color_pair(4))
                        elif is_active:
                            stdscr.attron(curses.color_pair(5) | curses.A_BOLD)
                            stdscr.addstr(y, 2, name_part[:w-2])
                            stdscr.addstr(y+1, 4, info_part[:w-4])
                            stdscr.attroff(curses.color_pair(5) | curses.A_BOLD)
                        else:
                            stdscr.addstr(y, 2, name_part[:w-2])
                            stdscr.attron(curses.color_pair(3))
                            stdscr.addstr(y+1, 4, info_part[:w-4])
                            stdscr.attroff(curses.color_pair(3))
            
                    # Footer (after for loop)
                        if is_delete_mode:
                            draw_footer(stdscr, f"Selected: {len(selected_profiles)}  Space: toggle  Enter: delete  q/ESC: cancel", message_color if message else 3)
                        else:
                            draw_footer(stdscr, message, message_color)

                    # Footer (after for loop)
                    if is_delete_mode:
                        draw_footer(stdscr, f"Selected: {len(selected_profiles)}  Space: toggle  Enter: delete  q/ESC: cancel", message_color if message else 3)
                    else:
                        draw_footer(stdscr, message, message_color)


        def draw_device_list(stdscr):
            h, w = stdscr.getmaxyx()
            draw_header(stdscr, "Select Device Profile")
            
            menu_items = []
            for d in DEVICE_PROFILES:
                builds = ",".join(d['builds'].keys())
                menu_items.append((d['id'], f"{d['manufacturer']} {d['model']} ({d['soc']})", f"Android: {builds}"))
            
            start_y = 5
            max_visible = (h - start_y - 4) // 2
            if max_visible < 1: max_visible = 1
            
            scroll_offset = 0
            if selected_idx >= max_visible:
                scroll_offset = selected_idx - max_visible + 1
            
            for i, (dev_id, desc, info) in enumerate(menu_items):
                if i < scroll_offset: continue
                display_idx = i - scroll_offset
                y = start_y + display_idx * 2
                if y >= h - 3: break
                
                if i == selected_idx:
                    stdscr.attron(curses.color_pair(2) | curses.A_BOLD)
                    stdscr.addstr(y, 2, f"► {desc}"[:w-2])
                    stdscr.addstr(y+1, 4, info[:w-4])
                    stdscr.attroff(curses.color_pair(2) | curses.A_BOLD)
                else:
                    stdscr.addstr(y, 4, desc[:w-4])
                    stdscr.attron(curses.color_pair(3))
                    stdscr.addstr(y+1, 6, info[:w-6])
                    stdscr.attroff(curses.color_pair(3))
            
            draw_footer(stdscr, message, message_color)
        
        def handle_main_input(key):
            nonlocal current_menu, selected_idx
            menu_count = 8
            
            if key == curses.KEY_UP:
                selected_idx = (selected_idx - 1) % menu_count
            elif key == curses.KEY_DOWN:
                selected_idx = (selected_idx + 1) % menu_count
            elif key in (curses.KEY_ENTER, 10, 13):  # Enter
                if selected_idx == 0:  # List & Apply
                    current_menu = "profile_list"
                    selected_idx = 0
                elif selected_idx == 1:  # Generate
                    current_menu = "device_list_gen"
                    selected_idx = 0
                elif selected_idx == 2:  # Regen
                    curses.endwin()
                    cmd_regen([])
                    set_message("Regeneration complete!", 2)
                    load_profiles()
                elif selected_idx == 3:  # Backup
                    curses.endwin()
                    name = input("\n  Backup name (Enter for auto): ").strip()
                    cmd_backup([name] if name else [])
                    set_message("Backup saved!", 2)
                    load_profiles()
                elif selected_idx == 4:  # Delete
                    current_menu = "profile_delete"
                    selected_idx = 0
                elif selected_idx == 5:  # Current settings
                    curses.endwin()
                    cmd_current([])
                    set_message("Done", 3)
                    load_profiles()
                elif selected_idx == 6:  # Verify
                    curses.endwin()
                    cmd_verify([])
                    set_message("Done", 3)
                    load_profiles()
                elif selected_idx == 7:  # Exit
                    return False
            elif key == ord('r') or key == ord('R'):
                load_profiles()
                set_message("Refreshed", 3)
            elif key == ord('?') or key == ord('h'):  # Help screen
                show_help_dialog(stdscr)
            elif key == ord('q') or key == ord('Q'):
                return False
            
            return True
        
        def show_help_dialog(stdscr):
            """Show help dialog with keyboard shortcuts"""
            h, w = stdscr.getmaxyx()
            dialog_w = min(50, w - 4)
            dialog_h = 18
            start_y = (h - dialog_h) // 2
            start_x = (w - dialog_w) // 2
            
            # Clear and draw help dialog
            for i in range(dialog_h + 1):
                stdscr.addstr(start_y + i, start_x, " " * (dialog_w + 2))
            
            # Border
            stdscr.addstr(start_y, start_x, "┌" + "─" * (dialog_w) + "┐")
            stdscr.attron(curses.color_pair(8) | curses.A_BOLD)
            stdscr.addstr(start_y, start_x + 2, " KEYBOARD SHORTCUTS ")
            stdscr.attroff(curses.color_pair(8) | curses.A_BOLD)
            stdscr.addstr(start_y + 1, start_x, "├" + "─" * (dialog_w) + "┤")
            
            help_items = [
                ("Navigation", ""),
                ("↑ / k", "Move up"),
                ("↓ / j", "Move down"),
                ("Enter / l", "Select / Apply"),
                ("", ""),
                ("Actions", ""),
                ("Space", "Toggle selection (delete mode)"),
                ("r / R", "Refresh profiles"),
                ("? / h", "Show this help"),
                ("", ""),
                ("Dialog", ""),
                ("y / Y", "Confirm (Yes)"),
                ("n / N / q / ESC", "Cancel / Go back"),
                ("", ""),
                ("Global", ""),
                ("q / Q", "Quit application"),
            ]
            
            for i, (key, desc) in enumerate(help_items):
                if not key and not desc:
                    stdscr.addstr(start_y + 3 + i, start_x + 2, "")
                elif not key:
                    stdscr.attron(curses.color_pair(8) | curses.A_BOLD)
                    stdscr.addstr(start_y + 3 + i, start_x + 2, desc)
                    stdscr.attroff(curses.color_pair(8) | curses.A_BOLD)
                else:
                    stdscr.attron(curses.color_pair(6))
                    stdscr.addstr(start_y + 3 + i, start_x + 4, key[:12])
                    stdscr.attroff(curses.color_pair(6))
                    stdscr.addstr(start_y + 3 + i, start_x + 18, desc)
            
            # Border
            stdscr.addstr(start_y + dialog_h - 2, start_x, "├" + "─" * (dialog_w) + "┤")
            stdscr.attron(curses.color_pair(8))
            stdscr.addstr(start_y + dialog_h - 1, start_x + 2, " Press any key to close ")
            stdscr.attroff(curses.color_pair(8))
            stdscr.addstr(start_y + dialog_h, start_x, "└" + "─" * (dialog_w) + "┐")
            stdscr.refresh()
            
            # Wait for key
            stdscr.getch()
        
        def handle_profile_list_input(key):
            nonlocal current_menu, selected_idx
            load_profiles()
            if not profiles:
                if key in (curses.KEY_ENTER, 10, 13, ord('q'), ord('Q'), 27):
                    current_menu = "main"
                    selected_idx = 0
                return True
            
            max_idx = len(profiles) - 1
            
            if key == curses.KEY_UP:
                selected_idx = max(0, selected_idx - 1)
            elif key == curses.KEY_DOWN:
                selected_idx = min(max_idx, selected_idx + 1)
            elif key in (curses.KEY_ENTER, 10, 13):
                prof_name = profiles[selected_idx]['name']
                curses.endwin()
                print(f"\n  Applying: {prof_name}")
                cmd_apply([prof_name, "--no-confirm"])
                set_message("Applied!", 2)
                load_profiles()
                if selected_idx >= len(profiles):
                    selected_idx = len(profiles) - 1
            elif key == ord('q') or key == ord('Q') or key == 27:  # ESC
                current_menu = "main"
                selected_idx = 0
            elif key == ord('r') or key == ord('R'):
                load_profiles()
                set_message("Refreshed", 3)
            
            return True
        
        def handle_device_list_gen(key):
            nonlocal current_menu, selected_idx
            max_idx = len(DEVICE_PROFILES) - 1
            
            if key == curses.KEY_UP:
                selected_idx = max(0, selected_idx - 1)
            elif key == curses.KEY_DOWN:
                selected_idx = min(max_idx, selected_idx + 1)
            elif key in (curses.KEY_ENTER, 10, 13):
                dev_id = DEVICE_PROFILES[selected_idx]['id']
                curses.endwin()
                cmd_gen([dev_id])
                set_message(f"Generated {dev_id} profile", 2)
                load_profiles()
                current_menu = "main"
                selected_idx = 0
            elif key == ord('q') or key == ord('Q') or key == 27:
                current_menu = "main"
                selected_idx = 0
            elif key == ord('r') or key == ord('R'):
                load_profiles()
                set_message("Refreshed", 3)
            
            return True
        
        def handle_profile_delete(key):
            nonlocal current_menu, selected_idx, selected_profiles
            load_profiles()
            if not profiles:
                if key in (curses.KEY_ENTER, 10, 13, ord('q'), ord('Q'), 27):
                    current_menu = "main"
                    selected_idx = 0
                    selected_profiles.clear()
                return True
            
            # Sort profiles by created date (newest first) - same as display
            sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
            max_idx = len(sorted_profiles) - 1
            
            if key == curses.KEY_UP:
                selected_idx = max(0, selected_idx - 1)
            elif key == curses.KEY_DOWN:
                selected_idx = min(max_idx, selected_idx + 1)
            elif key == ord(' '):  # Space to toggle selection
                prof_name = sorted_profiles[selected_idx]['name']
                if prof_name in selected_profiles:
                    selected_profiles.remove(prof_name)
                else:
                    selected_profiles.add(prof_name)
            elif key in (curses.KEY_ENTER, 10, 13):  # Enter to delete selected
                if not selected_profiles:
                    prof_name = sorted_profiles[selected_idx]['name']
                    to_delete = [prof_name]
                else:
                    to_delete = list(selected_profiles)
                
                # Show curses confirmation dialog
                confirm = confirm_delete_dialog(stdscr, to_delete)
                if confirm:
                    for name in to_delete:
                        p = PROFILES_DIR / f"{name}.json"
                        if p.exists():
                            p.unlink()
                    set_message(f"Deleted {len(to_delete)} profile(s)", 2)
                else:
                    set_message("Cancelled", 3)
                
                selected_profiles.clear()
                load_profiles()
                # Recalculate max_idx after reload
                sorted_profiles = sorted(profiles, key=lambda p: p.get('created', ''), reverse=True)
                if selected_idx >= len(sorted_profiles):
                    selected_idx = max(0, len(sorted_profiles) - 1)
            elif key == ord('q') or key == ord('Q') or key == 27:
                current_menu = "main"
                selected_idx = 0
                selected_profiles.clear()
            elif key == ord('r') or key == ord('R'):
                load_profiles()
                set_message("Refreshed", 3)
            
            return True
        
        # Main loop
        load_profiles()
        handlers = {
            "main": (draw_main_menu, handle_main_input),
            "profile_list": (draw_profile_list, handle_profile_list_input),
            "device_list_gen": (draw_device_list, handle_device_list_gen),
            "profile_delete": (draw_profile_list, handle_profile_delete),
        }
        
        running = True
        while running:
            stdscr.erase()
            draw_fn, handle_fn = handlers.get(current_menu, (draw_main_menu, handle_main_input))
            draw_fn(stdscr)
            stdscr.refresh()
            
            try:
                key = stdscr.getch()
                if key == -1: continue
                running = handle_fn(key)
            except KeyboardInterrupt:
                break
        
        return True
    
    try:
        curses.wrapper(main)
    except Exception as e:
        print(f"TUI Error: {e}")
        import traceback
        traceback.print_exc()

CMDS = {"list":(cmd_list,"List profiles"),"gen":(cmd_gen,"Generate profile [device_id]"),"apply":(cmd_apply,"Apply profile <name>"),"regen":(cmd_regen,"Full regen: stop, clear cache, randomize"),"verify":(cmd_verify,"Verify assignments table"),"backup":(cmd_backup,"Backup current [name]"),"current":(cmd_current,"Show current settings"),"devices":(cmd_devices,"List devices"),"export":(cmd_export,"Export profile <name> [out]"),"import":(cmd_import,"Import profile <file>"),"tui":(cmd_tui,"Interactive TUI mode (simple)"),"tui2":(cmd_tui_curses,"Interactive TUI mode (curses, arrow keys)"),"alias":(cmd_alias,"Print bashrc alias")}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        header("XPL Profile Manager"); print(f"Pkg: {PACKAGE_NAME}\nDB: {DB_PATH}\nProfiles: {PROFILES_DIR}\n")
        for c,(_,d) in CMDS.items(): print(f"  {c:<12} {d}")
        sys.exit()
    c = sys.argv[1]
    if c not in CMDS: print(f"Unknown: {c}"); sys.exit(1)
    # Check database exists via su
    try:
        subprocess.run(["su", "-c", f"test -f {DB_PATH}"], check=True)
    except:
        print(f"DB not found: {DB_PATH}"); sys.exit(1)
    try: CMDS[c][0](sys.argv[2:])
    except Exception as e: print(f"Error: {e}"); import traceback; traceback.print_exc()