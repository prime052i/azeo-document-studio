"""Measure recognition edit distance against authored reference strings."""
from time import perf_counter
from typing import Sequence

from azeo_document_studio.ocr_pdf import searchable_copy
from ocr_samples import LABELS, scan


CASES = {
    "eng": [LABELS["eng"], "Rotor speed 1450 rpm", "Voltage drop: 0.83 V"],
    "fra": [LABELS["fra"], "Débit mesuré: 24 litres", "Entrée principale à Lyon"],
    "deu": [LABELS["deu"], "Ölmenge: 25 Liter", "Straße am Südtor"],
}


def distance(actual: Sequence, expected: Sequence) -> int:
    row = list(range(len(expected)+1))
    for i, value in enumerate(actual, 1):
        updated = [i]
        for j, target in enumerate(expected, 1):
            updated.append(min(updated[-1]+1, row[j]+1, row[j-1]+(target != value)))
        row = updated
    return row[-1]


if __name__ == "__main__":
    print("profile,language,pages,char_errors,characters,word_errors,words,seconds")
    for degraded in (False, True):
        for language, labels in CASES.items():
            start = perf_counter()
            character_errors = word_errors = 0
            for expected in labels:
                result = searchable_copy(scan(expected, degraded=degraded), language)
                actual = " ".join(word.text for word in result.words[0])
                character_errors += distance(actual, expected)
                word_errors += distance(actual.split(), expected.split())
            print("degraded" if degraded else "clean", language, len(labels), character_errors,
                  sum(map(len,labels)), word_errors, sum(len(s.split()) for s in labels),
                  round(perf_counter()-start, 2), sep=",")
