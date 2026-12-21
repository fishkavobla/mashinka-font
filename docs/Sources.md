# Происхождение гарнитур / Font sources

Иван Вуколов · [Пишущая машинка](https://ivuk.su/mashinka/)

Основой послужили контуры цифровых моделей. Их размеры, расположение и характер удара реконструированы по материалам проекта. Дополнительные знаки предназначены для современных документов. Фотографии и музейные сканы в поставку не входят.

Each JSON master contains SVG paths in hundredths of a millimetre, centred on the type cell with positive Y down. The keys field identifies the repertoire of the simulated machine. Additional punctuation, accents and optical corrections are generated in lettering.py. The project used Codex for font engineering, reconstruction and testing. The models are independent interpretations.

| Семейство / Family | Основа / Basis | Условия / Terms |
|---|---|---|
| Moskva 8M | 90 positions redrawn for the Russian machine. Additional forms from [CMU Typewriter Text](https://ctan.org/pkg/cm-unicode). | [OFL](../licenses/Moskva8M.txt) |
| Underwood 5 | Recut [DejaVu Serif](https://dejavu-fonts.github.io/) and individual Cyrillic drawings. The 0, 1 and 3 use О, І and З. | [DejaVu](../licenses/Underwood5.txt) |
| GS | 92 positions redrawn for the Russian keyboard. Additional forms from [Source Serif Pro](https://github.com/adobe-fonts/source-serif). | [OFL](../licenses/GS.txt) |
| Blick 5 | Drawings for the Russian and Scientific type wheels, combined in one repertoire. | [OFL](../licenses/Blick5.txt) |
| Mignon 3 | Russian and Latin cylinders, adapted DejaVu Serif with separately drawn punches. | [DejaVu](../licenses/Mignon3.txt) |
| Bambino | Smoothed forms from the 90-position project cylinder based on [Truetypewriter PolyglOTT 3.76](https://www.fontspace.com/truetypewriter-polyglott-font-f14955). | [OFL](../licenses/Bambino.txt) |
| Baby RU | Drawings and individual registration offsets for Hermes Baby 6101369. | [OFL](../licenses/BabyRU.txt) |
| Baby Latin | Hermes Baby 6058676. Lowercase l serves as 1. Accented vowels derive from the four dead keys. | [OFL](../licenses/BabyLatin.txt) |
| Sholes | 44 single-case drawings. Registration offsets based on the project study of a Sholes & Glidden specimen. | [OFL](../licenses/Sholes.txt) |
| Simplex | 42 drawings for the rubber type of the Simplex Special 1. | [OFL](../licenses/Simplex.txt) |

Both cuts use the same repertoire and fixed advance. Print adds four outline variants per character. These simulate uneven ink transfer, mechanical play and repeated impressions. They do not reproduce the continuous movement of a ribbon.
