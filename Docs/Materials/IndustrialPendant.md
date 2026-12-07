> Документ исходных материалов Unity. Промпты и описание поверхностей сохранены; команды меню Unity и Unity-шейдеры относятся к прежнему прототипу. Актуальные Unreal-материалы находятся в Content/Prison/Materials.

# Подвесной коридорный светильник v1

Референс владельца: [промышленный светильник](../References/IndustrialPendant_Target.png). Созданы настоящая объёмная модель с UV, материалами и тремя LOD, Unity-префаб и OBJ для передачи художнику. Это первая версия на утверждение.

## Ассеты

- `Assets/_Project/Art/IndustrialPendant/IndustrialPendant_v1.prefab` — основной префаб; точка крепления находится в локальном нуле, корпус направлен вниз.
- `IndustrialPendant_LOD0.obj` и `.mtl` — экспорт модели в метрах с нормалями и UV. Сцена использует собственные `.asset`-меши, а OBJ служит исходником для обмена с Blender и другими редакторами.
- `Pendant_BaseColor_v1.png` — сгенерированный цвет потёртой окрашенной стали без освещения.
- `Pendant_Normal_v1.png` — технически рассчитанный микрорельеф.
- `Pendant_MetallicSmoothness_v1.png` — карта URP: металл в RGB, гладкость в альфа-канале. Ржавчина менее металлическая и более шероховатая.
- `IndustrialPendantTools.cs` — воспроизводимая геометрия, настройка материалов и размещение.

Нативное разрешение текстур — 1254×1254. Уровни детализации содержат 8064 / 4156 / 1920 треугольников соответственно.

Диаметр плафона около 66 см, высота с подвесом около 85 см. В сцене точка крепления находится на потолке на высоте 4,56 м; нижняя часть защитной клетки — примерно на 3,71 м. Плафон имеет отдельную внутреннюю поверхность и объёмный обод. Решётка, подвес, крепёж и колба сделаны геометрией. Материалы используют GPU instancing; LOD уменьшают сложность вдали.

## Размещение и свет

13 экземпляров стоят исключительно на осевых линиях коридоров:

- 8 — вдоль главного коридора, x = 5 м;
- 4 — вдоль камерного и бокового коридора, z = 10,5 м;
- 1 — посередине узкого контрольного перехода, между решётчатыми дверями.

В комнатах новые подвесы не размещаются. Старые тестовые меши светильников в коридорах скрыты, остальные тестовые модели пока сохранены. Существующие компоненты `Light`, их позиции и настройки не изменяются; инструмент сравнивает их состояние до и после размещения.

В новом префабе **нет компонентов Light, эмиссии и коллайдеров**. Колба выключена. Мощность, цвет, тени и свечение будут настроены отдельно после утверждения модели владельцем. Свет в отдельных студийных превью предназначен только для оценки модели и не переносится в игровую сцену.

## Текстура и происхождение

Цвет создан встроенным imagegen. Исходный PNG хранится в проекте в его нативном разрешении, без увеличения до фиктивных 4K. Остальные карты технически рассчитаны в редакторе по микрошуму и цветовой маске износа; это художественное приближение, не результат физического сканирования. Нормали и гладкость уточняют поверхность, а крупный объём создаёт геометрия.

Промпт генерации, built-in image_gen:

> Use case: photorealistic-natural. Asset type: a square seamless PBR BASE COLOR TEXTURE for a realistic 3D prison industrial pendant lamp, NOT an image of a lamp. Fill the entire square edge to edge with the same physical material: nearly black charcoal painted steel, subtle fine hammered grain, sparse small irregular chipped paint revealing dull brown-grey bare steel and restrained old dark orange-brown oxidation flecks. Match a worn dark industrial prison lamp with a metal dome and safety cage. Fine believable close-up detail, understated wear, about 90% charcoal intact painted metal, tiny scratches and scattered rust speckles, no large crackle pattern or chunky stone features. Flat orthographic material scan under completely even diffuse cross-polarized neutral light. The BASE COLOR must have NO directional illumination, NO shiny white highlights, NO cast shadows, NO vignetting, NO baked ambient occlusion, NO perspective. Truly seamless repeating edges horizontally and vertically. No UV islands, no objects, no bolts, no borders, no text, no labels, no normal-map colors, no collage. One material texture only, high native detail.

## Проверки

Команды редактора: `Glist Prison → Prepare Industrial Pendant Asset` и `Place Corridor Pendants (Visuals Only)`. Вторую команду запускать вне Play, в PrisonLayout. Команда сохраняет резервную копию открытой сцены и поддерживает Undo; ранее несохранённые изменения автоматически не записывает поверх исходной сцены.

Проверяются UV, нормали и вершины мешей, три уровня детализации, отсутствие Light/эмиссии, размещение по осевым линиям коридоров и неизменность существующих источников света. Интеграционный тест PrisonLayout также проверяет 13 экземпляров вместе с доступностью помещений и запуском сетевого хоста.
