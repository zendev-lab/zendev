---
zfp: 10
title: "提案、契约与规格的工程文档集合"
type: Feature
authors:
  - "zrr1999"
created: 2026-10-25
supersedes: []
---

# ZFP-0010: 提案、契约与规格的工程文档集合

## 摘要

以 `zendev document check` 和 `zendev-document` 发行包取代原有 proposal 入口，将检查机制扩展到提案、契约与规格。三类文档共享解析、schema、结构、引用、定义归属、历史与索引机制，在统一配置中集中声明多个集合，各集合独立拥有内容规则、编号和生命周期。跨集合引用使用明确的集合身份，区分设计依据、行为约束、依赖与替代。本次为破坏性更新，不保留旧命令、配置、Python 命名空间或索引格式的兼容层。

## 动机

现有 `ProposalConfig` 为一次检查定义一个目录、编号前缀、schema 和索引。不同 `type` 可以选择不同模板，但仍共享这套身份与关系空间。关系解析器只识别当前前缀，索引中的整数边也以同一提案集合为前提。把契约和规格仅作为新 `type` 加入，可以更换章节要求，却不能让它们独立编号或明确表达跨集合引用。

提案、契约和规格都需要元数据、可引用身份、正文结构与可追踪变更。为三种用途各写一个校验器会重复解释 Markdown、关系和修复安全规则。另一方面，强制三者使用提案生命周期，会混淆设计理由、当前承诺和行为描述。

[ZFP-0006](./ZFP-0006-domain-architecture.md) 已明确共享基础与领域策略的责任，以及校验、修复计划和写回边界；[ZFP-0004](./ZFP-0004-numeric-proposal-index.md) 定义了单集合的数值身份；[ZFP-0005](./ZFP-0005-proposal-repairs.md) 定义了机械检查与确定性修复。本提案沿用这些机制，重新定义工程文档的公开入口、配置和身份范围，消费仓库一次迁移到新模型。

## 设计

### 三类文档的边界

| 类别 | 回答的问题 | 负责的内容 | 不承担的结论 |
| --- | --- | --- | --- |
| 提案 `proposal` | 为什么改变，为什么选择这个方案？ | 问题、约束、备选方案、取舍和预期影响 | 文本入库不自动表示采纳、实现或发布 |
| 契约 `contract` | 边界双方必须遵守什么？ | 责任、输入输出、前置与后置条件、不变量、错误语义和兼容性承诺 | 不要求规定所有内部实现步骤 |
| 规格 `specification` | 在具体条件下，系统应如何表现？ | 行为规则、状态转换、边界条件、示例与验收标准 | 有规格和示例不等于实现已经通过验证 |

契约可以出现在规格中。只有在它需要独立引用、维护或由多个规格共同遵守时，才值得拆成独立文档；拆出后，其承诺以契约为权威，规格引用并细化它，避免复制另一份可独立漂移的保证。

三类文档没有一一对应或强制流水线关系。一份提案可以影响多个契约与规格；已有决定下的规格补充不必另写提案；已有系统也可以直接补充契约。是否需要新的设计决定，沿用消费仓库自身的治理规则，校验器不从文档类别或改动规模推断。

集合是共享一套策略与身份空间的文档组，类别是集合的用途。一个仓库可以有多个同类别集合，例如协议契约与存储契约。集合名、前缀、章节、作者格式、状态及允许的关系均由仓库声明，不根据目录名或自然语言猜测。

### 共用机制与规则所有者

沿用现有应用流程：读取同一次源快照，解析文档，检查实际状态，规划候选修复，检查候选，生成变更计划，再由显式写回入口应用。多集合编排持有整个检查范围内的配置、文档、schema 引用、模板、链接目标与 Git 基线，不能让关系检查与索引各自读取不同版本。

| 机制 | 共用的行为 | 集合拥有的策略 |
| --- | --- | --- |
| 身份与元数据 | 编号唯一、文件名及 H1 一致、JSON Schema 验证 | 前缀、编号字段、schema、标题模式 |
| 正文结构 | 基于 Markdown 事实检查标题、摘要、草稿标记和章节 | 模板、章节顺序、非空与占位符要求 |
| 关系与引用 | 解析身份、检查目标和边约束、生成反向关系 | 字段、允许目标、关系角色与无环要求 |
| 定义归属 | 声明与锚点一致、同一身份空间内当前所有者唯一 | 定义字段、ID 模式和锚点前缀 |
| 历史 | 对照显式 Git 基线检查记录保护与状态迁移 | 是否启用、状态表与有依据的例外 |
| 索引与修复 | 确定性投影、漂移检查、候选复验与写回保护 | 索引字段、路径和允许的机械修复 |

`zendev-core` 继续只拥有配置发现、源位置、诊断、源快照与 Markdown 事实。集合身份、关系、生命周期和修复安全规则属于工程文档应用，不放进 core。文档类别不提供一套隐含的状态表或固定章节；仓库的 schema、模板与集合策略是这些规则的唯一来源。

自动修复只使用可确定的事实，不生成契约承诺、规格正文、验收结果或语义关系。普通引用不能自动补成依赖，关系错误也不能通过删除引用或改编号消除。

### 公共入口与发行边界

公开命令统一为 `zendev document check`，独立命令为 `zendev-document check`。`document` 描述受检查的工程文档，提案只是其中一种用途。移除 `zendev proposal` 与 `zendev-proposal` 命令，不建立别名或按旧配置分派的兼容入口。

工程文档领域由 `zendev-document` 发行包和 `zendev.document` Python 命名空间拥有，替换 `zendev-proposal` 与 `zendev.proposal`。现有解析、图、历史、索引、修复与事务实现迁入新领域后共享，不复制三套实现。根发行包改为依赖同版本的 document 组件；core、message、evolution 与 log 的责任保持各自既有边界。

新 Python 模型以 `DocumentConfig` 表达仓库配置、`CollectionConfig` 表达集合策略、`DocumentKey(collection, number)` 表达编号身份、`Document` 表达带归属集合的源文档。校验、索引和修复应用接收同一个多集合状态，不能把某个集合的整数键直接当成全仓身份。`load_config`、`validate_repository`、`build_index`、`expected_index_text`、`check_project`、`plan_changes` 与 `apply_plan` 统一从 `zendev.document` 导出，分别承担加载、校验、投影与应用流程，CLI 不拥有这些领域规则。

移除原 `ProposalConfig`、`ProposalDocument` 等旧导入入口，不提供转发模块。未编号草稿通过所属集合与源路径区分，不伪造 `DocumentKey`。本文不要求把共享事务或 Markdown 事实放进新的通用框架。

检查保留已有参数所表达的操作，并统一应用于全部配置集合：

```shell
zendev document check
zendev document check --config zendev.toml --format json
zendev document check --base-ref origin/main
zendev document check --diff
zendev document check --fix --select h1,marker,defines
```

`--config` 显式选择一份统一配置；`--base-ref` 或 `DOCUMENT_BASE_REF` 指定本地 Git 基线；`--format` 接受 `human|json|github`。`--fix`、`--diff`、`--select` 与 `--partial` 沿用机械修复的操作含义，`--select` 选择修复规则，不选择集合。退出码仍以 `0` 表示有效、`1` 表示内容或索引无效、`2` 表示配置或环境错误。

### 集中声明多个集合

只使用 `zendev.toml` 或 `pyproject.toml` 的 `[tool.zendev]` 作为统一配置来源。自动发现继续选择调用目录向 Git 根方向的最近配置，显式 `--config` 不与其他来源合并；同目录两种统一来源冲突、无关 pyproject、符号链接入口及 worktree 边界的处理沿用统一发现机制。所有资源路径相对选定配置入口的目录解析，解析后必须留在该根目录内。

配置顶层 `version = 1` 仍表示统一 TOML 载体的版本；文档策略改为 `[document]`，不再接受 `[proposal]` 或专用 `proposal.toml` 布局。下面是一份包含三类集合的配置示例，其 schema 与模板由消费仓库提供：

```toml
version = 1

[document.index]
version = 3
path = "documents-index.json"

[document.collections.proposals]
kind = "proposal"
prefix = "PRP"
number_field = "number"
documents_dir = "proposals"
schema = "schemas/proposal.schema.json"

[document.collections.proposals.templates]
Decision = "templates/proposal.md"

[document.collections.proposals.index]
fields = ["number", "title", { name = "path", source = "path" }]

[document.collections.contracts]
kind = "contract"
prefix = "CTR"
number_field = "number"
documents_dir = "contracts"
schema = "schemas/contract.schema.json"

[document.collections.contracts.templates]
Boundary = "templates/contract.md"

[document.collections.contracts.graph]
fields = ["rationale"]

[document.collections.contracts.graph.targets]
rationale = ["proposals"]

[document.collections.contracts.defines]
field = "defines"
anchor_prefix = "term-"
id_pattern = "[a-z][a-z0-9]*(?:-[a-z0-9]+)*"

[document.collections.contracts.index]
fields = [
  "number",
  "title",
  "rationale",
  "defines",
  { name = "specified_by", source = "inverse", key = "specifications:conforms_to" },
]

[document.collections.specifications]
kind = "specification"
prefix = "SPC"
number_field = "number"
documents_dir = "specifications"
schema = "schemas/specification.schema.json"

[document.collections.specifications.templates]
Behavior = "templates/specification.md"

[document.collections.specifications.graph]
fields = ["conforms_to"]

[document.collections.specifications.graph.targets]
conforms_to = ["contracts"]

[document.collections.specifications.index]
fields = ["number", "title", "conforms_to"]
```

在 pyproject 中，`version` 位于 `[tool.zendev]`，其余表统一加 `tool.zendev.` 前缀，两种载体解释为相同策略。根级只接受 `document.index` 与 `document.collections`；前者必须提供 `version = 3` 与 `path`，后者至少声明一个集合。每个集合必须声明 `kind`、`prefix`、`number_field`、`documents_dir`、`schema`、非空模板映射与索引投影字段。`kind` 接受 `proposal|contract|specification`，用于表达用途，不暗含生命周期。

各集合可独立配置 `title_field`、`type_field`、`status_field`、`number_width`、`metadata_title`、文件名模式，以及既有的草稿、摘要、章节、链接、定义、图、历史与修复规则。默认标题和类型字段仍为 `title` 与 `type`，编号宽度为 4，标题模式为 `plain`；状态字段名默认为 `status`，字段名本身不启用状态检查。其余机械规则沿用 [配置参考](../docs/reference/configuration.md) 中的含义，改变的身份、图状态与索引规则以本文为准。策略不从另一个集合继承，也不引入全局默认策略表。

`graph.targets` 的键必须属于该集合的 `graph.fields`，值是非空的、已声明集合名列表。省略某个字段时，其允许目标仅为源集合；跨集合引用必须显式声明允许范围。关系字段也必须由源 schema 允许，并对原始数组类型与元素格式负责。角色字段与额外无环字段必须属于 `graph.fields`，冲突角色、未知目标和非法状态设置是配置错误。

聚合索引的路径与版本只在 `document.index` 中配置；集合的 `index` 只配置 `fields`，不再配置路径、版本或 `entries_key`。投影继续使用字符串 shorthand 及 `metadata|path|inverse` 来源；新格式的 inverse `key` 必须写为 `source-collection:source-field`，指向真实关系字段，且该字段必须允许当前集合作为目标，否则是配置错误。示例中的 `specified_by` 因而只收集规格集合的 `conforms_to`。

文档目录与草稿目录不得在集合间重叠、包含或经符号链接指向同一范围。一份源文档恰好归属一个集合；schema 或模板可以复用，但文档规则始终由其所属集合决定。索引不得覆盖任何配置、源文档、schema 或模板。未知键、错误类型、字段角色冲突与路径别名冲突在写回前报错，不通过覆盖顺序解释。

集中声明使身份注册、允许关系和资源快照都来自一份根配置。集合独立配置再由根文件聚合的方案会增加路径基准、重复定义与合并顺序，本次不引入该入口。这里集中的是策略声明，schema、模板与文档内容仍是独立的仓库文件。

### 身份与跨集合引用

每份编号文档的内部身份为 `(collection, number)`。编号仅在集合内唯一，路径与标题不参与身份；文件改名不会建立新记录。集合名是稳定的机器标识，使用 `[a-z][a-z0-9]*(?:-[a-z0-9]+)*`；改集合名属于身份迁移，不是普通目录整理。首版沿用数值编号与现有文件命名约束，不同时增加自由字符串主键。

新模式使用 `collection:PREFIX-NNNN` 表示限定引用，例如 `contracts:CTR-0001`。前缀和编号宽度由目标集合配置解释，前缀不得包含命名空间分隔符 `:`。整数和不带集合名的规范编号只指向源集合，不跨集合搜索，也不因为其他集合恰好具有相同前缀而猜测目标。不同集合可以复用前缀和数值编号，限定引用仍无歧义。

关系字段中的目标必须是已发现的编号文档，未编号草稿和外部 URL 不能充当图节点。未知集合、缺失目标、错误前缀、重复边、自边或不被该关系允许的目标集合均返回定位诊断。外部材料可以通过普通 Markdown 链接引用，不进入仓库内关系图。

关系的字段名由仓库选择，用途具有明确区别：

| 关系用途 | 含义与检查 |
| --- | --- |
| 普通关联 | 只要求目标有效且属于允许的集合；可用于 `rationale` 等设计依据，不隐含依赖或采纳 |
| 约束声明 | 源文档声明自己受目标文档约束；例如规格的 `conforms_to` 指向契约，不表示工具证明了符合性 |
| `requires` | 源文档依赖目标；对全部集合中具有此角色的边检查有向环 |
| `amends` / `supersedes` | 沿用修订和替代的现有约束，首版仅允许同集合目标 |

`rationale`、`conforms_to` 是示例仓库选择的字段名；两者在机制上都是检查目标完整性的普通关系，不新增一个推断自然语言符合性的检查器。允许目标集合由源集合策略明确声明。普通关联和约束关系不自动成为依赖，也不继承 `requires` 的状态与编号顺序规则。若同一目标确实同时是约束和依赖，应在两个字段分别声明。

新模式的 `graph.accepted_status` 无隐含默认值。只有源集合显式声明该值，且源文档处于该状态时，才对其全部传递依赖检查目标状态：目标集合也声明了 `accepted_status` 时按目标集合的值比较，未声明时只要求目标文档有效。这样可以让 `Stable` 规格依赖 `Active` 契约，而不把两者强制改成 `Accepted`。声明 `amends_field` 时必须同时明确 `accepted_status`；声明 `supersedes_field` 时还必须明确不同的 `superseded_status`，沿用现有修订与替代检查。历史迁移表不自动替代这些图策略。

`requires_earlier` 只能用于允许目标全部位于源集合的依赖字段；允许跨集合目标时启用它是配置错误，跨集合的数字大小不具有先后含义。额外的 `acyclic_fields` 首版也只用于集合内字段；跨集合的环通过各集合的 `requires_field` 所构成的联合依赖图检查，即使这些字段名字不同也不能漏检。

正文引用继续复用 Markdown 解析事实：普通正文中的规范身份、内容恰为单个身份的行内代码，以及指向已发现文档的本地链接可以形成文档引用。代码块、复合代码示例、HTML 注释和外部链接及其标签不形成仓库内引用。链接以实际目标为准，片段还需通过本地锚点检查。

正文提到另一份文档，不自动表示依赖。需要直接依赖声明的仓库可以按源集合显式启用 `graph.require_declared_references`；启用后，每个非自身的正文引用都必须在该集合配置的依赖角色字段中直接出现，`rationale` 或 `conforms_to` 不代替依赖声明。自身引用不要求自依赖，关系字段仍禁止自边。未启用时仍检查显式身份的目标有效性，但不要求把每次提及都声明为依赖。

概念定义的身份为 `(collection, concept-id)`。重复当前所有者在同一集合内报错；跨集合的同名术语不自动合并。需要共享术语时，仓库选择一个权威集合，并通过目标文档的显式锚点引用。定义所有权只沿同集合的有效替代链转移。

### 索引、历史与写回

跨集合关系不能输出为没有命名空间的整数，否则不同集合中的编号 `1` 会混为同一个目标。新模式使用聚合索引版本 3，条目仍以集合内的整数编号作为主键，关系统一投影为 `{ "collection": "contracts", "number": 1 }`，不把显示前缀再作为第二份身份存储。以上述配置投影三个示例，得到：

```json
{
  "version": 3,
  "collections": [
    {
      "name": "contracts",
      "kind": "contract",
      "number_field": "number",
      "documents": [
        {
          "number": 1,
          "title": "快照发布契约",
          "rationale": [{ "collection": "proposals", "number": 1 }],
          "defines": ["snapshot-publication"],
          "specified_by": [{ "collection": "specifications", "number": 1 }]
        }
      ]
    },
    {
      "name": "proposals",
      "kind": "proposal",
      "number_field": "number",
      "documents": [
        {
          "number": 1,
          "title": "快照发布采用显式版本比较",
          "path": "proposals/PRP-0001-snapshot-revision.md"
        }
      ]
    },
    {
      "name": "specifications",
      "kind": "specification",
      "number_field": "number",
      "documents": [
        {
          "number": 1,
          "title": "快照发布行为",
          "conforms_to": [{ "collection": "contracts", "number": 1 }]
        }
      ]
    }
  ]
}
```

每个集合记录 `number_field`，使消费者能够找到该集合条目的数值主键，而不依赖额外加载配置。各集合独立配置 metadata、路径与反向关系投影；编号字段必须按原名恰好投影一次，不能省略或重命名。反向关系明确指定源集合与源关系字段，不能把不同集合中恰好同名的字段混为一个关系。普通 metadata 数组保持原值；只有声明为关系的字段执行目标归一。未编号草稿继续校验，但不进入索引或成为关系目标。

集合按名称排序，文档按数值编号排序，关系目标按集合名与数值编号排序，字段按配置顺序输出。JSON 使用 UTF-8、两空格缩进与一个末尾换行。检查只产生这份聚合索引，不同时维护另一份权威关系登记表；仅有一个集合时也使用版本 3，不保留版本 2 的生成或读取模式。

历史比较以显式 Git 基线为准，加载基线与当前配置所描述的集合身份和路径，不能只按当前目录查找旧文件而漏掉目录移动或整个集合删除。整个集合移除时，按该集合的基线记录保护策略判断删除，不因当前配置缺失而跳过。没有基线时不声称完成历史检查。检查仍受各集合的记录保护、初始状态、迁移表与明确例外控制；不根据文档类别添加状态。

Git 基线同样只接受新的 document 配置，不保留旧 proposal 格式的历史解析器。首次迁移需要单独评审配置、集合身份与索引的转换，在迁移提交上完成当前快照检查，并以该提交作为后续历史检查的起点；该次检查不得宣称已验证旧新格式间的状态迁移。已有 Git 历史保留，但工具不猜测旧新身份映射。新格式内的普通路径移动可以保留身份，移除、复用或改变身份则按历史策略报告。

首版多集合检查以根配置声明的全部集合为一次运行单位，不提供只检查或修复一个集合的隐式快路径。配置错误或文档、关系、历史错误均阻止默认写回。修复计划纳入全部受检查输入，写入前再次校验快照；所有源文件与聚合索引都通过同一个写回边界。

沿用 [ZFP-0005 的修复安全规则](./ZFP-0005-proposal-repairs.md)：预览不写入；默认整体合法才写；显式部分修复仍不能引入身份、schema、关系、定义归属或历史错误，有剩余错误时不更新索引；普通写入失败尝试回滚，并准确报告残留。跨集合编排不增加跨文件系统崩溃原子性的承诺。修复可以规范化已经明确的目标表示，但不能把缺少集合名的跨集合意图猜成具体目标。

### 方案取舍与本次范围

仅增加三个 `type` 的方案可以复用现有模板选择，适合本来就共享同一编号、schema 和生命周期的文档；它不足以表达本提案要求的独立集合。为每类文档各实现一个检查器可以独立演进，却会重复 Markdown、关系和修复语义，使同一类错误在三个入口表现不同。

本提案采用一套工程文档机制和多个策略集合。首版覆盖三类用途、编号身份、集合内及跨集合关系，以及一次完整检查与修复；保留消费仓库规则的所有权。旧接口适配层会让同一领域持续承担两套命名、布局与索引语义，本次选择一次破坏性迁移。自由字符串主键、跨仓库关系、跨集合替代或定义转移、任意插件执行、自然语言符合性判断及测试结果自动认证均不在本次范围内。

### 三类文档示例

以下三个文档属于同一个假想仓库，演示一项设计理由如何关联到契约与规格。它们是本提案内的示例，不是 Zendev 已发布的配置或功能，也不代表其示例系统已经实现。仓库为 `Decision`、`Boundary` 和 `Behavior` 分别提供与所示 H2 一致的模板；对应 schema 要求整数 `number`、非空 `title` 和匹配的 `type`，并约束示例中的关系数组。

#### 提案：选择版本比较的理由

路径为 `proposals/PRP-0001-snapshot-revision.md`。提案记录选择与备选方案，将可观察保证交给契约维护。

```markdown
---
number: 1
title: "快照发布采用显式版本比较"
type: Decision
---

# PRP-0001: 快照发布采用显式版本比较

## 问题

两个调用者可能读取同一版快照并分别修改。无条件覆盖会使后完成的请求丢失另一个请求的更新。

## 方案与取舍

发布时提交读取到的版本，由发布入口比较当前版本；版本相同才接受更新。
无条件覆盖不能识别过期修改，文件修改时间又可能受到时间精度与外部整理影响。
显式版本需要调用者处理冲突，但可以给出可重复验证的行为。

## 影响

调用者遇到版本冲突后应重新读取并决定如何合并，不自动重试覆盖。
具体成功与失败保证由快照发布契约维护。
```

#### 契约：发布入口必须提供的保证

路径为 `contracts/CTR-0001-snapshot-publish.md`。`rationale` 是设计依据，`defines` 指明概念的权威归属。

```markdown
---
number: 1
title: "快照发布契约"
type: Boundary
rationale: ["proposals:PRP-0001"]
defines: ["snapshot-publication"]
---

# CTR-0001: 快照发布契约

## 边界

调用者通过 publish_snapshot(expected_revision, content) 提交更新。
所有参与并发发布的写入者必须使用此入口；外部直接改写存储不在该保证内。

<a id="term-snapshot-publication"></a>

## 保证

存储操作正常、内容有效且期望版本等于当前版本时，发布成功并使版本加一。
版本比较与发布构成一个不可分割的操作；两个持有相同期望版本的并发发布最多一个成功。
读取者只能看到某个完整版本，不能看到一部分新内容和一部分旧内容。

## 失败与兼容性

无效内容优先返回 invalid_content；内容有效但版本不匹配时返回 revision_conflict，两者均不改变当前快照。
发布前发生存储错误返回 storage_error，并保留原快照。
版本比较规则、错误含义和完整读取保证的改变需要按仓库治理规则评审。
```

#### 规格：具体条件下的行为与验收

路径为 `specifications/SPC-0001-snapshot-publish.md`。`conforms_to` 声明受契约约束，规格将错误条件和并发保证展开为可验收行为；测试仍需独立执行。

```markdown
---
number: 1
title: "快照发布行为"
type: Behavior
conforms_to: ["contracts:CTR-0001"]
---

# SPC-0001: 快照发布行为

## 输入与状态

初始快照为版本 7、内容 A。请求包含 expected_revision 与候选内容。未特别说明时，存储操作正常。
先校验候选内容；有效请求才参与版本比较和发布。

## 行为

| 条件 | 结果 | 发布后的快照 |
| --- | --- | --- |
| 内容无效，期望版本为 7 | invalid_content | 版本 7、内容 A |
| 内容无效，期望版本为 6 | invalid_content | 版本 7、内容 A |
| 内容有效，期望版本为 6 | revision_conflict | 版本 7、内容 A |
| 内容 B 有效，期望版本为 7 | 成功 | 版本 8、内容 B |
| 内容 B 有效，期望版本为 7，发布前存储失败 | storage_error | 版本 7、内容 A |

## 验收

在不注入存储错误的条件下，以两个独立调用者同时发布不同的有效内容，二者的期望版本均为 7。
应恰好一个成功、另一个返回 revision_conflict，最终版本为 8，内容等于成功者的完整输入。
持续读取时，每次结果必须等于某个已发布的完整快照。
错误注入用例应验证发布前失败保留版本 7 与内容 A。
测试位置与实际运行结果由实现变更提供，不在此文档中虚构通过记录。
```

### 检查输出与证据边界

复用通用诊断的 `code/message/path/line/hint/fixable` 字段与 `schema_version = 1` 的 JSON envelope。工程文档诊断统一使用 `document.*`，共享配置发现仍可返回 `config.*`；不输出旧 `proposal.*` 别名。位置来自实际源文件，所有诊断排序与候选修复报告都覆盖完整集合范围。

摘要按集合报告已编号文档和未编号草稿数量，并给出总数与聚合索引状态；不再输出 `formal_proposals`。例如：

```json
{
  "schema_version": 1,
  "command": "check",
  "ok": true,
  "diagnostics": [],
  "summary": {
    "collections": {
      "contracts": { "documents": 1, "drafts": 0 },
      "proposals": { "documents": 1, "drafts": 0 },
      "specifications": { "documents": 1, "drafts": 0 }
    },
    "documents": 3,
    "drafts": 0,
    "index": "up-to-date"
  }
}
```

未编号草稿与处于生命周期 `Draft` 状态的编号文档仍是不同概念，后者计入 `documents` 并进入索引。JSON envelope、统一配置载体和聚合索引分别版本化，三个版本号不互相替代。

检查器可以确认这些文档的类型、结构、身份、关系目标和定义归属满足配置。它不能从自然语言判断规格是否完整实现了契约，也不能因 `conforms_to` 存在而宣告测试通过。

需要关联测试或证明时，仓库可以用 schema 约束普通元数据并用本地链接连接证据。首版不运行任意检查插件、不执行文档中的命令，也不从测试文件存在推断验证成功。证据的适用版本、实际执行与结论仍由对应验证流程负责。

## 兼容性

本次为破坏性更新。消费仓库升级到实现本提案的发行版本时，必须同时迁移依赖、配置、命令、hook 与索引消费者：

| 原入口或格式 | 新入口或格式 |
| --- | --- |
| `zendev proposal check` / `zendev-proposal check` | `zendev document check` / `zendev-document check` |
| `zendev-proposal` 发行包及 `zendev.proposal` 导入 | `zendev-document` 发行包及 `zendev.document` 导入 |
| `[proposal]` 与其辅助表 | `[document.collections.<name>]` 与集合辅助表 |
| 专用 `proposal.toml` | `zendev.toml` 或 `[tool.zendev]` 中的集中声明 |
| 单集合版本 2 索引、整数关系边 | 版本 3 聚合索引、含集合名的结构化关系边 |
| `zendev-proposal-check` hook | `zendev-document-check` hook |
| `PROPOSAL_BASE_REF` | `DOCUMENT_BASE_REF` |
| `proposal.*` 诊断及 `formal_proposals` 摘要 | `document.*` 诊断及集合化摘要 |

移除旧命令、Python 转发、专用配置发现与解析、旧索引生成及旧字段别名。旧配置、配置中声明的索引版本 2 和旧基线格式必须返回明确错误；不得因为配置不合法而静默选择另一条执行路径。单集合消费仓库也必须声明一个集合，不另设简写模式。`--fix` 处理新格式的机械错误，不转换旧源配置。

已有生成文件若仍是版本 2，当前状态检查应报告索引漂移，不读取其中的旧关系来补全数据。只有新配置和源文档已经有效时，`--fix` 才可以完全根据新状态重建版本 3 文件；这属于生成物重建，不是旧索引解析模式。

迁移时为原文档选择集合名，保留原编号、前缀、正文与相对目录，把策略移入该集合，并为关系添加允许目标范围。`graph.accepted_status` 的旧默认值在新模式中消失，依赖该状态门禁的仓库必须显式声明；需要共享定义所有权的文档应留在同一集合。声明新的聚合索引路径，使用新命令生成索引，更新全部读取者后移除旧生成文件；迁移指南给出显式转换步骤，不让运行时继续兼容旧输入。

新的格式写入后，回滚需要恢复迁移前的仓库文件及对应工具版本，不能把新索引交给旧工具解释。历史发行物与 Git 历史不删除；旧 proposal 发行包停止跟随新版本发布。消息与 evolution 的独立工作流不因本次更新重命名。

统一配置中的旧 `[proposal]` 表属于非法顶层键，不能期望其他命令忽略它；共用该配置的消息流程也需要先完成配置迁移。独立消息策略与 evolution 文档规则本身不变。

本提案替换 [ZFP-0003](./ZFP-0003-cli-surface.md) 的提案命令、ZFP-0004 的单集合索引格式，以及 ZFP-0006 的提案发行边界和专用配置承诺；这些记录中的其他领域决定仍有效，因此不把整份旧提案声明为已被替代。

本提案记录设计，不修改工具实现，不迁移其他消费仓库。合并本文不表示工程文档能力已经采纳、实现或发布；实现变更依照仓库流程另行提交。

## 验证

后续实现应把本文三个示例组成真实的消费仓库 fixture，用仓库自带的 schema 和模板检验有效输入，并从可观察行为验证失败边界。验收至少覆盖三类文档的独立编号、跨集合目标解析、未知集合与目标、错误前缀、允许目标范围、重复边、自边、跨集合依赖环，以及同集合替代链与定义归属。

正文引用应区分普通提及、显式依赖、约束关系和代码示例。相同编号或前缀出现在不同集合时，不能把引用解析到错误目标；相同文件改名仍保持身份。跨集合数字大小不能用于判定依赖先后，外部资料不能进入本地关系图。

文档与索引的只读检查不得写入；候选整体无效时默认不写回；修复不得猜测语义关系、承诺或验收结果。多集合运行应覆盖输入变化、普通写入失败与回滚失败，证明诊断和残留文件清单准确，成功修复再次运行无变化。原先有意义的单集合内容、Markdown 与修复用例迁入一个集合运行，不能通过保留旧解析分支让旧接口测试继续通过。

统一 TOML 与 pyproject 配置应得到相同的集合模型、诊断与索引。覆盖目录重叠、共享模板、未知集合、非法角色、状态门禁、跨集合无环检查、全仓索引漂移及 inverse 源字段限定。关系存在错误时，CLI 与 Python 索引入口均拒绝生成或写回。

破坏性边界需要通过真实消费入口验证：旧命令、旧配置和配置中声明的索引版本 2 被拒绝；旧生成文件报告漂移，源状态有效时可重建为版本 3。独立安装 document 组件后，统一与独立命令均可检查多集合 fixture；新根发行包不依赖旧 proposal 组件，wheel 不携带 `zendev.proposal` 模块；新 hook 使用新命令，旧环境变量不会被回退读取。基线为新格式时验证目录移动、集合删除、记录保护与状态迁移；基线为旧格式时应明确失败。
