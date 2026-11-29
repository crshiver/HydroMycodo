import os
import threading
import time

from . import state

try:
    from simple_pid import PID
except ImportError:
    PID = None

try:
    import RPi.GPIO as GPIO

    GPIO.setmode(GPIO.BCM)
except (ImportError, RuntimeError):
    GPIO = None


class _MockGPIO:
    HIGH = 1
    LOW = 0
    BCM = "BCM"

    def setup(self, pin, mode):
        pass

    def output(self, pin, value):
        pass


gpio = GPIO or _MockGPIO()

DEFAULT_CONTROLLERS = [
    ("pH Up", "local/ph", 5.8, 2.0, 0.1, 0.05, 17, False),
    ("pH Down", "local/ph", 5.8, 2.0, 0.1, 0.05, 27, True),
    ("Nutrient A", "local/ec", 1.4, 3.0, 0.2, 0.1, 22, False),
    ("Nutrient B", "local/ec", 1.4, 3.0, 0.2, 0.1, 23, False),
    ("Temperature", "local/temp", 24.0, 2.0, 0.5, 0.1, 25, False),
    ("Fan", "local/humidity", 60.0, 1.5, 0.3, 0.05, 24, True),
]


class Controller:
    def __init__(self, name, sensor_topic, setpoint, kp, ki, kd, pin, reverse=False):
        self.name = name
        self.sensor_topic = sensor_topic
        self.setpoint = setpoint
        self.pin = int(pin)
        self.reverse = reverse
        self.pid = PID(kp, ki, kd, setpoint=setpoint, output_limits=(0, 30)) if PID else None

    def output_for(self, reading):
        if self.pid is None:
            return 0.0
        try:
            value = float(reading)
        except (TypeError, ValueError):
            return 0.0
        result = self.pid(value)
        return -result if self.reverse else result

    def apply(self, output):
        energized = output > 0
        gpio.output(self.pin, gpio.LOW if energized else gpio.HIGH)


def _load_controllers():
    controllers = []
    for index, defaults in enumerate(DEFAULT_CONTROLLERS):
        name = defaults[0]
        spec = os.environ.get(f"HYDRO_PID_{index}", "").strip()
        parts = spec.split(":") if spec else []
        values = list(defaults)
        if len(parts) >= 3:
            values[1] = parts[0]
            values[2] = float(parts[1])
            values[6] = int(parts[2])
        controllers.append(Controller(*values))
    return controllers


controllers = _load_controllers()


def describe_controllers():
    return [
        {
            "name": c.name,
            "sensor": c.sensor_topic,
            "setpoint": c.setpoint,
            "pin": c.pin,
            "enabled": c.pid is not None,
        }
        for c in controllers
    ]


def control_loop():
    for controller in controllers:
        gpio.setup(controller.pin, gpio.OUT)
        gpio.output(controller.pin, gpio.HIGH)
    while True:
        for controller in controllers:
            reading = state.value(controller.sensor_topic)
            controller.apply(controller.output_for(reading))
        time.sleep(60)


def start_pid():
    if PID is None:
        return
    threading.Thread(target=control_loop, name="pid", daemon=True).start()
