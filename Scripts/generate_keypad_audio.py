"""Original quiet keypad tone: rounded attack, two sine partials, short decay."""
import math
import struct
import wave
from pathlib import Path

def generate():
    path = Path(__file__).resolve().parents[1] / 'SourceAssets/Audio/KeypadSoftTap.wav'
    path.parent.mkdir(parents=True, exist_ok=True)
    rate, duration = 48000, .095
    samples = []
    for i in range(round(rate * duration)):
        t = i / rate
        attack = math.sin(min(1., t / .006) * math.pi / 2) ** 2
        release = math.sin(min(1., (duration-t) / .025) * math.pi / 2) ** 2
        envelope = attack * release * math.exp(-t / .029)
        tone = math.sin(2*math.pi*1046.5*t) + .16*math.sin(2*math.pi*1569.75*t)
        samples.append(round(32767 * .14 * envelope * tone))
    with wave.open(str(path), 'wb') as sound:
        sound.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        sound.writeframes(struct.pack('<' + 'h'*len(samples), *samples))
    return path

def generate_success():
    """Two mellow rising notes, with rounded attacks and a gentle bell decay."""
    path = Path(__file__).resolve().parents[1] / 'SourceAssets/Audio/KeypadSuccess.wav'
    path.parent.mkdir(parents=True, exist_ok=True)
    rate, duration = 48000, .44
    samples = []
    for i in range(round(rate * duration)):
        t = i / rate
        sample = 0.
        for onset, frequency, gain in ((0., 783.99, .085), (.11, 987.77, .10)):
            age = t - onset
            if age < 0:
                continue
            attack = math.sin(min(1., age/.012) * math.pi/2) ** 2
            release = math.sin(min(1., (duration-t)/.055) * math.pi/2) ** 2
            envelope = attack * release * math.exp(-age/.085)
            tone = math.sin(2*math.pi*frequency*age) + .08*math.sin(2*math.pi*frequency*2*age)
            sample += gain * envelope * tone
        samples.append(round(32767 * sample))
    with wave.open(str(path), 'wb') as sound:
        sound.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        sound.writeframes(struct.pack('<' + 'h'*len(samples), *samples))
    return path

if __name__ == '__main__':
    print(generate())
    print(generate_success())
