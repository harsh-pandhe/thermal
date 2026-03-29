from flask import Flask, render_template
from flask_socketio import SocketIO
import serial
import threading
import time

# --- CONFIGURATION ---
SERIAL_PORT = '/dev/ttyUSB0'  
BAUD_RATE = 460800

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")
serial_connected = False

# Serial Reading Thread
def read_serial():
    global serial_connected
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
        time.sleep(2)
        ser.reset_input_buffer()
        serial_connected = True
        print(f"Connected to {SERIAL_PORT}")
        
        while True:
            try:
                # Read line
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                
                # Check for Valid Data
                if line.startswith("START,"):
                    parts = line.split(',')[1:-1]
                    if len(parts) == 768:
                        # Convert to simple list of floats
                        temps = [float(x) for x in parts]
                        
                        # Send to all connected web clients
                        socketio.emit('thermal_data', {'data': temps})
                        
            except Exception:
                pass
            
    except Exception as e:
        print(f"Serial Error: {e}")
        serial_connected = False

# Start the thread immediately
thread = threading.Thread(target=read_serial)
thread.daemon = True
thread.start()

@app.route('/')
def index():
    return render_template('index.html')

if __name__ == '__main__':
    # Host 0.0.0.0 makes it accessible to other devices on WiFi
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)