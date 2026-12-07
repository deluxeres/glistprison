> Документ исходных материалов Unity. Промпты и описание поверхностей сохранены; команды меню Unity и Unity-шейдеры относятся к прежнему прототипу. Актуальные Unreal-материалы находятся в Content/Prison/Materials.

# Потёртый бетон стен

Базовый цвет: `Assets/_Project/Art/WornConcrete/WornConcrete_BaseColor_v1.png`. Сгенерирован встроенным imagegen; native-режим, без API-ключа. Это бесшовная цветовая карта, а не готовый рендер с запечёнными бликами. Карта нормалей технически получена из локального контраста базового цвета; это художественная аппроксимация, не фотограмметрический набор измеренных PBR-карт.

Шейдер `GlistPrison/Worn Wall Concrete` использует мировые координаты с покрытием 2 м и выбирает плоскость по нормали поверхности. Толщина стен не растягивает бетон. Мелкий рельеф — normal strength 0,55; roughness 0,72–0,88, metallic 0. Жёлтая изношенная полоса на высоте 1,05–1,43 м формируется шейдером и не появляется на горизонтальных поверхностях. Свет и отражения рассчитывает URP; поддержаны lightmaps и Meta pass.

## Точный промпт

Create one production game texture, square 2048x2048, a seamless tileable ALBEDO / BASE COLOR map of worn prison architectural poured concrete, realistic contemporary PBR material. ONLY the texture filling the entire canvas edge to edge, orthographic flat surface. Medium-light warm grey concrete, subtle beige grey mineral aggregate, very fine pores and small pitting, sparse fine hairline scratches, restrained irregular worn patches, believable grain at a two meter physical coverage. No tiles, no grout, no rectangular panels, no bricks, no painted stripe, no text, no props, no borders, no sphere previews, no lighting or shadows baked into the image, no specular highlights, no gradients. Neutral diffuse color capture with uniform flat illumination. Detailed fine-scale photorealistic surface, readable from first-person view without exaggerated black stains, no large cracks. Top/bottom and left/right must tile seamlessly.

Запрошено 2048×2048; фактическое нативное разрешение результата — 1254×1254, без искусственного увеличения. Оригинал сохранён в проекте.
## Уточнение материала

Базовая цветовая карта сохранена; шейдер убирает её цветовой уклон и сочетает мелкий масштаб с крупными пятнами потёртости. Итоговый множитель слегка холодный серый, roughness меняется по фактуре от 0,75 до 0,85, то есть smoothness 0,15–0,25. Металл и зеркальное покрытие стен не добавлялись: блики создаёт диэлектрический PBR-материал под источниками света.
