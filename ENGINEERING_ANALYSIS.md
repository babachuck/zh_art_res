# ZH Art Asset Manager 工程分析与优化台账

最后更新：2026-07-15

## 记录约定

- 每轮代码探索追加一条分析记录，使用 A-XXX 编号。
- 每个待修改项使用稳定编号，记录优先级、证据、建议方案和验收标准。
- 状态分为：待确认、已确认、实施中、已完成、暂缓。
- 数据快照与当前外部 Unity 资源目录可能不同步；分析时必须区分代码缺陷与快照陈旧。
- 配置业务语义以 ZH 项目配置表机器人任务 019f5e69-1e7e-7700-9d91-01250ca70984 的只读核验结果为优先证据；机器人结论仍需记录具体 xlsx、Sheet、字段、行号和 SVN revision。
- 未经明确实施指令，本文件只记录分析结论，不修改扫描器业务行为或生成数据。

## 系统基线

该仓库是 Unity 美术资源的离线扫描与静态展示工具，不是 Unity 工程本体。

主数据流：

1. config.json 提供外部 Unity 资源路径、Excel 路径、阈值和人工注册表。
2. scanner/main.py 调用各类扫描器，生成 data/assets_snapshot.json。
3. scanner/trend_recorder.py 维护最多 30 条趋势记录。
4. scripts/scan.sh 将数据复制到 web/data，并生成兼容 file 协议的 web/js/data.js。
5. web/js/app.js 和 web/js/views 下的视图读取同一份快照。

当前实现主要依赖目录结构、文件扩展名、文件名正则、Prefab YAML 片段和人工注册表；尚未形成完整的 Unity GUID 依赖图。

## 分析记录

### A-001：仓库结构与运行方式

日期：2026-07-15

范围：

- Python 扫描入口和分类扫描器
- 静态 Web 数据加载和视图路由
- 当前 Git 工作区与已提交版本的差异

结论：

- 当前本地代码明显领先于仅有 3 个提交的仓库历史，包含大量尚未提交的扫描和看板扩展。
- 项目没有 Python 依赖清单、前端包清单或自动化测试。
- 路径配置和 Python 解释器路径与当前机器强绑定。
- health_scorer.py、config_gaps.py、ref_analyzer.py 和 rules.json 已存在，但未接入主流程。

### A-002：全量资产扫描链路

日期：2026-07-15

范围：

- 中文名和 Prefab 路径索引
- 角色完整度
- 图集、FGUI、特效、场景、建筑、Prefab、Timeline
- 快照、趋势和前端消费

结论：

- 角色完整度为模型 30、动画 30、纹理 20、材质 10、Prefab 5、数据 5。
- 建筑由注册表驱动，即使资源不存在也会生成占位卡片。
- 建筑经过两遍扫描：先扫描 Prefab key，再回填模型资源和完整度。
- 当前快照时间为 2026-07-10 07:52:35，不代表 2026-07-15 的外部资源现状。
- 当前快照包含 77 个问题，其中 54 个为 TGA/PSD 格式问题，14 个为建筑缺少 Prefab。

### A-003：建筑、家具、NPC 交互与动作关联

日期：2026-07-15

范围：

- scanner/scanners.py 中建筑、家具和 npcComponent 扫描
- scanner/npc_action_scanner.py 中 CitySimulation YAML 解析
- web/js/views/buildings.js 与 furniture.js 中的前端关联
- 当前快照与外部 Unity 资源目录的差异

已确认结论：

1. 建筑 key 归一化逻辑分散在 scanner/main.py、scanner/scanners.py、buildings.js 和 furniture.js，内容已经发生漂移。
2. city_clinic 没有映射为 clinic，导致快照中的 9 个诊疗室家具全部显示为未配置；config.json 实际已有对应的 clinic 家具注册表。
3. npcComponent 的文件名通过从右侧拆一个下划线推断建筑和动作。该算法将 dining_hall_knife_l 错分为建筑 dining_hall_knife、动作 l，将 fishery_fish_cube 错分为建筑 fishery_fish、动作 cube。
4. 家具扫描会递归接收家具目录下所有 Prefab，没有限制 furniture_ 前缀。当前外部目录中存在 6 个 build_city_ 前缀 Prefab；下次扫描时它们可能被错误计入家具。
5. NPC YAML 简单值解析使用可跨换行的空白匹配。空 moveAniName 会吞入下一行 aniName，产生 moveAniName 等于 aniName: stir 一类脏数据。
6. YAML 行为块没有严格限制到单个 Unity MonoBehaviour 文档，容易把 extraModelDatas、chatBubbleDatas 或后续字段误当作动作步骤。
7. 当前快照共有 302 个 NPC 动作步骤，其中 126 个 moveAniName 包含 aniName:，63 个 aniName 以冒号结尾。这不是单纯展示问题，源数据在扫描阶段已经被错误解析。
8. NPC 动作结果丢失来源 Prefab 和建筑 ID，多个等级或同类建筑的重复行为合并后无法追溯。
9. 当前快照之后，家具目录新增或更新了 19 个 Prefab，包括 living_quarters 和 survivor_intake；必须先刷新快照，才能评价这些资源的最终覆盖率。
10. 建筑详情中的缺失路径提示写成 Scenes/Model/build/prefabs，但实际判定来源是 Scenes/Prefab/build。

待业务确认：

- dining_hall 的家具编号 003 有 lv1、lv2、lv3 三个变体，应作为一个家具的三个等级，还是三个独立资源。
- dining_hall 的 003、004 暂无中文注册表条目，是配置缺失还是不应作为展示家具。
- survivor_intake_lv03 目录中的 build_city_ Prefab 是误放目录，还是应归入另一类建筑组件。
- CitySimulation 中相同建筑不同 ID 的重复动作序列，前端应保留来源分别展示，还是归一化去重。

### A-004：配置机器人核验

日期：2026-07-15

状态：已完成

配置机器人任务：

- 019f5e69-1e7e-7700-9d91-01250ca70984

证据基线：

- 权威目录 SVN 工作副本版本 r4106；检查时间 2026-07-15 16:25:14 +08:00。
- build.xlsx、buildLv.xlsx、buildFurniture.xlsx、buildFurnitureLv.xlsx、resourcePath.xlsx、language.xlsx 均无本地修改或冲突；目录另有 4 个与本次无关的未版本控制报告/脚本。
- 关键文件最后变更版本：build r4068、buildLv r4104、buildFurniture r3680、buildFurnitureLv r3942、resourcePath r4040、language r3999。

确认结论：

1. build.xlsx/build 第18行 `101100004 / clinic / 诊疗室`，resourcePath 第124、151–159行使用 `city_clinic`，因此资产别名 `city_clinic → clinic`。
2. build 第14行正式类型为 `energyCenter`，resourcePath 第195行使用 `energy_center`；权威表不存在 `power_core`，canonical 使用 `energy_center`。
3. build 第25、43行 `101200003/101200021 / ironOrePlant / 石油1、石油2`，均未废弃；第26行 `refinery` 才是“炼油厂（废弃）”。因此 `oil_factory → iron_ore_plant`，不能映射到 `refinery`。
4. build 第19行 `101100005 / plaza / 休闲广场`；权威表不存在 `town_square`，因此 `recreation_square → plaza`。
5. `kitchen_room → dining_hall`、`hunter_house → fishery`、`dormitory_1/2 → living_quarters` 可作为资产层归一化；正式业务类型分别是 kitchen、hunterHouse、bedroom。
6. 食堂 `003_lv1/lv2/lv3` 是餐桌的三个等级模型，不是三个独立家具。resourcePath 第142–144行对应模型 8100017–8100019；buildFurniture 第82–85行的四张餐桌共用 `furniture_name_018`；language 第447行为“餐桌”；buildFurnitureLv 第1854–1933行按等级切换三个模型。
7. 食堂 `004` 没有 resourcePath、模型引用或权威业务名，目前不能作为独立配置家具展示。
8. 诊疗室真实关系为 `001=制药台×2`、`003=诊疗舱×4`（buildFurniture 第92–97行，resourcePath 第152行）；`005` Prefab 不存在，`014/015` 仅见于人工注册表，当前不进入已配置项或完整率分母。
9. survivor_intake 的 `build_city_*_003_01/02` 被主建筑 Prefab 嵌套引用，是建筑组成件，不是家具。
10. energy_center 正式 ID 为 101100000；`buju001` 在权威 xlsx、resourcePath 和引用链中均无正式语义，应保持未配置/孤立资产。

仍待策划确认：

- 食堂 `004` 是内部组件、废弃包装还是未来独立家具。
- 诊疗室 `014/015` 是否属于未来制作计划。
- `buju001` 的用途。
- language 中 `build_name_1000=熔炉` 与配置描述“能源中心”的命名冲突。
- buildLv 中休闲广场、现役石油建筑和废弃 refinery 指向 coal_factory 模型的异常。

### A-005：第一批工程修复

日期：2026-07-15

状态：已完成

实施内容：

- 新建 scanner/building_keys.py，集中维护 Python 侧建筑 canonical key 和最长前缀拆分逻辑。
- 修正 `city_clinic`、`oil_factory`、`recreation_square` 等资产别名，以及 CitySimulation 建筑 ID 映射。
- 按权威配置修正食堂、诊疗室家具注册表，移除无配置依据的诊疗室 005/014/015。
- 家具扫描只统计 `furniture_` Prefab；其他 Prefab 进入 `unexpected_prefabs`。
- 重写 CityNpcBehaviourSeq 的 Unity YAML 文档边界和字段解析，并保留 `source_prefab`、`build_id`。
- npcComponent 按已知建筑 key 最长前缀拆分动作名。
- 预览查找显式接收 Res 根目录；增量统计改用 FGUI `count/modules`。
- 修正 resourcePath.xlsx 的权威路径；读取器遇到工作簿中间空行时继续扫描，不再静默截断后半段资源。
- 新增 13 个 unittest，覆盖 resourcePath 空行、配置源路径、canonical key、建筑 Prefab 输出、权威注册表、最长前缀、家具过滤、预览根目录、YAML 空字段/文档边界、来源追溯和 FGUI 计数。

真实资源只读验证：

- NPC：7 个建筑、53 个序列、160 个步骤；`moveAniName` 吞行和伪 `aniName:` 均为 0。
- NPC canonical key 为 clinic、coal_factory、dining_hall、fishery、iron_ore_plant、living_quarters、plaza。
- 家具：48 个有效家具 Prefab，其中已配置 35、未配置 13；6 个非家具 Prefab 被隔离到异常列表。
- resourcePath 权威工作簿实际加载出 21 条中文索引和 23 组 Prefab 路径；修复前仅有 7 条人工覆盖和 1 组路径。
- 未重生成 data/assets_snapshot.json、web/data 或 trend，当前页面仍使用 2026-07-10 的旧快照。

### A-006：快照契约、前端关联与来源展示

日期：2026-07-15

状态：已完成

实施内容：

- 快照增加 `schema_version=1`、`scanner_version` 和后端发布的 `building_key_aliases`。
- 增加输入元数据：配置摘要、三个权威输入的存在性/最新修改时间、生成时间、扫描期间变更标记和 24 小时新鲜度策略。
- 发布前执行最小 Schema 校验；必需字段缺失、类型错误或版本不支持时直接阻止写入。
- CitySimulation 路径由 scanner/main.py 硬编码迁移到 config.json。
- buildings.js 和 furniture.js 删除各自维护的建筑别名表，统一调用 `canonicalBuildKey`；schema 1 快照以服务端映射为唯一依据。
- utils.js 集中保留一次旧快照兼容迁移，仅在 `schema_version` 缺失时使用；首次刷新 schema 1 正式快照后可删除。
- 看板侧栏显示快照年龄/过期状态；若扫描期间输入发生变化则显示明确警告。
- 建筑详情按 NPC 序列展示 `source_prefab`、`build_id` 和该来源包含的动作，重复序列可追溯。

验证结果：

- Python unittest 17 项全部通过；Node 前端行为测试 4 项全部通过。
- Python 编译、4 个相关 JavaScript 文件语法检查和 git diff 空白检查通过。
- 真实输入元数据只读采集耗时约 0.135 秒；Res、CitySimulation 和 resourcePath 三个输入均存在，测试期间未检测到输入变化。
- 使用当前 2026-07-10 legacy data.js 完整渲染建筑和家具视图成功，旧石油建筑关联仍可用，侧栏会将该快照标为过期。
- 未重生成正式快照，因此当前 data.js 仍走旧 schema 兼容分支。

### A-007：建筑等级列表只显示一个等级

日期：2026-07-15

状态：根因已确认，尚未实施修复

配置核验基线：SVN `r4136`；`build.xlsx`、`buildLv.xlsx`、`resourcePath.xlsx` 均为 clean。

现象复现：

- 当前快照中 `coal_factory` 只有一个等级项：`level=03`，来源是唯一的物理文件 `Scenes/Prefab/build/build_city_coal_factory_lv03.prefab`。
- 权威 `buildLv.xlsx` 中同一建筑存在多个配置/模型阶段。以 `101200001`、`101200019` 为例，`modelName` 包含 `8000001`、`8000002`、`8000003` 三个值；当前看板仍只显示 1 级。
- 自动化只读复现结果：`dashboard_levels=1`，`configured_model_stages=3`。

根因：

1. `scan_prefabs()` 只遍历物理 Prefab 文件，并从文件名正则 `_lv(\d+)` 提取所谓 `level`；它没有读取 `buildLv.lv`、`buildLv.modelName` 或 `resourcePath`。
2. `scan_buildings()` 的另一套等级逻辑只查建筑资源目录下名称包含 `lv` 的直属子目录；真实目录没有这类子目录，因此该来源通常为空。
3. 前端优先使用 `prefabs['内城建筑'].levels`，把数组长度直接渲染成“X级”，并把文件名中的 `03` 渲染成 `Lv03`。前端没有过滤掉等级，实际是在忠实展示错误语义的数据。
4. `buildLv.lv` 的权威配置范围为 1–30，没有 0；Prefab 名称 `lv03` 可被配置等级 1 或 1–30 复用，因此文件名后缀不是业务等级。
5. 客户端中等级 0 表示“无建筑数据/未建造”状态；正式资源选择从等级 1 开始，通过 `buildLv.modelName → resourcePath` 取 Prefab。0 级不能伪造为 `buildLv.xlsx` 的一行。

数据语义建议：

- `physical_prefabs`：实际存在的 Prefab 文件，不再称为等级。
- `business_levels`：权威 `buildLv.lv` 范围，例如 1–30。
- `visual_stages`：按不同 `modelName` 聚合，记录每个模型阶段覆盖的最小/最大业务等级和 `resourcePath`。
- `unbuilt_state`：单独表示等级 0/未建造状态；只有确认其展示资源后才提供资源明细。

修复验收边界：

- `coal_factory` 必须显示三个已配置模型阶段，而不是把唯一的 `lv03.prefab` 显示成一个业务等级。
- 对整段 1–30 共用同一 `modelName` 的建筑，应显示“配置等级 1–30 / 1 个美术阶段 / 1 个物理 Prefab”，不能制造 30 份或 4 份资产。
- 等级 0 单独显示为未建造状态，不能计入 `buildLv` 配置行或模型阶段数量。
- 增加“同一路径对应多个 modelName/等级区间”的回归 fixture，防止按路径去重后再次丢失阶段。

### A-008：专家资源分页与驻守建筑映射

日期：2026-07-22

状态：已完成

实施内容：

- 新增 16 类专家注册表，保留资源中的职业拼写（包括 `fishman`、`cleanner`），期望资源总数 63；技术员为 3 个，其余职业各 4 个。
- 新增 `scan_experts()`，扫描 `Character/Prefab/npc/expert_<职业>_<序号>_low.prefab`，按职业生成期望槽位、已完成槽位、额外文件、未登记职业和错误命名报告。
- 序号严格限制为两位数字；`_1`、`_001` 不会冒充 `_01`，同职业同槽重复文件会进入异常清单。
- 新增“专家资源”分页，每个职业一张卡片；每个期望 Prefab 独立显示，已找到项标绿，缺失项保留期望文件名。
- 卡片展示专家中文名、资源职业名、完成数量、完成百分比及驻守建筑名称/Prefab 映射。
- 超过期望数量的 Prefab 会在职业卡片中显示“额外资源”警告，不会被静默隐藏。
- 专家已找到数量接入侧栏资产总数和增量扫描计数。
- 全量扫描后同步更新 `data/assets_snapshot.json`、`web/data/assets_snapshot.json` 和 file 协议使用的 `web/js/data.js`。

真实资源验证：

- 扫描路径：`/Users/pwrd/zh/GameProject/Assets/Res/Character/Prefab/npc`。
- 当前仅存在 `expert_engineer_01_low.prefab`。
- 快照结果：16 类、期望 63、已找到 1、完整职业 0、缺失 62。
- 技术员为 `1/3`，完成槽位为 01；其余 15 类为 `0/4`。
- 未登记职业 0，错误命名 0。

映射说明：

- 驻守建筑按本次需求提供的美术 Prefab 名记录，不强制转换成配置表 canonical key。
- `guard` 根据相邻映射行归入“仓库 / build_city_supply_depot”。
- `power_core`、`sawmill`、`town_square`、`refinery` 等名称可能与当前配置 canonical key 不一致；专家分页展示的是需求给定的驻守资源映射，不用于覆盖建筑模块配置。

验证结果：

- Python unittest 20 项全部通过。
- Node 前端行为测试 5 项全部通过。
- Python 编译、JavaScript 语法、JSON 格式和 git diff 空白检查通过。
- 真实全量扫描成功，耗时约 0.4 秒。

### A-009：GitHub 推送与 CodeBuddy 云端部署能力核验

日期：2026-07-22

状态：已确认

当前链路：

- `scripts/scan.sh` 只执行本地全量扫描、复制 `data/*.json` 到 `web/data/`，并生成 `web/js/data.js`；没有上传或部署命令。
- `scanner/incremental.py` 只重新扫描、同步本地 Web 数据并输出差异日志；没有云端发布步骤。
- `scripts/schedule_scan.sh` 的 crontab 只运行增量扫描，不会部署 CloudStudio。
- Git 远端为 `git@github.com:babachuck/zh_art_res.git`，当前分支 `main`；`git push --dry-run origin main` 成功，说明 Codex 当前环境具备 GitHub SSH 推送权限。
- `gh auth status` 中旧 token 已失效，但不影响当前 Git SSH 推送链路；不应依赖该失效 token 创建 PR 或调用 GitHub API。
- WorkBuddy 历史记录显示云端由环境专用 `workbuddy_cloudstudio_deploy` 能力发布；该工具曾因不可用或缺少 `CS_API_KEY` 而失败。
- 当前 Codex 会话没有 `workbuddy_cloudstudio_deploy` 或 CodeBuddy/CloudStudio 发布工具，只有可部署到另一套 OpenAI Sites 托管的能力，无法据此覆盖现有 CodeBuddy URL。

线上核验：

- 当前线上地址仍可访问：`https://70ab450b1a1c4715872cda73f9690fde.app.codebuddy.work/`。
- 线上 `index.html` 尚无“专家资源”导航和 `experts.js`，说明本地改动没有自动同步到 CloudStudio。
- 当前 `HEAD` 与 `origin/main` 都停留在 `e791df7`，本地存在大量未提交改动；直接推送不会包含这些工作区变更，必须先安全分批提交。

结论：

- Codex 可以直接提交并推送 GitHub，但本次未执行真实推送。
- Codex 当前不能直接更新现有 CodeBuddy/CloudStudio 站点；缺少专用发布接口、脚本和凭据。
- 建议优先建立“GitHub 推送触发 CloudStudio 自动部署”的 CI/CD；备选方案是在仓库中增加只读取环境变量凭据的部署脚本。凭据不得写入仓库。

## 优化待办

| ID | 优先级 | 状态 | 待修改项 | 建议方案 | 验收标准 |
|---|---|---|---|---|---|
| KEY-001 | P0 | 已完成 | 建筑 key 归一化分散且漂移 | 后端发布映射，前端统一调用 canonicalBuildKey；视图内重复映射已移除 | schema 1 快照只使用后端映射；前端行为测试通过 |
| PARSER-001 | P0 | 已完成 | NPC YAML 动作解析跨行并污染字段 | 已按 Unity YAML 文档和缩进边界解析 | 真实资源 160 个步骤无吞行和伪动作，自动测试通过 |
| ASSOC-001 | P0 | 已完成 | npcComponent 文件名拆分错误 | 已使用已知建筑 key 的最长前缀匹配 | dining_hall_knife_l 和 fishery_fish_cube 测试通过 |
| FURN-001 | P0 | 已完成 | 非家具 Prefab 会进入家具统计 | 已限制 furniture_ 前缀并单独报告异常 | 真实资源 6 个 build_city_ Prefab 未计入家具总数 |
| CONFIG-001 | P0 | 已完成 | 人工建筑/家具注册表与权威配置冲突 | 已按 r4106 核验结果修正 energy_center、iron_ore_plant、plaza、食堂和诊疗室 | 配置测试通过；废弃 refinery 和无依据 town_square 不进入注册表 |
| TEST-001 | P0 | 实施中 | 核心解析逻辑无自动化测试 | 已建立 17 个 Python 测试和 4 个前端行为测试；下一批加入脱敏真实 fixture | 核心回归、schema 和 Web 关联已覆盖，真实 fixture 仍需补齐 |
| SOURCE-001 | P1 | 已完成 | NPC 动作无法追溯来源 | 后端保留 source_prefab/build_id，前端逐序列展示来源和动作 | 看板可定位原始 Prefab；重复动作可以解释来源 |
| FRESH-001 | P1 | 实施中 | 快照可能陈旧但页面只显示扫描时间 | 已写入输入 mtime/配置摘要并显示年龄；下一批增加扫描外轻量状态探针 | 扫描期间变化和超龄快照已告警；扫描完成后的外部变化仍需探针检测 |
| SCHEMA-001 | P1 | 已完成 | 快照字段由多处隐式约定 | 已定义 schema 1 并在生成后执行最小结构校验 | 必需字段缺失或类型错误会在写文件前失败 |
| PATH-001 | P1 | 实施中 | 多处绝对路径及预览根目录错误 | 预览和 CitySimulation 已配置化；下一批迁移脚本解释器及其余机器路径 | 仓库移动后可运行；有效预览不再因错误根目录为空 |
| COUNT-001 | P1 | 已完成 | 增量扫描读取 fgui.packages，实际字段为 modules | 已统一使用 fgui.count，缺失时回退 modules | 自动测试通过 |
| FURN-002 | P1 | 已确认 | living_quarters 的 003_01 等实例后缀被当成家具编号 01 | 区分逻辑家具编号、实例序号和等级模型；按配置 ID/资源路径建立显式关系 | 12 个宿舍实例能归入正确逻辑家具且不制造假缺口 |
| BUILD-LV-001 | P0 | 已确认 | Prefab 文件名后缀和文件数量被误当成建筑业务等级 | 接入 buildLv/modelName/resourcePath，分离 business_levels、visual_stages、physical_prefabs | coal_factory 展示 3 个模型阶段；普通建筑正确显示等级区间和物理文件数 |
| BUILD-LV-002 | P1 | 已确认 | 等级 0 与正式 buildLv 等级混用风险 | 将 0 建模为 unbuilt_state，资源来源需独立追踪 | 0 不进入 buildLv 行数或模型阶段数；页面明确标注“未建造” |
| EXPERT-001 | P0 | 已完成 | 缺少专家资源完成度分页 | 已按职业注册表扫描并逐槽展示，接入驻守建筑映射 | 16 张卡、63 个槽位；当前真实结果 1/63，已找到项标绿 |
| EXPERT-002 | P1 | 待确认 | 专家驻守建筑映射目前由人工需求维护，部分名称与配置 canonical key 不同 | 后续从权威专家/建筑配置表读取业务建筑 ID，同时保留美术 Prefab 映射 | 专家职业、业务建筑 ID、canonical key、Prefab 四层关系可追溯且无人工漂移 |
| DEPLOY-001 | P0 | 已确认 | 本地扫描、GitHub 推送和 CodeBuddy 部署彼此断开 | 建立 GitHub → CloudStudio 自动部署，或提供受控 deploy 脚本/API | 推送 main 后自动发布 web/，线上版本可追溯到 commit，失败不覆盖旧版本 |
| DEPLOY-002 | P1 | 已确认 | CloudStudio 发布依赖环境专用工具和未配置凭据 | 凭据只放密钥管理/环境变量，增加部署前权限检查与部署后 URL 验证 | 仓库不含密钥；无权限时明确失败；线上自动检查专家入口和快照时间 |
| COMPAT-001 | P2 | 待处理 | utils.js 保留 pre-schema 旧快照别名迁移 | 首次发布 schema 1 快照并验证后删除兼容常量 | 前端只消费 snapshot.building_key_aliases，旧错误别名不再存在代码中 |
| SNAP-001 | P1 | 待确认 | 数据文件多份复制，可能出现部分更新 | 临时文件生成并原子替换；一次发布同步 snapshot、trend 和 data.js | 中途失败不会留下新旧混合数据 |
| WEB-001 | P2 | 已确认 | 趋势图横轴宽度错误使用 H 计算 | 使用 W - PAD_L - PAD_R，并处理最大值为 0 | 折线占满绘图区；全零序列不会产生 NaN |
| WIRE-001 | P2 | 已确认 | 规则、健康度、配置缺口和引用分析未接线 | 明确每个模块的产品用途；接入主流程或删除实验代码 | 不再存在看似可用但永远不产出数据的模块 |
| DOC-001 | P2 | 已确认 | README 与当前功能不一致 | 按实际入口、依赖、数据结构和部署方式重写 | 新环境可依据 README 完成配置、扫描和查看 |

## 推荐实施顺序

1. 先建立 TEST-001，锁定现有真实样例。
2. 实施 KEY-001、ASSOC-001、FURN-001，统一关联语义。
3. 实施 PARSER-001 和 SOURCE-001，修复 NPC 行为数据。
4. 建立 SCHEMA-001，再修复 COUNT-001、PATH-001 和 FRESH-001。
5. 最后处理 Web、未接线模块、文档和发布原子性。

## 变更记录

- 2026-07-15：创建台账，补录 A-001、A-002，并完成 A-003 建筑/家具/NPC 关联分析。
- 2026-07-15：完成 A-004 配置机器人核验，冻结权威 canonical key 与家具语义。
- 2026-07-15：完成 A-005 第一批 P0 修复、13 个自动测试和真实资源只读验证；登记后续前端别名、真实 fixture、宿舍实例映射等优化项。
- 2026-07-15：完成 A-006 schema 1、输入新鲜度元数据、前端统一 key、NPC 来源展示及 4 个前端行为测试。
- 2026-07-15：完成 A-007 建筑等级缺失诊断；确认文件名 `lv03` 不是业务等级，登记 BUILD-LV-001/002 数据契约改造。
- 2026-07-22：完成 A-008 专家资源分页、16 类/63 槽位注册表、驻守建筑映射和真实快照发布；登记 EXPERT-002 配置化优化。
- 2026-07-22：完成 A-009 GitHub/CodeBuddy 部署链路核验；确认 Git SSH 可推送但现有 CloudStudio 无 Codex 发布入口，登记 DEPLOY-001/002。
