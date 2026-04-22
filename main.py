from mfrc522 import MFRC522
from machine import Pin, SoftSPI, PWM
import time

# --- PIN SETUP ---
sck  = Pin(14) # D5
mosi = Pin(13) # D7
miso = Pin(12) # D6
rst  = 5       # D1
cs   = 15      # D8

# Authorized UIDs
AUTHORIZED_KEYS = ["0xaff7b51f", "0x99213c59"]

# Initialize Servo on D4 (GPIO2)
# Standard servo duty: 40 (0 deg) to 115 (180 deg) at 50Hz
servo = PWM(Pin(2), freq=50)
SERVO_LOCKED = 38
SERVO_OPEN   = 80
servo.duty(SERVO_LOCKED)

# Initialize SoftSPI
spi = SoftSPI(baudrate=100000, polarity=0, phase=0, sck=sck, mosi=mosi, miso=miso)
spi.init()

# Initialize Reader
rdr = MFRC522(spi=spi, gpioRst=rst, gpioCs=cs)

print("Smart Door Ready. Place card...")

while True:
    (stat, tag_type) = rdr.request(rdr.REQIDL)
    
    if stat == rdr.OK:
        (stat, raw_uid) = rdr.anticoll()
        
        if stat == rdr.OK:
            # Format the UID as a hex string
            card_id = "0x%02x%02x%02x%02x" % (raw_uid[0], raw_uid[1], raw_uid[2], raw_uid[3])
            print("Detected UID:", card_id)

            if card_id in AUTHORIZED_KEYS:
                print("ACCESS GRANTED. Opening door...")
                servo.duty(SERVO_OPEN)
                time.sleep(5)  # Keep door open for 5 seconds
                
                print("Locking door...")
                servo.duty(SERVO_LOCKED)
            else:
                print("ACCESS DENIED.")
            
            # Wait a bit to prevent multiple triggers
            time.sleep(2)
            print("\nReady...")
            
    time.sleep(0.1)