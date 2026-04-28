from mfrc522 import MFRC522
from machine import Pin, SoftSPI, PWM, SoftI2C
from lcd_i2c import LcdI2C
import time
import network
from umqtt.simple import MQTTClient

# ─── CONFIGURATION ───────────────────────────────────────────
WIFI_SSID     = "hood hogan"
WIFI_PASSWORD = "1qa2ws3ed4rf"

# Adafruit IO Config
MQTT_BROKER   = "io.adafruit.com"
MQTT_USER     = "surajneet"
MQTT_KEY      = "aio_DziU72nNaAq0XyV41nQPpPkCaSSQ"
TOPIC_COMMAND = "surajneet/feeds/door-command"
TOPIC_STATUS  = "surajneet/feeds/door-status"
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
        
        # Wait for connection with timeout (10 seconds)
        timeout = 10
        while not wlan.isconnected() and timeout > 0:
            time.sleep(1)
            timeout -= 1
            print(".", end="")
            
    if wlan.isconnected():
        print('\nWiFi Connected:', wlan.ifconfig()[0])
    else:
        print('\nWiFi Connection Failed!')

# ─── MQTT CALLBACK ───────────────────────────────────────────
def on_message(topic, msg):
    command = msg.decode('utf-8').upper()
    print(f"MQTT Command: {command}")
    if command == "OPEN":
        open_door()
    elif command in ["CLOSE", "CLOSED", "LOCKED"]:
        close_door()


# ─── MQTT SETUP ──────────────────────────────────────────────
def connect_mqtt():
    client = MQTTClient(CLIENT_ID, MQTT_BROKER, user=MQTT_USER, password=MQTT_KEY, port=1883)
    client.set_callback(on_message)
    
    while True:
        try:
            print(f"Attempting Adafruit IO connection...")
            client.connect()
            client.subscribe(TOPIC_COMMAND)
            print("Connected to Adafruit IO!")
            # Report status on startup
            client.publish(TOPIC_STATUS, "LOCKED")
            return client
        except OSError as e:
            print(f"Connection failed ({e}). Retrying in 5s...")
            time.sleep(5)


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
    client.publish(TOPIC_STATUS, "OPEN")
    move_servo(SERVO_OPEN)

def close_door():
    print("Closing Door...")
    client.publish(TOPIC_STATUS, "LOCKED")
    move_servo(SERVO_LOCKED)


# ─── INITIALIZATION ──────────────────────────────────────────
connect_wifi()
client = connect_mqtt()

# RFID Setup (keep your existing SPI pins)
spi = SoftSPI(baudrate=100000, polarity=0, phase=0, sck=Pin(14), mosi=Pin(13), miso=Pin(12))
rdr = MFRC522(spi=spi, gpioRst=5, gpioCs=15)

# ─── MAIN LOOP ───────────────────────────────────────────────
print("System Ready!")
while True:
    try:
        # 1. Check for MQTT messages (Dashboard control)
        client.check_msg()
        
        # 2. Check for RFID tags (Physical control)
        (stat, tag_type) = rdr.request(rdr.REQIDL)
        if stat == rdr.OK:
            (stat, raw_uid) = rdr.anticoll()
            if stat == rdr.OK:
                open_door()
                time.sleep(5)
                close_door()
    except OSError as e:
        print("Connection lost, reconnecting...")
        client = connect_mqtt()
            
    time.sleep(0.1)

