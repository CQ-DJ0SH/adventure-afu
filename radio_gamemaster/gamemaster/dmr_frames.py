"""DMR-Sprachrahmen bauen und zerlegen (ETSI TS 102 361-1, Farbcode 1).

Ein Durchgang besteht aus Kopf (Voice LC Header), Sprachbursts A..F im
60-ms-Raster mit je drei AMBE-Rahmen (20 ms) und einem Abschluss (Terminator).
Die 49-Bit-AMBE-Rahmen kommen als 7 Bytes vom Vocoder.
"""
from bitarray import bitarray
from dmr_utils3 import ambe_utils, bptc, const, crc, hamming

STILLE_72 = bytes.fromhex('B9E881526173002A6B')        # AMBE-Stille, wie MMDVMHost sie sendet

_EMB = [None, const.EMB['BURST_B'], const.EMB['BURST_C'], const.EMB['BURST_D'],
        const.EMB['BURST_E'], const.EMB['BURST_F']]
_NULL_LC = bitarray('0' * 32)


def _bits(daten):
    b = bitarray(endian='big')
    b.frombytes(bytes(daten))
    return b


def lc_gruppenruf(quelle, ziel):
    """9 Byte Full LC fuer einen Gruppenruf: Optionen, Ziel (TG), Quelle (DMR-ID)."""
    return const.LC_OPT_G + ziel.to_bytes(3, 'big') + quelle.to_bytes(3, 'big')


def ambe49_zu_72(rahmen7):
    """7 Byte (49 Bit) vom Vocoder -> 9 Byte mit DMR-Fehlerschutz und Verwuerfelung."""
    return bytes(ambe_utils.convert49BitTo72BitAMBE(_bits(rahmen7)[:49]))


def ambe72_zu_49(bits72):
    return ambe_utils.convert72BitTo49BitAMBE(bits72).tobytes()


def _kopf_oder_ende(lc, ende):
    info = bptc.encode_terminator_lc(lc) if ende else bptc.encode_header_lc(lc)
    typ = const.SLOT_TYPE['VOICE_LC_TERM' if ende else 'VOICE_LC_HEAD']
    burst = info[0:98] + typ[0:10] + const.BS_DATA_SYNC + typ[10:20] + info[98:196]
    return burst.tobytes()


def kopf(lc):
    return _kopf_oder_ende(lc, False)


def abschluss(lc):
    return _kopf_oder_ende(lc, True)


def eingebettetes_lc(lc):
    """Verteilt das LC auf die vier 32-Bit-Stuecke der Bursts B..E."""
    b = _bits(lc)
    pruef = crc.csum5(lc)
    for stelle, bit in zip((32, 43, 54, 65, 76), pruef):
        b.insert(stelle, bit)
    for zeile in range(0, 112, 16):                      # 7 Zeilen Hamming(16,11,4)
        for i, bit in zip(range(zeile + 11, zeile + 16), hamming.enc_16114(b[zeile:zeile + 11])):
            b.insert(i, bit)
    for spalte in range(16):                             # 8. Zeile: Spaltenparitaet
        p = 0
        for zeile in range(7):
            p ^= b[zeile * 16 + spalte]
        b.append(p)
    stuecke = []
    for teil in range(4):                                # spaltenweise auslesen
        s = bitarray(endian='big')
        for spalte in range(teil * 4, teil * 4 + 4):
            s.extend(b[zeile * 16 + spalte] for zeile in range(8))
        stuecke.append(s)
    return stuecke


def sprachburst(nummer, ambe3, emb_lc):
    """Burst 0..5 (A..F) aus drei 9-Byte-AMBE-Rahmen."""
    a = _bits(b''.join(ambe3))
    if nummer == 0:
        mitte = const.BS_VOICE_SYNC
    else:
        emb = _EMB[nummer]
        mitte = emb[0:8] + (emb_lc[nummer - 1] if nummer < 5 else _NULL_LC) + emb[8:16]
    return (a[0:108] + mitte + a[108:216]).tobytes()


def ambe_aus_burst(daten33):
    """Die drei AMBE-Rahmen eines Sprachbursts als 7-Byte-Rahmen."""
    b = _bits(daten33)
    return [ambe72_zu_49(b[0:72]), ambe72_zu_49(b[72:108] + b[156:192]), ambe72_zu_49(b[192:264])]


class Durchgang:
    """Erzeugt die 33-Byte-Bursts eines Durchgangs samt Rahmentyp fuers Netz."""

    def __init__(self, quelle, ziel):
        self.lc = lc_gruppenruf(quelle, ziel)
        self.emb = eingebettetes_lc(self.lc)

    def bursts(self, rahmen7):
        """Liefert (typ, nummer, daten33); typ: 'kopf', 'sprache', 'ende'."""
        yield 'kopf', 1, kopf(self.lc)
        puffer = []
        nummer = 0
        for r in rahmen7:
            puffer.append(ambe49_zu_72(r))
            if len(puffer) == 3:
                yield 'sprache', nummer, sprachburst(nummer, puffer, self.emb)
                puffer = []
                nummer = (nummer + 1) % 6
        if puffer:
            puffer += [STILLE_72] * (3 - len(puffer))
            yield 'sprache', nummer, sprachburst(nummer, puffer, self.emb)
        yield 'ende', 2, abschluss(self.lc)
