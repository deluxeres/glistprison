> Документ исходных материалов Unity. Промпты и описание поверхностей сохранены; команды меню Unity и Unity-шейдеры относятся к прежнему прототипу. Актуальные Unreal-материалы находятся в Content/Prison/Materials.

# Крупная плитка тюремного пола

Это предыдущий, отклонённый визуальный вариант. Актуальное направление владельца — [полированный бетон с PBR-рельефом и отражениями](PolishedConcrete.md). Файлы сохранены для истории; плиточную версию не применять как целевую.

## Файлы

- `Assets/_Project/Art/PrisonFloor/PrisonFloorTiles_Large_BaseColor_v1.png` — Base Color, 1254×1254 px, четыре крупных плитки (2×2).
- `Assets/_Project/Art/PrisonFloor/PrisonFloorTiles_Large_v1.mat` — подготовленный материал Universal Render Pipeline/Lit.
- `Docs/References/PrisonFloor_Reference.png` — первый референс владельца.
- `Docs/References/PrisonEnvironment_Target.png` — целевой референс планировки и общих материалов.

Изображение создано встроенным инструментом **image_gen**, затем уточнено по просьбе владельца: вместо 4×4 сделано 2×2 крупных плитки. Промпт запрашивал 2048×2048, фактический результат инструмента — 1254×1254; изображение сохранено без искусственного увеличения. Настроены sRGB, mipmaps, Repeat, Trilinear и сохранение исходного NPOT-размера.

Это карта цвета. Карты нормалей, высоты, AO и изменяющейся шероховатости пока не созданы. Материал подготовлен отдельно; планировка сцены не заменена.

## Размер плитки в Unity

Чем меньше Tiling, тем крупнее плитка на одном и том же меше. Уменьшение Tiling вдвое увеличивает её линейный размер вдвое. В этой текстуре один повтор содержит две плитки по каждой оси.

Пример: если нужна плитка 0,75×0,75 м, один повтор текстуры занимает 1,5×1,5 м. На плоскости 12×24 м с UV 0…1 это соответствует Tiling 8×16. При другой UV-развёртке или ориентации меша значения нужно скорректировать.

После проверки в игре размер макета установлен на **0,6×0,6 м**. Для пола 12×24 м с его текущими UV это **Tiling 10×20**, а не 1×1. Масштаб исправлен в подготовленном материале и в отдельном материале, созданном Unity после перетаскивания картинки.

Чтобы назначить материал в открытой сцене: остановить Play, выбрать **Glist Prison → Apply Floor Material (60 cm tiles)** и сохранить сцену. Команда измеряет размеры пола по UV, поддерживает Undo и не сохраняет сцену без участия пользователя. Затем снова нажать Play. Правки, внесённые только в Play Mode, не сохраняют назначение материала после остановки.

## Блики

В материале задано:

- Shader: Universal Render Pipeline/Lit; Surface: Opaque.
- Base Map: сгенерированная текстура, белый цвет множителя.
- Metallic: 0 — камень/керамика является диэлектриком.
- Smoothness: **0,5** для текущего макета, чтобы не усиливать однообразный гладкий блеск на поверхности без normal/roughness-карт. Более гладкие отдельные участки на финальном материале следует задавать картой гладкости.
- Specular Highlights и Environment Reflections включены.

В сцене нужны источники света под подходящим углом. Для отражения помещения и светильников добавить Reflection Probe, охватить им комнату и выполнить Bake; для прямоугольных интерьеров можно использовать Box Projection. Камера, угол к полу, интенсивность света и геометрия влияют на вид блика.

Чтобы повторить неоднородный блеск и рельеф референса, следующим этапом нужны согласованные normal и smoothness/roughness карты. URP/Lit в Metallic workflow использует канал A Metallic Map для smoothness: roughness нужно преобразовать как `smoothness = 1 - roughness` и упаковать в соответствующий канал. Базовые яркие пятна ламп в Base Color не рисовать — они должны меняться вместе с освещением и камерой.

Документация: [URP Lit](https://docs.unity.cn/Packages/com.unity.render-pipelines.universal%4017.0/manual/lit-shader.html), [Reflection Probes](https://docs.unity.cn/Packages/com.unity.render-pipelines.universal%4017.0/manual/lighting/reflection-probes.html).

## Финальный промпт

```text
Edit this generated floor ALBEDO texture. Preserve the same realistic prison-floor material, desaturated charcoal and brown-grey stone/ceramic palette, subtle mineral grain, aged scuffing and narrow dirty grout. Change the layout from sixteen small tiles to EXACTLY FOUR MUCH LARGER SQUARE SLABS in a 2 by 2 grid. One narrow straight vertical grout joint through the middle and one horizontal joint through the middle. Edges should join in seamless horizontal and vertical repetition, with the outer half-grout completing the joint on repeat. Each large slab has restrained wear, small chipped corners, occasional subtle hairline crack, subtle mottled surface detail. Fine realistic physical detail appropriate for modern 3D prison interiors. Strictly straight top-down orthographic full-frame texture, no perspective. Keep even flat neutral diffuse lighting suitable for a base-color map: no baked reflections, no orange lamp pools, no shiny white streaks, no shadows or vignette. Do not make a material preview. Only one square texture image, no labels, no spheres, no text, no borders. Output 2048x2048 if possible.
```
