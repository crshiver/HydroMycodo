import threading

import paho.mqtt.client as mqtt

from . import state
from .config import (
    ACTUATOR_TOPIC,
    MQTT_HOST,
    MQTT_KEEPALIVE,
    MQTT_PORT,
    SENSOR_TOPIC,
)


def _make_client():
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        return mqtt.Client()


class MQTTService:
    def __init__(self, host=MQTT_HOST, port=MQTT_PORT, topic=SENSOR_TOPIC):
        self.host = host
        self.port = port
        self.topic = topic
        self.connected = threading.Event()
        self._stop = threading.Event()
        self._thread = None
        self._client = None

    def on_connect(self, client, userdata, flags, *args):
        if args and args[0] != 0:
            return
        client.subscribe(self.topic)
        self.connected.set()

    def on_disconnect(self, client, userdata, *args):
        self.connected.clear()

    def on_message(self, client, userdata, msg):
        try:
            value = msg.payload.decode().strip()
        except (UnicodeDecodeError, AttributeError):
            return
        state.update(msg.topic, value)

    def publish(self, topic, payload):
        if not self.connected.is_set() or self._client is None:
            return False
        result = self._client.publish(topic, str(payload))
        return result.rc == mqtt.MQTT_ERR_SUCCESS

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="mqtt", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        self.connected.clear()
        if self._client:
            self._client.disconnect()

    def _run(self):
        while not self._stop.is_set():
            try:
                client = _make_client()
                client.on_connect = self.on_connect
                client.on_disconnect = self.on_disconnect
                client.on_message = self.on_message
                self._client = client
                client.connect_async(self.host, self.port, MQTT_KEEPALIVE)
                client.loop_start()
                if self.connected.wait(10):
                    self._stop.wait()
                client.loop_stop()
                self._client = None
            except Exception:
                self.connected.clear()
            if not self._stop.is_set():
                self._stop.wait(5)


service = MQTTService()


def start_mqtt():
    service.start()


def publish_actuator(zone, device, state_value):
    if state_value not in {"on", "off"}:
        raise ValueError("state must be 'on' or 'off'")
    topic = ACTUATOR_TOPIC.format(zone=zone, device=device)
    return service.publish(topic, state_value)


def get_sensors():
    return state.get_sensors()
