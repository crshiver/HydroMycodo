from machine import Pin
from umqtt.simple import MQTTClient
import network
import time

WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASS"
BROKER = "YOUR_PI_IP"
NODE = "custom"


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASS)
        for _ in range(60):
            if wlan.isconnected():
                return wlan
            time.sleep(1)
    return wlan if wlan.isconnected() else None


if connect_wifi() is None:
    raise RuntimeError("WiFi connection failed")

client = MQTTClient(f"esp32-{NODE}", BROKER)
client.connect()
client.subscribe(f"hydromycodo/actuators/{NODE}/#")


def on_actuator(topic, payload):
    name = topic.decode().split("/")[-2]
    state = payload.decode().strip().lower()
    if name == "pump" and state in ("on", "off"):
        Pin(26, Pin.OUT).value(state == "on")


client.set_callback(on_actuator)
prefix = f"hydromycodo/sensors/{NODE}/"

while True:
    try:
        client.check_msg()
        client.publish(prefix + "value", "42.0")
    except Exception:
        pass
    time.sleep(30)
