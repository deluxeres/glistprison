> Документ исходных материалов Unity. Промпты и описание поверхностей сохранены; команды меню Unity и Unity-шейдеры относятся к прежнему прототипу. Актуальные Unreal-материалы находятся в Content/Prison/Materials.

# Потёртый металл труб v1

Исходный цвет сгенерирован встроенным imagegen (без CLI и API-ключа): `Assets/_Project/Art/PipeSteel/PipeSteel_BaseColor_v1.png`.

Рядом находятся `PipeSteel_Normal_v1.png`, `PipeSteel_MetallicSmoothness_v1.png` и `PipeSteel_v1.mat`. Normal и карта metallic/smoothness технически рассчитаны из исходной текстуры; это художественная аппроксимация, а не измеренный фотограмметрический набор. Основной металл около 0,91, редкие окисленные участки менее металлические; smoothness неоднородная, примерно 0,32–0,7.

Шейдер `GlistPrison/Worn Pipe Steel` использует плавное трёхплоскостное наложение в мировых координатах с покрытием 0,6 м. Масштаб царапин не растягивается вместе с длинными цилиндрами; нет резкого переключения проекции на закруглениях. Поддерживаются освещение URP, отражения, normal map, мягкие тени и lightmaps.

Материал назначается прямым участкам, коленам и муфтам в `Routed Ceiling Utilities v4`. Крепления и балки сохраняют прежние материалы. Геометрия, освещение и спавны не меняются. Повторно применить: **Glist Prison → Apply Worn Steel to Pipes**.

## Точный промпт

Use case: photorealistic-natural. Asset type: a single seamless tileable PBR ALBEDO / BASE COLOR texture for industrial metal pipes in a modern first-person prison game. Square 2048x2048, the flat material fills the entire canvas edge to edge, orthographic capture. Medium charcoal graphite steel with a cool neutral grey tone, exposed softly rubbed silver-grey wear, sparse thin scratches and scuffs in varied directions, fine brushed grain, tiny restrained oxidation specks on less than two percent of the surface. Mostly maintained metallic steel, slightly worn, not heavily rusted, not painted green or brown. Detailed but restrained, believable at a 0.6 meter physical texture repeat, no large damage or giant cracks. Uniform neutral diffuse illumination. Do not bake light, reflections, shine, shadows, highlights, ambient occlusion, or gradients into the albedo; metallic reflections will be supplied by the game shader. NO actual pipe objects, no cylinders, no material sphere, no panels, no borders, no logos, no labels, no text, no watermark, no map montage. Match opposite edges seamlessly.

Запрошено 2048×2048; фактическое нативное разрешение результата — 1254×1254, без искусственного увеличения. Уровни mipmap и anisotropic filtering 8 включены.

## Исправление привязки и креплений

При применении материал всегда заново привязывается к `Assets/_Project/Shaders/PipeSteel.shader`, включая уже существующий материал. Это исключает ссылку на GUID шейдера из другой проверочной копии. GUID основного шейдера не меняется.

Старые перекрывающиеся планки заменены 26 общими подвесами: одна нижняя перекладина на группу труб и две боковые тяги до потолка. Высота и ширина рассчитаны по фактическим габаритам труб и муфт; опоры не пересекаются с их bounds. Проверяется также зазор до поперечных балок.
