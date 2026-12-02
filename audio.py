"""Short original synthesized effects. The game also runs without a mixer."""
from array import array
from math import pi, sin
from random import Random

import pygame as pg


class Audio:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        mixer = pg.mixer.get_init()
        if mixer is None:
            return
        rate, sample_format, channels = mixer
        if sample_format != -16:
            return
        rng = Random(60)
        specs = {"swing": (207, 71, .13, .74), "hit": (136, 58, .14, .53),
                 "hurt": (91, 43, .23, .41), "coin": (610, 1210, .15, .04),
                 "chest": (185, 365, .19, .19), "potion": (319, 673, .24, .03),
                 "portal": (107, 318, .44, .06), "menu": (305, 467, .07, .02)}
        for name, (low, high, duration, noise) in specs.items():
            samples = array("h")
            phase = 0
            count = int(rate * duration)
            for index in range(count):
                progress = index / count
                phase += 2 * pi * (low + (high - low) * progress) / rate
                envelope = min(1, index / 100) * (1 - progress) ** 2
                wave = sin(phase) * (1 - noise) + rng.uniform(-noise, noise)
                sample = int(4100 * wave * envelope)
                samples.extend([sample] * channels)
            self.sounds[name] = pg.mixer.Sound(buffer=samples)

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def set_volume(self, percent):
        for sound in self.sounds.values():
            sound.set_volume(percent / 100)
