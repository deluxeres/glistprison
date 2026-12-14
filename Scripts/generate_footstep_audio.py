"""Original soft rubber-soled footsteps on concrete; deterministic foley layers."""
import math
import random
import struct
import wave
from pathlib import Path

def generate():
    dest = Path(__file__).resolve().parents[1] / 'SourceAssets/Audio/Footsteps'
    dest.mkdir(parents=True, exist_ok=True)
    result = []
    rate = 48000
    for running in (False, True):
        for variant in range(4):
            rng = random.Random(731 + variant * 47 + int(running) * 317)
            duration = .20 if running else .17
            low = mid = slow = 0.
            samples = []
            body_hz = (91 if running else 105) + rng.uniform(-8, 8)
            for i in range(round(duration * rate)):
                t = i / rate
                noise = rng.uniform(-1, 1)
                # Rounded low impact, muted sole texture, tiny delayed toe contact.
                low += .027 * (noise-low)
                mid += .18 * (noise-mid)
                slow += .004 * (noise-slow)
                texture = (mid-low)*.33 + (low-slow)*1.8
                heel = math.sin(2*math.pi*body_hz*t) * math.exp(-t/.022)
                toe_age = max(0., t-.035)
                toe = (low-slow) * math.sin(min(1., toe_age/.008)*math.pi/2)**2 * math.exp(-toe_age/.028)
                attack = math.sin(min(1., t/.006)*math.pi/2)**2
                tail = math.sin(min(1., (duration-t)/.035)*math.pi/2)**2
                sample = attack*tail*(.45*heel + texture*math.exp(-t/.037) + .28*toe)
                samples.append(sample)
            # Consistent low headroom across variants; runtime volume remains quiet.
            peak = max(map(abs, samples))
            amplitude = .16 if running else .13
            pcm = [round(32767 * amplitude * s/peak) for s in samples]
            name = ('Run' if running else 'Walk') + f'_{variant+1:02d}'
            path = dest / (name + '.wav')
            with wave.open(str(path), 'wb') as sound:
                sound.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
                sound.writeframes(struct.pack('<'+'h'*len(pcm), *pcm))
            result.append((name, path))
    return result

if __name__ == '__main__':
    for name, path in generate():
        print(path)
