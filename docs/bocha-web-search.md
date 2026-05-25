# 博查 Web Search 集成指南

## 概述

博查 Web Search 为 MiroFish 增加了一个新的前置步骤：在上传 PDF、MD、TXT 之前，用户可以先搜索联网网页，再把勾选结果的 `summary` 字段转成 TXT 现实种子。后续图谱构建、环境搭建、模拟运行和报告生成流程保持不变。

本次集成采用 MiroFish 现有的 REST + 前端表单模式，而不是新增 Plugin/Skill 注册体系：

- 后端新增 `/api/bocha/search` 作为搜索代理接口
- 前端新增首页 `Step 0` 搜索面板
- 用户勾选的网页结果会被转换成浏览器内的 `.txt` 文件对象，并直接复用既有文件上传链路

## 前置条件

1. 注册博查账号并获取 API Key：[https://open.bocha.cn](https://open.bocha.cn)
2. 设置环境变量：

```bash
export BOCHA_API_KEY="你的API_KEY"
```

说明：

- 如果后端未配置 `BOCHA_API_KEY`，也可以在首页 Step 0 面板中临时输入，仅用于当前浏览器会话
- `summary` 在当前集成中固定为 `true`，因为网页原文来源依赖 `summary` 字段

## 安装

在项目根目录执行：

```bash
cp .env.example .env
```

在 `.env` 中补充：

```bash
BOCHA_API_KEY=your_bocha_api_key_here
```

然后安装依赖：

```bash
npm run setup:all
```

## 使用方式

### Web UI 前置搜索

1. 启动项目后打开首页
2. 在 `00 / 博查 Web Search` 面板中填写：
   - `BOCHA_API_KEY`，可选
   - `query`，必填
   - `count`
   - `freshness`
   - `include` / `exclude`，高级可选
3. 点击“联网搜索”
4. 在返回结果中勾选需要作为现实种子的网页
5. 点击“加入现实种子”
6. 这些网页会以 `.txt` 文件的形式出现在原有上传区，随后与本地 PDF/MD/TXT 一起参与后续流程

### 后端 API 调用

请求地址：

```http
POST /api/bocha/search
Content-Type: application/json
```

请求示例：

```json
{
  "query": "OpenAI 最新新闻",
  "count": 10,
  "freshness": "oneWeek",
  "include": "openai.com|techcrunch.com",
  "exclude": "example.com"
}
```

如果不想依赖后端环境变量，也可以显式传入：

```json
{
  "api_key": "sk-xxx",
  "query": "OpenAI 最新新闻",
  "count": 10
}
```

返回结果示例：

```json
{
  "success": true,
  "data": {
    "log_id": "d71841ad20095f61",
    "query": "OpenAI 最新新闻",
    "total_estimated_matches": 123,
    "results": [
      {
        "name": "网页标题",
        "url": "https://example.com",
        "displayUrl": "example.com",
        "snippet": "网页摘要",
        "summary": "网页原文摘要",
        "siteName": "站点名称",
        "siteIcon": "https://example.com/icon.png",
        "dateLastCrawled": "2024-07-22T00:00:00Z",
        "language": null
      }
    ]
  }
}
```

## 参数说明

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| query | string | 是 | 搜索关键字或语句 |
| freshness | string | 否 | 时效性：`noLimit` / `oneDay` / `oneWeek` / `oneMonth` / `oneYear`，默认 `noLimit` |
| count | integer | 否 | 返回结果数量，`1-50`，默认 `10` |
| summary | boolean | 固定开启 | 当前集成中不可关闭，因为网页原文导入依赖该字段 |
| include | string | 否 | 限定搜索域名，多个域名用 `|` 或 `,` 分隔 |
| exclude | string | 否 | 排除搜索域名，格式同 `include` |

## 返回结果

每条搜索结果包含：

- `name`：网页标题
- `url`：网页链接
- `snippet`：内容摘要
- `summary`：网页内容摘要，用作导入 MiroFish 的 TXT 原文
- `siteName`：来源网站名称
- `dateLastCrawled`：抓取时间

## 错误处理

当前实现覆盖了以下博查 API 错误场景：

- `400`：请求参数错误
- `401`：API Key 无效或缺失
- `403`：余额不足
- `429`：触发频率限制，服务端会执行指数退避并最多重试 3 次
- `500`：上游服务异常

## 测试

建议执行：

```bash
cd backend && uv run pytest tests/test_bocha_search.py
cd frontend && npm run build
```

如需真实联调，可在本地配置 `BOCHA_API_KEY` 后启动整套服务并从首页执行搜索与勾选导入。

## 注意事项

- API Key 通过环境变量 `BOCHA_API_KEY` 注入，请勿硬编码
- 当前网页导入能力依赖 `summary` 字段，前端已固定开启且不允许关闭
- 单次搜索后可以继续多次搜索，并跨搜索批次勾选网页结果
- 可选网页数量上限复用原有“上传文件数量限制/处理能力”，本次集成未额外修改该约束
- 当前实现只把网页结果注入为现实种子来源，不改变 Step 1 之后的模拟逻辑

## 相关链接

- 博查开放平台：[https://open.bocha.cn](https://open.bocha.cn)
- MiroFish 项目主页：[https://github.com/666ghj/MiroFish](https://github.com/666ghj/MiroFish)
