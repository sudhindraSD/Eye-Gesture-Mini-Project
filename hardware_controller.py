"""
Hardware Controller Module
Handles all serial communication with SimulIDE hardware (LED, Matrix, OLED, Buzzer)
"""

import serial
import serial.tools.list_ports
import time


class HardwareController:
    """Controls SimulIDE hardware via serial communication"""
    
    def __init__(self, port="COM2", baudrate=115200, timeout=1):
        """Initialize serial connection to SimulIDE"""
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
        
        # Hardware states
        self.led_status = False
        self.matrix_pattern = ""  # 32-bit binary string
        self.oled_text = "READY"
        
        self.connect()
    
    def connect(self):
        """Establish serial connection"""
        try:
            self.ser = serial.Serial(
                self.port, 
                self.baudrate, 
                timeout=self.timeout,
                write_timeout=2  # Add write timeout
            )
            time.sleep(0.1)  # Wait for connection to stabilize
            self.ser.reset_input_buffer()  # Clear any stale data
            self.ser.reset_output_buffer()
            print(f"✅ Hardware connected to {self.port}")
            return True
        except Exception as e:
            print(f"⚠️ {self.port} not available - running without hardware")
            print(f"   Error: {e}")
            self.ser = None
            return False
    
    def send_command(self, command, flush=True):
        """Send raw command to serial port"""
        if self.ser is None:
            return False
        
        try:
            # Encode if string
            cmd_bytes = command.encode() if isinstance(command, str) else command
            
            # Write command
            bytes_written = self.ser.write(cmd_bytes)
            
            # Flush to ensure immediate send
            if flush:
                self.ser.flush()
            
            return bytes_written == len(cmd_bytes)
        except serial.SerialTimeoutException:
            print(f"❌ Serial timeout sending: {command}")
            return False
        except Exception as e:
            print(f"❌ Serial error: {e}")
            return False
    
    # LED CONTROL
    
    def led_on(self):
        """Turn LED on"""
        self.led_status = True
        return self.send_command(b"LEDON\n")
    
    def led_off(self):
        """Turn LED off"""
        self.led_status = False
        return self.send_command(b"LEDOFF\n")
    
    def led_toggle(self):
        """Toggle LED state"""
        if self.led_status:
            return self.led_off()
        else:
            return self.led_on()
    
    # MATRIX CONTROL (8x32 LED Matrix)
    
    def matrix_set(self, pattern):
        """
        Set matrix pattern
        pattern: 32-character binary string (e.g., "11111111111111111111111111111111")
        """
        if len(pattern) != 32:
            print(f"❌ Matrix pattern must be 32 characters, got {len(pattern)}")
            return False
        
        self.matrix_pattern = pattern
        command = f"MXBAR:{pattern}\n"
        success = self.send_command(command)
        if success:
            print(f"📊 Matrix set: {pattern[:8]}...{pattern[-8:]}")
        return success
    
    def matrix_clear(self):
        """Clear matrix (all LEDs off)"""
        self.matrix_pattern = ""
        return self.send_command(b"MXCLEAR\n")
    
    def matrix_full(self):
        """Set matrix to full (all LEDs on)"""
        pattern = "1" * 32
        return self.matrix_set(pattern)
    
    def matrix_toggle(self):
        """Toggle matrix between full and clear"""
        if self.matrix_pattern:
            return self.matrix_clear()
        else:
            return self.matrix_full()
    
    # OLED CONTROL
    
    def oled_display(self, text, style=4):
        """
        Display text on OLED screen
        text: Message to display
        style: Display style (1-4)
        """
        self.oled_text = text
        command = f"OLED:STYLE{style}:{text}\n"
        return self.send_command(command)
    
    def oled_clear(self):
        """Clear OLED display"""
        self.oled_text = ""
        return self.oled_display(" ")
    
    # BUZZER CONTROL
    
    def beep_short(self):
        """Short beep"""
        result = self.send_command(b"BEEP:SHORT\n", flush=True)
        if result:
            time.sleep(0.05)  # Small delay to let Arduino process
        return result
    
    def beep_long(self):
        """Long beep"""
        result = self.send_command(b"BEEP:LONG\n", flush=True)
        if result:
            time.sleep(0.1)  # Longer delay for long beep
        return result
    
    def beep_success(self):
        """Success beep pattern"""
        result = self.send_command(b"BEEP:SUCCESS\n", flush=True)
        if result:
            time.sleep(0.15)  # Delay for success pattern
        return result
    
    # COMBINED OPERATIONS
    
    def all_on(self):
        """Turn all hardware on (max power mode)"""
        self.led_on()
        self.matrix_full()
        self.oled_display("MAX POWER!")
        self.beep_long()
        print("⚡ ALL HARDWARE ON - MAX POWER")
    
    def all_off(self):
        """Turn all hardware off"""
        self.led_off()
        self.matrix_clear()
        self.oled_display("OFF")
        print("🔌 ALL HARDWARE OFF")
    
    def connection_flash(self, duration=1.0):
        """Flash all hardware to indicate connection"""
        print("🎉 CONNECTION FLASH")
        self.all_on()
        time.sleep(duration)
        self.all_off()
    
    def shutdown_sequence(self):
        """Shutdown sequence"""
        print("💤 SHUTDOWN SEQUENCE")
        self.oled_display("GOODBYE")
        time.sleep(0.5)
        self.all_off()
    
    # STATE GETTERS
    
    def get_led_status(self):
        """Get current LED state"""
        return self.led_status
    
    def get_matrix_pattern(self):
        """Get current matrix pattern"""
        return self.matrix_pattern
    
    def get_oled_text(self):
        """Get current OLED text"""
        return self.oled_text
    
    def get_states(self):
        """Get all hardware states"""
        return {
            'led': self.led_status,
            'matrix': self.matrix_pattern,
            'oled': self.oled_text
        }
    
    # CLEANUP
    
    def cleanup(self):
        """Close serial connection"""
        if self.ser:
            self.all_off()
            time.sleep(0.5)
            self.ser.close()
            print("✅ Hardware connection closed")


# Test function
if __name__ == "__main__":
    print("Testing Hardware Controller...")
    hw = HardwareController()
    
    if hw.ser:
        print("\n1. Testing LED...")
        hw.led_on()
        time.sleep(1)
        hw.led_off()
        
        print("\n2. Testing Matrix...")
        hw.matrix_full()
        time.sleep(1)
        hw.matrix_clear()
        
        print("\n3. Testing OLED...")
        hw.oled_display("HELLO!")
        time.sleep(1)
        
        print("\n4. Testing Buzzer...")
        hw.beep_short()
        time.sleep(0.5)
        
        print("\n5. Testing MAX POWER...")
        hw.all_on()
        time.sleep(2)
        
        hw.cleanup()
    else:
        print("Hardware not connected - test skipped")
