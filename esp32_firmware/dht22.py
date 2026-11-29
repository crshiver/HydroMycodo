from machine import Pin
from umqtt.simple import MQTTClient
import dht
import network
import time

WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASS"
BROKER = "YOUR_PI_IP"
NODE = "dht22"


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


wlan = connect_wifi()
if wlan is None:
    raise RuntimeError("WiFi connection failed")

dht = dht.DHT22(Pin(4))
client = MQTTClient(f"esp32-{NODE}", BROKER)
client.connect()

while True:
    try:
        dht.measure()
        prefix = f"hydromycodo/sensors/{NODE}/"
        client.publish(prefix + "temp", str(dht.temperature()))
        client.publish(prefix + "humidity", str(dht.humidity()))
    except Exception:
        pass
    time.sleep(30)
