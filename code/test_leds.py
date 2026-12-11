from machine import Pin
from neopixel import NeoPixel
import time

NUM_LEDS = 30            # change to your strip's LED count
np = NeoPixel(Pin(15), NUM_LEDS)

for color in [(40, 0, 0), (0, 40, 0), (0, 0, 40), (0, 0, 0)]:
    np.fill(color)       # every LED the same color (0-255 per channel)
    np.write()           # nothing changes until write()
    time.sleep(1)
