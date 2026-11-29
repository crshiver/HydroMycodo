from machine import I2C, Pin
from umqtt.simple import MQTTClient
import network
import time
import bme680
import ccs811

WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASS"
BROKER = "YOUR_PI_IP"
NODE = "bme680_ccs811"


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

i2c = I2C(0, scl=Pin(22), sda=Pin(21))
bme = bme680.BME680_I2C(i2c)
ccs = ccs811.CCS811(i2c)

client = MQTTClient(f"esp32-{NODE}", BROKER)
client.connect()
prefix = f"hydromycodo/sensors/{NODE}/"

while True:
    try:
        if bme.data.heat_stable:
            client.publish(prefix + "temp", str(round(bme.data.temperature, 1)))
            client.publish(prefix + "humidity", str(round(bme.data.humidity, 1)))
            client.publish(prefix + "pressure", str(round(bme.data.pressure)))
            client.publish(prefix + "gas_resistance", str(bme.data.gas_resistance))
        if ccs.data_ready():
            client.publish(prefix + "eco2", str(ccs.eco2))
            client.publish(prefix + "tvoc", str(ccs.tvoc))
    except Exception:
        pass
    time.sleep(20)
