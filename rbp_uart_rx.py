import serial
import json

# Configure the serial port
# Ensure the baud rate matches the Pyboard's UART configuration (115200)
SERIAL_PORT = '/dev/serial0'  # Or '/dev/serial0' or '/dev/ttyAMA0'
BAUD_RATE = 115200  # Common baud rate for UART communication

try:
    # Initialize serial connection
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=100)
    ser.flush() # Flush any existing input buffer
    print(f"Listening for UART data on {SERIAL_PORT} at {BAUD_RATE} baud...")

    while True:
        if ser.in_waiting > 0:
            try:
                # Read a line from the serial port (until a newline character)
                line = ser.readline().decode('utf-8').rstrip()
                print(ser.readline())
                if line:
                    print(f"Received raw: {line}")
                    # Optionally, try to parse it as JSON
                    try:
                        data_dict = json.loads(line)
                        print(f"Parsed JSON: {data_dict}")
                        # You can now access data_dict["ts"], data_dict["acc"]["x"], etc.
                    except json.JSONDecodeError as e:
                        print(f"Could not decode JSON: {e}")
            except UnicodeDecodeError as e:
                print(f"UnicodeDecodeError: {e}. Received non-UTF-8 data.")
            except Exception as e:
                print(f"An error occurred while reading from serial: {e}")

except serial.SerialException as e:
    print(f"Serial port error: {e}")
    print(f"Please ensure that {SERIAL_PORT} is the correct port and is not in use.")
    print("You might need to configure UART on your Raspberry Pi (e.g., disable serial console).")
except KeyboardInterrupt:
    print("\nExiting program.")
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("Serial port closed.")