"""
lcd_i2c.py — MicroPython driver for HD44780 LCD via PCF8574 I2C backpack
Compatible with ESP8266 / ESP32 running MicroPython.

Default I2C address: 0x27  (some boards use 0x3F)
Default pinout (PCF8574 bit → LCD pin):
  P0 → RS, P1 → RW, P2 → EN, P3 → Backlight
  P4 → D4, P5 → D5, P6 → D6, P7 → D7
"""

import time

# PCF8574 bit masks
_RS   = 0x01   # Register Select  (0=command, 1=data)
_RW   = 0x02   # Read/Write       (always 0 = write)
_EN   = 0x04   # Enable pulse
_BL   = 0x08   # Back-light

# HD44780 commands
_LCD_CLEARDISPLAY   = 0x01
_LCD_RETURNHOME     = 0x02
_LCD_ENTRYMODESET   = 0x04
_LCD_DISPLAYCONTROL = 0x08
_LCD_CURSORSHIFT    = 0x10
_LCD_FUNCTIONSET    = 0x20
_LCD_SETCGRAMADDR   = 0x40
_LCD_SETDDRAMADDR   = 0x80

# Flags for display entry mode
_LCD_ENTRYLEFT           = 0x02
_LCD_ENTRYSHIFTDECREMENT = 0x00

# Flags for display on/off control
_LCD_DISPLAYON  = 0x04
_LCD_CURSORON   = 0x02
_LCD_BLINKON    = 0x01
_LCD_DISPLAYOFF = 0x00
_LCD_CURSOROFF  = 0x00
_LCD_BLINKOFF   = 0x00

# Row offsets for 16x2 and 20x4 LCDs
_ROW_OFFSETS = (0x00, 0x40, 0x14, 0x54)


class LcdI2C:
    def __init__(self, i2c, address=0x27, cols=16, rows=2):
        self._i2c     = i2c
        self._addr    = address
        self._cols    = cols
        self._rows    = rows
        self._backlight = _BL          # backlight ON by default
        self._display_function = 0x00  # 4-bit, 1-line, 5x8 dots
        self._display_control  = _LCD_DISPLAYON | _LCD_CURSOROFF | _LCD_BLINKOFF
        self._display_mode     = _LCD_ENTRYLEFT | _LCD_ENTRYSHIFTDECREMENT
        self._init()

    # ------------------------------------------------------------------ init
    def _init(self):
        time.sleep_ms(50)   # Wait for LCD power-on

        # Send 0x03 three times (8-bit init sequence — see HD44780 datasheet)
        self._write4bits(0x03)
        time.sleep_ms(5)
        self._write4bits(0x03)
        time.sleep_us(150)
        self._write4bits(0x03)
        time.sleep_us(150)

        # Switch to 4-bit interface
        self._write4bits(0x02)

        # Function set: 4-bit, rows, 5x8 font
        rows_flag = 0x08 if self._rows > 1 else 0x00
        self._command(_LCD_FUNCTIONSET | rows_flag)
        time.sleep_us(50)

        # Display control
        self._command(_LCD_DISPLAYCONTROL | self._display_control)
        time.sleep_us(50)

        self.clear()

        # Entry mode
        self._command(_LCD_ENTRYMODESET | self._display_mode)
        time.sleep_us(50)

        self._command(_LCD_RETURNHOME)
        time.sleep_ms(2)

    # --------------------------------------------------------------- public API
    def clear(self):
        self._command(_LCD_CLEARDISPLAY)
        time.sleep_ms(2)

    def home(self):
        self._command(_LCD_RETURNHOME)
        time.sleep_ms(2)

    def set_cursor(self, col, row):
        row = max(0, min(row, self._rows - 1))
        self._command(_LCD_SETDDRAMADDR | (col + _ROW_OFFSETS[row]))

    def print(self, text):
        for ch in text:
            self._write(ord(ch), _RS)

    def backlight(self, on=True):
        self._backlight = _BL if on else 0x00
        self._write_i2c(self._backlight)

    def show_cursor(self, on=True):
        if on:
            self._display_control |= _LCD_CURSORON
        else:
            self._display_control &= ~_LCD_CURSORON
        self._command(_LCD_DISPLAYCONTROL | self._display_control)

    def blink(self, on=True):
        if on:
            self._display_control |= _LCD_BLINKON
        else:
            self._display_control &= ~_LCD_BLINKON
        self._command(_LCD_DISPLAYCONTROL | self._display_control)

    def display(self, on=True):
        if on:
            self._display_control |= _LCD_DISPLAYON
        else:
            self._display_control &= ~_LCD_DISPLAYON
        self._command(_LCD_DISPLAYCONTROL | self._display_control)

    # ------------------------------------------------------------ convenience
    def write_line(self, row, text):
        """Write a padded line to the given row (0-indexed). Truncates/pads to cols."""
        self.set_cursor(0, row)
        self.print(text[:self._cols].ljust(self._cols))

    # ----------------------------------------------------------------- low-level
    def _command(self, value):
        self._write(value, 0)

    def _write(self, value, mode):
        high = mode | (value & 0xF0)        | self._backlight
        low  = mode | ((value << 4) & 0xF0) | self._backlight
        self._write4bits_raw(high)
        self._write4bits_raw(low)

    def _write4bits(self, value):
        data = (value << 4) | self._backlight
        self._write4bits_raw(data)

    def _write4bits_raw(self, data):
        self._write_i2c(data | _EN)
        time.sleep_us(1)
        self._write_i2c(data & ~_EN)
        time.sleep_us(50)

    def _write_i2c(self, data):
        self._i2c.writeto(self._addr, bytes([data]))
