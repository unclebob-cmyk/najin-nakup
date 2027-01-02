"""Nadomestni prevod samo za preizkuse: dolg je približno toliko kot slovenski in ima slovenske veznike ter šumnike."""
import re

from prevajalnik.samotest import NadomestniMotor
from prevajalnik.segment import OZNAKA

VEZNIKI = {"the": "ta", "of": "od", "and": "ter", "is": "je", "are": "so", "was": "bil", "were": "bili", "with": "pri", "for": "za", "that": "da",
           "this": "ta", "these": "ti", "those": "tisti", "which": "ki", "by": "po", "from": "iz", "have": "imajo", "has": "ima", "been": "bil", "not": "ne",
           "be": "biti", "as": "kot", "it": "ga", "an": "en", "or": "ali", "can": "lahko", "may": "lahko", "at": "pri", "their": "njihov",
           "sample": "vzorec", "anxiety": "anksioznost"}      # izraza, ki ju poznata nadomestni motor in vgrajeni seznam


def psevdo(besedilo: str) -> str:
    def beseda(m):
        if zamenjava := VEZNIKI.get(m[0].lower()):
            return zamenjava.capitalize() if m[0][0].isupper() else zamenjava
        b = m[0].translate(str.maketrans("cszCSZ", "čšžČŠŽ"))
        return b + "a" if len(b) > 6 and b.islower() else b
    deli, konec = [], 0
    for m in OZNAKA.finditer(besedilo):
        deli += [re.sub(r"[^\W\d_]+", beseda, besedilo[konec:m.start()]), m[0]]
        konec = m.end()
    return "".join(deli) + re.sub(r"[^\W\d_]+", beseda, besedilo[konec:])


class Motor(NadomestniMotor):
    def __init__(self, prevedi=psevdo):
        super().__init__(prevedi)
