import serial
import serial.tools.list_ports
import time

# List available ports
print("Scanning for available COM ports...")
ports = serial.tools.list_ports.comports()
if ports:
    print("Available ports:")
    for port in ports:
        print(f"  {port.device} - {port.description}")
else:
    print("No COM ports found!")

# Try to connect to COM6
try:
    ser = serial.Serial("COM6", 9600, timeout=1)
    print(f"Connected to {ser.port}")
except serial.SerialException as e:
    print(f"Error: Could not open COM6 - {e}")
    print("\nTroubleshooting tips:")
    print("1. Check if com0com is installed and running")
    print("2. Verify COM6 exists in Device Manager")
    print("3. Make sure no other program is using COM6")
    exit(1)

while True:
    val = input("Enter brightness (0-255, or q to quit): ").strip()
    if val.lower() == "q":
        break
    if val.isdigit():
        num = int(val)
        if 0 <= num <= 255:
            ser.write(f"{num}\n".encode())
            print("Sent:", num)
        else:
            print("Enter between 0 and 255")
    else:
        print("Invalid input, enter numbers only")

ser.close()