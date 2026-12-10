# 验证报告 · 2026-12-10 UTC

目标版本为正式 1.15.3、2026-12-01 发布、原版 checksum `c055`。2026-12-05 首查，2026-12-10 恢复时重查，并在打包前再次查阅官方 Steam 公告与 Steam public build `27028128`。官方论坛直接访问受限。仓库基线是 `origin/main` 的 `3e9eab05b052ceed91b052dacf4a1ee06eb664e4`。 [Steam 公告](https://steamcommunity.com/app/529340/announcements/) · [Steam public 分支记录](https://steamdb.info/app/529340/depots/)

| 等级 | 结果 | 核查范围 |
| --- | --- | --- |
| A 原生文档 | 关键定义已核查 | 精确版引擎文档和原版脚本快照确认法令字段、既有修正、百分比单位、基础费用及国家资格证据。附庸界面中的颁布者语义仍需引擎确认。 |
| B 静态 | 通过 | 脚本解析、允许的字段与修正、条件和作用域引用、本地化键与 BOM、元数据、DDS 压缩与透明通道、ZIP 完整性、逐字比对及可重复打包。 |
| C 逻辑模型 | 通过 | 清、共和及社会主义中国、获承认中央政府、未获承认分裂势力、外国和汉主流外国；目标州、外国分割州、撤销、零 AI 权重与五套项目的静态独立性。脚本谓词在给定作用域下运行，州修正模型以原版 State 附着为前提。 |
| D 真实引擎 | **未验证** | 云工作区无同版游戏。尚需确认加载、图标和双语界面、启撤、基础成本与实际扣费、分割州、附庸州、AI 主动决策与接管、存档重载、错误日志、五 Mod 同时运行及无额外 DLC 环境。 |

执行以下正式包检查，9 个自动化测试通过，ZIP 可解压且 SHA-256 校验通过。Git 差异白名单检查覆盖四个已有项目及各自 ZIP、SHA 文件，包括 `OverseasChineseMobilization/` 的大小写目录。测试不将模拟结果作为引擎结果。 [原生参考与固定快照](NATIVE_SCRIPT_REFERENCE.md)

```sh
python3 -B chinese_frontier_development/tools/package_mod.py
python3 -B chinese_frontier_development/tools/package_mod.py --check
python3 -B chinese_frontier_development/tools/test_mod.py --base 3e9eab05b052ceed91b052dacf4a1ee06eb664e4 --native /tmp/cfd-digests/1.15.3 /tmp/cfd-reference/vanilla_parsed
unzip -t chinese_frontier_development.zip
sha256sum -c chinese_frontier_development.zip.sha256
git diff --check origin/main
```

国家条件检查引擎传入的 Country，州条件检查实际州所有者资格。两项检查独立。附庸界面的颁布国绑定，以及两个同具中国资格的政权形成宗主与附庸时的所有权行为，须通过实机核实。另需观察真实引擎是否在 AI 接管时保留既有法令。 [本地独立与联合验收](../README.md#安装与验收)
