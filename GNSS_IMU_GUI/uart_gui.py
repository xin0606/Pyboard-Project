import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.ticker as ticker
matplotlib.use("Qt5Agg")      # 表示使用 Qt5
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtCore import QTimer
from collections import deque
import sys, serial, json, threading, queue, time
    

# --- UART 和資料佇列設定 ---
SERIAL_PORT = '/dev/ttyAMA0'  # 根據您的 Raspberry Pi 設定調整
BAUD_RATE = 115200
data_queue = queue.Queue()
stop_event = threading.Event() # 用於優雅地停止執行緒


# 設定此路徑以從檔案模擬 UART 輸入
# 將其設定為 None 以使用實際的序列埠
# SIMULATION_FILE_PATH = "sensor_data_20250615_114035.jsonl" 
SIMULATION_FILE_PATH = None # 取消註解此行以使用序列埠

DATA_LENGTH_SEC = 5
# --- IMU data deque ---
IMU_DATA_RATE = 100
MAX_SAMPLES_IMU = IMU_DATA_RATE*DATA_LENGTH_SEC
timestamps_imu = deque(maxlen=MAX_SAMPLES_IMU)
acc_x_data = deque(maxlen=MAX_SAMPLES_IMU)
acc_y_data = deque(maxlen=MAX_SAMPLES_IMU)
acc_z_data = deque(maxlen=MAX_SAMPLES_IMU)
gyr_x_data = deque(maxlen=MAX_SAMPLES_IMU)
gyr_y_data = deque(maxlen=MAX_SAMPLES_IMU)
gyr_z_data = deque(maxlen=MAX_SAMPLES_IMU)
# --- GNSS data deque ---
GNSS_DATA_RATE = 1
MAX_SAMPLES_GNSS = GNSS_DATA_RATE*DATA_LENGTH_SEC
timestamps_gnss = deque(maxlen=MAX_SAMPLES_GNSS)
lat_data = deque(maxlen=MAX_SAMPLES_GNSS)
lon_data = deque(maxlen=MAX_SAMPLES_GNSS)
alt_data = deque(maxlen=MAX_SAMPLES_GNSS)


# --- UART 讀取器執行緒函式 (修改為可從檔案模擬或從序列埠讀取) ---
def uart_reader_thread_func(port_arg, baud_arg, data_q, stop_event_ref):
    # 根據 SIMULATION_FILE_PATH 的值決定操作模式
    # 在檔案模擬模式下，port_arg 和 baud_arg 將被忽略

    if SIMULATION_FILE_PATH:
        # --- 從檔案模擬 ---
        sim_file = SIMULATION_FILE_PATH
        print(f"Simulating data input from file: {sim_file}")
        last_utc_time = None
        try:
            with open(sim_file, 'r') as f:
                for line_content in f:
                    if stop_event_ref.is_set():
                        print("Stop event set, stopping file reader.")
                        break
                    
                    line_content = line_content.strip()
                    if not line_content:
                        continue

                    try:
                        data_dict = json.loads(line_content)
                        current_utc_time = data_dict.get('utc')

                        # 根據 UTC 時間戳記模擬延遲
                        if current_utc_time is not None:
                            if last_utc_time is not None:
                                time_diff = current_utc_time - last_utc_time
                                if time_diff > 0:
                                    time.sleep(min(time_diff, 1.0)) # 將最大延遲限制為 1 秒
                                elif time_diff < 0:
                                    print(f"Warning: UTC timestamp decreased in file: {last_utc_time} -> {current_utc_time}. Applying small fixed delay.")
                                    time.sleep(0.01)
                                # 如果 time_diff 為 0，則不進行明確的休眠，快速處理
                            last_utc_time = current_utc_time
                        else: 
                            # 如果資料中沒有 UTC，則使用固定的短延遲
                            time.sleep(0.05) 
                        
                        data_q.put(data_dict)
                            
                    except json.JSONDecodeError as e:
                        print(f"Could not decode JSON from file: {e} - Line: '{line_content}'")
                    except Exception as e:
                        print(f"Error processing line from file: {e}")
                
                print("Finished reading from simulation file.")
                # 可選：循環播放檔案以進行連續模擬。
                # 若要啟用，請取消註解以下區塊並根據需要調整。
                # print("File simulation ended. To loop, modify the code.")
                # while not stop_event_ref.is_set(): # 循環播放範例
                #     f.seek(0) # 回到檔案開頭
                #     last_utc_time = None # 重設 last_utc_time 以進行循環
                #     print("Restarting simulation from file...")
                #     for line_content_loop in f: # 重新讀取檔案
                #         if stop_event_ref.is_set(): break
                #         # ... (此處重複上述的行處理和延遲邏輯) ...
                #         # 為了簡潔起見，此處省略了重複的邏輯
                #         # 您需要複製上面的 try/except 區塊來處理行
                #         pass # 佔位符
                #     if stop_event_ref.is_set(): break
                #     time.sleep(2) # 循環播放之間的延遲


        except FileNotFoundError:
            print(f"Error: Simulation file not found: {sim_file}")
        except Exception as e:
            print(f"Exception in file simulation part of thread: {e}")
        finally:
            print("File simulation part of reader thread finished.")

    else:
        #--- 從序列埠讀取 (原始邏輯) ---
        port = port_arg
        baud = baud_arg
        
        if not isinstance(baud, int) or baud <= 0:
            print(f"Error: Invalid baud rate for serial port mode: {baud}. Thread exiting.")
            return
        if not isinstance(port, str) or not port:
            print(f"Error: Invalid port for serial port mode: {port}. Thread exiting.")
            return

        print(f"Attempting to read from serial port: {port} at {baud} baud...")
        ser = None
        try:
            ser = serial.Serial(port, baud, timeout=0.1) # timeout 允許定期檢查 stop_event
            ser.flush()
            print(f"Listening for UART data on {port} at {baud} baud...")
            while not stop_event_ref.is_set():
                if ser.in_waiting > 0:
                    try:
                        line = ser.readline().decode('utf-8').rstrip()
                        if line:
                            try:
                                data_dict = json.loads(line)
                                data_q.put(data_dict)
                            except json.JSONDecodeError as e:
                                print(f"Could not decode JSON: {e} - Line: '{line}'")
                    except UnicodeDecodeError as e:
                        print(f"UnicodeDecodeError: {e}. Received non-UTF-8 data.")
                    except Exception as e:
                        # 避免在序列埠斷開連接時過度列印錯誤
                        # print(f"An error occurred while reading from serial: {e}")
                        pass # 或者更不頻繁地記錄日誌
                else:
                    # 短暫休眠以允許其他執行緒執行並減少 CPU 使用率
                    time.sleep(0.01) 

        except serial.SerialException as e:
            print(f"Serial port error in thread: {e}")
            print(f"Please ensure that {port} is the correct port and is not in use.")
        except Exception as e:
            print(f"Exception in UART reader thread: {e}")
        finally:
            if ser and ser.is_open:
                ser.close()
            print("UART reader thread finished.")

# --- IMU 資料繪圖函式 (無變更) ---
def plot_imu_data(ts_imu_data, ax_data, ay_data, az_data, gx_data, gy_data, gz_data,
                    ts_gnss_data, lat_data_list, lon_data_list, alt_data_list):
    plt.close('all')
    fig = plt.figure(figsize=(10, 8), dpi=100)

    # 加速度計圖表
    ax1 = fig.add_subplot(3, 1, 1)
    if ts_imu_data: # 檢查是否有 IMU 資料可繪製
        ax1.plot(ts_imu_data, ax_data, label='Acc X', color='r')
        ax1.plot(ts_imu_data, ay_data, label='Acc Y', color='g')
        ax1.plot(ts_imu_data, az_data, label='Acc Z', color='b')
    ax1.set_title('Accelerometer Data')
    ax1.set_xlabel('UTC Time (s)') # 更新 X 軸標籤
    ax1.set_ylabel('Acceleration (m/s^2)')
    ax1.legend(loc='upper left')
    ax1.grid(True)
    if ts_imu_data and len(ts_imu_data) > 0: # 確保 ts_imu_data 非空
        min_ts = min(ts_imu_data)
        max_ts = max(ts_imu_data) if len(ts_imu_data) > 1 else min_ts + 1
        ax1.set_xlim(min_ts, max_ts)
    ax1.xaxis.set_major_formatter(ticker.FormatStrFormatter('%.2f')) # 設定 X 軸刻度格式

    # --- 陀螺儀圖表 ---
    ax2 = fig.add_subplot(3, 1, 2)
    if ts_imu_data: # 陀螺儀使用 IMU 時間戳記
        ax2.plot(ts_imu_data, gx_data, label='Gyro X', color='c')
        ax2.plot(ts_imu_data, gy_data, label='Gyro Y', color='m')
        ax2.plot(ts_imu_data, gz_data, label='Gyro Z', color='y')
    ax2.set_title('Gyroscope Data')
    ax2.set_xlabel('UTC Time (s)') # 更新 X 軸標籤
    ax2.set_ylabel('Angular Velocity (rad/s)')
    ax2.legend(loc='upper left')
    ax2.grid(True)
    if ts_imu_data and len(ts_imu_data) > 0: # 確保 ts_imu_data 非空
        min_ts = min(ts_imu_data)
        max_ts = max(ts_imu_data) if len(ts_imu_data) > 1 else min_ts + 1
        ax2.set_xlim(min_ts, max_ts)
    ax2.xaxis.set_major_formatter(ticker.FormatStrFormatter('%.2f')) # 設定 X 軸刻度格式

    # --- GNSS LLA 圖表 ---
    ax3 = fig.add_subplot(3, 1, 3)
    if ts_gnss_data: # GNSS 使用其自身的時間戳記
        ax3.plot(ts_gnss_data, lat_data_list, label='Latitude', color='lime')
        ax3.plot(ts_gnss_data, lon_data_list, label='Longitude', color='orange')
        ax3_alt = ax3.twinx()
        ax3_alt.plot(ts_gnss_data, alt_data_list, label='MSL Altitude (m)', color='purple', linestyle='--')
        ax3_alt.set_ylabel('MSL Altitude (m)')
        ax3_alt.legend(loc='upper right')
    ax3.set_title('GNSS LLA Data')
    ax3.set_xlabel('UTC Time (s)') # 更新 X 軸標籤
    ax3.set_ylabel('Latitude/Longitude (degrees)')
    ax3.legend(loc='upper left')
    ax3.grid(True)
    if ts_gnss_data and len(ts_gnss_data) > 0: # 確保 ts_gnss_data 非空
        min_ts = min(ts_gnss_data)
        max_ts = max(ts_gnss_data) if len(ts_gnss_data) > 1 else min_ts + 1
        ax3.set_xlim(min_ts, max_ts)
    ax3.xaxis.set_major_formatter(ticker.FormatStrFormatter('%.2f')) # 設定 X 軸刻度格式

    plt.tight_layout()
    return fig

# --- 初始畫布 ---
initial_fig = plot_imu_data([], [], [], [], [], [], [], [], [], [], [])
canvas = FigureCanvas(initial_fig)

# --- PyQt5 應用程式設定 ---
app = QtWidgets.QApplication(sys.argv)
MainWindow = QtWidgets.QMainWindow()
MainWindow.setObjectName("MainWindow")
MainWindow.setWindowTitle("GNSS IMU Sensor Data GUI (Live)")
MainWindow.resize(1000, 900)

graphicview = QtWidgets.QGraphicsView(MainWindow)
graphicview.setGeometry(10, 10, 980, 880)
graphicscene = QtWidgets.QGraphicsScene()
graphicscene.setSceneRect(0, 0, 960, 860)
graphicscene.addWidget(canvas)
graphicview.setScene(graphicscene)

# --- 圖表更新函式 ---
def update_gui_plot():
    global canvas # 全域變數已在頂層定義

    data_processed_this_update = False
    while not data_queue.empty():
        try:
            data_item = data_queue.get_nowait()
            data_processed_this_update = True # 標記已處理資料

            if isinstance(data_item, dict) and 'type' in data_item:
                data_type = data_item.get('type')
                utc_time = data_item.get('utc') # 從 JSON 取得 UTC 時間

                if utc_time is None: # 跳過沒有時間戳記的資料
                    print(f"Skipping data item with no UTC time: {data_item}")
                    continue

                if data_type == "IMU":
                    if 'acc' in data_item and 'gyro' in data_item:
                        acc = data_item['acc']
                        gyro = data_item['gyro']
                        
                        timestamps_imu.append(utc_time)
                        acc_x_data.append(acc.get('x'))
                        acc_y_data.append(acc.get('y'))
                        acc_z_data.append(acc.get('z'))
                        gyr_x_data.append(gyro.get('x'))
                        gyr_y_data.append(gyro.get('y'))
                        gyr_z_data.append(gyro.get('z'))
                    else:
                        print(f"IMU data missing 'acc' or 'gyro' field: {data_item}")
                        
                elif data_type == "GNSS":
                    if 'pos' in data_item:
                        pos = data_item['pos']
                        
                        timestamps_gnss.append(utc_time)
                        lat_data.append(pos.get('lat'))
                        lon_data.append(pos.get('lon'))
                        alt_data.append(pos.get('alt'))
                    else:
                        print(f"GNSS data missing 'pos' field: {data_item}")
                else:
                    print(f"Unknown data type: {data_type} in {data_item}")
            else:
                print(f"Received invalid data item from queue: {data_item}")

        except queue.Empty:
            break # 佇列為空
        except Exception as e:
            print(f"Error processing data from queue: {e}")

    # 僅當有新資料處理或緩衝區中有資料時才重新繪製
    if data_processed_this_update or len(timestamps_imu) > 0 or len(timestamps_gnss) > 0:
        # 確保在傳遞給 plot_imu_data 之前，deque 不是空的，或者 plot_imu_data 能處理空 deque
        # plot_imu_data 中的檢查應該能處理這個問題
        new_fig = plot_imu_data(list(timestamps_imu), list(acc_x_data), list(acc_y_data), list(acc_z_data),
                                  list(gyr_x_data), list(gyr_y_data), list(gyr_z_data),
                                  list(timestamps_gnss), list(lat_data), list(lon_data), list(alt_data))
        
        graphicscene.clear()
        new_canvas_widget = FigureCanvas(new_fig)
        graphicscene.addWidget(new_canvas_widget)
        canvas = new_canvas_widget


# --- 啟動 UART 讀取器執行緒 ---
uart_thread = threading.Thread(target=uart_reader_thread_func, 
                               args=(SERIAL_PORT, BAUD_RATE, data_queue, stop_event), 
                               daemon=True) 
uart_thread.start()

# --- 計時器設定 ---
timer = QTimer()
timer.timeout.connect(update_gui_plot)
timer.start(100)  # GUI 更新頻率 (毫秒)

# --- 處理應用程式關閉 ---
def on_close_event(event):
    print("Closing application...")
    stop_event.set() # 通知 UART 執行緒停止
    if uart_thread and uart_thread.is_alive(): # 檢查 uart_thread 是否存在且仍在執行
        print(f"Waiting for reader thread ({uart_thread.name}) to finish...")
        uart_thread.join(timeout=2.0) # 等待執行緒結束，設定超時 2 秒
        if uart_thread.is_alive():
            print(f"Reader thread ({uart_thread.name}) did not stop in time.")
    else:
        print("Reader thread was not running or already finished.")
    event.accept() # 接受關閉事件

MainWindow.closeEvent = on_close_event 

MainWindow.show()
sys.exit(app.exec_())