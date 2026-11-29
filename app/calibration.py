from . import state
from .config import BASE_DIR

try:
    import board
    import busio
    from adafruit_ads1x15.ads1115 import ADS1115

    ads = ADS1115(busio.I2C(board.SCL, board.SDA))
except (ImportError, RuntimeError, ValueError, OSError):
    ads = None

CALIBRATION_FILE = BASE_DIR / "calibration.txt"


def calibrate_ph():
    if ads is None:
        raise RuntimeError("ADS1115 not available")
    print("Place probe in pH 7.0 buffer, then press Enter")
    input()
    v7 = ads.read_adc(0)
    print("Place probe in pH 4.0 buffer, then press Enter")
    input()
    v4 = ads.read_adc(0)
    slope = 1.0 / (v7 - v4)
    offset = 7.0 - slope * v7
    CALIBRATION_FILE.write_text(f"ph_slope={slope}\nph_offset={offset}\n", encoding="utf-8")
    return slope, offset


def read_ph():
    if ads is None or not CALIBRATION_FILE.exists():
        return None
    values = dict(
        line.strip().split("=", 1)
        for line in CALIBRATION_FILE.read_text(encoding="utf-8").splitlines()
        if "=" in line
    )
    ph = float(values["ph_slope"]) * ads.read_adc(0) + float(values["ph_offset"])
    state.update("local/ph", round(ph, 2))
    return round(ph, 2)


def main():
    if not CALIBRATION_FILE.exists() or input("Recalibrate pH? [y/N] ").lower() == "y":
        calibrate_ph()
    print(read_ph())


if __name__ == "__main__":
    main()
