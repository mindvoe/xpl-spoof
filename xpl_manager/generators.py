"""Random value generators for spoofing profiles."""

import random
import string
from typing import Callable
from xpl_manager.devices import DeviceProfile


class RandomStringGenerator:
    NUMBERS = "0123456789"
    UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    LOWER = "abcdefghijklmnopqrstuvwxyz"
    HEX = "0123456789ABCDEF"

    @staticmethod
    def hex(length: int) -> str:
        return ''.join(random.choice(RandomStringGenerator.HEX) for _ in range(length))

    @staticmethod
    def num(length: int) -> str:
        return ''.join(random.choice(RandomStringGenerator.NUMBERS) for _ in range(length))

    @staticmethod
    def alphanum(length: int) -> str:
        chars = RandomStringGenerator.NUMBERS + RandomStringGenerator.UPPER + RandomStringGenerator.LOWER
        return ''.join(random.choice(chars) for _ in range(length))


class Randomizers:
    @staticmethod
    def imei() -> str:
        return RandomStringGenerator.num(15)

    @staticmethod
    def meid() -> str:
        return RandomStringGenerator.hex(14).upper()

    @staticmethod
    def android_id() -> str:
        return RandomStringGenerator.hex(16).lower()

    @staticmethod
    def gsf_id() -> str:
        return RandomStringGenerator.hex(16).upper()

    @staticmethod
    def mac() -> str:
        raw = RandomStringGenerator.hex(12).upper()
        return ':'.join(raw[i:i+2] for i in range(0, 12, 2))

    @staticmethod
    def uuid() -> str:
        return (
            f"{random.randint(0, 0xffffffff):08x}-"
            f"{random.randint(0, 0xffff):04x}-"
            f"{random.randint(0, 0xffff):04x}-"
            f"{random.randint(0, 0xffff):04x}-"
            f"{random.randint(0, 0xffffffffffff):012x}"
        )

    @staticmethod
    def serial() -> str:
        return RandomStringGenerator.alphanum(12)

    @staticmethod
    def iccid() -> str:
        return "89" + RandomStringGenerator.num(18) + str(random.randint(0, 9))

    @staticmethod
    def imsi(mcc: str = "274", mnc: str = "299") -> str:
        return mcc + mnc + RandomStringGenerator.num(9)

    @staticmethod
    def msisdn_simple() -> str:
        return RandomStringGenerator.num(10)

    @staticmethod
    def ssid() -> str:
        prefixes = ["FBI", "NSA", "CIA", "Guest", "Free", "Home", "Office", "Cafe", "Hotel"]
        return random.choice(prefixes) + "-" + RandomStringGenerator.alphanum(4)

    @staticmethod
    def ipv4() -> str:
        return f"{random.randint(1, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"

    @staticmethod
    def gateway() -> str:
        return f"192.168.{random.randint(0, 255)}.1"

    @staticmethod
    def dns() -> str:
        return random.choice(["1.1.1.1", "8.8.8.8", "9.9.9.9", "208.67.222.222"])

    @staticmethod
    def boot_id() -> str:
        return Randomizers.uuid()

    @staticmethod
    def drm_id() -> str:
        return ''.join(random.choice(string.hexdigits.lower()) for _ in range(64))

    @staticmethod
    def adv_id() -> str:
        return Randomizers.uuid()

    @staticmethod
    def oaid() -> str:
        return Randomizers.uuid()

    @staticmethod
    def vaid() -> str:
        return f"{random.randint(0, 0xffffffff):08x}-u4ls-k487-f35f-h37afe0pomwq"

    @staticmethod
    def aaid() -> str:
        return Randomizers.vaid()

    @staticmethod
    def bt_name() -> str:
        brands = ["Galaxy", "iPhone", "Pixel", "OnePlus", "Xiaomi", "OPPO", "Vivo", "Moto", "Nokia", "Sony"]
        return random.choice(brands) + " " + RandomStringGenerator.alphanum(4)

    @staticmethod
    def vbmeta() -> str:
        return RandomStringGenerator.hex(64).lower()


# Mapping of setting key -> randomizer function
RANDOMIZERS: dict[str, Callable[[], str]] = {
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
    "android.build.fingerprint": lambda: Randomizers.uuid(),  # placeholder, overridden by device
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


# Device-specific settings derived from device profile
DEVICE_SETTINGS: dict[str, Callable[[DeviceProfile], str]] = {
    "device.manufacturer": lambda p: p.manufacturer,
    "device.brand": lambda p: p.brand,
    "device.model": lambda p: p.model,
    "device.codename": lambda p: p.device,
    "android.build.version": lambda p: p.latest_api,
    "android.build.version.sdk": lambda p: {"14": "34", "15": "35", "16": "36"}[p.latest_api],
    "android.build.fingerprint": lambda p: p.latest_build,
    "android.build.id": lambda p: p.latest_build.split("/")[2],
    "android.build.display.id": lambda p: p.latest_build.split("/")[2],
    "android.build.description": lambda p: (
        f"{p.brand}_{p.device}-user {p.latest_api} "
        f"{p.latest_build.split('/')[2]} release-keys"
    ),
    "android.build.flavor": lambda p: f"{p.brand}_{p.device}-user",
    "android.build.codename": lambda p: f"{p.brand}_{p.device}",
    "soc.board.manufacturer": lambda p: p.manufacturer,
    "soc.board.model": lambda p: p.soc,
    "soc.cpu.architecture": lambda p: p.arch,
    "soc.cpu.processor.count": lambda p: str(p.cpu),
    "soc.cpu.abi": lambda p: p.abi,
    "soc.cpu.abi.list": lambda p: f"{p.abi},armeabi-v7a,armeabi",
    "soc.board.config.code.name": lambda p: p.board,
    "soc.board.manufacturer.id": lambda p: p.hardware,
    "soc.gpu.open.gles.renderer": lambda p: (
        "Adreno 750" if "Snapdragon" in p.soc else "Mali-G715"
    ),
    "hardware.memory.total": lambda p: "12",
    "hardware.memory.available": lambda p: "7",
    "display.width": lambda p: "1400",
    "display.height": lambda p: "3100",
    "display.refresh.rate.hz": lambda p: "120",
    "display.density.dpi": lambda p: "560",
    "hardware.camera.count": lambda p: "4",
    "battery.capacity.mah": lambda p: "5000",
}


def generate_profile(device: DeviceProfile | None = None, name: str | None = None) -> dict:
    """Generate a complete spoofing profile."""
    from datetime import datetime
    from xpl_manager.devices import DEVICE_PROFILES
    from xpl_manager.hooks import DEFAULT_LOCALE

    if device is None:
        device = random.choice(DEVICE_PROFILES)

    settings = {}

    # Random values first
    for key, fn in RANDOMIZERS.items():
        settings[key] = fn()

    # Device-specific settings (override random)
    for key, fn in DEVICE_SETTINGS.items():
        settings[key] = fn(device)

    # Default locale/network settings
    settings.update(DEFAULT_LOCALE)

    profile_name = name or f"prof_{device.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    return {
        "name": profile_name,
        "created": datetime.now().isoformat(),
        "package": "com.ggv.roworldsea.aos",
        "device": device.id,
        "android": device.latest_api,
        "settings": settings,
    }