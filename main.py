from mfrc522 import MFRC522
from machine import Pin, SoftSPI, PWM, SoftI2C
from lcd_i2c import LcdI2C
import time
import network
from umqtt.simple import MQTTClient

# ─── CONFIGURATION ───────────────────────────────────────────
WIFI_SSID     = "hood hogan"
WIFI_PASSWORD = "1qa2ws3ed4rf"
MQTT_BROKER   = "10.158.74.140"  # ← CHANGE THIS TO YOUR PC'S IP
MQTT_TOPIC    = "home/door"
CLIENT_ID     = "esp8266_door"

# Pins
servo_pin = Pin(2)  # D4
SERVO_LOCKED = 38
SERVO_OPEN   = 85

# ─── WIFI SETUP ──────────────────────────────────────────────
def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print('Connecting to WiFi...')
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        while not wlan.isconnected():
            pass
    print('WiFi Connected:', wlan.ifconfig()[0])

# ─── MQTT CALLBACK ───────────────────────────────────────────
def on_message(topic, msg):
    command = msg.decode('utf-8')
    print(f"MQTT Command: {command}")
    if command == "open":
        open_door()
    elif command == "closed":
        close_door()

# ─── DOOR ACTIONS ────────────────────────────────────────────
current_duty = SERVO_LOCKED
def move_servo(target_duty):
    global current_duty
    s = PWM(servo_pin, freq=50)
    step = 1 if target_duty > current_duty else -1
    while current_duty != target_duty:
        current_duty += step
        s.duty(current_duty)
        time.sleep(0.03)
    time.sleep(0.5)
    s.deinit()

def open_door():
    print("Opening Door...")
    move_servo(SERVO_OPEN)

def close_door():
    print("Closing Door...")
    move_servo(SERVO_LOCKED)

# ─── INITIALIZATION ──────────────────────────────────────────
connect_wifi()
client = MQTTClient(CLIENT_ID, MQTT_BROKER)
client.set_callback(on_message)
client.connect()
client.subscribe(MQTT_TOPIC)
print("MQTT Subscribed to:", MQTT_TOPIC)

# RFID Setup (keep your existing SPI pins)
spi = SoftSPI(baudrate=100000, polarity=0, phase=0, sck=Pin(14), mosi=Pin(13), miso=Pin(12))
rdr = MFRC522(spi=spi, gpioRst=5, gpioCs=15)

# ─── MAIN LOOP ───────────────────────────────────────────────
print("System Ready!")
while True:
    # 1. Check for MQTT messages (Dashboard control)
    client.check_msg()
    
    # 2. Check for RFID tags (Physical control)
    (stat, tag_type) = rdr.request(rdr.REQIDL)
    if stat == rdr.OK:
        (stat, raw_uid) = rdr.anticoll()
        if stat == rdr.OK:
            # Add your RFID authorization logic here
            open_door()
            time.sleep(5)
            close_door()
            
    time.sleep(0.1)
