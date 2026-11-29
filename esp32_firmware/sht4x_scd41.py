from machine import I2C, Pin
from umqtt.simple import MQTTClient
import network
import time
import sht4x
import scd4x

WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASS"
BROKER = "YOUR_PI_IP"
NODE = "sht4x_scd41"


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
sht = sht4x.SHT4X(i2c)
scd = scd4x.SCD4X(i2c)
scd.start_periodic_measurement()

client = MQTTClient(f"esp32-{NODE}", BROKER)
client.connect()
prefix = f"hydromycodo/sensors/{NODE}/"

while True:
    try:
        temperature, humidity = sht.measure()
        client.publish(prefix + "temp", str(round(temperature, 1)))
        client.publish(prefix + "humidity", str(round(humidity, 1)))
        client.publish(prefix + "co2", str(scd.CO2))
    except Exception:
        pass
    time.sleep(30)
