# 小程序音视频托管方案评估（订单 2768）

一份研究文档 + 一套可复跑的校验代码，用于在微信小程序上线播客栏目之前，判断音频节目与视频切片需要哪些服务类目与资质，并对比三种托管方案。

- 交付文档：[docs/hosting-evaluation.md](docs/hosting-evaluation.md)
- 校验脚本：`scripts/validate_doc.py`（逐条对照 4 条验收标准）
- 测试：`tests/`（pytest，含反向对照，证明校验会真的变红）
- 配置开关桩：`app/config.py` + `app/main.py`（`podcast_hosting_mode` 的两个取值）
- 机读证据：[docs/checks/ac-states.log](docs/checks/ac-states.log)

## 1. 环境要求

| 依赖 | 版本 | 说明 |
| --- | --- | --- |
| Python | 3.11 及以上 | 校验脚本与测试都用标准库 + pytest |
| pytest | 8.x | 仅测试需要 |
| fastapi | 0.11x | 仅配置开关桩的接口测试需要 |

校验脚本本身**只依赖 Python 标准库**，不装任何包也能跑；测试需要 pytest，接口测试需要 fastapi。

## 2. 安装

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install pytest fastapi httpx
```

## 3. 运行校验（逐条验收标准）

```bash
python scripts/validate_doc.py
```

预期输出（4 条全 PASS，退出码 0）：

```text
[PASS] AC1 对比表维度数（A/B/C 三方案） :: expected=7 actual=7
[PASS] AC2 资质要求附公开来源链接与查阅日期 :: expected=5/5 actual=5/5
[PASS] AC3 切换条件与步骤使用配置项及两个取值 :: expected=podcast_hosting_mode x3 actual=podcast_hosting_mode x3
[PASS] AC4 全文无客户名称或真实主体信息 :: expected=0 actual=0
RESULT: PASS
```

资质表里每条来源链接后面紧跟自己的查阅日期，形如 `https://…（查阅 2026-12-02）`；「查阅日期」列再按来源逐条列出（如 `微信开放文档 2026-12-02；gov.cn 2026-12-02`）。AC2 的校验不是「这一行有链接也有日期」就算过，而是按 URL 逐个核对「每条链接都带自己的查阅日期」，行内链接数与带日期链接数必须相等。

脚本同时写出：

- `docs/checks/ac1-dimensions.log`（对比表表头与维度计数）
- `docs/checks/ac2-sources.log`（每条资质的链接数、其中各自带查阅日期的链接数、链接总数）
- `docs/checks/ac3-config.log`（配置项出现次数与两个取值是否出现）
- `docs/checks/ac4-fictional.log`（各类敏感模式的命中情况）
- `docs/checks/ac-states.log`（5 列定长：AC编号|状态项|期望值|实测值|证据文件）

## 4. 运行测试

```bash
python -m pytest tests -q
```

预期输出：`19 passed`，退出码 0。

测试分两类：

1. **正向断言**：真实文档必须通过 4 条检查；
2. **反向对照**：把文档在内存里改坏（删维度、去日期、改配置项名、注入邮箱/手机号/标记词），检查必须变红——证明这些检查不是空跑。

## 5. 配置开关桩

文档第 3 节的切换步骤依赖配置项 `podcast_hosting_mode`，取值为 `self_hosted` 与 `external_hosted`。桩实现从环境变量 `PODCAST_HOSTING_MODE` 读取，未设置时默认 `external_hosted`（对应文档的过渡期建议）。

```bash
# PowerShell
$env:PODCAST_HOSTING_MODE = "self_hosted"
python -m uvicorn app.main:app --port 8000
# 另开一个终端，用浏览器或 HTTP 客户端访问 8000 端口的 /api/podcast/hosting
```

注意：上面的端口只在本机调试时使用；具体访问地址请自行按本机回环地址拼接，本文不给出完整 URL。

返回值形如 `{"mode": "self_hosted", "player_origin": "in_app", "analytics_scope": "full"}`；改为 `external_hosted` 则 `player_origin` 变为 `external_platform`、`analytics_scope` 变为 `aggregate_only`。非法取值会抛 `ConfigError`（接口返回 500 并说明合法取值）。

## 6. 目录结构

```text
repo/
  docs/
    hosting-evaluation.md        交付文档正文
    checks/                      机读证据与原始日志
  scripts/validate_doc.py         文档校验器（标准库）
  app/config.py                   托管模式配置读取
  app/main.py                     只读接口桩
  tests/test_validate_doc.py      文档校验的正/反向用例
  tests/test_hosting_mode.py      配置开关用例
```

## 7. 与其它工单的对接点

- 播放器与节目详情页：本仓库只提供托管模式判定，播放器按 `player_origin` 分支渲染；
- 收听数据回流：`analytics_scope=full` 时才上传细粒度埋点，`aggregate_only` 只用平台侧聚合数；
- 媒体存储与 CDN：自托管时由基础设施工单提供，本仓库不含存储实现。

## 8. 数据说明

本文档与代码中的机构、会员、节目均为虚构示例，不含任何真实企业、个人或联系方式。

## 9. 一键复跑全部检查

```bash
python scripts/run_checks.py
```

依次执行文档校验、19 条 pytest 用例、5 个来源链接的匿名可达性探测，把 UTF-8 原始输出写入 `docs/checks/01-validate.log`、`02-pytest.log`、`03-links.log`，每个日志末尾带 `EXIT=<code>`。三条命令都退出 0 时脚本自身退出 0。

单独跑其中一项：

```bash
python scripts/validate_doc.py   # 文档 4 条验收标准
python -m pytest tests -q        # 19 passed
python scripts/check_links.py    # 5 个链接全部 200
```
