"""Original thriller score for the scam video (composed in code): low drone in D minor, pulsing synth bass at 100 BPM,
ticking hi-hat like a stock clock, sparse dark piano. Writes build/score.wav (SECONDS env)."""
import os, wave
import numpy as np
SR = 32000; BPM = 100; BEAT = 60 / BPM; SEC = float(os.environ.get('SECONDS_', 600))
n = int(SEC * SR); t = np.arange(n) / SR; out = np.zeros(n, np.float32); rng = np.random.default_rng(2)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
prog = [38, 38, 34, 36]                                         # D  D  Bb  C (bars of 4 beats)
bar = 4 * BEAT
for k in range(int(SEC / bar) + 1):
    root = prog[k % 4]; s0 = int(k * bar * SR); m = min(n - s0, int(bar * SR))
    if m <= 0: break
    tt = np.arange(m) / SR
    drone = sum(np.sin(2 * np.pi * hz(root + o) * tt + d) * a for o, a, d in ((0, .5, 0), (7, .25, 1), (12, .2, 2)))
    out[s0:s0 + m] += (drone * 0.12 * np.minimum(1, tt / 0.6) * np.minimum(1, (bar - tt) / 0.6)).astype(np.float32)
    for b in range(8):                                          # pulsing bass, eighth notes
        p0 = s0 + int(b * BEAT / 2 * SR); L = int(BEAT / 2 * SR * 0.9)
        if p0 + L > n: break
        u = np.arange(L) / SR; sq = np.sign(np.sin(2 * np.pi * hz(root - 12) * u))
        out[p0:p0 + L] += (sq * np.exp(-u * 9) * 0.06).astype(np.float32)
    for b in range(16):                                         # ticking hats, sixteenth notes
        p0 = s0 + int(b * BEAT / 4 * SR); L = int(0.03 * SR)
        if p0 + L > n: break
        out[p0:p0 + L] += (rng.normal(0, 1, L) * np.exp(-np.arange(L) / SR * 180) * (0.05 if b % 4 == 0 else 0.025)).astype(np.float32)
    if k % 2 == 1:                                              # sparse piano: minor third over the root
        for j, mm in enumerate((root + 26, root + 29)):
            p0 = s0 + int((2 + j * 0.5) * BEAT * SR); L = int(2.5 * SR)
            if p0 + L > n: break
            u = np.arange(L) / SR; f = hz(mm)
            out[p0:p0 + L] += ((np.sin(2 * np.pi * f * u) + 0.3 * np.sin(4 * np.pi * f * u)) * np.exp(-u * 1.8) * 0.07).astype(np.float32)
out = np.convolve(out, np.ones(3) / 3, 'same'); out /= max(1e-6, np.abs(out).max()) / 0.6
os.makedirs('build', exist_ok=True)
with wave.open('build/score.wav', 'wb') as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((out * 32767).astype(np.int16).tobytes())
print('score', SEC)
