# AOCI-CODE —— 仓库认知索引（项目活地图）

> 北大 AI 应用与创新实验室开源（github.com/aoci-spec/aoci-code，FSL-1.1-MIT，Go 单二进制）。
> 把整个仓库压缩成纯文本索引（FRAS 格式），Agent 开工先读索引定位、再回真实代码核实——"地图带路，代码定案"。
> 2026-11-28 本机 xiaoke-app 全流程实测通过（建索引→子Agent定位→真机验证→回退→增量维护闭环）。

## ⚡ 运行协议（AI 第一眼必读）

- 二进制唯一路径：`/Users/ggy/Developer/agent-os/tools/aoci/aoci`（v0.1.1，darwin-arm64）。**别下第二份、别改路径**
- 用法：`/Users/ggy/Developer/agent-os/tools/aoci/aoci --repo <项目根> <命令>`；MCP 模式 `aoci mcp --repo <根>`（stdio JSON-RPC，宿主没接 MCP 也能用脚本驱动）
- **禁止**：升级/重装二进制；手改 `.aoci/` 内部状态文件；绕过真人审批（scope 变更必须真人在 TTY 手输确认短语，AI 代签会被识破——2026-11-28 实测）
- 索引条目由 AI（模型）创作，机器只管结构校验：tag 字典、A≤6 项、R≤8 项、F≤160 字、S 按重要度配额——**违规会被打回，逐字节修复重提**
- 写条目前必须读 `aoci_maintain` 返回的 `authoring_meta`（正式字典），`expected_e` 规模字母必须遵守
- 跑不通：原样报错给用户，别自作主张升级或绕过治理

## 核心命令

```
aoci --repo <根> init --locale zh-CN --agent codex   # 初始化（生成 .aoci/ + aoci 三件套 + AGENTS.md 追加托管区块 + 宿主配置）
aoci --repo <根> scan                                # 建基线（机械，零 token；新文件统计见 --dry-run）
aoci --repo <根> index agent guide --agent codex --json   # 实时 Guide：stage/complete/next_action 一切以此为准
aoci --repo <根> verify / check                      # 终态校验（complete=true 且 next_action=none 才算收口）
aoci --repo <根> update-entry                        # 单条回写（与 MCP aoci_update_entry 同管线）
aoci --repo <根> scope rule add ... → scope activate # 排除范围（真人审批）
aoci --repo <根> ui                                  # 本地只读状态页
```

## 维护流程（日常）

1. 代码改动后调 `aoci_maintain`（无参）：返回漂移候选（只含被改文件，零全量重扫）
2. 对每个候选：读源码 → 创作新条目 → `aoci_update_entry`（整批 entries 数组一次提交）
3. `remaining=0` 后依次 verify → check → guide，三者全绿才算完
4. **git pull 后同此流程**：成本 ∝ 改动量，与仓库大小无关（实测改 1 文件只报 1 候选；撤销后 hash 重新吻合零成本）

## 优缺点（实测结论）

**优点**：冷启动定位极快（子 Agent 只读索引+1 文件即完成定位与方案，零全仓搜索）；FRAS 的 S 字段沉淀隐性约束（"宁可写 - 不能编"）；机器治理杜绝编造；增量维护天然适配频繁 pull；本地跑不联网不上传代码。

**缺点/注意**：
- 首次建索引要 AI 逐文件写条目——一次性成本随项目规模涨（xiaoke-app 4300 行≈43 条≈4.2K token 索引；官方 50 万行≈200K token）
- 索引**常驻上下文**：大项目 200K token 是巨款——**小于 5 万行的项目用轻量路由层（6 个导航文件）就够，别上 AOCI**
- 索引是快照：作者化遗漏（实测漏了 /api/config）不会自动发现，靠使用中发现 → update-entry 补
- 索引文件含代码描述：公司项目**只能留本地**，绝不推公司仓；xiaoke-app 的 web/data/（对话隐私）已排除并留审计

## 运行记录（台账）

- **2026-11-28 · 第 1 次实装实测 · 本机**：v0.1.1 darwin-arm64 装到 skills/bin/（23MB 单文件+README）。xiaoke-app 全流程：init（无 git 触发全仓扫描，往 .aoci/config.json 的 exclude_dirs 加 build/.gradle/.idea 后 89 文件）→ scan 52ms → 2 批共 43 条条目（3 次字典违规被打回修正）→ web/data 隐私排除走真人 TTY 审批（AI 代签失败，用户亲手批）→ 子 Agent 冷启动只读索引定位 +api/ping 接口，真机 curl 一次通过 → 回退后 0 漂移自动对齐 → 补 /api/config 缺口（用 baseline.json 指纹 update-entry 同管线成功）。终态 aligned/complete。**坑**：①无 git 的项目 init 会把构建产物全收进来，先配排除再 scan；②驱动 MCP 时注意回包会覆盖暂存文件；③E 规模字母必须用 expected_e。当前验证组合：aoci 0.1.1 + 系统 python3（驱动脚本）+ CodeBuddy 无 MCP 直连（stdio 脚本驱动可行）
