# 影视器材数据 + 离线单文件工具

**`filmmaker-tools.html`** —— 1.6 MB 单文件，双击即在浏览器打开，完全离线。
机身 392 台 / 镜头 560 系列（4001 个焦段）/ 13 种标准画幅门。

- **分层导航**：机身＝品牌 → 系列（ALEXA / VENICE / URSA…）→ 型号；镜头＝品牌 → 系列 → 焦段
- **像场覆盖图**：选门看像场圆能否盖住画幅框，给余量百分比
- **解压预览**（变形镜）：记录门 + 压缩比 → 解压后比例，并判断拍 2.39:1 需要多宽的门
- **计算器**：存储/录制时长、景深、等效焦距、镜头×机身兼容反查（"能拍什么格式"）


基础数据拉取日期：2026-12-04（ProProduction / OpenSpecs，原字段未裁剪）；2026-12-13 起补充了一批缺项条目（机身 193 台、镜头系列 289 个），新增条目同样保留原始字段结构。

## 文件

| 文件 | 内容 | 条数 | 许可 |
|---|---|---|---|
| `lenses-proproduction.json` | 镜头系列 + 每焦段规格 | 560 系列 / **4001 个焦段条目** | CC BY 4.0 |
| `cameras-proproduction.json` | 机身 + 各记录模式的画幅门尺寸（mm） | 301 台 | CC BY 4.0 |
| `cameras-openspecs.json` | 机身 + 传感器 mm + 记录模式 + 码率 + Netflix 认证 + 时间码 | 358 台（含手工补录与 2026-12 补充条目） | CC BY 4.0 |

## 字段速查

### 镜头（ProProduction，`items[]`）
- `make`, `series`, `focals[]`, `mounts[]`, `anamorphic`, `squeeze`, `tags[]`
- `apertures[focal]`：定焦为数值，变焦为 `[广角T, 长焦T, 广角mm, 长焦mm]`
- `specs[focal]`：`t`（[最大, 最小]）、`f_stop`、`close_focus_m`、`weight_kg`、
  `front_mm`、`length_mm`、`image_circle_mm`、`illumination_circle_mm`、`magnification`
- `source` / `source_kind`（manufacturer / rental / rehouser）

### 机身 · 画幅门（ProProduction，`items[]`）
- `brand`, `model`, `resolutions[].gates[]{gate,w,h}`（w/h 单位 mm）
- 用于像场覆盖判断：`image_circle_mm / 2 >= sqrt(w²+h²)/2`

### 机身 · 记录模式（OpenSpecs，`cameras[]`）
- `sensor{widthMm,heightMm,diagonalMm,photosites,pixelPitchUm}`
- `modes[]{mode, width, height, codec, bitDepth, chroma, maxFps, mbps, mbpsByFps, rates[]}`
- `netflixApproved`, `maxFps`, `timecode`, `sources[]`
- 存储计算：`字节/小时 = mbps × 3600 / 8 × 1000²`（mbps 为 Mb/s）

## 许可与署名

- 镜头与画幅门数据：Data from ProProduction — https://proproduction.app/camera-lens-api （CC BY 4.0）
- 机身记录模式数据：Camera data: OpenSpecs.Video (https://www.openspecs.video), CC BY 4.0
- 自用无义务，但保留这两行最省事；若二次分发必须保留。

## 还差的

- 景深公式、等效焦距、覆盖图都靠上面字段 + 公式即可算，不需要额外数据。
- 若想要 13,000+ 支镜头（含老镜头、变形镜），用 Motion Picture Lens Database
  （https://www.robertcmorton.com/lens-database/ ，非商业），无 JSON，需自行抓取。

## 工具的限制（自用够，别当权威）

- 像场判定只看「像场直径 ≥ 门对角线」，不含暗角渐变与裁切余量，临界值（±3%）要实拍验。
- 变形镜的「记录门」是物理门尺寸，2.39 门配 2× 会算出 4.78:1，这是数学正确而非 bug；页内会提示 2.39 需要的门宽。
- 兼容反查优先用机型的画幅门；没有门数据的机型退回传感器全幅，结论偏保守。
- 镜头按「系列 + 焦段」组织，不区分改口厂（GL Optics / TLS / ZerøOptik 单列成独立品牌）。

## 数据清洗记录（2026-12）

- 跨库同名合并：`EOS C400` 与 `C400`、`LUMIX GH5` 与 `LUMIX GH5 (DC-GH5)` 等 17 组由两家数据源写法不同造成的重复，已按「品牌 + 去前缀型号」合并为一条，画幅门与记录模式同时保留。
- 品牌别名：`Blackmagic` → `Blackmagic Design`，`Z Cam` → `Z CAM`。
- Canon 型号统一 `EOS` 前缀（C50 → EOS C50、R1 → EOS R1），系列收敛为 EOS C / EOS R 两条。
- 结果：机身 222 → 217 台（2026-12-06 手工补录 Sony FX5 → **218 台**），品牌 19 → **17 个**，无重复型号。

## 镜头格式列（S35 / 全画幅 / 4433）

规格表新增「格式」列，按**像场 Ø（对角线）**判定，不是按厂商标称：

| 标签 | 判定阈值（球面镜） | 对应门 |
|---|---|---|
| 4433 | Ø ≥ 54.9 | 44×33，对角线 55.0 |
| 全画幅 | Ø ≥ 43.2 | 36×24，对角线 43.3 |
| S35 | Ø ≥ 31.0 | 24.89×18.66，对角线 31.1 |
| S16·M4/3 | 更小 | — |

- 容差 0.1 mm，用于吸收厂商标称差异（例如 31.1 / 31.4 都算 S35）。
- **变形镜单独一套阈值**：按 2.39 门对角线判（S35 26.9 / 全画幅 39.0 / 4433 47.6）。原因：变形镜像场按 2.39 门设计，直接套全门阈值会把 Master Anamorphic 这类低判成 S16。
- 系列级标签由各焦段合并得出，跨档显示为 `S35→全画幅`。
- 当前分布：焦段层面 全画幅 1107 / S35 605 / 4433 232 / S16·M4/3 76 / 无数据 7（共 2027）。
- Ø≥60 的 65mm 画幅镜头（ARRI Prime 65、Cooke Panchro 65/i、Leitz THALIA 65 等）同样标 4433 —— 它覆盖 44×33，但不代表只能用到 4433。

## App 版（CameraKit 风格）

`filmmaker-app.html`：按 CameraKit iOS 的界面语言重做的版本（参考 App Store 官方截图），与 `filmmaker-tools.html`（v1 网页版）并存。

- 结构：底部四项 tab（机身 / 镜头 / 计算 / 收藏）＋ 顶栏 46px 毛玻璃
- 列表：大标题 + 搜索 + 品牌 chips（横向滚动）+ 品牌分组粘性表头；品牌按旗下最新机型年份排序，品牌内按年份倒序
- 详情：品牌色横幅（按品牌取色，自动判明暗字）+ 核心参数胶囊 + 画幅门/记录模式表
- 镜头详情：焦段行（焦段 / T / 最近 / kg / 前径 / 像场Ø / 格式标签），点击焦段跳到像场覆盖
- 收藏：localStorage `ck_fav_v2`，详情页右上角 ☆
- 对比：机身详情 → 对比，A/B 双列参数表
- 构建：`TPL=template-app.html OUT=filmmaker-app.html python3 build.py`
- 已验证：217 台 + 268 系列全量打开 0 报错；390/320px 无横向溢出；桌面 560px 居中

### 层级结构（2026-12 改版）

列表不再平铺全部机型，改为三层钻取：

1. **大类 · 品牌/厂牌**：2 列卡片网格，显示「台数 · 系列数 · 最新年份」；机身 17 个品牌、镜头 39 个厂牌
2. **小类 · 系列**：品牌页顶部按系列数量自适应 —— ≤5 用 chips，>5 用下拉（`全部系列` + 每系列台数/最新年）；未选系列时按系列分组，组头粘性滚动（每个分组包在 `.gsec` 里，保证同时只有一条表头吸顶）
3. **型号/焦段**：行点击进详情

搜索在任一层都可用，且锁定在当前品牌/厂牌内；顶栏返回键逐层后退（详情 → 品牌页 → 品牌网格）。

### 参考机身联动（2026-12）

镜头页顶部可指定一台「参考机身」，之后所有镜头参数围绕它计算：

- 覆盖判定：用该机身所选画幅门的对角线作为「需要像场 Ø」，逐焦段比对 `image_circle_mm`；可切换机身上的任意门（默认取最大门）。
- 镜头列表：行尾显示 `✓ 覆盖` / `部分 n/m` / `差 x.x mm`（原格式标签降为副标题），并提供「全部 / 能覆盖 N」筛选（品牌页内按该品牌计数）。
- 镜头详情：顶部横幅给出结论（覆盖 / 部分覆盖 / 不覆盖 + 机身名），「核心」显示机身门需求 Ø，焦段行逐行给出判定；像场覆盖图叠加机身门（黄色）与传感器轮廓（灰色虚线）。
- 计算页：存储默认选中该机身，景深与等效焦距默认使用它的门（下拉首项 `★`）。
- 机身详情：「设为参考机身」「能用的镜头」一键把该机身为基准并跳到镜头页。

数据来源说明：判定用机身画幅门尺寸取自 ProProduction（gate w/h），不做插值；某机身无门数据时退回传感器全幅。

## 手工补录机型（官方数据，非两库收录）

- **Sony FX5**（2026-12-06 补录）：OpenSpecs / ProProduction 截至 2026-12-06 均未收录。条目按 OpenSpecs schema 手工录入，来源：Sony 官方规格页、Sony《Recording Formats FX5》海报 PDF、Help Guide、Netflix 认证（CineD）、Catalyst Browse 实测码率（tecstaff.jp）、Luminxel。X-OCN 逐模式码率官方未公布，仅 5K OG 有实测（LT 1800 / C1 1600 / C2 1100 Mb/s）；5K120 / 4K240p 为固件 V2.0（计划 2027-08 后）。录入脚本 `add-fx5.py`，改前备份 `*.bak-fx5`。
