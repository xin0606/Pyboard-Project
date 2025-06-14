import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
matplotlib.use("Qt5Agg")      # 表示使用 Qt5

from PyQt5 import QtWidgets, QtCore
from PyQt5.QtCore import QTimer
import sys
from collections import deque

# --- IMU 資料儲存 ---
MAX_SAMPLES = 100  # 圖表上顯示的取樣點數量
timestamps_imu = deque(maxlen=MAX_SAMPLES)
acc_x_data = deque(maxlen=MAX_SAMPLES)
acc_y_data = deque(maxlen=MAX_SAMPLES)
acc_z_data = deque(maxlen=MAX_SAMPLES)
gyr_x_data = deque(maxlen=MAX_SAMPLES)
gyr_y_data = deque(maxlen=MAX_SAMPLES)
gyr_z_data = deque(maxlen=MAX_SAMPLES)
# GNSS 時間戳記使用 deque
timestamps_gnss = deque(maxlen=MAX_SAMPLES)
lat_data = deque(maxlen=MAX_SAMPLES)
lon_data = deque(maxlen=MAX_SAMPLES)
alt_data = deque(maxlen=MAX_SAMPLES)

current_sample_time = 0 # 用於模擬的時間戳記或取樣計數器

# --- GUI 更新控制 ---
gnss_update_counter = 0
GUI_UPDATE_RATE_HZ = 10 # 假設 QTimer 頻率為 10Hz (100ms)
GNSS_DATA_RATE_HZ = 1
# GNSS 資料應該在每 (GUI_UPDATE_RATE_HZ / GNSS_DATA_RATE_HZ) 次 GUI 更新時擷取一次
GNSS_UPDATE_RATIO = int(GUI_UPDATE_RATE_HZ / GNSS_DATA_RATE_HZ) if GNSS_DATA_RATE_HZ > 0 else float('inf')


# --- IMU 資料繪圖函式 ---
# 修改函式簽章以接受 IMU 和 GNSS 的獨立時間戳記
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
    ax1.set_xlabel('Sample Time / Number')
    ax1.set_ylabel('Acceleration (m/s^2)')
    ax1.legend(loc='upper left')
    ax1.grid(True)
    if ts_imu_data:
        min_ts = min(ts_imu_data)
        max_ts = max(ts_imu_data) if len(ts_imu_data) > 1 else min_ts + 1
        ax1.set_xlim(min_ts, max_ts)

    # --- 陀螺儀圖表 ---
    ax2 = fig.add_subplot(3, 1, 2)
    if ts_imu_data: # 陀螺儀使用 IMU 時間戳記
        ax2.plot(ts_imu_data, gx_data, label='Gyro X', color='c')
        ax2.plot(ts_imu_data, gy_data, label='Gyro Y', color='m')
        ax2.plot(ts_imu_data, gz_data, label='Gyro Z', color='y')
    ax2.set_title('Gyroscope Data')
    ax2.set_xlabel('Sample Time / Number')
    ax2.set_ylabel('Angular Velocity (rad/s)')
    ax2.legend(loc='upper left')
    ax2.grid(True)
    if ts_imu_data:
        min_ts = min(ts_imu_data)
        max_ts = max(ts_imu_data) if len(ts_imu_data) > 1 else min_ts + 1
        ax2.set_xlim(min_ts, max_ts)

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
    ax3.set_xlabel('Sample Time / Number')
    ax3.set_ylabel('Latitude/Longitude (degrees)')
    ax3.legend(loc='upper left')
    ax3.grid(True)
    if ts_gnss_data:
        min_ts = min(ts_gnss_data)
        max_ts = max(ts_gnss_data) if len(ts_gnss_data) > 1 else min_ts + 1
        ax3.set_xlim(min_ts, max_ts)

    plt.tight_layout()
    return fig

# --- 模擬/取得 IMU 資料的函式 ---
def get_imu_data_sample():
    """
    模擬 IMU 資料的預留函式。
    請將此函式替換為您實際的 IMU 資料擷取邏輯。
    返回: (timestamp, acc_x, acc_y, acc_z)
    """
    global current_sample_time
    current_sample_time += 1
    # 模擬資料
    sim_ax = np.sin(current_sample_time * 0.1) + np.random.normal(0, 0.2)
    sim_ay = np.cos(current_sample_time * 0.1) + np.random.normal(0, 0.2)
    sim_az = -9.8 + np.random.normal(0, 0.1) # 模擬 Z 軸上的重力
    return current_sample_time, sim_ax, sim_ay, sim_az
    # 對於真實資料，您可能需要從感測器程式庫或檔案讀取

def get_gyro_data_sample():
    """
    模擬 IMU 資料的預留函式。
    請將此函式替換為您實際的 IMU 資料擷取邏輯。
    返回: (timestamp, acc_x, acc_y, acc_z)
    """
    global current_sample_time
    current_sample_time += 1
    # 模擬資料
    sim_gx = np.sin(current_sample_time * 0.05) + np.random.normal(0, 0.1)
    sim_gy = np.cos(current_sample_time * 0.05) + np.random.normal(0, 0.1)
    sim_gz = np.random.normal(0, 0.05)
    return current_sample_time, sim_gx, sim_gy, sim_gz
    # 對於真實資料，您可能需要從感測器程式庫或檔案讀取

# --- GNSS LLA 資料模擬函式 ---
def get_gnss_data_sample():
    """
    模擬 GNSS LLA 資料的預留函式。
    請將此函式替換為您實際的 GNSS 資料擷取邏輯。
    返回: (timestamp, latitude, longitude, altitude)
    """
    global current_sample_time
    current_sample_time += 1
    # 模擬資料
    sim_lat = 25.0 + np.random.normal(0, 0.01)  # 模擬緯度
    sim_lon = 121.0 + np.random.normal(0, 0.01) # 模擬經度
    sim_alt = 100 + np.random.normal(0, 5)      # 模擬高度
    return current_sample_time, sim_lat, sim_lon, sim_alt

# --- 初始畫布 ---
# 建立一個初始的空圖表或帶有初始 (零) 資料的圖表
initial_fig = plot_imu_data([], [], [], [], [], [], [], [], [], [], [])
canvas = FigureCanvas(initial_fig)

# --- PyQt5 應用程式設定 ---
app = QtWidgets.QApplication(sys.argv)
MainWindow = QtWidgets.QMainWindow()
MainWindow.setObjectName("MainWindow")
MainWindow.setWindowTitle("GNSS IMU Sensor Data GUI")
MainWindow.resize(1000, 900) # 調整視窗大小

graphicview = QtWidgets.QGraphicsView(MainWindow)
# 如果 MainWindow 大小顯著改變，或使用佈局管理器，則調整 geometry
graphicview.setGeometry(10, 10, 980, 880) # 稍微調整以適應新視窗大小

graphicscene = QtWidgets.QGraphicsScene()
# 根據 graphicview 大小減去邊界來調整場景矩形
graphicscene.setSceneRect(0, 0, 960, 860) # 稍微調整以適應新 graphicview 大小
graphicscene.addWidget(canvas)
graphicview.setScene(graphicscene)

# --- 圖表更新函式 ---
def update_gui_plot():
    global canvas
    global timestamps_imu, acc_x_data, acc_y_data, acc_z_data
    global gyr_x_data, gyr_y_data, gyr_z_data
    global timestamps_gnss, lat_data, lon_data, alt_data
    global gnss_update_counter, GNSS_UPDATE_RATIO

    # 1. 取得新的 IMU 資料 (加速度計和陀螺儀)
    # 假設 get_imu_data_sample 和 get_gyro_data_sample 代表同一次 IMU 取樣事件
    ts_imu_val, new_ax, new_ay, new_az = get_imu_data_sample()
    # 陀螺儀資料的模擬函式也回傳時間戳記，但我們將 IMU 資料視為一組，使用 ts_imu_val
    _ignored_ts_gyro, new_gx, new_gy, new_gz = get_gyro_data_sample()

    timestamps_imu.append(ts_imu_val)
    acc_x_data.append(new_ax)
    acc_y_data.append(new_ay)
    acc_z_data.append(new_az)
    gyr_x_data.append(new_gx)
    gyr_y_data.append(new_gy)
    gyr_z_data.append(new_gz)

    # 2. 根據 GNSS_UPDATE_RATIO 條件式取得 GNSS 資料
    gnss_update_counter += 1
    if gnss_update_counter >= GNSS_UPDATE_RATIO:
        gnss_update_counter = 0 # 重設計數器
        ts_gnss_val, new_lat, new_lon, new_alt = get_gnss_data_sample()
        
        timestamps_gnss.append(ts_gnss_val)
        lat_data.append(new_lat)
        lon_data.append(new_lon)
        alt_data.append(new_alt)

    # 3. 重新繪製資料
    new_fig = plot_imu_data(list(timestamps_imu), list(acc_x_data), list(acc_y_data), list(acc_z_data),
                              list(gyr_x_data), list(gyr_y_data), list(gyr_z_data),
                              list(timestamps_gnss), list(lat_data), list(lon_data), list(alt_data))
    
    # 4. 更新場景中的畫布
    graphicscene.clear()
    new_canvas_widget = FigureCanvas(new_fig)
    graphicscene.addWidget(new_canvas_widget)
    canvas = new_canvas_widget


# --- 計時器設定 ---
timer = QTimer()
timer.timeout.connect(update_gui_plot)
# QTimer 頻率設定為 100ms (10Hz)
# 如果 IMU 是 100Hz，此處的模擬實際上是以 10Hz 取樣 IMU。
# 若要真正模擬 100Hz IMU 和 1Hz GNSS，get_imu_data_sample 內部應處理或緩衝資料。
# 此處的 GNSS_UPDATE_RATIO (10Hz/1Hz = 10) 是基於 GUI 更新速率。
timer.start(100)

MainWindow.show()
sys.exit(app.exec_())