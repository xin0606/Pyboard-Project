import uasyncio as asyncio
import pyb, time, ujson
from pyb import Timer, Pin, ExtInt
from machine import SoftI2C, UART
from micropython_icm20948 import icm20948

########## Global variable ######################
pps_flag = False
pps_count = 0
pps_stamp = 0
last_pps_stamp = 0
clock_freq = 0
gnss_count = 0
imu_flag = False
imu_stamp = 0
imu_drdy_flag = False
latest_imu_data = None # To store the latest IMU data

########### start local timer (1MHz) #################
Clk = Timer(2, prescaler=83, period=0x3FFFFFFF)

##################### IMU ############################
scl_pin=Pin('X9',Pin.IN, Pin.PULL_UP)
sda_pin=Pin('X10',Pin.IN, Pin.PULL_UP)
i2c = SoftI2C(scl=scl_pin, sda=sda_pin, freq=400000)
print("I2C devices found:", i2c.scan())
# WHO_AM_I
whoami = i2c.readfrom_mem(0x68, 0x00, 1)[0]
if whoami != 0xEA:
    raise Exception(f"ICM-20948 not detected, WHO_AM_I=0x{whoami:02X}")
print("ICM-20948 detected.")
# Initialize IMU
icm = icm20948.ICM20948(i2c=i2c, address=0x68)
time.sleep_ms(100)
# Switch to user bank 0
i2c.writeto_mem(0x68, 0x7F, b'\x00')
# INT_PIN_CFG: latch + auto-clear
i2c.writeto_mem(0x68, 0x0F, b'\x30')
# INT_ENABLE_1: RAW_DATA_RDY_EN = 1
i2c.writeto_mem(0x68, 0x11, b'\x01')

# Read IMU raw data
def read_imu_data(imu_stamp):
    try:
        accx, accy, accz = icm.acceleration
        gyrox, gyroy, gyroz = icm.gyro
        i2c.readfrom_mem(0x68, 0x39, 1)
        # Avoid dummy data
        if all(abs(v) < 0.01 for v in (accx, accy, accz, gyrox, gyroy, gyroz)):
            return None
        return imu_stamp, accx, accy, accz, gyrox, gyroy, gyroz
    except Exception as e:
        print("IMU read error:", e)
        return None

############## connect GNSS receiver #############################
gnss = UART(6, 38400, timeout=100)

############## UART TX  Initialization ############################
rbp = UART(3, 115200, timeout=100)

############## ISR ############################################
# PPS ISR
def PPS_ISR(line=None):
    global pps_flag, pps_count, pps_stamp
    # Only set a flag and store the latest values
    pps_flag = True
    pps_count += 1
    pps_stamp = Clk.counter()
    
# IMU interrupt
def IMU_ISR(line):
    global imu_flag, imu_stamp
    imu_flag = True
    imu_stamp = Clk.counter()

## IRQ
# PPS pin and interrupt
pps_pin = Pin('X4', Pin.IN)
pps_interrupt = ExtInt(pps_pin, ExtInt.IRQ_RISING, Pin.PULL_NONE, PPS_ISR)
# IMU pin and interrupt
imu_int_pin = Pin('X3', Pin.IN)
imu_interrupt = ExtInt(imu_int_pin, ExtInt.IRQ_RISING, Pin.PULL_NONE, IMU_ISR)


################ Multithread Function #########################################
# Async task: log pps  to file
async def log_pps_to_file():
    with open('/sd/pps_log.txt', 'w') as f:
        last_logged = 0
        while True:
            global pps_flag, pps_count, pps_stamp
            if pps_flag and pps_count != last_logged:
                f.write("{},{}\n".format(pps_count, pps_stamp))
                f.flush()
                last_logged = pps_count
                pps_flag = False
            await asyncio.sleep_ms(10)

# Async task: print PPS and timestamp
async def print_pps():
    last_pps = 0
    while True:
        if pps_count != last_pps:
            print("PPS:", pps_count, "Timestamp:", pps_stamp)
            last_pps = pps_count
        await asyncio.sleep_ms(10)  # Check frequently
        
# Async task: read and print data from UART
async def read_uart_data():
    print("Starting UART reader task...")
    global gnss_count
    while True:
        if gnss.any(): # Check if there's any data waiting
            data = gnss.readline() # Read a line
            if data:
                #gnss_count +=1
                #print("GNSS Count", gnss_count)
                print(data)
        await asyncio.sleep_ms(1) # Poll gnss periodically, adjust as needed
        
# Async task: read and log gnss data to file
async def log_gnss_data_to_file():
    global gnss_count
    print("Starting gnss data logger task...")
    file_path = '/sd/gnss_log.txt' # Define file path
    try:
        # Open the file in append mode ('a') if you want to add to it across reboots/restarts
        # or 'w' to overwrite it each time the script starts.
        with open(file_path, 'w') as f_gnss:
            print(f"Logging GNSS data to {file_path}")
            while True:
                if gnss.any():
                    data = gnss.readline()
                    if data:
                        gnss_count += 1
                        f_gnss.write(str(data) + '\n') # Write byte string representation
                        if gnss_count % 10 == 0: # Flush every 10 messages, for example
                            f_gnss.flush()           
                await asyncio.sleep_ms(20) # Poll UART periodically
    except OSError as e:
        print(f"Error opening or writing to {file_path}: {e}")
        print("GNSS data logging to file disabled.")
        while True: # Keep task alive but doing nothing
            await asyncio.sleep_ms(1000)

# Async task: calculate clock frequency
async def cal_freq():
    global pps_stamp, last_pps_stamp, clock_freq
    while True:
        if pps_stamp != last_pps_stamp:
            # calculate frequency
            clock_freq = pps_stamp - last_pps_stamp
            print("Clock frequency: ", clock_freq)
            last_pps_stamp = pps_stamp
        await asyncio.sleep_ms(100)

# Async task: IMU data
async def Get_IMU():
    global imu_flag, imu_stamp, imu_drdy_flag, latest_imu_data
    while True:
        
        if imu_flag:
            imu_flag = False  # clear flag 
            # Read IMU data from I2C
            try:
                imu_data = read_imu_data(imu_stamp)
                if imu_data:
                    print(imu_data)
                    latest_imu_data = imu_data
                    imu_drdy_flag = True  # Set data ready flag
            except Exception as e:
                print("I2C read error:", e)
                 
        await asyncio.sleep_ms(500)
        
# Async task: send the data from pyboard to rbp
async def TX_Data_RBP():
    global imu_drdy_flag, latest_imu_data, rbp
    print("Starting IMU data UART sender task...")
    while True:
        if imu_drdy_flag:
            imu_drdy_flag = False  # Reset the flag
            if latest_imu_data:
                try:
                    # Format data as JSON
                    # (imu_stamp, accx, accy, accz, gyrox, gyroy, gyroz)
                    data_dict = {
                        "ts": latest_imu_data[0],
                        "acc": {"x": latest_imu_data[1], "y": latest_imu_data[2], "z": latest_imu_data[3]},
                        "gyro": {"x": latest_imu_data[4], "y": latest_imu_data[5], "z": latest_imu_data[6]}
                    }
                    json_data = ujson.dumps(data_dict)
                    rbp.write(json_data + '\n')  # Send JSON string followed by a newline
                    # print(f"Sent IMU data: {json_data}") # Optional: for debugging
                except Exception as e:
                    print(f"Error sending IMU data via UART: {e}")
            # else:
                # This case should ideally not be reached if Get_IMU sets the flag only after data is ready
                # print("IMU data ready flag was set, but latest_imu_data is None.")
        await asyncio.sleep_ms(20) # Check the flag periodically

async def main():
    await asyncio.gather(
        read_uart_data(),
        cal_freq(),
        Get_IMU(),
        TX_Data_RBP()
        )

# Start asyncio event loop
asyncio.run(main())
