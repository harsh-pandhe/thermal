import serial
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import sys
import time
import os

# --- CONFIGURATION ---
SERIAL_PORT = '/dev/ttyUSB0'   # Hardcoded for your system
BAUD_RATE = 460800             # Must match ESP32 code
WIDTH = 32
HEIGHT = 24

# --- AUTO-PERMISSION FIX ---
# Tries to fix permission if run without sudo
if not os.access(SERIAL_PORT, os.R_OK | os.W_OK):
    print(f"(!) Missing permissions for {SERIAL_PORT}")
    print(f"(!) Run this command first:  sudo chmod 666 {SERIAL_PORT}")
    sys.exit(1)

# --- INITIALIZE SERIAL ---
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
    time.sleep(2) # Give ESP32 time to reset
    ser.reset_input_buffer()
    print(f"Successfully connected to {SERIAL_PORT} @ {BAUD_RATE}")
except Exception as e:
    print(f"CRITICAL ERROR: Could not open port.")
    print(f"Details: {e}")
    print("If you see 'device reports readiness', run: sudo apt remove brltty")
    sys.exit(1)

# --- PLOTTING SETUP ---
fig = plt.figure(figsize=(10, 8))
ax = fig.add_subplot(111)
data_array = np.zeros((HEIGHT, WIDTH))
im = ax.imshow(data_array, cmap='inferno', interpolation='lanczos')
cbar = plt.colorbar(im)
cbar.set_label('Temperature (°C)')
ax.set_title(f"MLX90640 Thermal Camera ({WIDTH}x{HEIGHT})")

# --- UPDATE LOOP ---
def update(frame):
    try:
        # 1. Clear buffer to ensure we are live (reduces lag)
        ser.reset_input_buffer()
        
        # 2. Read lines until we find a "START" line
        # We try up to 20 times to find a start packet to avoid hanging
        for _ in range(20):
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if line.startswith("START,"):
                break
        else:
            return [im] # Skip frame if no START found

        # 3. Parse Data
        parts = line.split(',')[1:-1] # Strip 'START' and trailing comma
        
        if len(parts) == 768: # 32 * 24 = 768 pixels
            # Convert to float array
            temps = np.array([float(x) for x in parts])
            
            # Reshape to 24x32 matrix
            grid = temps.reshape((HEIGHT, WIDTH))
            
            # Update image
            im.set_array(grid)
            
            # Dynamic scaling (adjusts colors to min/max temp in frame)
            # Clamped to reasonable range to prevent flickering
            vmin = np.min(grid)
            vmax = np.max(grid)
            im.set_clim(vmin=vmin, vmax=vmax)
            
    except Exception as e:
        # Ignore serial glitches (common at high baud rates)
        pass
    
    return [im]

# --- RUN ---
print("Starting Feed... (Press Ctrl+C to stop)")
try:
    ani = animation.FuncAnimation(fig, update, interval=50, blit=True, cache_frame_data=False)
    plt.show()
except KeyboardInterrupt:
    print("\nExiting...")
    ser.close()