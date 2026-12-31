"""Home Assistant integration over MQTT (with MQTT discovery).

Runs as its own small service. It reads the player status that the OLED
service already writes for the setup page and publishes it to MQTT; commands
from Home Assistant go into the same command queue the setup page uses.

Entities (all grouped under one device "Chapter Player <hostname>"):
  sensors        Status, Titel, Autor, Kapitel, Fortschritt, Akku, Profil, Hörzeit heute
  binary sensor  Lädt, Hörzeit erreicht, Problem
  diagnosis      Temperatur, Arbeitsspeicher, Speicherkarte, WLAN-Signal, Letzter Start,
                 Offline-Bücher, Offline-Speicher, Bücher, Hörzeit 7 Tage (once a minute)
  number         Lautstärke (settable)
  buttons        Abspielen, Pause, 15 Minuten mehr
  select         Profil (only when profiles are configured)

The names follow the language chosen on the web page (German until somebody
chooses English); the unique ids never change, so Home Assistant keeps the
entity ids and automations when the language changes.
"""
from __future__ import annotations

import json
import math
import re
import socket
import time
from typing import Any

from . import __version__, i18n
from .config import AppConfig, load_config
from .device_report import DeviceReport
from .listening_log import today_seconds
from .player_control import WebPlayerStatus, load_web_player_status, queue_web_player_command

DISCOVERY_PREFIX = "homeassistant"
STATUS_INTERVAL_SECONDS = 2.0
FULL_REPUBLISH_SECONDS = 300.0
CONFIG_CHECK_SECONDS = 30.0
STALE_STATUS_SECONDS = 120.0
DEVICE_SECONDS = 60.0


def device_id() -> str:
    return "chapter_" + re.sub(r"[^a-z0-9_]", "_", socket.gethostname().lower())


def base_topic() -> str:
    return f"chapter/{device_id()}"


NAMES = {
    "de": {
        "state": "Status", "title": "Titel", "author": "Autor", "chapter": "Kapitel", "progress": "Fortschritt",
        "limit_left": "Hörzeit übrig", "limit_reached": "Hörzeit erreicht", "more_time": "15 Minuten mehr",
        "listened_today": "Hörzeit heute", "profile": "Profil", "volume": "Lautstärke", "play": "Abspielen",
        "pause": "Pause", "battery": "Akku", "charging": "Lädt", "output": "Ausgabe",
        "profile_select": "Profil wählen", "speaker": "Lautsprecher", "headphones": "Kopfhörer",
        "temperature": "Temperatur", "memory": "Arbeitsspeicher", "card": "Speicherkarte", "wifi": "WLAN-Signal",
        "last_boot": "Letzter Start", "offline_books": "Offline-Bücher", "offline_gb": "Offline-Speicher",
        "library_books": "Bücher", "listened_week": "Hörzeit 7 Tage", "problem": "Problem",
    },
    "en": {
        "state": "Status", "title": "Title", "author": "Author", "chapter": "Chapter", "progress": "Progress",
        "limit_left": "Listening time left", "limit_reached": "Listening time used up", "more_time": "15 more minutes",
        "listened_today": "Listened today", "profile": "Profile", "volume": "Volume", "play": "Play",
        "pause": "Pause", "battery": "Battery", "charging": "Charging", "output": "Output",
        "profile_select": "Choose profile", "speaker": "Speaker", "headphones": "Headphones",
        "temperature": "Temperature", "memory": "Memory", "card": "SD card", "wifi": "Wi-Fi signal",
        "last_boot": "Last start", "offline_books": "Offline books", "offline_gb": "Offline storage",
        "library_books": "Books", "listened_week": "Listened in 7 days", "problem": "Problem",
    },
}
HEADPHONE_WORDS = {NAMES[language]["headphones"].casefold() for language in NAMES} | {"headphones"}


def name(key: str) -> str:
    return NAMES[i18n.language(default="de")][key]


def playback_state(status: WebPlayerStatus) -> str:
    if not status.has_session:
        return "idle"
    return "playing" if status.is_playing else "paused"


def status_payload(status: WebPlayerStatus, profile_seconds_today: float) -> dict[str, Any]:
    progress = round(100 * status.current_time / status.duration, 1) if status.duration else 0
    return {
        "state": playback_state(status),
        "title": status.title,
        "author": status.author,
        "chapter": status.chapter,
        "progress": progress,
        "volume": 0 if status.muted else status.volume_percent,
        "battery": status.battery_percent if status.battery_percent >= 0 else None,
        "charging": "ON" if status.charging else "OFF",
        "profile": status.profile,
        "listened_today": round(profile_seconds_today / 60),
        "limit_left": math.ceil(status.limit_left / 60) if status.limit_left >= 0 else None,
        "limit_reached": "ON" if status.limit_left == 0 else "OFF",
        "output": name("headphones") if status.output == "headphones" else name("speaker"),
    }


def discovery_messages(status: WebPlayerStatus) -> list[tuple[str, dict[str, Any]]]:
    node = device_id()
    base = base_topic()
    device = {
        "identifiers": [node],
        "name": f"Chapter Player {socket.gethostname()}",
        "manufacturer": "Chapter (Mgns55/franz-hoerbuch)",
        "model": "Audiobookshelf player",
        "sw_version": __version__,
    }
    common = {"availability_topic": f"{base}/availability", "device": device}

    def sensor(key: str, name: str, **extra: Any) -> tuple[str, dict[str, Any]]:
        return (
            f"{DISCOVERY_PREFIX}/sensor/{node}/{key}/config",
            {
                **common,
                "name": name,
                "unique_id": f"{node}_{key}",
                "state_topic": f"{base}/state",
                "value_template": "{{ value_json.%s }}" % key,
                **extra,
            },
        )

    messages = [
        sensor("state", name("state"), icon="mdi:book-music"),
        sensor("title", name("title"), icon="mdi:book-open-variant"),
        sensor("author", name("author"), icon="mdi:account"),
        sensor("chapter", name("chapter"), icon="mdi:format-list-numbered"),
        sensor("progress", name("progress"), unit_of_measurement="%", icon="mdi:progress-clock"),
        sensor("listened_today", name("listened_today"), unit_of_measurement="min", icon="mdi:timer-outline"),
        sensor("profile", name("profile"), icon="mdi:account-child"),
        (
            f"{DISCOVERY_PREFIX}/number/{node}/volume/config",
            {
                **common,
                "name": name("volume"),
                "unique_id": f"{node}_volume",
                "state_topic": f"{base}/state",
                "value_template": "{{ value_json.volume }}",
                "command_topic": f"{base}/volume/set",
                "min": 0,
                "max": 100,
                "step": 5,
                "unit_of_measurement": "%",
                "icon": "mdi:volume-high",
            },
        ),
        (
            f"{DISCOVERY_PREFIX}/button/{node}/play/config",
            {**common, "name": name("play"), "unique_id": f"{node}_play",
             "command_topic": f"{base}/command", "payload_press": "play", "icon": "mdi:play"},
        ),
        (
            f"{DISCOVERY_PREFIX}/button/{node}/pause/config",
            {**common, "name": name("pause"), "unique_id": f"{node}_pause",
             "command_topic": f"{base}/command", "payload_press": "pause", "icon": "mdi:pause"},
        ),
    ]
    # always there, so that an automation keeps its entity when the limit is switched off for a while
    messages += [
        sensor("limit_left", name("limit_left"), unit_of_measurement="min", icon="mdi:timer-sand"),
        (
            f"{DISCOVERY_PREFIX}/binary_sensor/{node}/limit_reached/config",
            {**common, "name": name("limit_reached"), "unique_id": f"{node}_limit_reached",
             "state_topic": f"{base}/state", "value_template": "{{ value_json.limit_reached }}",
             "icon": "mdi:sleep"},
        ),
        (
            f"{DISCOVERY_PREFIX}/button/{node}/more_time/config",
            {**common, "name": name("more_time"), "unique_id": f"{node}_more_time",
             "command_topic": f"{base}/command", "payload_press": "more_time", "icon": "mdi:timer-plus-outline"},
        ),
    ]
    def diagnosis(key: str, **extra: Any) -> tuple[str, dict[str, Any]]:
        return sensor(key, name(key), state_topic=f"{base}/device", entity_category="diagnostic", **extra)

    messages += [
        diagnosis("temperature", unit_of_measurement="°C", device_class="temperature", state_class="measurement"),
        diagnosis("memory", unit_of_measurement="%", state_class="measurement", icon="mdi:memory"),
        diagnosis("card", unit_of_measurement="%", state_class="measurement", icon="mdi:micro-sd"),
        diagnosis("wifi", unit_of_measurement="dBm", device_class="signal_strength", state_class="measurement"),
        diagnosis("last_boot", device_class="timestamp"),
        diagnosis("offline_books", state_class="measurement", icon="mdi:book-arrow-down"),
        diagnosis("offline_gb", unit_of_measurement="GB", state_class="measurement", icon="mdi:download-circle"),
        diagnosis("library_books", state_class="measurement", icon="mdi:bookshelf"),
        diagnosis("listened_week", unit_of_measurement="min", icon="mdi:calendar-week"),
        (
            f"{DISCOVERY_PREFIX}/binary_sensor/{node}/problem/config",
            {**common, "name": name("problem"), "unique_id": f"{node}_problem",
             "state_topic": f"{base}/device", "value_template": "{{ value_json.problem }}",
             "json_attributes_topic": f"{base}/device",
             "json_attributes_template": "{{ {'text': value_json.problem_text} | tojson }}",
             "device_class": "problem", "entity_category": "diagnostic"},
        ),
    ]
    if status.battery_percent >= 0:
        messages.append(sensor("battery", name("battery"), unit_of_measurement="%", device_class="battery",
                               state_class="measurement"))
        messages.append(
            (
                f"{DISCOVERY_PREFIX}/binary_sensor/{node}/charging/config",
                {**common, "name": name("charging"), "unique_id": f"{node}_charging",
                 "state_topic": f"{base}/state", "value_template": "{{ value_json.charging }}",
                 "device_class": "battery_charging"},
            )
        )
    if status.headphones_available:
        messages.append(
            (
                f"{DISCOVERY_PREFIX}/select/{node}/output/config",
                {**common, "name": name("output"), "unique_id": f"{node}_output",
                 "state_topic": f"{base}/state", "value_template": "{{ value_json.output }}",
                 "command_topic": f"{base}/output/set", "options": [name("speaker"), name("headphones")],
                 "icon": "mdi:headphones"},
            )
        )
    if status.profiles:
        messages.append(
            (
                f"{DISCOVERY_PREFIX}/select/{node}/profile_select/config",
                {**common, "name": name("profile_select"), "unique_id": f"{node}_profile_select",
                 "state_topic": f"{base}/state", "value_template": "{{ value_json.profile }}",
                 "command_topic": f"{base}/profile/set", "options": list(status.profiles),
                 "icon": "mdi:account-switch"},
            )
        )
    return messages


def handle_message(topic: str, payload: str) -> None:
    base = base_topic()
    payload = payload.strip()
    if topic == f"{base}/command" and payload in {"play", "pause"}:
        queue_web_player_command(payload)
    elif topic == f"{base}/command" and payload == "more_time":
        queue_web_player_command("more_time", 15)
    elif topic == f"{base}/volume/set":
        try:
            queue_web_player_command("volume", min(max(int(float(payload)), 0), 100))
        except ValueError:
            pass
    elif topic == f"{base}/output/set" and payload:
        wanted = "headphones" if payload.casefold() in HEADPHONE_WORDS else "speaker"
        queue_web_player_command("set_output", text=wanted)
    elif topic == f"{base}/profile/set" and payload:
        queue_web_player_command("switch_profile", text=payload)


def make_client(config: AppConfig):
    import paho.mqtt.client as mqtt

    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=device_id())
    except AttributeError:          # paho-mqtt 1.x
        client = mqtt.Client(client_id=device_id())
    if config.mqtt_username:
        client.username_pw_set(config.mqtt_username, config.mqtt_password or None)
    client.will_set(f"{base_topic()}/availability", "offline", retain=True)
    return client


def mqtt_settings(config: AppConfig) -> tuple:
    return (config.mqtt_enabled, config.mqtt_host, config.mqtt_port, config.mqtt_username, config.mqtt_password)


def run_bridge() -> None:
    client = None
    settings: tuple = ()
    last_config_check = -1e9
    last_payload: dict | None = None
    last_discovery_key: tuple = ()
    last_full_publish = 0.0
    report = DeviceReport()
    last_device: dict | None = None
    last_device_check = last_device_publish = -1e9
    while True:
        now = time.monotonic()
        if now - last_config_check >= CONFIG_CHECK_SECONDS:
            last_config_check = now
            config = load_config()
            wanted = mqtt_settings(config)
            if wanted != settings:
                if client is not None:
                    try:
                        client.publish(f"{base_topic()}/availability", "offline", retain=True)
                        client.loop_stop()
                        client.disconnect()
                    except Exception:
                        pass
                    client = None
                settings = wanted
                last_payload = None
                last_discovery_key = ()
                if config.mqtt_enabled and config.mqtt_host:
                    try:
                        client = make_client(config)
                        client.on_message = lambda _c, _u, msg: handle_message(
                            msg.topic, msg.payload.decode("utf-8", "replace")
                        )

                        def on_connect(c, _userdata, _flags, *rest):
                            nonlocal last_discovery_key, last_payload
                            base = base_topic()
                            c.subscribe([(f"{base}/command", 0), (f"{base}/volume/set", 0), (f"{base}/profile/set", 0),
                                         (f"{base}/output/set", 0)])
                            c.publish(f"{base}/availability", "online", retain=True)
                            last_discovery_key = ()
                            last_payload = None

                        client.on_connect = on_connect
                        client.connect_async(config.mqtt_host, config.mqtt_port, keepalive=60)
                        client.loop_start()
                        print(f"MQTT: connecting to {config.mqtt_host}:{config.mqtt_port}")
                    except Exception as error:
                        print(f"MQTT: could not start: {error}")
                        client = None
        if client is not None and client.is_connected():
            status = load_web_player_status()
            if status.updated_at and time.time() - status.updated_at > STALE_STATUS_SECONDS:
                status = WebPlayerStatus(volume_percent=status.volume_percent, profile=status.profile,
                                         profiles=status.profiles, battery_percent=status.battery_percent,
                                         charging=status.charging, limit_minutes=status.limit_minutes,
                                         limit_left=status.limit_left)
            discovery_key = (status.battery_percent >= 0, status.profiles, status.headphones_available,
                             i18n.language(default="de"))
            if discovery_key != last_discovery_key:
                for topic, payload in discovery_messages(status):
                    client.publish(topic, json.dumps(payload, ensure_ascii=False), retain=True)
                last_discovery_key = discovery_key
            payload = status_payload(status, today_seconds(status.profile))
            if payload != last_payload or now - last_full_publish >= FULL_REPUBLISH_SECONDS:
                client.publish(f"{base_topic()}/state", json.dumps(payload, ensure_ascii=False), retain=True)
                last_payload = payload
                last_full_publish = now
            if now - last_device_check >= DEVICE_SECONDS:
                last_device_check = now
                try:
                    device = report.payload(config, status.profile)
                except Exception as error:      # a missing value must never stop the player's own messages
                    print(f"MQTT: device values could not be read: {error}")
                    device = None
                if device and (device != last_device or now - last_device_publish >= FULL_REPUBLISH_SECONDS):
                    client.publish(f"{base_topic()}/device", json.dumps(device, ensure_ascii=False), retain=True)
                    last_device = device
                    last_device_publish = now
        time.sleep(STATUS_INTERVAL_SECONDS)


def main() -> None:
    try:
        import paho.mqtt.client  # noqa: F401
    except ImportError:
        print("MQTT: python3-paho-mqtt is not installed; Home Assistant integration disabled.")
        while True:
            time.sleep(3600)
    run_bridge()


if __name__ == "__main__":
    main()
