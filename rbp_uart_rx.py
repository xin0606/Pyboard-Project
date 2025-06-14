import serial
import json
import time # For timestamping filenames or data

# --- Configuration ---
SERIAL_PORT = '/dev/ttyAMA0' # Or '/dev/serial0'
BAUD_RATE = 115200
ENABLE_FILE_LOGGING = False  # Set to False to disable logging to a file
LOG_FILENAME_PREFIX = "sensor_data_"

# --- Function to save JSON data to a file ---
def save_json_to_file(data_dict, filename="received_data.jsonl"):
    """Appends a JSON object to a file, one JSON object per line."""
    try:
        # You could add a timestamp to the data itself before saving if needed
        # data_dict['received_timestamp_rpi'] = time.time()
        with open(filename, 'a') as f:
            json.dump(data_dict, f)  # Write the dictionary as a JSON object
            f.write('\n')            # Add a newline to separate JSON objects
    except IOError as e:
        print(f"Error saving data to file {filename}: {e}")
    except Exception as e:
        print(f"An unexpected error occurred while saving to file: {e}")

# --- Main part of the script ---
output_filename = None
if ENABLE_FILE_LOGGING:
    output_filename = f"{LOG_FILENAME_PREFIX}{time.strftime('%Y%m%d_%H%M%S')}.jsonl"
    print(f"File logging enabled. Saving received data to: {output_filename}")
else:
    print("File logging disabled.")

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) # timeout=1 second
    ser.flush()
    print(f"Listening for UART data on {SERIAL_PORT} at {BAUD_RATE} baud...")

    while True:
        if ser.in_waiting > 0:
            try:
                line = ser.readline().decode('utf-8').rstrip()
                if line:
                    # print(f"Received raw: {line}") # Optional: for debugging
                    try:
                        data_dict = json.loads(line)
                        print(f"Parsed JSON: {data_dict}")
                        
                        # --- Call the function to save the data if logging is enabled ---
                        if ENABLE_FILE_LOGGING and output_filename:
                            save_json_to_file(data_dict, output_filename)
                        
                    except json.JSONDecodeError as e:
                        print(f"Could not decode JSON: {e} - Line: '{line}'")
            except UnicodeDecodeError as e:
                print(f"UnicodeDecodeError: {e}. Received non-UTF-8 data.")
            except Exception as e:
                print(f"An error occurred while reading from serial: {e}")

except serial.SerialException as e:
    print(f"Serial port error: {e}")
    print(f"Please ensure that {SERIAL_PORT} is the correct port and is not in use.")
except KeyboardInterrupt:
    print("\nExiting program.")
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("Serial port closed.")
    if ENABLE_FILE_LOGGING and output_filename:
        print(f"Data was being saved to {output_filename}")