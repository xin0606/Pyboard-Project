import time
import spacecan
from imu import IMUHandler

# 初始化 SpaceCAN
responder = spacecan.Responder.from_file("config.json")
services = spacecan.Services(responder).from_file("config.json")

set_param = services.parameter.set_parameter_value

# 參數 ID（依照 config.json）
PARAM_MODE = 1
PARAM_INTERRUPTS = 2
PARAM_ACCEL = 3
PARAM_GYRO = 4

# 功能 ID
FUNC_SET_MODE = 1
FUNC_COLD_RESTART = 2
FUNC_WARM_RESTART = 3

# Callbacks
def on_bus_switch():
    print("Bus switched")

def received_scet(coarse, fine):
    print(f"SCET received [{coarse}, {fine}]")

def received_utc(day, ms, sub_ms):
    print(f"UTC received [{day}, {ms}, {sub_ms}]")

responder.on_bus_switch = on_bus_switch
responder.received_scet = received_scet
responder.received_utc = received_utc

# 功能執行器
def perform_function(function_id, arguments):
    if function_id == FUNC_SET_MODE:
        print(f"Set mode: {arguments[0]}")
        set_param(PARAM_MODE, arguments[0])
    elif function_id in (FUNC_COLD_RESTART, FUNC_WARM_RESTART):
        print(f"Restart triggered: {function_id}")
        set_param(PARAM_MODE, 1)

services.function.perform_function = perform_function

# 主迴圈
imu = IMUHandler()

responder.connect()
responder.start()

try:
    print("Running IMU-SpaceCAN system...")
    while True:
        time.sleep_ms(1)
        if imu.check_interrupt():
            data = imu.read()
            if data:
                print(f"[{data['count']}] t = {data['stamp']} us")
                print(f"  Accel: {data['accel']}")
                print(f"  Gyro : {data['gyro']}")
                set_param(PARAM_INTERRUPTS, data["count"])
                set_param(PARAM_ACCEL, data["accel"])
                set_param(PARAM_GYRO, data["gyro"])

except KeyboardInterrupt:
    print("KeyboardInterrupt - stopping...")

responder.stop()
responder.disconnect()
print("Stopped")
