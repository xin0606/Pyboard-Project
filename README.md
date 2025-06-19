# Group E Final Project

## Project Description

The final project aims to develop a multi-sensor time synchronization platform using PyBoard.

For multi-sensor fusion, time synchronization is the most critical technique. Using a MCU to synchronize all sensors can be easily achieved with PyBoard and MicroPython.

## System Architecture

The system integrate the GNSS receiver with IMU module. The GNSS receiver provides accurate UTC time and 1 pulse per second (1PPS) signal for time synchronization. The pyBoard internal clock provides time stamp to GNSS and IMU sensors and convert the time stamp to UTC time.

![System Architecture](Figure/Pyboard_Project_Concept.jpg)

## Sensor Hardware

### GNSS Receiver

**Ublox F9P**

* **High Precision**: Multi-band GNSS receiver supporting centimeter-level accuracy.

* **Multi-Constellation Support**: Compatible with GPS, GLONASS, Galileo, and BeiDou.

* **RTK Capability**: Real-Time Kinematic (RTK) for precise positioning.

* **1PPS Signal**: Provides 1 Pulse Per Second (1PPS) signal for time synchronization.

* **Low Power Consumption**: Designed for efficient energy usage.

* **Interfaces**: Supports UART, USB, SPI, and I2C communication.

* **Robust Design**: Suitable for industrial and outdoor applications.

![GNSS Receiver](Figure/ublox_f9p_C099.jpg)

### IMU

**TDK ICM-20948**

The TDK ICM-20948 IMU is a low power 9-axis motion tracking device, it combines
a 3-axis gyroscope, 3-axis accelerometer and 3-axis compass. However, weʼll focus
on the gyroscope and accelerometer in this project, and integrate raw data from
them with GNSS data.

![IMU](Figure/ICM-20948.png)

## Work Assignments

### GNSS Receiver

* Yaxun Yang / P48131034
* Jessica / N96144284

### IMU

* Tseng Yi Chen / P48131076
* Hsiang En Chien / P46124277

### SpaceCAN

* Tseng Yi Chen / P48131076
* Hsin Cheng Liao / P48134032

### System Integration & GUI

* Hsin Cheng Liao / P48134032

## Result Demonstration

### GNSS IMU Real time GUI

![GNSS_IMU_GUI](Figure/GNSS_IMU_GUI.png)

### SpaceCAN GUI

![SpaceCAN_GUI](Figure/SpaceCAN_GUI.png)

### Final Demo
[Final_Demo_video](https://youtu.be/dk80gExpVYA)