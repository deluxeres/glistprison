"""Prepare soft concrete footsteps from Kenney's CC0 Impact Sounds recordings.
Uses only the standard library, including inside Unreal Python.
"""
import math
import struct
import wave
from pathlib import Path

def prepare(source, running):
    with wave.open(str(source), 'rb') as sound:
        rate, channels = sound.getframerate(), sound.getnchannels()
        assert sound.getsampwidth() == 2
        data = struct.unpack('<'+'h'*sound.getnframes()*channels, sound.readframes(sound.getnframes()))
    mono = [sum(data[i:i+channels])/(32768*channels) for i in range(0, len(data), channels)]
    # Remove bass knocks and soften the front edge, with no synthetic pitched layer.
    highpass = math.exp(-2*math.pi*(165 if running else 210)/rate)
    lowpass = 1-math.exp(-2*math.pi*(3100 if running else 2400)/rate)
    previous = high = low = smooth = 0.
    filtered = []
    for sample in mono:
        high = highpass*(high+sample-previous)
        previous = sample
        low += lowpass*(high-low)
        smooth += lowpass*(low-smooth)
        filtered.append(smooth)
    stretch = .97 if running else 1.10
    count = round(len(filtered)*stretch)
    samples = []
    for i in range(count):
        index = min(i/stretch, len(filtered)-1)
        left = int(index)
        frac = index-left
        sample = filtered[left]*(1-frac)+filtered[min(left+1, len(filtered)-1)]*frac
        t, remaining = i/rate, (count-1-i)/rate
        attack = math.sin(min(1., t/(.004 if running else .007))*math.pi/2)**2
        release = math.sin(min(1., remaining/.026)*math.pi/2)**2
        samples.append(sample*attack*release)
    peak = max(map(abs, samples))
    assert peak > 0
    amplitude = .13 if running else .11
    return rate, [round(32767*amplitude*sample/peak) for sample in samples]

def generate():
    dest = Path(__file__).resolve().parents[1] / 'SourceAssets/Audio/Footsteps'
    result = []
    for running in (False, True):
        for variant in range(4):
            take = (variant+1)%5 if running else variant
            source = dest/'KenneyOriginals'/f'footstep_concrete_{take:03d}.wav'
            rate, pcm = prepare(source, running)
            name = ('Run' if running else 'Walk')+f'_{variant+1:02d}'
            path = dest/(name+'.wav')
            with wave.open(str(path), 'wb') as sound:
                sound.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
                sound.writeframes(struct.pack('<'+'h'*len(pcm), *pcm))
            result.append((name, path))
    return result

if __name__ == '__main__':
    for name, path in generate():
        print(path)
