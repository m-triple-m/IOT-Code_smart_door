from mfrc522 import MFRC522
from machine import Pin, SoftSPI, PWM, SoftI2C
from lcd_i2c import LcdI2C
import time

# --- PIN SETUP ---
# RFID (SPI)
sck  = Pin(14) # D5
mosi = Pin(13) # D7
miso = Pin(12) # D6
rst  = 5       # D1
cs   = 15      # D8

# LCD (I2C)
# D2=SDA (4), D3=SCL (0)
sda_lcd = Pin(4)
scl_lcd = Pin(0)

# SERVO (PWM)
# D4 (2)
servo_pin = Pin(2)

# --- CONFIGURATION ---
AUTHORIZED_KEYS = {
    "0xaff7b51f": "Alice",
    "0x99213c59": "Bob"
}

# 1. Initialize LCD
try:
    i2c = SoftI2C(sda=sda_lcd, scl=scl_lcd, freq=100000)
    lcd = LcdI2C(i2c, address=0x27, cols=16, rows=2)
    lcd.write_line(0, "Smart Door")
    lcd.write_line(1, "Starting...")
    print("LCD Initialized OK")
except:
    print("LCD not found. Check wiring on D2/D3.")
    lcd = None

# 2. Initialize Servo
servo = PWM(servo_pin, freq=50)
SERVO_LOCKED = 38
SERVO_OPEN   = 85
current_duty = SERVO_LOCKED
servo.deinit()

def move_servo(target_duty, delay=0.03):
    global current_duty
    s = PWM(servo_pin, freq=50)
    step = 1 if target_duty > current_duty else -1
    while current_duty != target_duty:
        current_duty += step
        s.duty(current_duty)
        time.sleep(delay)
    time.sleep(0.5)
    s.deinit()

# 3. Initialize RFID
spi = SoftSPI(baudrate=100000, polarity=0, phase=0, sck=sck, mosi=mosi, miso=miso)
spi.init()
rdr = MFRC522(spi=spi, gpioRst=rst, gpioCs=cs)

print("System Ready!")
if lcd:
    lcd.write_line(0, "Smart Door")
    lcd.write_line(1, "Scan your key...")

while True:
    (stat, tag_type) = rdr.request(rdr.REQIDL)
    
    if stat == rdr.OK:
        (stat, raw_uid) = rdr.anticoll()
        
        if stat == rdr.OK:
            card_id = "0x%02x%02x%02x%02x" % (raw_uid[0], raw_uid[1], raw_uid[2], raw_uid[3])
            print("Detected UID:", card_id)

            if card_id in AUTHORIZED_KEYS:
                name = AUTHORIZED_KEYS[card_id]
                print(f"ACCESS GRANTED: {name}")
                if lcd:
                    lcd.write_line(0, "ACCESS GRANTED")
                    lcd.write_line(1, f"Hi, {name}!")
                
                move_servo(SERVO_OPEN)
                time.sleep(5)
                
                print("Locking...")
                if lcd:
                    lcd.write_line(0, "Locking...")
                    lcd.write_line(1, "")
                move_servo(SERVO_LOCKED)
                
            else:
                print("ACCESS DENIED.")
                if lcd:
                    lcd.write_line(0, "ACCESS DENIED")
                    lcd.write_line(1, card_id)
                time.sleep(2)
            
            if lcd:
                lcd.write_line(0, "Smart Door")
                lcd.write_line(1, "Scan your key...")
            print("\nReady...")
            
    time.sleep(0.1)