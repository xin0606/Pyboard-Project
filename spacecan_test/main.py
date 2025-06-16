# import uasyncio as asyncio
# import pyb, time, ujson, spacecan
# from pyb import Timer, Pin, ExtInt
# from machine import SoftI2C, UART
# from micropython_icm20948 import icm20948
# 
# ########## Global variable ######################
# time_sync = False # time sync flag
# pps_flag = False
# pps_stamp = 0
# pps_utc_flag = False
# pps_utc = 0
# last_pps_stamp = 0
# last_pps_utc = 0
# clock_freq = 0
# imu_flag = False
# imu_stamp = 0
# imu_drdy_flag = False # IMU data ready flag
# latest_imu_data = None # Store the latest IMU data
# param = 0
# gnss_drdy_flag = False # gnss data ready flag
# utc_nmea = 0
# lla_nmea = (0.0, 0.0, 0.0)
# 
# 
# ########### start local timer (1MHz) #################
# Clk = Timer(2, prescaler=83, period=0x3FFFFFFF)
# 
# ##################### IMU ############################
# scl_pin=Pin('X9',Pin.IN, Pin.PULL_UP)
# sda_pin=Pin('X10',Pin.IN, Pin.PULL_UP)
# i2c = SoftI2C(scl=scl_pin, sda=sda_pin, freq=400000)
# print("I2C devices found:", i2c.scan())
# # WHO_AM_I
# whoami = i2c.readfrom_mem(0x68, 0x00, 1)[0]
# if whoami != 0xEA:
#     raise Exception(f"ICM-20948 not detected, WHO_AM_I=0x{whoami:02X}")
# print("ICM-20948 detected.")
# # Initialize IMU
# icm = icm20948.ICM20948(i2c=i2c, address=0x68)
# time.sleep_ms(10)
# # Switch to user bank 0
# i2c.writeto_mem(0x68, 0x7F, b'\x00')
# time.sleep_ms(10)
# # INT_PIN_CFG: latch + auto-clear
# i2c.writeto_mem(0x68, 0x0F, b'\x30')
# time.sleep_ms(10)
# # INT_ENABLE_1: RAW_DATA_RDY_EN = 1
# i2c.writeto_mem(0x68, 0x11, b'\x01')
# time.sleep_ms(10)
# print("IMU initialization successfull")
# 
# # Read IMU raw data
# def read_imu_data():
#     try:
#         # accelerometer and gyro
#         accx, accy, accz = icm.acceleration
#         gyrox, gyroy, gyroz = icm.gyro
#         # temperature
#         # i2c.readfrom_mem(0x68, 0x39, 1)
#         # Avoid dummy data
#         if all(abs(v) < 0.01 for v in (accx, accy, accz, gyrox, gyroy, gyroz)):
#             return None
#         return [accx, accy, accz, gyrox, gyroy, gyroz]
#     except Exception as e:
#         print("IMU read error:", e)
#         return None
# 
# # calculate the utc time of IMU measurement
# def cal_imu_utc(imu_stamp, pps_stamp, pps_utc, clk_freq):
#     # time difference in seconds
#     dt = (imu_stamp - pps_stamp)/clk_freq
#     # add the time difference to get imu_utc
#     imu_utc = pps_utc + dt
#     return imu_utc
# 
# ############## GNSS receiver #############################
# gnss = UART(6, 38400, timeout=100)
# 
# # parse nmea
# def nmea_checksum_ok(line: bytes) -> bool:
#     try:
#         star = line.index(b'*')
#         given = int(line[star+1:star+3], 16)
#     except (ValueError, IndexError):
#         return False
#     calc = 0
#     for b in line[1:star]:
#         calc ^= b
#     return calc == given
# 
# def dmm_to_deg(dmm: bytes, hemi: bytes) -> float:
#     if not dmm:
#         return 0.0
#     val = float(dmm)
#     deg = int(val // 100)
#     minu = val - deg*100
#     dec = deg + minu/60.0
#     if hemi in (b'S', b'W'):
#         dec = -dec
#     return -dec
# 
# 
# ############## UART TX Initialization ############################
# rbp = UART(3, 115200, timeout=100)
# 
# 
# ############## SpaceCan ######################################
# 
# 
# 
# ############## ISR ############################################
# # PPS ISR
# def PPS_ISR(line=None):
#     global pps_flag, pps_stamp, pps_utc_flag
#     # Only set a flag and store the latest values
#     pps_flag = True
#     pps_utc_flag = False
#     pps_stamp = Clk.counter()
#     
# # IMU ISR
# def IMU_ISR(line):
#     global imu_flag, imu_stamp
#     imu_flag = True
#     imu_stamp = Clk.counter()
# 
# ##################### IRQ #####################
# # PPS pin and interrupt
# pps_pin = Pin('X4', Pin.IN)
# pps_interrupt = ExtInt(pps_pin, ExtInt.IRQ_RISING, Pin.PULL_NONE, PPS_ISR)
# # IMU pin and interrupt
# imu_int_pin = Pin('X3', Pin.IN)
# imu_interrupt = ExtInt(imu_int_pin, ExtInt.IRQ_RISING, Pin.PULL_NONE, IMU_ISR)
# 
# 
# ################ Concurrency Function #########################################
#         
# # Async task: read GNSS data from UART
# async def Get_GNSS():
#     print("Starting UART GNSS task...")
#     global param1, utc_nmea, lla_nmea, pps_utc_flag, pps_utc, time_sync, gnss_drdy_flag
#     while True:
#         if gnss.any(): # Check if there's any data waiting
#             line = gnss.readline() # Read a line
#             if line and line.startswith(b'$GNGGA'):
#                 #---------------checksum---------------
#                 ok = nmea_checksum_ok(line)
#                 param1 = 1 if ok else 0
#                 
#                 #---------------Exract GGA---------------
#                 if ok:
#                     f = line.split(b',')
#                     try:
#                         # utc time
#                         utc_nmea = float(f[1])
#                         pps_utc = utc_nmea
#                         if pps_utc_flag == False:
#                             pps_utc_flag = True
#                             time_sync = True
#                         lat = dmm_to_deg(f[2], f[3])
#                         lon = dmm_to_deg(f[4], f[5])
#                         alt = float(f[9]) if f[9] else 0.0
#                         lla_nmea = (lat, lon, alt)
#                         gnss_drdy_flag = True
#                         # print("OK para1:", param1, "UTC:", utc_nmea, "LLA:", lla_nmea) # for debugging
#                     except(ValueError, IndexError):
#                         print("Parse error", line)
#                 else:
#                     print("BAD param1:", param1, line)
#         await asyncio.sleep_ms(1) # Poll gnss periodically, adjust as needed
# 
# # Async task: calculate clock frequency
# async def Cal_Freq():
#     global pps_stamp, last_pps_stamp, clock_freq
#     while True:
#         if pps_stamp != last_pps_stamp:
#             # calculate frequency
#             if last_pps_stamp == 0:
#                 clock_freq = 1e6
#             else:
#                 clock_freq = pps_stamp - last_pps_stamp
#             # print("Clock frequency: ", clock_freq) # for debugging
#             last_pps_stamp = pps_stamp
#         await asyncio.sleep_ms(100)
# 
# # Async task: read IMU data
# async def Get_IMU():
#     global imu_flag, imu_stamp, imu_drdy_flag, latest_imu_data, pps_stamp, pps_utc, clock_freq, time_sync
#     while True:
#         
#         if imu_flag == True:
#             imu_flag = False  # clear flag 
#             # Read IMU data from I2C
#             try:
#                 # get imu data
#                 imu_data = read_imu_data()
#                 # calculate imu utc
#                 if time_sync and pps_utc_flag:
#                     imu_utc = cal_imu_utc(imu_stamp, pps_stamp, pps_utc, clock_freq)
#                     imu_data.insert(0, imu_utc)
#                     if imu_data:
#                         latest_imu_data = imu_data
#                         imu_drdy_flag = True  # Set data ready flag
#             except Exception as e:
#                 print("I2C read error:", e)
#                  
#         await asyncio.sleep_ms(50)
#         
# # Async task: send data from pyboard to rbp
# async def TX_Data_RBP():
#     global imu_drdy_flag, latest_imu_data, time_sync, utc_nmea, lla_nmea, gnss_drdy_flag
#     print("Starting IMU and GNSS data UART sender task...")
#     while True:
#         # GNSS data sending
#         if gnss_drdy_flag:
#             gnss_drdy_flag = False
#             try:
#                 # format data as JSON
#                 # (type, utc, lat, lon, msl_height)
#                 gnss_data_dict = {
#                     "type":"GNSS",
#                     "utc": utc_nmea,
#                     "pos": {"lat": lla_nmea[0], "lon": lla_nmea[1], "alt": lla_nmea[2]}
#                 }
#                 gnss_json_data = ujson.dumps(gnss_data_dict)
#                 rbp.write(gnss_json_data + '\n')  # Send JSON string followed by a newline
#                 # print(f"Sent GNSS data: {gnss_json_data}") # Optional: for debugging
#             except Exception as e:
#                 print(f"Error sending GNSS data via UART: {e}")
#         
#         # IMU data sending
#         if imu_drdy_flag:
#             imu_drdy_flag = False  # Reset the flag
#             if (latest_imu_data) and time_sync:
#                 try:
#                     # Format data as JSON
#                     # (type, utc, accx, accy, accz, gyrox, gyroy, gyroz)
#                     imu_data_dict = {
#                         "type": "IMU",
#                         "utc": latest_imu_data[0],
#                         "acc": {"x": latest_imu_data[1], "y": latest_imu_data[2], "z": latest_imu_data[3]},
#                         "gyro": {"x": latest_imu_data[4], "y": latest_imu_data[5], "z": latest_imu_data[6]}
#                     }
#                     imu_json_data = ujson.dumps(imu_data_dict)
#                     rbp.write(imu_json_data + '\n')  # Send JSON string followed by a newline
#                     # print(f"Sent IMU data: {imu_json_data}") # Optional: for debugging
#                 except Exception as e:
#                     print(f"Error sending IMU data via UART: {e}")
#             
#         await asyncio.sleep_ms(20) # Check the flag periodically
# 
# async def main():
#     await asyncio.gather(
#         Get_GNSS(),
#         Cal_Freq(),
#         Get_IMU(),
#         TX_Data_RBP()
#         )
# 
# # Start asyncio event loop
# asyncio.run(main())





import time
import spacecan
from imu import IMUHandler

# 初始化 SpaceCAN
responder = spacecan.Responder.from_file("config.json")
services = spacecan.Services(responder).from_file("config.json")

set_param = services.parameter.set_parameter_value

# 參數 ID（依照 config.json）
PARAM_GNSS_UTC = 1
PARAM_GNSS_LONGTITUDE = 2
PARAM_GNSS_LATITUDE = 3
PARAM_GNSS_ALTITUDE = 4
PARAM_IMU_UTC = 5
PARAM_IMU_ACCEL_X = 6
PARAM_IMU_ACCEL_Y = 7
PARAM_IMU_ACCEL_Z = 8
PARAM_IMU_GYRO = 9
PARAM_IMU_GYRO = 10
PARAM_IMU_GYRO = 11

# 功能 ID
FUNC_READ_GNSS_UTC = 1
FUNC_READ_GNSS_LONGTITUDE = 2
FUNC_READ_GNSS_LATITUDE = 3
FUNC_READ_GNSS_ALTITUDE = 4
FUNC_READ_IMU_UTC = 5
FUNC_READ_IMU_ACCEL_X = 6
FUNC_READ_IMU_ACCEL_Y = 7
FUNC_READ_IMU_ACCEL_Z = 8
FUNC_READ_IMU_GYRO_X = 9
FUNC_READ_IMU_GYRO_Y = 10
FUNC_READ_IMU_GYRO_Z = 11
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

