"""Sprach-Codec fuer DMR (AMBE+2, 2450 bit/s): 8-kHz-PCM <-> 7-Byte-Rahmen.

Austauschbar: Wer statt der Software-Loesung einen DVSI-Stick (ThumbDV)
verwenden will, schreibt eine Klasse mit denselben drei Methoden.
"""
import numpy as np
from blip25_vocoder import LiveEncoder, Rate, Vocoder

RATE = 8000
RAHMEN = 160                 # 20 ms


class SoftwareVocoder:
    name = 'blip25-vocoder (Software)'

    def kodiere(self, pcm):
        """int16-Array (8 kHz) -> Liste von 7-Byte-Rahmen."""
        enc = LiveEncoder(Rate.HALF_RATE_2450X2450)
        return list(enc.push(np.ascontiguousarray(pcm, dtype=np.int16))) + list(enc.flush())

    def neuer_dekoder(self):
        return Dekoder()


class Dekoder:
    """Ein Dekoder je empfangenem Durchgang (der Codec merkt sich Vorgaengerrahmen)."""

    def __init__(self):
        self.v = Vocoder(Rate.HALF_RATE_2450X2450)

    def dekodiere(self, rahmen7):
        return self.v.decode_bits(bytes(rahmen7))

    def luecke(self):
        """Verlorener Rahmen: letzten halten und ausblenden."""
        return self.v.decode_bits(self.v.erasure_frame)


def dekodiere_alle(vocoder, rahmen):
    d = vocoder.neuer_dekoder()
    teile = [d.dekodiere(r) for r in rahmen]
    return np.concatenate(teile) if teile else np.zeros(0, dtype=np.int16)
