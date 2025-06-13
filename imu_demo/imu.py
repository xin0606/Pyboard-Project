from pyb import Pin, ExtInt, Timer
from machine import SoftI2C
import time
from micropython_icm20948 import icm20948

class IMUHandler:
    def __init__(self, scl='X9', sda='X10', int_pin='X1', address=0x68):
        self.i2c = SoftI2C(scl=scl, sda=sda, freq=400000)
        self.address = address
        self.imu_flag = False
        self.imu_count = 0
        self.imu_stamp = 0
        self.last_stamp = 0
        self.timer = Timer(2, prescaler=83, period=0x3FFFFFFF)

        print("I2C devices found:", self.i2c.scan())
        whoami = self.i2c.readfrom_mem(self.address, 0x00, 1)[0]
        if whoami != 0xEA:
            raise Exception(f"ICM-20948 not detected, WHO_AM_I=0x{whoami:02X}")
        print("ICM-20948 detected.")

        self.icm = icm20948.ICM20948(i2c=self.i2c, address=self.address)
        time.sleep_ms(100)
        #self.i2c.writeto_mem(self.address, 0x0F, b'\x10')  # Enable accel/gyro
        #self.i2c.writeto_mem(self.address, 0x10, b'\x01')  # Enable DMP or settings
        self.i2c.writeto_mem(self.address, 0x0F, b'\x30')  
        self.i2c.writeto_mem(self.address, 0x7F, b'\x00')
        self.i2c.writeto_mem(self.address, 0x11, b'\x01')
        self.int_pin = Pin(int_pin, Pin.IN)
        self.extint = ExtInt(Pin(int_pin, Pin.IN), ExtInt.IRQ_RISING, Pin.PULL_NONE, self._callback)

    def _callback(self, line):
        now = self.timer.counter()
        if now - self.last_stamp > 2000:
            self.imu_flag = True
            self.imu_stamp = now
            self.imu_count += 1
            self.last_stamp = now

    def read(self):
        try:
            accx, accy, accz = self.icm.acceleration
            gyrox, gyroy, gyroz = self.icm.gyro
            self.i2c.readfrom_mem(self.address, 0x39, 1)  # Dummy read
            if all(abs(v) < 0.01 for v in (accx, accy, accz, gyrox, gyroy, gyroz)):
                return None
            return {
                "accel": [accx, accy, accz],
                "gyro": [gyrox, gyroy, gyroz],
                "count": self.imu_count,
                "stamp": self.imu_stamp
            }
        except Exception as e:
            print("IMU read error:", e)
            return None

    def check_interrupt(self):
        if self.imu_flag:
            self.imu_flag = False
            return True
        return False
