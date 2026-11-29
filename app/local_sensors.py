import threading
import time

from . import state
from .config import LOCAL_SENSOR_INTERVAL

try:
    import board
    import busio

    _i2c = busio.I2C(board.SCL, board.SDA)
except (ImportError, RuntimeError, ValueError, OSError):
    board = None
    busio = None
    _i2c = None

try:
    import adafruit_dht
except ImportError:
    adafruit_dht = None
try:
    import adafruit_shtc3
except ImportError:
    adafruit_shtc3 = None
try:
    import adafruit_sht4x
except ImportError:
    adafruit_sht4x = None
try:
    import adafruit_bme680
except ImportError:
    adafruit_bme680 = None
try:
    import adafruit_scd4x
except ImportError:
    adafruit_scd4x = None
try:
    import adafruit_ccs811
except ImportError:
    adafruit_ccs811 = None

_devices = {}


def _device(name, factory):
    if name not in _devices:
        try:
            _devices[name] = factory()
        except Exception:
            _devices[name] = None
    return _devices[name]


def read_local_sensors():
    data = {}

    def put(topic, value):
        data[topic] = value
        state.update(topic, value)

    if adafruit_dht and board:
        dht = _device("dht", lambda: adafruit_dht.DHT22(board.D4))
        if dht:
            try:
                put("local/dht_temp", round(dht.temperature, 1))
                put("local/dht_hum", round(dht.humidity, 1))
            except Exception:
                pass

    if _i2c:
        if adafruit_shtc3:
            sht = _device("shtc3", lambda: adafruit_shtc3.SHTC3(_i2c))
            if sht:
                try:
                    put("local/sht_temp", round(sht.temperature, 1))
                    put("local/sht_hum", round(sht.relative_humidity, 1))
                except Exception:
                    pass
        if adafruit_sht4x:
            sht4 = _device("sht4x", lambda: adafruit_sht4x.SHT4x(_i2c))
            if sht4:
                try:
                    temperature, humidity = sht4.measurements
                    put("local/sht4x_temp", round(temperature, 1))
                    put("local/sht4x_hum", round(humidity, 1))
                except Exception:
                    pass
        if adafruit_bme680:
            bme = _device("bme680", lambda: adafruit_bme680.Adafruit_BME680_I2C(_i2c))
            if bme:
                try:
                    put("local/bme_temp", round(bme.temperature, 1))
                    put("local/bme_hum", round(bme.relative_humidity, 1))
                    put("local/bme_pressure", round(bme.pressure))
                    gas = getattr(bme, "gas", None)
                    if gas is not None:
                        put("local/bme_gas", gas)
                except Exception:
                    pass
        if adafruit_scd4x:
            def scd_factory():
                sensor = adafruit_scd4x.SCD4X(_i2c)
                sensor.start_periodic_measurement()
                return sensor

            scd = _device("scd4x", scd_factory)
            if scd:
                try:
                    if scd.data_ready:
                        put("local/co2", scd.CO2)
                except Exception:
                    pass
        if adafruit_ccs811:
            ccs = _device("ccs811", lambda: adafruit_ccs811.CCS811(_i2c))
            if ccs:
                try:
                    if ccs.data_ready():
                        put("local/eco2", ccs.eco2)
                        put("local/tvoc", ccs.tvoc)
                except Exception:
                    pass
    return data


def sensor_loop():
    while True:
        try:
            read_local_sensors()
        except Exception:
            pass
        time.sleep(LOCAL_SENSOR_INTERVAL)


def start_local_sensors():
    threading.Thread(target=sensor_loop, name="local-sensors", daemon=True).start()
