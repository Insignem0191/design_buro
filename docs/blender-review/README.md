# Blender в дизайн-бюро. От модели до чертежа

**22 декабря 2026 · ОВ-01 · 45 репозиториев · 2 эксперимента на Mac**

[Открыть отчёт в PDF, 29 страниц](Blender-45.pdf) · [Скачать каталог с поиском](index.html) · [Получить все заметки в JSON](notes.json)

Первые шесть страниц PDF содержат выводы, измерения, сравнение и порядок внедрения. С седьмой страницы идут карточки. В GitHub для интерактивного каталога скачайте файл HTML и откройте локально. Он работает без сети, кроме переходов к источникам.

## Решение

**Первым развивать выпуск SVG из IFC через установленный Bonsai.** Вынести из вёрстки координаты стен и проёмов. Определять положение размерных линий по граням модели, проверять совпадение после экспорта. Сохранить утверждённые шаблоны А3, шрифты, марки, ссылки и векторные подписи. Проверять итог по [правилам выпуска](../../knowledge/practice/verification.md).

| Группа MECE | Что выбрано | Что это улучшит |
| --- | --- | --- |
| A · Исходные данные | Штатный импорт glTF и происхождение размеров из interior-design-master | Отличать габарит с выступами от размера корпуса и не терять сведения при замене модели |
| B · Модель и детали | Home Builder 5 на отдельной комнате, CAD Sketcher для детали | Оценить затраты на параметрическую правку и перенос в существующую сцену |
| C · Чертежи и обмен | Bonsai и ProfRino для помещения, Woodwork для шкафа, Blueprint Tool для готовой тумбы | Получать виды из геометрии, находить устаревшие размерные привязки |
| D · Визуализация | Контуры Freestyle на 4.1 и сравнение порогов шума Cycles | Уменьшить объём ручной обводки иллюстраций и измерить стоимость пробного рендера |
| E · Контроль качества | Приёмы arjun988, EL4CTEO и BlenderProc | Раздельно обнаруживать выход предмета за рамку и закрытие другим предметом |
| F · Инфраструктура | Сохранить действующий [Blender Lab MCP и пакетный запуск](../../Bureau/README.md) | Избежать второго сервера исполнения кода и зависимости от чужого профиля Mac |

Из [набора arjun988](https://github.com/arjun988/blender-skills/tree/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills) изучены пять инструкций из 95. Наибольшая польза для бюро у последовательности приёмки по контрольным ракурсам. Для [EL4CTEO](https://github.com/EL4CTEO/blender-skills/tree/164b01d081a3a45920402b527c0dddb4b02a3b14/skills) обнаружено 28 навыков в изученной версии, включая проверку границ кадра. В [нашей сборке](../../Bureau/stack.json) ранее выбраны 11. Устанавливать целиком оба набора не предлагается.

## Что удалось воспроизвести

### Окно

На трёх раздельных копиях [BB-01.ifc](../../BaseBureau/Models/BB-01.ifc) в фоновом Blender 5.2.4 LTS с IfcOpenShell 0.9.0.post1 получено по пять SVG. Для каждого запуска использовалась пустая папка с копией стилей без выгруженных видов и кэша. Порядок запуска операторов взят из [reopen.py](../../BaseBureau/scripts/reopen.py). Хеш SHA-256 исходника до и после совпал, `db11f45e18e35af0be9b293b40ab9192ddb6c23ccd34f4c40b790ac937ad72be`.

1. Зафиксированы план 1:25 и оконная развёртка SOUTH 1:40. В исходнике ширина окна 2270 мм.
2. Объекты IfcWindow и связанный IfcOpeningElement перемещены по мировой оси X на 200 мм. Сохранены связи заполнения и вычитания. После повторного открытия X изменился с 580 до 780 мм. Правая граница стала 3050 мм. Расчётная цепочка получилась 780 + 2270 + 380 = 3430 мм.
3. В третьем опыте для того же сдвига координаты двух точек IfcAnnotation `1DjyR8l5b4wQ2fOO0dcM3I` получены из X проёма и ширины прямоугольного профиля. В этой конкретной системе отсчёта Y обеих точек равен 5760 мм. Для произвольной стены нужны преобразования локальных осей.

| X на листе в мм | До | После перемещения | После пересчёта точек |
| --- | ---: | ---: | ---: |
| Левая грань окна на плане | 62,5563 | 70,5563 | 70,5563 |
| Левый конец размера | 62,5563 | 62,5563 | 70,5563 |
| Правая грань окна на плане | 153,3563 | 161,3563 | 161,3563 |
| Правый конец размера | 153,3563 | 153,3563 | 161,3563 |
| Левая грань на оконной развёртке | 29,125 | 34,125 | 34,125 |

Сравнивались крайние X координат путей IfcWindow и x1, x2 линии DIMENSION. **Подпись 2270 верна даже при смещении линии на 8 мм.** Это результат прямой правки двух размещений в конкретном IFC. Другие операции и виды привязок могут вести себя иначе.

Следующий опыт охватывает листы 2, 15 и 16 [Р16](../../BaseBureau/OV-01-R16/README.md). Понадобится сверить исходники, перевести развёртку в 1:25, получить разрез и проверить на готовом А3 перенос, изменение ширины и удаление проёма. До этого автоматическую синхронизацию всего альбома считать неподтверждённой.

### Выступ ручки

В тестовом GLB две прямоугольные сетки. Корпус 1000 × 650 × 2640 мм, ручка 20 × 19 × 160 мм. [Измеритель](../../Bureau/space/measure_asset.py) с ожидаемой глубиной 650 мм получил 669 мм, отклонение +19 мм. Качество для рендера проверку не прошло из-за неприменённого масштаба, отсутствия UV и материалов. Контрольный образец не является реальной моделью М1. В [ведомости](../../BaseBureau/OV-01-R16/Schedule.csv) у М1 ширина 2340 мм. Ход створок проверяется [отдельно](../../Bureau/space/README.md).

## Как читать отбор

[Git Stars](https://git-stars.org/en/repositories/topic/blender), GitHub по [теме](https://github.com/search?q=topic%3Ablender&s=stars&o=desc&type=repositories) и [слову](https://github.com/search?q=blender&s=stars&o=desc&type=repositories) дали 139 уникальных имён после удаления повторов. В анализ вошли 17 из этой выборки и 28 из целевого поиска по задачам, включая [Awesome Blender](https://github.com/agmmnn/awesome-blender) и локальный набор инструментов. Это подборка для бюро, не рейтинг всего GitHub.

Для 13 репозиториев предложен пилот инструмента или метода, 22 оставлены в резерве, 10 пропущены для текущей конфигурации. У каждого одна основная группа по ожидаемому результату. Изучены профильные файлы или документы, внешние программы не устанавливались. Указанная версия исходника может отличаться от установленной. Лицензии кода, контента и платных услуг требуют раздельной проверки. Условия и критерии проверки приведены в карточках.

## Указатель по группам

### A · Исходные данные

| Код | Репозиторий | Назначение | Решение | Источник |
| --- | --- | --- | --- | --- |
| A01 | [KhronosGroup/glTF-Blender-IO](https://github.com/KhronosGroup/glTF-Blender-IO) | Обмен моделями мебели через glTF и GLB с контролем единиц и осей. | пилот | [18ed65a9](https://github.com/KhronosGroup/glTF-Blender-IO/blob/18ed65a97898dd0d45f31ffca26513cf3460c2a6/addons/io_scene_gltf2/blender/imp/blender_gltf.py) |
| A02 | [akseolabs-seo/interior-design-master](https://github.com/akseolabs-seo/interior-design-master) | Связать предмет на плане с моделью поставщика и источником каждого габарита. | пилот | [68e3c690](https://github.com/akseolabs-seo/interior-design-master/blob/68e3c690a4367cd2ee44e53bee0632c50b72f831/references/furniture-product.schema.json) |
| A03 | [lylongfts/cad2cube](https://github.com/lylongfts/cad2cube) | Импорт DXF в Blender с контролем единиц, слоёв и экземпляров блоков. | резерв | [d07bdb06](https://github.com/lylongfts/cad2cube/blob/d07bdb064d875d34f868d5c71377a432d7c39b31/operators.py) |
| A04 | [kolibril13/blender_enhanced_svg](https://github.com/kolibril13/blender_enhanced_svg) | Импорт сложных SVG в Blender, включая связанные растровые элементы. | резерв | [64f073a6](https://github.com/kolibril13/blender_enhanced_svg/blob/64f073a63a39ce356beb396cf7baf5c2f71a03ee/enhanced_svg/blender_manifest.toml) |
| A05 | [BlueCollar-Systems/PDF-Importer-Blender](https://github.com/BlueCollar-Systems/PDF-Importer-Blender) | Загрузка векторной геометрии, надписей и изображений из PDF в Blender. | пропустить | [a67a3e56](https://github.com/BlueCollar-Systems/PDF-Importer-Blender/blob/a67a3e5605797c7d005b5d277f6c1ebdd2d63504/COMPATIBILITY.md) |
| A06 | [perarnia/fSpy](https://github.com/perarnia/fSpy) | Восстанавливать перспективу камеры по фотографии интерьера. | резерв | [702189ec](https://github.com/perarnia/fSpy/blob/702189ec5acbbd2c8ba492db0e52ecb5fc908f5c/src/gui/solver/solver.ts) |
| A07 | [perarnia/fSpy-Blender](https://github.com/perarnia/fSpy-Blender) | Переносить рассчитанную перспективу из файла .fspy в Blender. | резерв | [eec40b08](https://github.com/perarnia/fSpy-Blender/blob/eec40b085d45cc623fd379998d85b88de679d4b8/fspy_blender/addon.py) |

### B · Модель и детали

| Код | Репозиторий | Назначение | Решение | Источник |
| --- | --- | --- | --- | --- |
| B01 | [CreativeDesigner3D/home_builder_5](https://github.com/CreativeDesigner3D/home_builder_5) | Параметрические помещения, проёмы, шкафы и связанные виды. | пилот | [6793f427](https://github.com/CreativeDesigner3D/home_builder_5/blob/6793f427bcc2314535e1ee7e14f41dbfb30ad8ad/operators/layouts.py) |
| B02 | [hlorus/CAD_Sketcher](https://github.com/hlorus/CAD_Sketcher) | Параметрические эскизы с геометрическими ограничениями для деталей мебели. | пилот | [6cba5414](https://github.com/hlorus/CAD_Sketcher/blob/6cba5414f20b0f9852edc645fe12bd954d09425a/model/sketch.py) |
| B03 | [ranjian0/building_tools](https://github.com/ranjian0/building_tools) | Быстрое моделирование оболочек зданий из типовых контуров. | резерв | [02165346](https://github.com/ranjian0/building_tools/blob/0216534645b15b3f8aac0bd1d7e6674e2972b9b3/btools/api/api.py) |
| B04 | [s-leger/archipack](https://github.com/s-leger/archipack) | Архитектурные объекты и старый механизм вывода планов в SVG. | пропустить | [5a6243bf](https://github.com/s-leger/archipack/blob/5a6243bf1edf08a6b429661ce291dacb551e5f8a/archipack_io_export_svg.py) |
| B05 | [voxel-wiz/Archimesh_Blender_Addon](https://github.com/voxel-wiz/Archimesh_Blender_Addon) | Генератор помещений Archimesh с параметрами стен, пола и плинтусов. | резерв | [607d7587](https://github.com/voxel-wiz/Archimesh_Blender_Addon/blob/607d758728a9bc619d722ec1e25d35347cd91540/achm_room_maker.py) |
| B06 | [mikhailefimov/blender_furniture_builder](https://github.com/mikhailefimov/blender_furniture_builder) | Сборка корпусной мебели скриптом из прямоугольных блоков. | пропустить | [8aebe473](https://github.com/mikhailefimov/blender_furniture_builder/blob/8aebe473be12234bec30b261a060fbfbb1458047/furniture_lib.py) |
| B07 | [princeton-vl/infinigen](https://github.com/princeton-vl/infinigen) | Процедурная генерация комнат и вариантов мебели для испытаний. | пропустить | [3a33ea71](https://github.com/princeton-vl/infinigen/blob/3a33ea7191a9cece395eb572ee6136643b3c2a80/src/infinigen/assets/objects/shelves/cabinet.py) |
| B08 | [alessandro-zomparelli/tissue](https://github.com/alessandro-zomparelli/tissue) | Повторяемые объёмные узоры на декоративных поверхностях. | резерв | [896cc8ea](https://github.com/alessandro-zomparelli/tissue/blob/896cc8ea7a1d0c6273e842cadf001aa39d4c3a05/tessellate_numpy.py) |
| B09 | [CGCookie/retopoflow](https://github.com/CGCookie/retopoflow) | Ручное упрощение сложных моделей по форме исходной поверхности. | резерв | [ac2570c5](https://github.com/CGCookie/retopoflow/blob/ac2570c5292c1dd90190fd3641b4dbc42cf4bd63/retopoflow/rftool_contours/contours_ops.py) |
| B10 | [CurioCrafter/CurioMesh](https://github.com/CurioCrafter/CurioMesh) | Автоматическое упрощение плотных моделей и сканов. | резерв | [8b18fd05](https://github.com/CurioCrafter/CurioMesh/blob/8b18fd05501ccee09a264985a543e3752f08b566/autoretopo.py) |

### C · Чертежи и обмен

| Код | Репозиторий | Назначение | Решение | Источник |
| --- | --- | --- | --- | --- |
| C01 | [IfcOpenShell/IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) | Планы, разрезы и развёртки из IFC через Bonsai в Blender. | пилот | [3951e29a](https://github.com/IfcOpenShell/IfcOpenShell/blob/3951e29abf1a91402c0cdb6454053c4472c05ea9/src/bonsai/bonsai/bim/module/drawing/operator.py) |
| C02 | [ProfRino/bonsai-bim-skills](https://github.com/ProfRino/bonsai-bim-skills) | Создавать виды и аннотации из сценария в Bonsai. | пилот | [cc51dd8a](https://github.com/ProfRino/bonsai-bim-skills/blob/cc51dd8a7bc0d7443235439adf998baa6b4e9008/skills/bonsai-drawings/bonsai_drawings.py) |
| C03 | [andriitech/blender-woodwork](https://github.com/andriitech/blender-woodwork) | Параметрическая корпусная мебель и листы деталей. | пилот | [a9eed9bc](https://github.com/andriitech/blender-woodwork/blob/a9eed9bc73334ea806a68356f6e9fbe94b4747f9/woodwork/core/drawing.py) |
| C04 | [divergentinc2021/blueprint-tool](https://github.com/divergentinc2021/blueprint-tool) | Векторные проекции мебели из Blender с вычислением размеров и скрытых линий. | пилот | [f890dd29](https://github.com/divergentinc2021/blueprint-tool/blob/f890dd293debd7dc7eed52240c684bc82f72b2b4/blueprint_tool/core.py) |
| C05 | [kevancress/MeasureIt_ARCH](https://github.com/kevancress/MeasureIt_ARCH) | Аннотации и размеры моделей Blender с выдачей SVG и DXF. | резерв | [a7d649ed](https://github.com/kevancress/MeasureIt_ARCH/blob/a7d649ed5eae29ac3fb6bbc5e8384eb9956e04bb/measureit_arch_render.py) |
| C06 | [nortikin/sverchok](https://github.com/nortikin/sverchok) | Параметрические схемы и SVG из узлов Sverchok. | резерв | [7231d08d](https://github.com/nortikin/sverchok/blob/7231d08d17110e0447db78a2f29ee7842a6f4978/nodes/svg/svg_document.py) |
| C07 | [mozman/ezdxf](https://github.com/mozman/ezdxf) | Внешняя Python-библиотека для чтения, проверки и визуализации DXF. | резерв | [f1d4dd2f](https://github.com/mozman/ezdxf/blob/f1d4dd2fb3e8edf591adcbaa64be0aeee18774e1/src/ezdxf/addons/drawing/svg.py) |
| C08 | [LibreCAD/LibreCAD](https://github.com/LibreCAD/LibreCAD) | Независимая двухмерная CAD-проверка DXF и пакетная конвертация. | резерв | [947d6161](https://github.com/LibreCAD/LibreCAD/blob/947d616173b6f0d674a72ba9c51b9f079083fdfa/README.md) |
| C09 | [TiemenB/Blender-qcad](https://github.com/TiemenB/Blender-qcad) | Обмен одной плоской гранью между Blender и QCAD через DXF. | пропустить | [b86b4ca9](https://github.com/TiemenB/Blender-qcad/blob/b86b4ca92ae1b91c939c3d04d0f7b63b13687ba9/dxf_export_extra_v5_addon.py) |
| C10 | [andy1000101/blender-to-svg](https://github.com/andy1000101/blender-to-svg) | Ортогональные виды активного полигонального объекта в SVG. | пропустить | [74e621e0](https://github.com/andy1000101/blender-to-svg/blob/74e621e0f5365be63bb8e5df3f2f33d0861ac8d8/svg_multiview_exporter_v1_4.py) |

### D · Визуализация

| Код | Репозиторий | Назначение | Решение | Источник |
| --- | --- | --- | --- | --- |
| D01 | [blender/blender](https://github.com/blender/blender) | Получать контуры помещения и предметов из сцены для иллюстраций. | пилот | [b3f6b007](https://github.com/blender/blender/blob/b3f6b00740bd46913afbf23c923609290656ccbf/source/blender/makesrna/intern/rna_scene.cc) |
| D02 | [blender/cycles](https://github.com/blender/cycles) | Сокращать время рендера интерьера при контролируемом уровне шума. | пилот | [7c48cb71](https://github.com/blender/cycles/blob/7c48cb71e997a022595910549ab6c5a8bb6c0e8d/src/integrator/adaptive_sampling.cpp) |
| D03 | [Poly-Haven/polyhavenassets](https://github.com/Poly-Haven/polyhavenassets) | Управлять разрешением текстур и HDRI в общей библиотеке. | резерв | [014da32f](https://github.com/Poly-Haven/polyhavenassets/blob/014da32f2e3a3ac81782451c802efbdc5a00de93/operators/bulk_download.py) |
| D04 | [BlenderKit/Blendkit](https://github.com/BlenderKit/Blendkit) | Быстро подбирать готовые интерьерные модели и материалы. | резерв | [3de040b9](https://github.com/BlenderKit/Blendkit/blob/3de040b978dc1048b50eb38220cdb1f1f44aaa94/append_link.py) |
| D05 | [gregzaal/Gaffer](https://github.com/gregzaal/Gaffer) | Искать причину бликов и засветки, изолируя источники света. | резерв | [f6633b80](https://github.com/gregzaal/Gaffer/blob/f6633b80e9263607c358a11ae0531c02cc073c6f/operators.py) |
| D06 | [ucupumar/ucupaint](https://github.com/ucupumar/ucupaint) | Редактировать и запекать слои материалов в Blender. | резерв | [cc8ed815](https://github.com/ucupumar/ucupaint/blob/cc8ed81552f1b69de4f21ff35d88c5af61518436/Bake.py) |
| D07 | [LuxCoreRender/BlendLuxCore](https://github.com/LuxCoreRender/BlendLuxCore) | Оценить альтернативный рендер для сцен со сложными световыми отражениями и каустикой. | пропустить | [dd8bfc97](https://github.com/LuxCoreRender/BlendLuxCore/blob/dd8bfc97335ade4ee783ccde42250f86e70b24a1/blender_manifest.toml) |
| D08 | [lommaj/floorplan-to-3d-skill](https://github.com/lommaj/floorplan-to-3d-skill) | Защищать область изображения по координатам модели. | резерв | [6999ff5f](https://github.com/lommaj/floorplan-to-3d-skill/blob/6999ff5fef73d2ec76eef60c9ed3c31b97a83b2d/scripts/mask_from_projection.py) |

### E · Контроль качества

| Код | Репозиторий | Назначение | Решение | Источник |
| --- | --- | --- | --- | --- |
| E01 | [arjun988/blender-skills](https://github.com/arjun988/blender-skills) | Проверять визуализацию по заданным ракурсам и регистрировать замечания до повторного просмотра. | пилот | [7b6c2b12](https://github.com/arjun988/blender-skills/blob/7b6c2b12b00c9774d4e504f785db32ce9761f250/.claude/skills/qa-review/SKILL.md) |
| E02 | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | Предупреждать, что важный предмет вышел за край кадра. | пилот | [164b01d0](https://github.com/EL4CTEO/blender-skills/blob/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-camera-framing/scripts/camera_frame.py) |
| E03 | [DLR-RM/BlenderProc](https://github.com/DLR-RM/BlenderProc) | Выявлять случайное перекрытие камеры перед пакетным рендером. | пилот | [76bd8b82](https://github.com/DLR-RM/BlenderProc/blob/76bd8b82ee19489843578ff045298642197bf883/blenderproc/python/camera/CameraValidation.py) |
| E04 | [YLIANG021/YL-MeshCheckHUD](https://github.com/YLIANG021/YL-MeshCheckHUD) | Интерактивная диагностика сеток в окне Blender. | резерв | [f1493ac4](https://github.com/YLIANG021/YL-MeshCheckHUD/blob/f1493ac4b2da8d9a8b35a84b9d64ab39c1a000bb/meshcheck/core/geometry.py) |
| E05 | [ryanjosephking/meshlint](https://github.com/ryanjosephking/meshlint) | Поиск дефектов полигональной сетки по набору правил. | пропустить | [2c807d7c](https://github.com/ryanjosephking/meshlint/blob/2c807d7cb4291e426f3eb81db5ee887796845f2b/meshlint.py) |

### F · Инфраструктура

| Код | Репозиторий | Назначение | Решение | Источник |
| --- | --- | --- | --- | --- |
| F01 | [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) | Управлять сценой через альтернативный сервер MCP и подключаемые сервисы. | пропустить | [ed60f22a](https://github.com/ahujasid/mcp-for-blender/blob/ed60f22a78d1a30e57178622092dcb6bda0fa9e6/addon.py) |
| F02 | [EL4CTEO/rust-blender-mcp](https://github.com/EL4CTEO/rust-blender-mcp) | Получать числовые ответы о расстояниях и пересечениях объектов. | резерв | [7c116152](https://github.com/EL4CTEO/rust-blender-mcp/blob/7c116152e713579f695f4a8e02b76b42de45e138/crates/bridge/src/ops/measure.rs) |
| F03 | [nutti/fake-bpy-module](https://github.com/nutti/fake-bpy-module) | Находить опечатки в вызовах Python API до запуска Blender. | резерв | [e974bdf7](https://github.com/nutti/fake-bpy-module/blob/e974bdf73a211878174334b328571353718f971a/src/fake_bpy_module/generator/generator.py) |
| F04 | [mondeja/pytest-blender](https://github.com/mondeja/pytest-blender) | Запускать повторяемые проверки скриптов внутри Blender через pytest. | резерв | [2f135547](https://github.com/mondeja/pytest-blender/blob/2f1355473c60c73d24616b6081352fc05fd3e741/pytest_blender/plugin.py) |
| F05 | [JacquesLucke/blender_vscode](https://github.com/JacquesLucke/blender_vscode) | Перезапускать расширения и отлаживать сценарии из VS Code. | пропустить | [d30e14bc](https://github.com/JacquesLucke/blender_vscode/blob/d30e14bc6f13e61247ccc2bd89f1a0116b5cf8db/src/extension.ts) |
