# Обновлённые решётки камер

На `/Game/Maps/PrisonLayout` шесть моделей `Meshy_AI_Cell_Block_A_1101_20261215_texture` разделены на общие ассеты `SM_CellFront_Frame` и `SM_CellFront_Leaf` в `/Game/Prison/Props/CellReleaseUpdated`. Исходный ассет не изменён. Существующие акторы сохраняют неподвижную раму, трансформы и материал; отдельно редактируемые створки находятся в `Gameplay/Guard cell release/Updated grilles`.

Створки имеют Mobility = Movable, коллизию по фактической геометрии и теги `CellRelease.Moving`, `CellRelease.Collision`. Существующий `GlistCellDoorControl` на пульте управляет ими через E и реплицируемое состояние. Travel = (0, -128, 0) см; створки смещены на 10 см в сторону коридора, чтобы при скольжении не пересекать неподвижные прутья. Проём центральной створки около 117 × 231 см. Нижний порог исходной рамы оставлен.

При следующей замене модели следует сохранить отдельную створку и её теги. Цельная модель фасада без выделенной дверцы не сможет открываться отдельно от боковин.

Установка: `Scripts/repair_updated_cell_gates.py` (останавливается, если подвижные створки уже настроены). Проверка сохранённой карты и подготовка отдельной сетевой тестовой карты: `Scripts/validate_updated_cell_gates.py`. Рендер закрытого/открытого положения без сохранения сцены: `Scripts/review_updated_cell_gates.py`.

Копия исходной карты указана в `Saved/CellGateRepair/applied.json`. Проверка объектов — `verified.json`; функциональная проверка через настоящий ввод E — `functional.log` (`GLIST_CELL_TEST result=PASS`). Тестовые карты создаются отдельно от основной: `/Game/Tests/UpdatedCellDoorValidation` и `/Game/Tests/UpdatedCellDoorNetworkValidation`.

Проверка отдельными процессами listen server и клиента также прошла: `client.log` содержит `result=PASS reason=client_E_server_motion_replicated_blink`, все шесть створок синхронно открываются/закрываются от клиентского ввода E, индикация приходит по сетевому состоянию.
