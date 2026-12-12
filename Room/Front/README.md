# Орех и вишня · фронтальный вид

[Финальный PNG](Front-05.png) · [Рабочая сцена Blender на этом Mac](Walnut-Front.blend)

Сцена размером 149 482 680 байт хранится локально рядом с PNG и не входит в коммит. Контрольная сумма SHA-256 исходной версии сцены для этого рендера — `7ff45c425a0662e40e0d787b03d7bb266d45479850613a6bfccec9874343523e`.

В [Walnut-Front.blend](Walnut-Front.blend) выберите **кадр 5** и нажмите **F12** (на некоторых клавиатурах Mac — Fn + F12). Активная камера — «05 · Орех и вишня». Для просмотра через камеру в 3D Viewport используйте View → Cameras → Active Camera. На кадрах 1–4 остались другие точки обзора. Они рассчитаны на формат 4:3, для них в этой версии потребуется вернуть соотношение сторон. В выпуск входит один квадратный кадр.

## Сцена

Blender 4.5.17 LTS, Cycles на Apple M2 Max через Metal. Разрешение 3840 × 3840. Камера 45,42 мм, высота 1144 мм, фокус 3,76 м, диафрагма f/6,7. Для фронтального вида в узкой комнате камера вынесена за стену. Ближняя плоскость отсечения проходит перед ТВ-тумбой. Стены сохранены.

Адаптивная выборка до 512 сэмплов, порог шума 0,016, минимум 24 сэмпла, встроенное шумоподавление Cycles и цвет AgX. В файл упакованы 40 изображений. Рендер сделан без генеративной обработки.

## Привязка мебели

Комната 3430 × 5530 мм по исходному эскизу. Размеры взяты из модели, до заказа мебели нужен обмер. Артикулы розничных товаров не утверждены.

| Элемент | Размер в сцене |
|---|---:|
| Двухместный диван, ширина × глубина × высота | 1832 × 929 × 759 мм |
| Столешница консоли у подлокотника | 1116 × 574 мм |
| Журнальный столик, диаметр | 720 мм |
| От дивана до края круглой столешницы в плане | ≈ 338 мм |
| От журнального столика до ТВ-тумбы в плане | 1005 мм |

Ширина основного прохода измерена со стороны ТВ-тумбы. Зазор между диваном и столиком предназначен для сидящего. Геометрия дивана проверена на пересечения с панелями, шкафом, консолью и ближней тумбой. Постельный текстиль проверен относительно обеих тумб и радиатора.

## Источники для бюро

Использованы модели Blendkit (BlenderKit) с [лицензией Royalty Free](https://www.blenderkit.com/docs/licenses/). Для презентации и продажи дизайн-проекта используйте рендер. Не продавайте модели как 3D-ассеты. Файл Blender предназначен для внутренней работы.

- Tomasz Jaworski — [Module sofa](https://www.blenderkit.com/asset-gallery-detail/34e9f2a4-d2da-4bb2-94ae-0d7548c9eaed/), адаптация в двухместный диван, и [Bed 4](https://www.blenderkit.com/asset-gallery-detail/95b6725a-3bb6-4997-82c8-5cb73ac15d3b/), текстиль.
- antoine f — [Books set](https://www.blenderkit.com/asset-gallery-detail/eeb1056c-1858-4fd7-99bd-e9ca9b9fc6c0/) и [Art book](https://www.blenderkit.com/asset-gallery-detail/02b2d942-1676-4247-b19c-0e9fa34815a2/).
- Rudolf Wohland — [Stacks of books](https://www.blenderkit.com/asset-gallery-detail/e3ebbbaf-5d2d-4d3e-859c-9de7bfa5dd25/). Focul — [ваза с ветками](https://www.blenderkit.com/asset-gallery-detail/9d9a4d34-9fca-4314-ba72-ebf2b7e6eac8/). Flareworks Studio — [книги для столика](https://www.blenderkit.com/asset-gallery-detail/cdbac5b6-54c6-4489-a718-6185eb728420/).
- [Poly Haven, CC0](https://polyhaven.com/license) — [велюр](https://polyhaven.com/a/velour_velvet), [американский орех](https://polyhaven.com/a/american_walnut_veneer), [тёмный орех](https://polyhaven.com/a/smoked_walnut_veneer), [паркет](https://polyhaven.com/a/herringbone_parquet), [камень](https://polyhaven.com/a/marble_01), [лён](https://polyhaven.com/a/rough_linen), [штукатурка](https://polyhaven.com/a/white_plaster_02), [сад за окном](https://polyhaven.com/a/borghese_gardens).
- Cleveland Museum of Art — [Classical Turkish Carpet with the Lotto Pattern, 2015.61](https://www.clevelandart.org/art/2015.61). Для поверхности ковра использована [открытая коллекция музея](https://www.clevelandart.org/open-access).
