# Как выбрать шрифт

Откройте **specimen.html** после распаковки архива. Введите свой текст и переключайте модели. «Все знаки» показывает алфавит выбранной модели. «Серия ударов» помогает сравнить повтор одной буквы. Если знака нет, пробник предупредит о подстановке.

«Шаг машинки» устанавливает 12 пт. При печати в масштабе 100 % с нулевым межбуквенным интервалом шаг соответствует цифровой модели. «Для чтения» подбирает кегль по высоте прописной Н или H. При увеличении кегля растёт и шаг. Выбранный вручную кегль сохраняется при смене моделей.

| Машинка / Machine | Mashinka… | Языки / Languages | Шаг при 12 пт / mm | Для чтения / pt | Знаков / Characters |
|---|---|---|---:|---:|---:|
| Москва 8М | Moskva 8M | RU + EN | 2.60 | 12 | 200 |
| Underwood № 5 | Underwood 5 | RU + EN | 3.175 | 12 | 201 |
| Rheinmetall GS | GS | RU + EN | 2.60 | 12 | 201 |
| Blickensderfer № 5 | Blick 5 | RU + EN | 2.54 | 14 | 164 |
| Mignon № 3 | Mignon 3 | RU + EN | 2.54 | 14 | 168 |
| Optima Bambino | Bambino | RU | 2.60 | 16 | 109 |
| Hermes Baby № 6101369 | Baby RU | RU | 2.50 | 12 | 102 |
| Hermes Baby № 6058676 | Baby Latin | EN | 2.00 | 15 | 138 |
| Sholes & Glidden | Sholes | EN · ABC | 2.54 | 17 | 87 |
| Simplex Special 1 | Simplex | EN · ABC | 2.822 | 16 | 86 |

**Документы.** Установите нужные TTF и перезапустите редактор. Для обновления замените предыдущую версию. В меню ищите Mashinka. Сравните [образцы](Mashinka.pdf) и [таблицы знаков](Glyphs.pdf). Красным показан Digital, чёрным — четыре варианта Print. Для контроля на бумаге распечатайте [проверочные листы](Print-Tests.pdf) без подгонки. Измерьте контрольную линию и сравните расстояния между буквами.

**Особенности.** У Sholes и Simplex строчные отображаются прописными. В Baby Latin есть сорок гласных с диакритикой. У некоторых моделей цифры имеют рисунок букв. Код цифры сохраняется. В Print при включённых контекстных заменах OpenType (`calt`) выбор оттиска зависит от предыдущей литеры. У Bambino и Simplex первые четыре одинаковые буквы в начале строки постепенно бледнеют. Затем цикл повторяется. Без `calt` остаётся один оттиск на знак.

**Сайт.** Скопируйте папки web и licenses. Сохраните относительные пути к файлам. Пример для одной гарнитуры приведён ниже. Папка с документацией и JavaScript пробника для подключения шрифтов не нужны.

## English

Mashinka is a set of typewriter fonts from Ivan Vukolov’s [interactive typewriter project](https://ivuk.su/mashinka/). Choose **Digital** for clean outlines or **Print** for the texture of an inked impression. Unpack the collection and open **specimen.html** to compare both styles offline.

Install TTF files from **desktop** for documents. Use the table above to choose a model, language and reading size. RU and EN indicate Russian and English. ABC means capitals only. At 12 pt with zero tracking and 100% print scale, character pitch matches the model. The two Hermes Baby machines have different pitches. Their alphabets are separate.

With OpenType contextual alternates (`calt`) enabled, Print cycles through four impressions of a repeated character. Without this feature each character keeps its default textured form. The [glyph atlas](Glyphs.pdf) shows the Digital form in red and all four impressions in black. Print the [test sheets](Print-Tests.pdf) at actual size.

For the web, keep **web** and **licenses** together. The example uses the Print cut of Moskva 8M. [License terms](../LICENSE) are listed per family.

```html
<link rel="stylesheet" href="web/fonts.css">
<style>
  .letter {
    font: 400 20px/1.5 "Mashinka Moskva 8M Print", monospace;
    font-feature-settings: "calt" 1;
    font-synthesis: none;
  }
</style>
<p class="letter">Письмо из Москвы. Moscow, 1974.</p>
```
