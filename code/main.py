# main.py - LED audio visualizer (MicroPython on Raspberry Pi Pico)
from machine import I2S, Pin
from neopixel import NeoPixel
import array, math, time, sys, select

# ---------------- settings to tune ----------------
NUM_LEDS       = 60     # LEDs on your strip
MAX_BRIGHTNESS = 0.30   # 0-1; up to 0.5 on the Korad at 2 A
NOISE_FLOOR    = 10000  # our quiet-room mic level (measured)
LOUD_LEVEL     = 40000  # our loud-talking mic level (measured)
ATTACK         = 0.35   # how fast it brightens (0-1)
DECAY          = 0.12   # how fast it fades (0-1)
HUE_SPEED      = 0.18   # how fast the color glides (0-1)
SHIFT          = 8      # our mic is the ICS-43434 (14 for SPH0645)
# --------------------------------------------------

RATE, SAMPLES = 16000, 256
np = NeoPixel(Pin(15), NUM_LEDS)
mic = I2S(0, sck=Pin(16), ws=Pin(17), sd=Pin(18), mode=I2S.RX,
          bits=32, format=I2S.MONO, rate=RATE, ibuf=8192)
buf = array.array("i", [0] * SAMPLES)
usb = select.poll()
usb.register(sys.stdin, select.POLLIN)

def hsv_to_rgb(h, s, v):
    """Hue/saturation/value (0-1 each) -> (r, g, b) 0-255."""
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]
    return int(r * 255), int(g * 255), int(b * 255)

def listen():
    """Return (loudness 0-1, pitch in Hz) for 16 ms of sound."""
    mic.readinto(buf)
    total = 0
    for s in buf:
        total += s >> SHIFT
    mean = total // SAMPLES           # remove the mic's DC offset
    sq, crossings, prev = 0, 0, 0
    for s in buf:
        d = (s >> SHIFT) - mean
        sq += d * d
        if (d >= 0) != (prev >= 0):
            crossings += 1
        prev = d
    level = math.sqrt(sq / SAMPLES)
    loud = (level - NOISE_FLOOR) / (LOUD_LEVEL - NOISE_FLOOR)
    loud = min(max(loud, 0.0), 1.0)
    if loud < 0.08:                   # ignore background noise
        loud = 0.0
    pitch = crossings * RATE / (2 * SAMPLES)
    return loud, pitch

def pitch_to_hue(hz):
    """80 Hz -> 0.0 (red) ... 2000 Hz -> 0.75 (purple), on a log scale."""
    hz = min(max(hz, 80), 2000)
    return 0.75 * math.log(hz / 80) / math.log(2000 / 80)

def read_laptop():
    """If the website sent 'hue,bright' (0-255 each), return them as 0-1."""
    if usb.poll(0):
        line = sys.stdin.readline().strip()
        try:
            h, b = line.split(",")
            return int(h) / 255, int(b) / 255
        except ValueError:
            pass
    return None

hue = bright = 0.0
target_hue = target_bright = 0.0
last_laptop = time.ticks_add(time.ticks_ms(), -10000)
last_color = None

while True:
    msg = read_laptop()
    if msg:                                        # laptop mode
        target_hue, target_bright = msg
        last_laptop = time.ticks_ms()
    elif time.ticks_diff(time.ticks_ms(), last_laptop) > 2000:   # mic mode
        loud, pitch = listen()
        target_bright = loud
        if loud > 0.1:              # only change color when there's sound
            target_hue = pitch_to_hue(pitch)
    else:
        time.sleep_ms(5)            # laptop mode, waiting for the next message

    # glide toward the targets (this is the smoothing)
    speed = ATTACK if target_bright > bright else DECAY
    bright += (target_bright - bright) * speed
    hue += (target_hue - hue) * HUE_SPEED

    glow = bright if bright > 0.02 else 0   # fully dark when there's no sound
    color = hsv_to_rgb(hue, 1.0, glow * MAX_BRIGHTNESS)
    if color != last_color:         # only talk to the strip when the color changes
        np.fill(color)
        np.write()
        last_color = color
    else:
        time.sleep_ms(2)            # nothing to send: give USB/Thonny time to work
