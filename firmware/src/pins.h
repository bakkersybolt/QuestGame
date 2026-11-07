#pragma once

// Pins of the test set on the FireBeetle 2 ESP32-S3-U. Source of truth:
// .docs/hardware/design-docs/aansluitschema.md (§1 pin table, §2 I2C). Change them only together with that document.
// GPIO 4-8, 39-42, 45, 46 and 48 belong to the camera; 21 is the on-board led (LED_PIN), 38 is spare.

namespace pins {

// I2C bus A (I2C0, Wire): camera SCCB, IMU + compass, SHT41, GPS
constexpr int I2C_A_SDA = 1;
constexpr int I2C_A_SCL = 2;
// I2C bus B (I2C1, Wire1): MAX17048 only (0x36 collides with the AXP313A on bus A on older boards)
constexpr int I2C_B_SDA = 43;
constexpr int I2C_B_SCL = 44;
constexpr uint32_t I2C_HZ = 100000;  // long Qwiic chain + camera; 400 kHz once the scan is stable

// I2C addresses (7 bit)
constexpr uint8_t ADDR_COMPASS = 0x1C;  // LIS3MDL
constexpr uint8_t ADDR_GPS = 0x20;      // L76K Gravity (not 0x10)
constexpr uint8_t ADDR_CAMERA = 0x30;   // OV2640 SCCB
constexpr uint8_t ADDR_AXP313A = 0x36;  // camera power, bus A, only on board version V1.1 or older
constexpr uint8_t ADDR_CLIMATE = 0x44;  // SHT41
constexpr uint8_t ADDR_IMU = 0x6A;      // LSM6DS3TR-C
constexpr uint8_t ADDR_BATTERY = 0x36;  // MAX17048, bus B

// microSD (SPI2 / FSPI)
constexpr int SD_SCK = 17;
constexpr int SD_MOSI = 15;
constexpr int SD_MISO = 16;
constexpr int SD_CS = 9;

// Amplifier MAX98357 (I2S1, standard I2S)
constexpr int I2S_BCLK = 12;
constexpr int I2S_LRC = 13;
constexpr int I2S_DOUT = 14;

// Microphone SPM1423 (I2S0, PDM RX only works on I2S0). GPIO 47 is also the on-board button: do not press it.
constexpr int PDM_CLK = 47;
constexpr int PDM_DATA = 11;

constexpr int LED_RING = 18;  // SK6812, 8 leds, through RMT
constexpr int LED_RING_COUNT = 8;

// Compass needle on the ring (lib/compass, compass_ring::Layout). RING_CLOCKWISE: whether the led numbers run
// clockwise seen from the head (from above, the communicator upright); checked at the hardware stop of sprint 5b.
// RING_LED0_DEG is only the fallback without an alignment: where led 0 points, in degrees clockwise from +x of a
// flat compass board (z up). Once the admin has run align_ring ("Ring uitlijnen" on #9), the stored alignment
// (NVS key ring_align) replaces it and the mounting of the board no longer matters.
constexpr float RING_LED0_DEG = 0.0f;
constexpr bool RING_CLOCKWISE = true;

// Axes of the compass (LIS3MDL) in those of the accelerometer (LSM6DS3TR-C) on the Adafruit board ADA-5543, per
// output axis x, y, z: the source axis of the LIS3MDL (1 = x, 2 = y, 3 = z), negative = flipped. {1, 2, 3} = the same
// axes, as assumed in sprint 5b (the board file of Adafruit, github.com/adafruit/Adafruit-LSM6DS3TR-C-LIS3MDL-PCB rev
// A, has one X/Y/Z legend for both chips; Adafruit_AHRS uses them without remapping). The hardware stop showed a
// heading that swings 30-80 degrees when tilting 20 degrees, so measure it: tools/compass_axes.py (turn and tilt the
// communicator for a minute) prints the line to put here. It must be a rotation (checked at compile time). Applied
// after the calibration, so a stored calibration stays valid; align the ring again after changing it.
constexpr int8_t MAG_AXES[3] = {1, 2, 3};

constexpr int KEYPAD_ADC = 10;  // ADC1_CH9 (ADC1 works next to wifi), resistor ladder with 10 kOhm pull-up
constexpr int BUTTON = 3;       // thumb button to GND, internal pull-up, active low

// Camera clock (fixed on the board); the OV2640 only answers on SCCB while XCLK runs
constexpr int CAMERA_XCLK = 45;

}  // namespace pins
