# 中华开拓 / Chinese Frontier Development

**Mod 1.0.0** · **Victoria 3 正式版 1.15.3**（2026 年 12 月 1 日发布，原版 checksum `c055`，2026 年 12 月 10 日 UTC 核查）。独立州级法令，支持简体中文和英文，无额外 DLC、前置 Mod 或外部运行依赖。技术依据为 1.15.3 引擎生成文档及同版原版脚本快照。 [原生脚本参考](docs/NATIVE_SCRIPT_REFERENCE.md)

| 法令 | 所选州的原生修正 | 基础权威力 |
| --- | --- | --- |
| 移民实边 / Frontier Settlement | 移民吸引力 +200% | 50 |
| 文教归化 / Cultural Integration | 文化同化速度 +1000% | 50 |

中国国家定义 `cd:CHI` 及被原版指认为中国中央政府的政权可用。大清、共和或社会主义政体只要符合该国家资格即可使用。两个法令各自生效，无科技、年代、次数或冷却门槛。AI 主动选用权重为零。已整合、未整合和海外州使用原版法令规则。权威力按原版持续扣用，原版费用修正仍适用。撤销由原版法令系统解除对应州修正。

移民实边提高市场内迁移使用的吸引力，实际迁入仍取决于迁移法律、资格和市场。同化只改变符合原版条件的 POP 的同化速度。文化故乡、接纳等级、当地文化构成及原版同化目标规则仍适用。未整合州同化较慢。Mod 不改主流文化名单，也不增加文化接纳或宗教改信。 [设计与限制](docs/DESIGN.md)

## 安装与验收

1. 将 ZIP 中的 `chinese_frontier_development/` 解压到 Victoria 3 的用户数据 `mod/` 目录。Windows 通常为 `Documents/Paradox Interactive/Victoria 3/mod/`。确认 `chinese_frontier_development/.metadata/metadata.json` 存在，再在 Paradox Launcher 中将中华开拓加入一个新播放集并启用。若未显示，重启 Launcher 并检查用户数据位置及嵌套层级。
2. 暂时仅启用中华开拓，从主菜单确认游戏版本为 1.15.3，开一个大清测试档。用政治视角的法令菜单找到两项法令，核对中文或英文名称、图标和基础权威力 50。记录各州已有费用修正。
3. 在广东的大清地块逐个启用并核对两项州修正。同一州可尝试同时启用两项。以广东葡萄牙地块和未施令的另一个大清州对照。查看人口界面的文化资格、宗教和职业，留意本来就会发生的人口流动。
4. 保存测试档，退出再重载，检查两项法令、权威支出与对应修正。逐个撤销，再次保存并重载，确认各自的修正均已消失。检查用户数据目录的 `logs/error.log` 是否有 `cfd_` 或法令、DDS 相关错误。
5. 用独立测试档验证共和/社会主义中国、原版指定的中央政府和不具资格的外国。对附庸州先用拥有 Vassalization III 的原版普通法令验证界面允许施令，再分别用外国宗主→中国附庸、中国宗主→外国附庸测试，记录发布方、州所有者及谁支付权威力。若测试档中两个不同政权均具中国资格且形成宗主与附庸关系，也用普通界面复查此组合。用另一个档观察 AI 接管后已有法令及 AI 自行颁布的情况。
6. 用另一个播放集同时启用仓库中五个 Mod 并重复步骤 2 至 4。也可用双 Mod 独立档让兰芳通过《动员侨民》取得汉主流文化，再检查兰芳仍无两项法令资格。

云环境未安装真实 1.15.3 引擎。实机加载、AI、附庸州及存读档列在验收范围。 [验证报告](docs/VALIDATION.md)

## 测试与打包

从仓库根目录运行。开发工具需要 Python 3.10 或以上。仓库隔离测试使用中华开拓加入前的固定提交，合并后仍可复查。

```sh
python3 chinese_frontier_development/tools/test_mod.py --sources-only --base 3e9eab05b052ceed91b052dacf4a1ee06eb664e4
python3 chinese_frontier_development/tools/package_mod.py
python3 chinese_frontier_development/tools/package_mod.py --check
python3 chinese_frontier_development/tools/test_mod.py --base 3e9eab05b052ceed91b052dacf4a1ee06eb664e4
sha256sum -c chinese_frontier_development.zip.sha256
```

Windows 可在 PowerShell 执行 `Get-FileHash -Algorithm SHA256 .\chinese_frontier_development.zip`，与校验文件核对。 [版本记录](docs/CHANGELOG.md)
