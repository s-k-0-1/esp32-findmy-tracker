"""Reset the ESP32 and print its serial log for a few seconds.
Usage: .venv\\Scripts\\python serial-log.py COM5 [seconds]
"""
import sys, time
import serial

port = sys.argv[1]
secs = float(sys.argv[2]) if len(sys.argv) > 2 else 15
s = serial.Serial(port, 115200, timeout=0.2)
# Pulse EN (reset) via RTS, keep BOOT (DTR) high so it boots normally.
s.dtr = False
s.rts = True
time.sleep(0.2)
s.rts = False
end = time.time() + secs
while time.time() < end:
    line = s.readline()
    if line:
        print(line.decode(errors="replace").rstrip())
s.close()
