# 原生脚本参考

目标为 2026-12-01 公开发布的 1.15.3，原版 checksum `c055`，Steam public build `27028128`。2026-12-05 首查，2026-12-10 复查。Paradox 论坛页面受 robots 和云网络 403 限制，版本和发布日期以开发商在 Steam 发布的补丁公告及 public 构建为证。开发日志将 1.16 定在 2027-03-11。 [官方 Steam 公告](https://steamcommunity.com/app/529340/announcements/) · [SteamDB 公开分支](https://steamdb.info/app/529340/depots/) · [Paradox 新闻稿](https://www.paradoxinteractive.com/media/press-releases/paradox-interactive/build-a-better-tomorrow-for-hundreds-of-millions)

原版脚本以 Vic3TimelineExtended 的解析快照 394f46380f0a47d65ae28eb8ad13f609fedd1648 为据。快照 manifest 从游戏 `launcher-settings.json` 读出 1.15.3。引擎文档用 Modding Digests 的 d77a1c02e69ce377d9d2a613118f5b29c266a165。CWTools 核对结构，v3ref 1.13.11 仅提供图标尺寸和 Alpha 参考。 [快照 manifest](https://github.com/jakeOmega/Vic3TimelineExtended/blob/394f46380f0a47d65ae28eb8ad13f609fedd1648/vanilla_parsed/manifest.json) · [1.15.3 引擎文档](https://github.com/Victoria-3-Modding-Co-op/Modding-Digests/tree/d77a1c02e69ce377d9d2a613118f5b29c266a165/1.15.3/docs) · [CWTools Decree 结构](https://github.com/cwtools/cwtools-vic3-config/blob/bec10017635de6dac01525210b4c932db0ce1c40/config/common/decrees.cwt)

| 原生接口或行为 | 1.15.3 依据 |
| --- | --- |
| `texture`、`country_trigger`、`state_trigger`、`modifier`、`cost`、`ai_weight` | `game/common/decrees/00_decree.txt`。`decree_promote_social_mobility` 使用两个作用域的触发器，并省略 `unlocking_technologies`。`decree_emergency_relief` 定义 `cost = 50`。 |
| `state_migration_pull_mult` | `decree_greener_grass_campaign` 使用 `0.25`，即 +25%。同版 `docs/modifiers.log` 中掩码为 `state`，原版修正类型标记 `percent = yes`。中华开拓只写 `2.0`，即 +200%，省去原版法令的固定数值项 `state_migration_pull_add`。 |
| `state_assimilation_mult` | `decree_promote_national_values` 使用 `0.5`，即 +50%。同版掩码为 `state` 且 `percent = yes`。这里用 `10.0`，即 +1000%。该原版法令另使用允许文化故乡同化、允许没有当地目标文化时同化及改信等修正。中华开拓只选同化倍率。 |
| `owner`、`country_definition`、`global_var`、`custom_tooltip` | `docs/event_targets.log` 与 `docs/triggers.log`。State 的 `owner` 链接返回 Country。1.15.3 的 `decree_promote_social_mobility` 在 `state_trigger` 中用 `owner ?= { … }`。同版快照 18 项法令中有 17 项含 `state_trigger`，这些条件均未引用 `scope:country`。原版部分 `ai_weight` 引用该命名作用域。 |
| `cd:CHI`、`chinese_central_government` | `game/common/country_formation` 有 `CHI` 的成立定义，`history/countries/chi - china.txt` 有 `c:CHI` 的历史档。`game/common/journal_entries/00_reunify_china.txt` 的 `je_reunify_china` 识别中央政府指针及 `c:CHI`，完成后清除旧指针。法令按 Country Definition 判断 `CHI`，据此覆盖不同政府体制和指针清除后的中国。普通军阀、分裂势力和仅有汉主流文化的外国无额外资格。 |
| 基础费用、状态、添加、移除、替换 | 概念本地化 `concept_decree_desc` 说明持续消耗权威力和撤销时移除效果。`decree_cost` 是 State 的实际成本链接，`state_decree_cost_mult` 是原版修正。`docs/effects.log` 记录 `add_decree`、`remove_decree`、`replace_decree` 支持 Country/State，`has_decree` 支持 State。Mod 由原版界面管理，无自定义 Effect。 |
| POP 同化 | `game/common/defines/00_defines.txt` 的 `NPops` 默认禁止在该 POP 的文化故乡同化。`concept_assimilation_desc` 说明文化接纳、文化故乡、激进派及未整合州因素。保留原版合资格 POP 的目标选择，包括多个主流文化。资料不足以重建引擎在多个合格目标之间的完整排序。 |
| 图标与编码 | 同版法令的 `texture` 指向 `gfx/interface/icons/decree/*.dds`。v3ref 的原版法令直接提取 PNG 为 158×158、带 Alpha。本 Mod 原创图以 Inkscape 渲染，ImageMagick 以 DXT5（BC3）压缩并保留 Alpha。1.15.3 原版原始 DDS 的压缩格式未直接取得。两套 `.yml` 带 UTF-8 BOM，原生修正使用游戏自身的本地化提示。 |

[原版法令快照](https://github.com/jakeOmega/Vic3TimelineExtended/blob/394f46380f0a47d65ae28eb8ad13f609fedd1648/vanilla_parsed/common/decrees.json) · [修正类型](https://github.com/jakeOmega/Vic3TimelineExtended/blob/394f46380f0a47d65ae28eb8ad13f609fedd1648/vanilla_parsed/common/modifier_types.json) · [重统一中国](https://github.com/jakeOmega/Vic3TimelineExtended/blob/394f46380f0a47d65ae28eb8ad13f609fedd1648/vanilla_parsed/common/journal_entries.json#L51439) · [原版图标提取脚本](https://github.com/alcaras/v3ref/blob/bd8e3f7da313a57d0509559d59cff7617cc49513/scripts/extract_art.sh)

从仓库根目录可复核两份固定参考。测试只读取参考，安装包不含这些资料。

```sh
git clone https://github.com/Victoria-3-Modding-Co-op/Modding-Digests.git /tmp/modding-digests
git -C /tmp/modding-digests checkout d77a1c02e69ce377d9d2a613118f5b29c266a165
git clone --filter=blob:none --sparse https://github.com/jakeOmega/Vic3TimelineExtended.git /tmp/cfd-vanilla
git -C /tmp/cfd-vanilla sparse-checkout set vanilla_parsed
git -C /tmp/cfd-vanilla checkout 394f46380f0a47d65ae28eb8ad13f609fedd1648
python3 chinese_frontier_development/tools/test_mod.py --base 3e9eab05b052ceed91b052dacf4a1ee06eb664e4 --native /tmp/modding-digests/1.15.3 /tmp/cfd-vanilla/vanilla_parsed
```
