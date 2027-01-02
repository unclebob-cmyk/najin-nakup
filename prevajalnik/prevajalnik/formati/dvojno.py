"""PDF, v katerem sta izvirna in prevedena stran druga ob drugi."""
from __future__ import annotations

from pathlib import Path

import pymupdf

from . import NapakaDatoteke

RAZMIK = 12


def dvojni_pdf(izvirnik: Path, prevod: Path, cilj: Path):
    with pymupdf.open(izvirnik) as levo, pymupdf.open(prevod) as desno, pymupdf.open() as skupaj:
        for dok in (levo, desno):
            dok.bake()                          # podčrtave, opombe in izpolnjena polja postanejo del strani, sicer se ne prenesejo
        for n in range(max(len(levo), len(desno))):
            strani = [d[n] if n < len(d) else None for d in (levo, desno)]
            mere = [s.rect if s else next(t for t in strani if t).rect for s in strani]
            nova = skupaj.new_page(width=mere[0].width + RAZMIK + mere[1].width, height=max(m.height for m in mere))
            x = 0
            for dok, stran, mera in zip((levo, desno), strani, mere):
                if stran and stran.get_contents():
                    zasuk, kje = stran.rotation, pymupdf.Rect(x, 0, x + mera.width, mera.height)
                    stran.set_rotation(0)           # zasukane strani vstavimo zasukane, kakršne vidi bralec
                    nova.show_pdf_page(kje, dok, n, rotate=-zasuk)
                x += mera.width + RAZMIK
            nova.draw_line((mere[0].width + RAZMIK / 2, 0), (mere[0].width + RAZMIK / 2, nova.rect.height), color=(0.8, 0.8, 0.8), width=0.5)
        if kazalo := [v for v in desno.get_toc() if 0 < v[2] <= len(skupaj)]:
            try:
                skupaj.set_toc(kazalo)
            except ValueError:                      # pokvarjeno kazalo v izvirniku ni razlog, da dokumenta ne bi bilo
                pass
        skupaj.set_metadata({"title": f"{izvirnik.stem} (angleško in slovensko)"})
        try:
            skupaj.save(cilj, garbage=3, deflate=True)
        except (pymupdf.mupdf.FzErrorBase, RuntimeError, OSError) as e:
            raise NapakaDatoteke(f"Datoteke {cilj.name} ni mogoče shraniti. Če je odprta v drugem programu, jo zapri in poskusi znova.") from e
