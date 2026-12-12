# 影视器材数据 + 离线单文件工具

离线单文件影视器材查询工具：机身 / 镜头 / 画幅门数据库 + 计算器。双击 `index.html` 即开，无后端、无网络依赖。
机身 392 台 / 镜头 560 系列（4001 个焦段）/ 13 种标准画幅门。

- **分层导航**：机身＝品牌 → 系列 → 型号；镜头＝品牌 → 系列 → 焦段
- **像场覆盖**：选画幅门，判断镜头像场能否覆盖并给出余量
- **计算器**：存储/录制时长、景深、等效焦距、镜头×机身兼容反查

数据在 `cameras-openspecs.json`、`cameras-proproduction.json`、`lenses-proproduction.json`，由 `build.py` 合并后注入模板生成 `index.html`（与 `filmmaker-app.html` 同源）。

## 许可与署名

本项目数据来自以下开源数据集，按 **CC BY 4.0** 使用；二次分发必须保留署名：

- 镜头与画幅门数据：Data from ProProduction — https://proproduction.app/camera-lens-api （CC BY 4.0）
- 机身记录模式数据：Camera data: OpenSpecs.Video — https://www.openspecs.video （CC BY 4.0）
