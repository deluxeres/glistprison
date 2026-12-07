> Документ исходных материалов Unity. Промпты и описание поверхностей сохранены; команды меню Unity и Unity-шейдеры относятся к прежнему прототипу. Актуальные Unreal-материалы находятся в Content/Prison/Materials.

# Полированный бетон

Актуальная цель: бетонный пол с визуальным рельефом, потёртостями и отблесками, как на референсе владельца. Регулярная мелкая плитка не используется.

## Состав

Папка `Assets/_Project/Art/ConcreteFloor`:

- `Concrete_BaseColor_v1.png` — цвет без нарисованных бликов, sRGB.
- `Concrete_Normal_v1.png` — normal map для пор и трещин, импорт Normal Map.
- `Concrete_Roughness_v1.png` — шероховатость, линейный импорт.
- `Concrete_Height_v1.png` — высота для эффекта глубины, линейный импорт.
- `PolishedConcrete_v1.mat` — материал на собственном URP-шейдере `GlistPrison/Polished Concrete`.
- `ReflectionLamp_Emissive.mat` — светящиеся поверхности существующих потолочных светильников.
- `PrisonBlock_Reflection.exr` — отражение окружения, снятое в сцене макета.

Карты созданы встроенным **image_gen**, нативный размер каждой — **1254×1254 px**. Без увеличения до фиктивных 4K. Мелкий рельеф дополнительно повторяется с другим масштабом в шейдере. Карты — художественный авторинг, не результат сканирования геометрии.

## Назначение

Остановить Play и выбрать **Glist Prison → Apply Polished Concrete and Reflections**. Команда изменяет открытый PrisonPrototype через Undo и помечает сцену несохранённой; сохранение сцены остаётся отдельным действием пользователя. Открытая сцена не заменяется файлом из проверочной копии.

Для другой локации переместить и подогнать объём Reflection Probe, а также обновить снимок окружения. Сохранённая cubemap отражает статическое окружение макета. Движущиеся игроки в неё автоматически не добавляются. Если cubemap отсутствует, используется одноразовое обновление Realtime Probe.

## Как работает поверхность

- **Metallic = 0** в шейдере: это бетон. Отражения возникают из гладкости и влажного слоя.
- Normal и дополнительный мелкий normal меняют реакцию на свет.
- Height используется в восьмишаговом параллаксе; это визуальная глубина поверхности, а не изменение коллайдера или силуэта меша.
- Roughness отдельно определяет форму бликов: гладкие участки отражают резче, изношенные — мягче.
- Wetness добавляет тонкий гладкий поверхностный слой.
- Reflection Probe и эмиссия светильников дают отражения окружения, а прямое освещение реагирует на normal map.
- Материал ориентирован по мировым XZ и предназначен для горизонтального пола. Не использовать его на стенах без изменения проекции.
- Регулярные швы выключены. При необходимости Construction Cut Spacing можно включить для редких технологических разрезов.

Основные параметры: Texture Coverage = 2 м; Surface Relief = 0,65; Fine Relief = 0,12; Parallax Depth = 0,005 м; Damp Surface Coat = 0,35. Итоговый блеск оценивается по рендеру Unity, а не по изображению Base Color.

## Промпты

### Base Color

```text
Generate a very high fidelity seamless PBR BASE COLOR / ALBEDO texture for a weathered polished concrete prison floor. This is CONCRETE, not metallic steel, not ceramic tile, not gravel or cobblestones. One continuous square surface of dark medium warm-grey cement with subtle brown-grey undertones. Surface resembles dense trowelled industrial concrete worn smooth by foot traffic: gentle mottled cement pigmentation, very fine pores, shallow surface abrasion, sparse delicate hairline cracks, rubbed smooth patches and restrained ingrained dirt. Keep the concrete dense, smooth and finely detailed, NOT coarse crusted rock and NOT uniformly sandy. No regular tile grid, no grout lines, no borders or slabs arranged in a pattern. We will add sparse construction cuts and polished wet-looking reflections in the shader. Full frame straight-down orthographic texture asset, perfectly square, continuous seamless repeat in both directions. Neutral diffuse illumination ONLY: no specular highlights, no white or orange streaks, no lamp reflections, no directional light, no cast shadows or vignette. Keep sufficient medium-tone color detail, not near-black. Modern photorealistic 3D game material with crisp microdetail, highest native image resolution and quality. Only the single color texture, no sphere, room, lighting demo, comparison board, labels, text or watermark.
```

### Normal

```text
Convert this supplied seamless concrete base-color image into a corresponding TANGENT-SPACE NORMAL MAP for a realistic 3D game material. Preserve all feature positions, hairline crack paths, pores and broad smooth worn areas exactly; square format, no crop, no tile grid or borders. Output only the normal map using standard OpenGL tangent-space +Y colors: flat surfaces approximately RGB(128,128,255), normal vectors blue-purple overall, tiny directional red/green variations for shallow pores, delicate concrete surface abrasion and fine hairline cracks. The dense trowelled concrete is nearly flat, not bumpy rocks or wrinkled fabric; restrained microrelief for attractive light reflections. Broad albedo mottling must not turn into giant bumps. No gray albedo, lighting, shadows, text, labels or material sphere. Clean technical normal texture with highest native detail.
```

### Roughness

```text
Create a ROUGHNESS MAP corresponding to this supplied seamless polished concrete base-color image. Preserve the same layout, fine crack paths and pore locations. Square single grayscale technical texture. Gray values represent physical roughness: polished smooth and damp rubbed areas dark gray around 35-65/255; more abraded dry concrete medium gray around 100-150/255; tiny pores and cracks somewhat rougher, restrained lighter values up to 175/255. Include natural irregular broad interlocking smooth patches, not all uniformly grainy. About half the surface should produce noticeably sharper attractive reflections and the remainder softer reflections. Transitions naturally mottled and feathered; fine detailed wear. Dense contemporary prison concrete, no tile grid. Seamless repeat. This is roughness, not a shaded color photo: no directional illumination, no baked lamp highlights, no spheres, labels, borders or text.
```

### Height

```text
Convert this supplied seamless polished concrete image into its corresponding GRAYSCALE HEIGHT MAP for subtle parallax relief in a realistic game shader. Preserve exactly the feature locations, delicate hairline crack paths and pores, no rotation or crop. White is higher, black is lower. Dense flat concrete surface is near a stable middle gray plane; tiny pores and thin cracks are shallow dark recesses; subtle trowel marks and worn smooth patches have very small height variation. Do NOT convert broad differences in albedo coloration into mountains. Keep fine microrelief subtle, not rocks, crumpled foil or wood. No grid, borders, new joints, shadows, light reflections, labels or sphere. Single square seamless technical height texture, highest native resolution.
```
