# import uasyncio as asyncio
# import pyb
# from pyb import Timer, Pin, ExtInt
# from machine import SoftI2C, UART
# from micropython_icm20948 import icm20948
# 
# ## Global variable
# pps_flag = False
# pps_count = 0
# pps_stamp = 0
# last_pps_stamp = 0
# clock_freq = 0
# imu_count = 0
# gnss_count = 0
# 
# ## start local timer (1MHz)
# Clk = Timer(2, prescaler=83, period=0x3FFFFFFF)
# 
# ## connect IMU
# # IIC Check
# i2c = SoftI2C(scl='X9', sda='X10', freq=400000)
# print("I2C devices found:", i2c.scan())
# # WHO_AM_I
# whoami = i2c.readfrom_mem(0x69, 0x00, 1)[0]
# if whoami != 0xEA:
#     raise Exception(f"ICM-20948 not detected, WHO_AM_I=0x{whoami:02X}")
# print("ICM-20948 detected.")
# icm = icm20948.ICM20948(i2c=i2c, address=0x69)
# # Configure ICM20948 Interrupt (Pulsed, Active HIGH, Raw Data Ready)
# # Ensure User Bank 0 is selected again if unsure about library's state leaving
# i2c.writeto_mem(0x69, 0x7F, b'\x00') 
# # INT_PIN_CFG (Register 0x0F in User Bank 0): LATCH_INT_EN = 0 (pulsed), INT_LEVEL = 0 (active high)
# i2c.writeto_mem(0x69, 0x0F, b'\x00')  # Changed from b'\x10' for pulsed interrupt
# # INT_ENABLE (Register 0x10 in User Bank 0): RAW_RDY_EN = 1
# i2c.writeto_mem(0x69, 0x10, b'\x01')
# 
# ## connect GNSS receiver
# uart = UART(6, 38400, timeout=100)
# 
# ## ISR
# # PPS ISR
# def PPS_ISR(line=None):
#     global pps_flag, pps_count, pps_stamp
#     # Only set a flag and store the latest values
#     pps_flag = True
#     pps_count += 1
#     pps_stamp = Clk.counter()
#     
# ## IMU ISR
# def IMU_ISR(line=None):
#     global imu_count
#     # add IMU interrupt count
#     imu_count += 1
#     
# 
# ## IRQ
# # PPS pin and interrupt
# pps_pin = Pin('X4', Pin.IN)
# pps_interrupt = ExtInt(pps_pin, ExtInt.IRQ_RISING, Pin.PULL_NONE, PPS_ISR)
# # IMU pin and interrupt
# imu_pin = Pin('X3', Pin.IN)
# imu_interrupt = ExtInt(imu_pin, ExtInt.IRQ_RISING, Pin.PULL_NONE, IMU_ISR)
# 
# 
# # Async task: log pps  to file
# async def log_pps_to_file():
#     with open('/sd/pps_log.txt', 'w') as f:
#         last_logged = 0
#         while True:
#             global pps_flag, pps_count, pps_stamp
#             if pps_flag and pps_count != last_logged:
#                 f.write("{},{}\n".format(pps_count, pps_stamp))
#                 f.flush()
#                 last_logged = pps_count
#                 pps_flag = False
#             await asyncio.sleep_ms(10)
# 
# # Async task: print PPS and timestamp
# async def print_pps():
#     last_pps = 0
#     while True:
#         if pps_count != last_pps:
#             print("PPS:", pps_count, "Timestamp:", pps_stamp, "IMU:", imu_count)
#             last_pps = pps_count
#         await asyncio.sleep_ms(10)  # Check frequently
#         
# # Async task: read and print data from UART
# # async def read_uart_data():
# #     print("Starting UART reader task...")
# #     global gnss_count
# #     while True:
# #         if uart.any(): # Check if there's any data waiting
# #             data = uart.readline() # Read a line
# #             if data:
# #                 gnss_count +=1
# #                 print("GNSS Count", gnss_count)
# #         await asyncio.sleep_ms(20) # Poll UART periodically, adjust as needed
#         
# # Async task: read and log UART data to file
# async def log_uart_data_to_file():
#     global gnss_count
#     print("Starting UART data logger task...")
#     file_path = '/sd/gnss_log.txt' # Define file path
#     try:
#         # Open the file in append mode ('a') if you want to add to it across reboots/restarts
#         # or 'w' to overwrite it each time the script starts.
#         with open(file_path, 'w') as f_gnss:
#             print(f"Logging GNSS data to {file_path}")
#             while True:
#                 if uart.any():
#                     data = uart.readline()
#                     if data:
#                         gnss_count += 1
#                         f_gnss.write(str(data) + '\n') # Write byte string representation
#                         if gnss_count % 10 == 0: # Flush every 10 messages, for example
#                             f_gnss.flush()           
#                 await asyncio.sleep_ms(20) # Poll UART periodically
#     except OSError as e:
#         print(f"Error opening or writing to {file_path}: {e}")
#         print("GNSS data logging to file disabled.")
#         while True: # Keep task alive but doing nothing
#             await asyncio.sleep_ms(1000)
# 
# # Async task: calculate clock frequency
# async def cal_freq():
#     global pps_stamp, last_pps_stamp, clock_freq
#     while True:
#         if pps_stamp != last_pps_stamp:
#             # calculate frequency
#             clock_freq = pps_stamp - last_pps_stamp
#             print("Clock frequency: ", clock_freq, "IMU:", imu_count)
#             last_pps_stamp = pps_stamp
#         await asyncio.sleep_ms(100)
# 
# async def main():
#     await asyncio.gather(
#         log_pps_to_file(),
#         cal_freq(),
#         log_uart_data_to_file()
#         )
# 
# # Start asyncio event loop
# asyncio.run(main())

####################IMU Test######################################
# from pyb import Pin, ExtInt, Timer
# from machine import SoftI2C
# import time
# from micropython_icm20948 import icm20948
# 
# # 全域變數
# imu_flag = False
# imu_test_flag = False
# imu_count = 0
# imu_stamp = 0
# last_stamp = 0
# 
# # 1MHz Timer
# t2 = Timer(2, prescaler=83, period=0x3FFFFFFF)
# 
# # I2C detect
# scl_pin=Pin('X9',Pin.IN, Pin.PULL_UP)
# sda_pin=Pin('X10',Pin.IN, Pin.PULL_UP)
# i2c = SoftI2C(scl=scl_pin, sda=sda_pin, freq=400000)
# print("I2C devices found:", i2c.scan())
# 
# # WHO_AM_I
# whoami = i2c.readfrom_mem(0x68, 0x00, 1)[0]
# if whoami != 0xEA:
#     raise Exception(f"ICM-20948 not detected, WHO_AM_I=0x{whoami:02X}")
# print("ICM-20948 detected.")
# 
# # Initialize IMU
# icm = icm20948.ICM20948(i2c=i2c, address=0x68)
# time.sleep_ms(100)
# 
# # i2c.writeto_mem(0x68, 0x0F, b'\x10')  
# # i2c.writeto_mem(0x68, 0x10, b'\x01')
# 
# # Switch to user bank 0
# i2c.writeto_mem(0x68, 0x7F, b'\x00')
# 
# # INT_PIN_CFG: latch + auto-clear
# i2c.writeto_mem(0x68, 0x0F, b'\x30')
# 
# # INT_ENABLE_1: RAW_DATA_RDY_EN = 1
# i2c.writeto_mem(0x68, 0x11, b'\x01')
# 
# 
# # IMU interrupt
# def imu_callback(line):
#     #print("start")
#     global imu_flag, imu_count, imu_stamp, last_stamp, imu_test_flag
#     imu_count += 1
#     #print(imu_count)
#     imu_test_flag = True
#     
# #     now = t2.counter()
# #     print(f"{now}")
# #     if now - last_stamp > 2000:
# #         imu_flag = True
# #         imu_count += 1
# #         imu_stamp = now
# #         last_stamp = now
# 
# # Interrupt pin setting
# imu_int_pin = Pin('X3', Pin.IN)
# print(f"{imu_int_pin.value()}")
# extint = ExtInt(imu_int_pin, ExtInt.IRQ_RISING, Pin.PULL_NONE, imu_callback)
# 
# 
# # Read IMU raw data
# def read_imu_data():
#     try:
#         accx, accy, accz = icm.acceleration
#         gyrox, gyroy, gyroz = icm.gyro
#         i2c.readfrom_mem(0x68, 0x39, 1)
#         # Avoid dummy data
#         if all(abs(v) < 0.01 for v in (accx, accy, accz, gyrox, gyroy, gyroz)):
#             return None
#         return accx, accy, accz, gyrox, gyroy, gyroz
#     except Exception as e:
#         print("IMU read error:", e)
#         return None
# 
# print("開始等待 IMU 中斷，按 Ctrl+C 停止")
# 
# # try:
# #     while True:
# #         if imu_flag:
# #             imu_flag = False
# #             data = read_imu_data()
# #             if data:
# #                 accx, accy, accz, gyrox, gyroy, gyroz = data
# #                 print(f"[{imu_count}] t = {imu_stamp} us")
# #                 pr
# #     print(f"總共讀取 {imu_count} 筆資料")
# #     print(f"最後時間戳: {imu_stamp} us")
# # 主程式 loop 裡檢查 flag
# while True:
#     if imu_test_flag:
#         imu_test_flag = False  # 清除 flag
# 
#         # 在這裡安全地讀 I2C
#         try:
#             status = i2c.readfrom_mem(0x68, 0x2D, 1)
#             print("INT received, status =", status[0])
#         except Exception as e:
#             print("I2C read error:", e)
#     time.sleep_ms(10)int(f"  Accel: x={accx:.3f}, y={accy:.3f}, z={accz:.3f}")
# #                 print(f"  Gyro : x={gyrox:.3f}, y={gyroy:.3f}, z={gyroz:.3f}\n")
# #         time.sleep_ms(1)
# # 
# # except KeyboardInterrupt:
# #     print("\n停止")
# #     print(f"總共讀取 {imu_count} 筆資料")
# #     print(f"最後時間戳: {imu_stamp} us")
# # 主程式 loop 裡檢查 flag
# while True:
#     if imu_test_flag:
#         imu_test_flag = False  # 清除 flag
# 
#         # 在這裡安全地讀 I2C
#         try:
#             status = i2c.readfrom_mem(0x68, 0x2D, 1)
#             print("INT received, status =", status[0])
#         except Exception as e:
#             print("I2C read error:", e)
#     time.sleep_ms(10)


######################## UART TX RX test###################################

## connect GNSS receiver
import pyb

# connect UART RX pin('Y2')
uart = pyb.UART(6, 38400, timeout=100)  # 38400 for u-blox, adjust if needed
file_path = '/sd/gnss_log_1.txt' # Define file path
f_gnss = open(file_path, 'w')
while True:
    if uart.any():
        line = uart.readline()
        f_gnss.write(str(line)+'\n')
        f_gnss.flush()
#         if line and line.startswith(b'$G'