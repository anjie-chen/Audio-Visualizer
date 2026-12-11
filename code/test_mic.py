from machine import I2S, Pin
import array, math, time

SHIFT = 8           # our mic is the ICS-43434 (use 14 for an SPH0645)
SAMPLES = 256

mic = I2S(0, sck=Pin(16), ws=Pin(17), sd=Pin(18),
          mode=I2S.RX, bits=32, format=I2S.MONO,
          rate=16000, ibuf=8192)
buf = array.array("i", [0] * SAMPLES)   # 32-bit samples

while True:
    mic.readinto(buf)                     # grab 256 samples (16 ms of sound)
    mean = sum(s >> SHIFT for s in buf) // SAMPLES   # the mic has a DC offset; remove it
    sq = sum(((s >> SHIFT) - mean) ** 2 for s in buf)
    level = math.sqrt(sq / SAMPLES)       # RMS = "how loud"
    print(int(level))
    time.sleep(0.05)
