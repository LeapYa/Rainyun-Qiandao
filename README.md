# Rainyun-Qiandao-v3.7 (Selenium)

**🐳 容器化部署，内置定时任务**

**v3.7 版本更新！修复低功耗 ARM 设备（如 RK3566 / 泰山派）因容器 CPU 限额过低导致的页面渲染超时，`PAGE_LOAD_TIMEOUT` 与低资源模式支持环境变量配置**

**雨云签到工具 容器化部署后可实现每日自动签到~**

众所周知，雨云为了防止白嫖加入了~~TCaptcha验证码~~**Cap 验证**，但主包对JS逆向一窍不通，纯请求的方法便走不通了。

因此只能曲线救国，使用 **Selenium+OpenCV** 来模拟真人操作。

经不严谨测试，目前的方案验证码识别率高达**~~48.3%~~ 99%**~~，不过多次重试最终也能通过验证，那么目的达成~~！

**本分支特色功能：**

1. ✅ Docker 一键部署 —— 提供 `Dockerfile` 与 `docker-compose`，开箱即用，无需配置环境
2. ✅ GitHub Actions —— 支持利用 GitHub Actions 免费资源进行每日自动签到，无需服务器
3. ✅ 宝塔面板 (BT Panel) / Linux 特殊虚拟主机运行 —— 提供 `script/run_bt.sh` 脚本，无需配置环境
4. ✅ 多账号支持 —— 支持配置无限个账号并发签到（多账号之间用英文竖线分隔），各账号随机浏览器指纹，并发执行
5. ✅ 多通道通知 —— 支持 PushPlus、WXPusher、钉钉、QQ 开放平台机器人、Server酱、企业微信群机器人、自定义 Webhook 和邮件
6. ✅ 代理 IP 池 —— 支持配置 HTTP 代理，防止因 IP 封锁导致的签到失败
7. ✅ 智能截图 —— 签到成功/失败自动截图并压缩上传，不仅有图有真相，还节省流量
8. ✅ 拦截自动代理 —— 动态探测 `app.rainyun.com` 可达性，被拦截时自动抓取国内免费代理绕过（无需手动配置，直连可达时优先直连，覆盖海外 Actions、海外/国内 VPS、Docker 等所有环境）
9. ✅ 签到状态校验 —— 点击领取奖励后轮询检查按钮是否变为“已完成”，检测验证码加载框（三个点）防止网络慢导致误判

## 多账号签到状态与重试（GitHub Actions）

签到状态按账号记录在 `temp/checkin-state.json`（日期 + 已完成账号的 sha256 前 16 位，不存明文账号），由 Actions cache 保存（restore + `always()` save，部分成功也保存）。

- 定时 / push 触发：全部账号今日已完成才整批跳过；部分完成只跑未完成账号，已完成账号生成跳过成功结果，不重复登录。
- 手动触发（workflow_dispatch）：永不跳过，传 `IGNORE_CHECKIN_STATE=true` 全部账号重跑。
- 失败分类：账号/密码错误等凭据类失败不可重试；超时、代理、网络等临时失败可重试，下次定时触发继续跑未完成账号。
- 退出码：无任何账号成功 → exit 1；存在可重试失败 → exit 1；只剩不可重试失败 → exit 0 并输出 warning（避免凭据写错时每天两次标红）。

## 食用方法

> [!NOTE]
> **GitHub Actions 配置教程**：[https://www.leapya.com/article/2](https://www.leapya.com/article/2) —— Fork 后配置 Secrets 即可每日自动签到，无需服务器。
>
> 下方文档主要针对 Docker / 宝塔面板等自建部署方式。
> 青龙面板部署方式独立于下方步骤，请见 [青龙面板部署教程](https://www.leapya.com/article/22)。

### 1. 拉取项目

> **在哪执行**：下面的命令都在**要运行签到的服务器 / NAS 上**执行，不是在你的 Windows / Mac 本地电脑上。请先 SSH 登录目标服务器（或打开 NAS 终端、宝塔的 SSH 终端），进入准备存放项目的目录（如 `/opt`、`/www/wwwroot` 或群晖的 `/volume1/docker`），再运行下面的命令。后面第 2、3 步的配置和 `docker compose` 命令也都在这个服务器上的项目目录里执行。

```bash
# 在服务器上执行（默认走国内 GitHub 加速镜像，仓库内容与官方一致）
git clone https://ghproxy.net/https://github.com/LeapYa/Rainyun-Qiandao.git
cd Rainyun-Qiandao
```

如果服务器直连 GitHub 正常，也可以直接使用官方地址 `git clone https://github.com/LeapYa/Rainyun-Qiandao.git`。通过加速镜像 clone 的仓库，后续 `git pull` 也会走该镜像；若以后镜像失效，可在项目目录执行 `git remote set-url origin https://github.com/LeapYa/Rainyun-Qiandao.git` 切回官方源。

### 2. 配置环境变量

在服务器上的项目目录里复制 `.env.example` 为 `.env`，并填入你的账号信息：

```bash
cp .env.example .env
```

编辑 `.env` 的雨云账号配置，填写账号、密码和可选的通知备注。多账号之间用英文竖线分隔（格式见下表示例）。

<details>
<summary>📋 <b>完整参数列表（点击展开）</b></summary>

#### 🔐 雨云账号配置

| 变量名 | 说明 | 示例 |
| --- | --- | --- |
| `RAINYUN_USERNAME` | 雨云账号（必填），多账号用 `\|` 分隔 | `user1@qq.com\|user2@163.com` |
| `RAINYUN_PASSWORD` | 对应密码（必填），按账号顺序用 `\|` 分隔 | `pass1\|pass2` |
| `RAINYUN_ACCOUNT_LABELS` | 通知中的账号备注（可选），按账号顺序用 `\|` 分隔 | `账号1\|账号2` |

备注留空时，通知显示雨云账号本身。

使用 GitHub Actions 每日签到时，可在仓库 Secrets 中添加 `RAINYUN_ACCOUNT_LABELS`。手动触发时若输入了测试凭据，推送显示测试账号。

#### 📢 通知渠道配置（可选，至少配一个才能收到推送）

| 变量名 | 说明 |
| --- | --- |
| `PUSHPLUS_TOKEN` | [PushPlus](http://www.pushplus.plus/) Token |
| `WXPUSHER_APP_TOKEN` | [WXPusher](http://wxpusher.zjiecode.com/admin/) App Token |
| `WXPUSHER_UIDS` / `WXPUSHER_TOPIC_IDS` | WXPusher 接收者 UID / 主题 ID，多个用 `,` 分隔 |
| `DINGTALK_ACCESS_TOKEN` / `DINGTALK_SECRET` | 钉钉机器人 Access Token / 加签密钥（密钥可选） |
| `QQ_BOT_APP_ID` / `QQ_BOT_CLIENT_SECRET` | QQ 开放平台机器人 AppID / AppSecret |
| `QQ_BOT_GROUP_OPENID` / `QQ_BOT_USER_OPENID` | QQ 群聊 / 单聊 OpenID，至少填一项 |
| `SERVERCHAN_SENDKEY` | [Server酱](https://sct.ftqq.com/) SendKey |
| `WECOM_BOT_KEY` | 企业微信群机器人 Webhook 地址里的 `key` 参数 |
| `WEBHOOK_URL` | 自定义 Webhook 地址，支持 `$title`、`$content`、`$markdown` |
| `WEBHOOK_METHOD` / `WEBHOOK_CONTENT_TYPE` | 请求方法 / 内容类型，默认 `POST` / `application/json` |
| `WEBHOOK_HEADERS` / `WEBHOOK_BODY` | 请求头 / 请求体模板，均可选 |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASS` / `SMTP_TO` | 邮件（SMTP）配置，`SMTP_TO` 不填默认发给第一个签到账号 |

> **关于推送内容超长**：HTML 推送超限时会依次尝试无截图报告和精简摘要。PushPlus 会先按 10 万字（会员）尝试，失败后自动按 2 万字（实名）限额重试。

<details>
<summary>📖 <b>各渠道配置说明（点击展开）</b></summary>

各渠道内容上限：PushPlus 实名 2 万字 / 会员 10 万字，WXPusher 4 万字，钉钉约 2 万字，企业微信 4096 字节，Server酱较宽松。超限时自动降级到无截图报告或精简摘要。

##### QQ 开放平台机器人

1. 在 QQ 开放平台创建机器人，从管理后台取得 AppID 和 AppSecret。 [QQ 开放平台](https://q.qq.com/)
2. 通过机器人的 Webhook 或 WebSocket 事件获取接收方 OpenID。群聊通知需要先将机器人加到目标群，在群里 @ 机器人，从事件数据 `d.group_openid` 取值。单聊通知需要先与机器人建立好友关系并发送消息，从事件数据 `d.author.user_openid` 取值。 [群聊事件](https://bot.q.qq.com/wiki/develop/api-v2/autogen/event/group_at_message_create.html) · [单聊事件](https://bot.q.qq.com/wiki/develop/api-v2/autogen/event/c2c_message_create.html)
3. 如果机器人设置了 IP 白名单，将运行签到任务的公网出口 IPv4 加入白名单。使用 GitHub Actions 时，可选择具有固定出口的自托管运行器。 [QQ 开发基础设置](https://bot.q.qq.com/wiki/#_8-2-服务器-ip-白名单)
4. 自建部署把以上变量填入 `.env`（直接运行脚本时，请将变量导入进程环境），GitHub Actions 则在仓库中添加同名 Secrets。签到结束后，机器人会主动发送 Markdown 签到报告，内容过长时会改发精简报告或摘要。接收端需要允许机器人主动发送。 [消息收发规则](https://bot.q.qq.com/wiki/develop/api-v2/server-inter/message/overview.html) · [Markdown 消息](https://bot.q.qq.com/wiki/develop/api-v2/server-inter/message/type/markdown.html)

QQ 按 `SCREENSHOT_MODE` 选取截图，上传到机器人素材后嵌入同一条报告。默认仅附上失败账号的截图。上传失败或消息长度不足时，报告会省略对应截图。发送结束后，程序会清理本次上传的素材以释放配额，已发送的截图仍可查看。 [QQ 素材管理](https://bot.q.qq.com/wiki/develop/api-v2/server-inter/message/material-management.html)

##### Server酱

到 [Server酱](https://sct.ftqq.com/) 获取 SendKey 填入 `SERVERCHAN_SENDKEY` 即可，程序按前缀自动选择端点：`SCT` 开头走 `sctapi.ftqq.com`，`sctp` 开头走 `push.ft07.com`。标题会按接口要求去掉换行并截断到 32 字符，正文发送 Markdown 报告。免费版每天 5 条额度。 [接口文档](https://sct.ftqq.com/docs/integrations/python/)

##### 企业微信群机器人

在企业微信群里添加群机器人，复制 Webhook 地址里 `key=` 后面的值填入 `WECOM_BOT_KEY`。程序使用 `markdown_v2` 消息类型（支持标题、列表、分割线、表格，与报告语法一致），内容上限 4096 字节，超长时自动降级到精简报告或摘要；企业微信客户端 4.1.36 以下会把 `markdown_v2` 显示为纯文本。每个机器人每分钟最多 20 条。 [消息推送配置说明](https://developer.work.weixin.qq.com/document/path/91770)

##### 自定义 Webhook

`WEBHOOK_URL` 与 `WEBHOOK_BODY` 都支持三个占位符：`$title`（标题）、`$content`（纯文本摘要）、`$markdown`（Markdown 报告）。URL 里的占位符按 URL 编码替换，请求体里的按 `WEBHOOK_CONTENT_TYPE` 转义（JSON 转义 / 表单 URL 编码 / 原样）。请求头可写 JSON 对象或每行一个 `Key: Value`；不填 `WEBHOOK_BODY` 时发送 `{"title": ..., "content": ...}`。HTTP 2xx 视为发送成功。

</details>

#### ⚙️ 运行参数（可选）

| 变量名                  | 说明                             | 默认值    |
| ----------------------- | -------------------------------- | --------- |
| `SCHEDULE_TIME`       | 内置调度器每日签到时间           | `08:00` |
| `SCHEDULE_JITTER`    | 每日签到的随机延迟上限（分钟），在 `SCHEDULE_TIME` 基础上随机延后，设 `0` 关闭 | `15` |
| `DEBUG`               | 开启调试日志                     | `false` |
| `MAX_DELAY`           | 多账号错峰启动最大随机延时（秒） | `15`    |
| `MAX_WORKERS`         | 最大并发账号数：`auto` 按容器可用核数扣除宿主机当前 CPU 繁忙负载、再结合内存预算自动计算（上限 `4` 防风控），也可填整数固定 | `auto`  |
| `TIMEOUT`             | 页面元素等待 / 滑块验证码超时：`auto` 按实测 CPU 算力在 `15 至 45`s 间取值；也可填具体毫秒数值固定（Actions workflow 显式设 `60000` 不受影响） | `auto`  |
| `CAP_TIMEOUT`         | Cap PoW 计算与签到结果确认的最长轮询时间（秒）：`auto` 按实测 CPU 算力在 `45 至 240`s 间缩放（基准 `60`s），也可填具体秒数固定 | `auto`  |
| `CHECKIN_MAX_RETRIES` | 签到失败最大重试次数             | `2`     |
| `DAILY_REWARD`        | 每日奖励自动选择：`points`=500 积分（默认）/ `lottery`=抽奖券 × 1 | `points` |
| `CLEAN_BROWSER`       | 干净浏览器（默认开启）：跳过 stealth/指纹脚本，用页面自己的 Cap widget 验证；仅调试旧模式时设 `false`。无桌面 Linux 仍需 `xvfb-run` | `true` |
| `PAGE_LOAD_TIMEOUT`   | 页面加载超时（秒）：`auto` 用 V8 实测 CPU 算力系数缩放（基准 `25`s，锐龙9 等快核约 `20 至 25`s，弱核按比例放宽，范围 `20 至 180`s）；也可填具体秒数固定 | `auto` |
| `LOW_RESOURCE_MODE`   | 低资源浏览器参数：`auto` 在 Docker 内检测到 CPU 配额 < 1 核或内存上限 ≤ 1536MB 时自动开启（减少后台节流与多渲染进程开销）；`true`/`false` 强制开关 | `auto` |
| `DOCKER_MEM_LIMIT`    | Docker compose 容器内存上限（仅 Docker 生效，修改后需 `docker compose up -d` 重建容器） | `1g` |

> **内存与 CPU 建议**：单账号 1 GB 起步（`MAX_WORKERS=1` + swap），Docker/青龙建议 2 GB；多账号并发建议 2 GB 以上。Xvfb 本身只占几十 MB，主要占用是 Chrome（实测单账号约 400 至 470MB）。**CPU 默认不设硬上限**（v3.7 起 compose 移除了 `cpus` 限制）：签到是短时突发任务，不设限时可由 Linux 调度器动态调用宿主机所有空闲核心，空闲期浏览器退出后 CPU 占用自然为 0。低功耗 ARM 开发板（树莓派、RK3566 等 Cortex-A55 设备）尤其**不要自己把 `cpus` 限到 1 核以下**——0.3 核 A55 跑 Vue 前端 JS 会让渲染进程超时，且报出的 `Timed out receiving message from renderer` 很容易被误当成网络/代理问题。

**想人为限制 CPU 占用（可选）**：不要直接改 `docker-compose.yml`（避免 `git pull` 冲突），在同目录新建 `docker-compose.override.yml`（compose 会自动合并）：

```yaml
services:
  rainyun-once:
    cpus: '1.5'
  rainyun-schedule:
    cpus: '1.5'
```

#### 🌐 代理 IP（可选）

| 变量名            | 说明             | 默认值           |
| ----------------- | ---------------- | ---------------- |
| `PROXY_API_URL` | 代理 IP 接口地址 | 不填则不使用代理 |

#### 📸 截图与压缩（可选）

| 变量名              | 说明                                                                  | 默认值          |
| ------------------- | --------------------------------------------------------------------- | --------------- |
| `SCREENSHOT_MODE` | 截图嵌入策略：`all` 全部 / `failed_only` 仅失败 / `none` 无截图 | `failed_only` |
| `SCREENSHOT_QUALITY` | 截图 JPEG 质量上限（10-100），实际只会更低：逐档下调取画质仍达标的最低档，设得很低时等同固定质量 | `35` |
| `TINYPNG_API_KEY` | [TinyPNG](https://tinypng.com/developers) API Key（每月免费 500 次）   | 不填则本地压缩  |

</details>

### 3. 启动服务（选择一种模式）

根据你的不同场景和使用需求，从以下三种模式中**选择一种**运行

#### 模式一：使用Docker定时运行（推荐）

适合长期部署：容器持续运行，启动后随机延迟 1 至 5 分钟执行首次签到，之后每天在 `SCHEDULE_TIME`（默认 08:00）基础上随机延迟 0 至 15 分钟自动执行。镜像支持 **AMD64 / ARM64**，默认拉取南京大学 GHCR 国内镜像 `ghcr.nju.edu.cn/leapya/rainyun-qiandao:latest`（与官方 `ghcr.io` 同步，国内免代理直拉，无需本地编译）；镜像会自行启动 Xvfb，环境变量和 `.env` 配置保持不变。

```bash
# 拉取最新预构建镜像并启动定时服务
sudo docker compose pull
sudo docker compose up -d

# 查看实时日志
sudo docker compose logs -f

# 停止服务
sudo docker compose down
```

升级执行 `sudo docker compose pull && sudo docker compose up -d`（从 v3.6 或更早版本升级请同步新的 `docker-compose.yml` 后重建容器）。镜像源切换、本地编译、拉取超时、升级后旧限额未失效或切换官方 Chrome 镜像等问题见[常见问题](#常见问题)。

#### 模式二：使用Docker单次运行

适合测试账号配置是否正确，或者临时手动执行一次签到。运行结束后容器会自动退出。

```bash
# 首次使用可先拉取预构建镜像
sudo docker compose --profile once pull rainyun-once

# 立即执行一次签到（前台运行，可看到实时日志）
sudo docker compose --profile once up rainyun-once

# 或者后台运行
sudo docker compose --profile once up -d rainyun-once
```

#### 模式三：在宝塔面板 (BT Panel) / Linux 虚拟主机运行

适用于不方便使用 Docker，希望直接在 Linux 服务器（如宝塔面板环境）上运行本工具的用户，如果需要再虚拟主机上运行，请确保您的虚拟主机支持 Python 3.8+ 和 Chromium 浏览器，或者购买和使用**特殊虚拟主机**（任意使用所有函数/完全ROOT权限的虚拟主机）。

> **注意**：完整安装（Python环境 + Chromium浏览器）需要约 **200MB - 300MB** 的磁盘空间。如果您的主机空间不足 300MB，请勿尝试安装。

##### (1) 环境准备

确保您的服务器安装了 **Python 3.8+**。如果是宝塔面板：

1. 在“软件商店”搜索并安装 **“Python管理器”**。
2. 在 Python管理器 中安装 Python 3.9 或更高版本。

##### (2) 安装 Chromium 浏览器

如果您拥有 root 权限或特殊虚拟主机，请务必执行此步骤以安装系统级依赖和浏览器。
（如果无法安装Chromium，只能尝试跳过此步直接运行，但极大率会因为缺失系统库而报错）

```bash
# 给予脚本执行权限
chmod +x script/install_chromium.sh

# 运行安装脚本（需要 root 权限）
sudo ./script/install_chromium.sh
```

如果脚本执行成功，会显示 Chromium 和 ChromeDriver 的版本号。

##### (3) 安装 Python 依赖

建议使用虚拟环境（防止污染系统库）：

```bash
# 创建虚拟环境 (venv)
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

##### (4) 配置定时任务（Crontab）

我们提供了一个专门用于配合 Crontab 的启动脚本 `script/run_bt.sh`。

**在宝塔面板中添加计划任务：**

- **任务类型**：Shell 脚本
- **任务名称**：雨云每日签到
- **执行周期**：每天 08:00（或其他您想要的时间）
- **脚本内容**：

```bash
# 请修改为实际的Rainyun-Qiandao项目所在路径
bash /www/wwwroot/Rainyun-Qiandao/script/run_bt.sh
```

## 代理IP配置（可选）

项目支持两种代理方式：**拦截自动代理**（免配置）和 **自建代理接口**（可选）。

### 拦截自动代理（免配置）

雨云会动态拦截部分 IP（覆盖海外数据中心、部分国内云服务器等），表现为 `ERR_CONNECTION_REFUSED`。

脚本会动态探测 `app.rainyun.com` 可达性，被拦截时自动抓取国内免费代理绕过：

- 内置 5 个国内免费代理源（89IP、快代理、齐云IP、开心代理、ProxyScrape）并发抓取，无第三方依赖，无需从 GitHub 安装额外库（代理源选取参考了 [freeproxy](https://github.com/CharlesPikachu/freeproxy)，感谢原作者开源）
- 以 `app.rainyun.com` 为探针并发验证（状态 200 且响应 ≤3s），找到可用代理即停，确保代理能真正连上雨云
- 每个账号每次签到独立获取代理，失败自动重试
- **无需任何配置**，直连可达时优先直连，被拦截时自动启用代理

> 本地运行（国内网络）不受影响，直连即可。

### 自建代理接口（可选）

如果需要每个账号使用不同的代理IP，可以配置 `PROXY_API_URL` 环境变量。

> 由于签到任务时间比较长（大概需要三到五分钟），但免费代理的时效很短，所以如果要配置代理IP，建议购买按量付费的时间较长的代理IP，十几块钱就有一千个了，可以用很久了

### 配置方式

在 `.env` 文件中添加：

```bash
# 代理IP接口地址（不填则不使用代理）
PROXY_API_URL=http://your-proxy-api.com/get?token=xxx
```

### 支持的接口返回格式

程序支持多种常见的代理接口返回格式：

```
# 格式1：纯文本
192.168.1.1:8080

# 格式2：JSON
{"ip": "192.168.1.1", "port": 8080}

# 格式3：JSON（proxy字段）
{"proxy": "192.168.1.1:8080"}

# 格式4：嵌套JSON
{"code": 0, "data": {"ip": "192.168.1.1", "port": 8080}}

# 格式5：带协议前缀
http://192.168.1.1:8080
```

### 工作流程

1. 每个账号签到前，会单独请求一次代理接口获取新的代理IP
2. 获取代理后会自动验证连通性
3. 如果代理获取失败或验证不通过，会使用本地IP继续签到（降级策略）

## 其他注意事项

### 账号安全

- **请不要将账号密码硬编码在脚本中，而是通过环境变量传递**。
- 建议使用单独的账号进行签到，避免因为主账号异常而导致的影响。

## 更新日志

### 2026-12-29 (v3.7)

- 修复低功耗 ARM / 低 CPU 配额设备页面加载超时（#14）：低功耗 Cortex-A55 在 `cpus: '0.3'` 配额下渲染进程跑不完页面 JS，而 `safe_get` 超时后用 `window.stop()`（同样需要渲染进程执行 JS）停加载，导致连续卡满 30s×2 并抛出 `Timed out receiving message from renderer`，被误判为网络或代理连接失败
- 超时抢救改走浏览器层：优先调用 CDP `Page.stopLoading`（浏览器进程处理，不等渲染进程执行 JS），失败再回退 JS；检查 `readyState` 前将 script timeout 压到 12s，`finally` 恢复原超时；渲染进程仍无响应时明确报 `页面渲染无响应（本机 CPU/内存不足）`，`proxy_failed=False` 不再无意义换代理重试，也不再计入 `is_proxy_error`
- 新增环境变量 `PAGE_LOAD_TIMEOUT`（默认 `auto`，原硬编码 `30s`）：不按核心数瞎猜（锐龙 9 一颗核和洋垃圾至强 / Cortex-A55 的一核完全不是一个算力），启动浏览器后直接在 V8 里跑固定整数循环实测真实 JS 执行耗时，与桌面 x86 参考基准对比算出算力系数，双向缩放页面超时——锐龙 9 等快核约 `20 至 25s`（原默认 30s/60s 不必要地等太久），老至强/弱核按比例放宽，范围 `20 至 180s`；跑分不可用时回退 `30s` 兜底，显式填数值则直接固定。同时显式设置 script timeout 为 `15s`（采纳 issue 中用户环境变量调超时的建议）
- 超时覆盖到 Cap 验证码与元素等待链路（不只是 `driver.get`）：新增 `CAP_TIMEOUT`（默认 `auto`，控制 Cap PoW 计算 + 签到结果确认轮询窗口，替代原硬编码 60s，范围 `45 至 240s`）与 `TIMEOUT=auto`（元素等待/滑块超时基准 15s，范围 `15 至 45s`），Cap 触发按钮就绪等待也从固定 10s 改为按算力 `10 至 30s` 自适应（成功确认后都会立即跳出，不会因为上限长而多等）
- 多账号并发 `MAX_WORKERS` 支持 `auto`（Docker compose 默认改为 `auto`）：综合容器 CPU 配额/可用核数、**采样 `/proc/stat` 扣除宿主机当前繁忙负载后的剩余核余量**（每个并发浏览器预留约 1.5 核）与内存预算（每实例预留约 600MB）计算并发数，上限 4 防同 IP 并发风控
- 宝塔面板模式三同步适配：`run_bt.sh` 在无 `DISPLAY` 时自动用 `xvfb-run` 启动有头浏览器（`install_chromium.sh` 补装 `xvfb` 并优先装 `chromium` 避免 Ubuntu snap 过渡包）；显式指定 `CHROME_BIN` 时自动配对系统 `chromedriver`（支持 `CHROMEDRIVER_BIN` 指定路径），GitHub Actions 裸机运行逻辑保持不变
- Docker 默认镜像源改为南京大学 GHCR 国内镜像 `ghcr.nju.edu.cn/leapya/rainyun-qiandao:latest`，国内免代理直拉；新增 `GHCR_IMAGE` 环境变量可一行切回官方 `ghcr.io` 源；拉取项目默认使用国内 GitHub 加速镜像，并明确全部部署命令应在目标服务器 / NAS 上执行
- 文档整理：精简模式一正文并将镜像构建、升级旧限额、切换官方 Chrome 镜像等说明收进常见问题；重写致谢章节，改为上游项目、代码贡献、问题反馈三张表格集中汇总
- 新增 `LOW_RESOURCE_MODE=auto` 自适应：读取 cgroup v1/v2 CPU 配额与内存上限，Docker 内 CPU 配额 < 1 核或内存上限 ≤ 1536MB 时自动追加 `--disable-gpu`、`--disable-background-timer-throttling`、`--disable-backgrounding-occluded-windows`、`--disable-renderer-backgrounding`、`--renderer-process-limit=2`（实测降低渲染进程调度开销）；普通 VPS 默认不触发
- `docker-compose.yml` **默认移除 `cpus` 硬上限**（原 `0.3` / `0.5`），改由 Linux 调度器按宿主机空闲核心动态分配（签到时吃满空闲核、空闲时自动归零），需要人为限流的用户可用 `docker-compose.override.yml` 覆盖；透传 `PAGE_LOAD_TIMEOUT` 与 `LOW_RESOURCE_MODE`；`diagnose_page_load_failure` 增加容器可用核数/CPU 配额/架构/内存上限、实测 CPU 算力系数、cgroup OOM kill 与 CPU 配额限流（`nr_throttled`）次数输出，诊断阶段 script timeout 压到 6s 防止诊断本身卡死

### 2026-12-28 (v3.6)

- Docker 支持 ARM64 (aarch64) 多架构：基础镜像从仅支持 amd64 的 `selenium/standalone-chrome:4.15.0` 改为 `debian:trixie-slim` + Debian 官方 `chromium` / `chromium-driver`，同时支持 `linux/amd64` 与 `linux/arm64`（群晖 / 飞牛 NAS、树莓派、ARM VPS 可直接运行），镜像压缩体积从约 1GB 降至约 450MB
- 新增 GHCR 预构建多架构镜像 `ghcr.io/leapya/rainyun-qiandao:latest`（公开可匿名拉取）：`docker-compose.yml` 默认指定该 `image` 并保留 `build: .` 回退，`docker compose pull && docker compose up -d` 免本地编译，环境变量完全不变
- 浏览器路径适配：Docker 内自动探测 Chromium / Chrome 二进制路径（支持 `CHROME_BIN` 指定），驱动使用同版本 `chromedriver`；非 Docker Linux 环境（Actions、宝塔）行为不变；镜像内补充 `procps` 保证僵尸进程清理与健康检查正常
- 新增 `Dockerfile.selenium` 备选方案（`selenium/standalone-chrome:4.55.0` 多架构）与 `script/docker_smoke_test.py` 冒烟脚本；新增 `.github/workflows/docker-build.yml`（手动或打 `v*` 标签时通过 Buildx 构建并推送多架构镜像，并在 `ubuntu-24.04-arm` 原生 ARM 机器上跑浏览器冒烟）
- 提醒：当前浏览器验证覆盖了依赖导入与 Chromium 启动冒烟，真实账号在 Chromium 156 下过 Cap 验证码的表现欢迎反馈；如有兼容问题可切换 `Dockerfile.selenium`（见模式一说明）

<details>
<summary>📜 历史更新日志（v3.5 及更早，点击展开）</summary>

### 2026-12-07 (v3.5)

- 修复 Docker 部署无法启动浏览器：v3.3 起 `CLEAN_BROWSER` 默认开启后，Docker 镜像实际跑不起来——基础镜像启动 Xvfb 的 `entry_point.sh` 挂在 `Cmd` 上，被 Dockerfile 的 `CMD ["python3", "rainyun.py"]` 整段覆盖，容器内没有 X server，有头 Chrome 直接启动失败；镜像里的 `DISPLAY=:99` 又让脚本跳过告警，所以失败没有任何提示。现改为镜像自行启动 Xvfb 并等它就绪后再运行脚本，不依赖 `init` 进程转发信号。**Docker 用户升级需重新构建镜像**：`sudo docker compose up -d --build`
- 新增推送渠道：Server酱（`SERVERCHAN_SENDKEY`，按 SendKey 前缀自动选择 Turbo / Server酱³ 端点）、企业微信群机器人（`WECOM_BOT_KEY`，`markdown_v2` 消息，上限 4096 字节）、自定义 Webhook（`WEBHOOK_URL`，支持 `$title` / `$content` / `$markdown` 占位符）
- 新增 QQ 开放平台机器人推送（`QQ_BOT_*`）：发送 Markdown 报告，可附截图（上传到 QQ 素材库），群聊与单聊可同时发送
- 新增通知账号备注 `RAINYUN_ACCOUNT_LABELS`，按账号顺序用英文竖线分隔；留空时通知显示雨云账号本身
- 定时模式改为启动后随机延迟 1-5 分钟执行首次签到，每日定时在 `SCHEDULE_TIME` 基础上随机延迟 0-15 分钟（`SCHEDULE_JITTER` 可调，设 `0` 关闭），避免每天固定时刻触发
- 恢复 `docker-compose` 的 `rainyun-once` 单次运行服务：`sudo docker compose --profile once up rainyun-once`
- 通知报告里的账号名做 HTML / Markdown 转义，备注含特殊字符也不会破坏排版
- 同步上游 workflow：合并或推送失败不再静默跳过（标红并通知）；上游历史被重写导致无共同祖先时给出明确报错与手动命令；合并后仍与上游有差异时列出未合入的改动；本地提交都已包含在上游时按 patch-id 自动对齐；手动触发可勾选 `force_sync` 强制对齐
- 感谢 @qiuxtao 在 [PR #8](https://github.com/LeapYa/Rainyun-Qiandao/pull/8) 贡献 Docker 虚拟显示问题的定位、QQ 机器人推送与账号备注

### 2026-12-01 (v3.4)

- 2026-12-01 起，雨云 Cap 从隐形自动验证改为点击触发：点完“500 积分”后需点击页面里的验证按钮才开始 PoW 计算。脚本自动定位 `<cap-widget>` 自定义元素，在其 shadow DOM 内点击 `.captcha-trigger` 触发按钮；找不到按钮时按原流程继续，两种模式与灰度环境都能跑
- 修复 Cookie 过期走密码登录时，登录表单被 Vue 重渲染抛 stale element 直接判失败的问题，改为重试填写
- 签到日志语义化：按钮优先定位主文案 span，奖励日志固定为“选择签到奖励: 500 积分（环境变量 DAILY_REWARD=points）”，页面文案统一转义换行符，日志不再被多行文本打断
- 按钮文案无法识别时判失败并重试，不再按“已签到”静默跳过，避免无声漏签
- 增加北京时间 12:00 兜底触发，并用签到状态缓存去重：当天已成功签到的运行直接跳过脚本，不重复登录雨云，跳过的运行约 17 秒结束
- 日期判断按上海时区计算，跨 UTC 零点不会误判当天是否已签到

### 2026-11-27 (v3.3)

- 2026-11-27 起，雨云签到验证码切换为 Cap。Cap 的 instrumentation 会检测 Selenium 的 `cdc_` 标记、`navigator.webdriver` 与 stealth/指纹篡改，新增 `CLEAN_BROWSER`：关闭 automation 开关、跳过 stealth/指纹脚本、使用 Chrome 原生 UA、Xvfb 有头运行、清理 `cdc_` 标记
- GitHub Actions 与 Docker 默认启用 `CLEAN_BROWSER`：Actions 通过 `xvfb-run` 提供有头环境，Docker 使用基础镜像自带的 Xvfb（`DISPLAY=:99`）
- `CLEAN_BROWSER` 现已默认开启，无需设置；旧模式（headless + stealth + 指纹）无法通过 Cap，该变量降级为调试逃生口，仅对比测试时设 `false`
- 感谢 @3259006402 在 [PR #4](https://github.com/LeapYa/Rainyun-Qiandao/pull/4) 贡献每日签到奖励选择功能
- 新增 `DAILY_REWARD` 环境变量：每日签到奖励可选 `points`（500 积分，默认）或 `lottery`（抽奖券 × 1），不配置时行为与之前完全一致
- 签到弹窗奖励按钮改为按文案匹配选择，命中不到配置的文案时回退到第一个按钮并告警，避免前端再改文案就整段漏签
- 支持别名（integral / 积分 / 500积分 / ticket / 抽奖券 / 抽奖），大小写、空格、下划线不影响解析
- 采纳 Copilot 审查建议：匹配前先等待奖励按钮可见，选中后确认按钮可点击再返回，避免弹窗未就绪时误判文案不匹配或点击失败
- 修复签到结果误报：60 秒轮询结束时若验证码未触发且未见“已领取/已完成”，改判失败走重试，不再误报成功
- 修复发布版本时重复触发签到：`daily-checkin.yml` 的 push 触发限定 `main` 分支（推 tag 不再触发），并加 `concurrency` 互斥，避免两个运行同时对同一账号签到、验证码挑战互相顶掉（11-28 00:08 误报成功的根因）

### 2026-11-26 (v3.2)

- 感谢 @zizaiweiwo 在 [issue #3](https://github.com/LeapYa/Rainyun-Qiandao/issues/3) 反馈页面改动并指出新按钮结构，本次修复据此定位
- 修复雨云积分任务改版导致的签到失败：每日签到由 `<a>领取奖励</a>` 改为 `button.daily-check-in-task`（文字“去签到 / 已完成”），点击后需在弹窗内再点“500 积分”才触发验证码。新版按“点任务按钮 → 点弹窗奖励 → 识别验证码 → 等待已领取”执行，旧结构继续兼容，页面灰度期间不漏签
- 修复改版后积分节点读取失败被误判为签到失败：积分读不到时记 0 并继续，签到结果以按钮/弹窗状态为准
- 验证码轮询不再只依赖旧版 `div#t_verify` 加载框，改为检测实际可见的验证码 iframe，兼容慢网络下弹窗迟到

### 2026-09-24 (v3.1)

- 新增仓库保活机制：GitHub 规定公开仓库 60 天无 commit 推送会自动禁用 scheduled workflow（每日签到运行不算仓库活动，照样被掐）。`daily-checkin.yml` 新增保活步骤，每次运行时检测最后一次提交距今天数，≥45 天（留 15 天缓冲）时自动推送一个轻量 keepalive 提交（写 `.github/keepalive.txt` 时间戳，带 `[skip ci]` 不触发递归），<45 天则跳过。该步骤 `if: always()`，签到失败也会执行；workflow 新增 `permissions: contents: write` 授权推送
- 新增 Fork 自动同步上游：`sync-upstream.yml` 每天北京时间 6:30（签到前 15 分钟）检查上游，有新提交自动合并推送到 Fork 的 main；冲突时优先保留本地修改，其余上游变更照常合入；在上游仓库自身自动跳过。此后 Fork 用户无需再手动 Sync fork
- 修正脚本启动横幅版本号：2.3 → 3.1（v3.0 发布时漏改）

### 2026-09-01 (v3.0)

- 验证码识别切换为纯算法方案（ICR）：黑色区域阈值分割 + 多角度模板匹配 + 贪心冲突消解，一次识别全部目标，替代 ddddocr；`requirements.txt` 移除 ddddocr，解除 Python <3.13 上限与 onnxruntime 的 glibc 强绑定（Alpine 下可用 apk 安装 opencv/numpy 运行）
- 修复 Actions 偶发页面卡住：页面加载策略改为 `eager`（DOMContentLoaded 即返回），跨太平洋慢子资源挂起不再导致 `driver.get()` 卡满超时；新增 `safe_get` 容错跳转，超时后页面实际已就绪则继续流程，不再误判为连接失败
- 修复诊断函数缺失 `import json`/`import requests` 导致页面超时诊断实际失效
- 修复 ChromeDriver 版本错位：`/usr/bin/chromedriver` 固定路径仅限 Docker 使用，Actions 等环境改由 Selenium Manager 自动对齐版本
- 截图压缩优化：压缩实现从 Pillow 切换到项目已有依赖 OpenCV，不为压缩单独引入新依赖；新增 `SCREENSHOT_QUALITY` 配置（默认 35，语义为质量上限），自适应搜索取逐通道 SSIM ≥ 0.95 的最低档，体积不超过所设质量的固定编码；色度 4:4:4 不降采样，修复彩色状态文字渗色；启用 JPEG 优化霍夫曼表与渐进式编码

### 2026-08-10

- 修复登录按钮 `StaleElementReferenceException`：填账号密码可能触发 Vue 重渲染导致 `login_button` 引用失效，改为填完后重新获取按钮再点击；同时 `visibility_of_element_located` 改为 `element_to_be_clickable` 确保 `enabled` 状态
- 修复代理重试反复命中慢代理：删除 `_IN_ACTIONS` 硬编码，改为 `check_rainyun_blocked()` 实时探测 `app.rainyun.com` 可达性决定是否走代理（雨云拦截为动态策略，未拦截时直连）；`get_freeproxy_ip` 新增 `exclude_ips` 参数，重试时跳过本轮已失败代理；`check_rainyun_blocked` 异常分支细化（仅连接类异常判拦截，网络毛刺不误判）；拦截探测结果缓存 5 分钟避免重试反复吃 timeout
- 修复直连场景下 renderer 超时误判为代理失败：动态探测改为直连后，Actions runner 性能波动导致的 renderer 超时被误判为 `proxy_failed=True`。区分代理/直连场景，有代理时触发换代理，直连时走普通重试
- 新增页面加载超时诊断信息：记录浏览器状态（URL/title/readyState/page_source 长度）和服务端连通性（requests 探测响应时间），区分网络波动/服务端慢/页面资源卡住三种场景
- 新增 Chrome 性能日志：页面超时时 dump 卡住期间的关键网络请求（失败请求/慢响应 TTFB>1s/主文档请求），可直接看出是 DNS/TTFB/资源下载哪个环节卡住
- 移除改进版 freeproxy 依赖：拦截自动代理改用自建轻量级抓取模块（5 个国内代理源并发抓取 + 探针验证找到即停），`requirements.txt` 不再包含 `git+https` 的 GitHub 依赖，国内安装不受 DNS 污染影响
- 移除 ip2region 离线定位依赖：国内源（89IP/快代理/齐云/开心）代理本身即 CN，ProxyScrape 自带国家码过滤，无需 ip2region.xdb

### 2026-08-03 (v2.3)

- 新增海外 IP 自动代理：海外环境（GitHub Actions、海外 VPS、Docker 等）被雨云拦截时，自动检测并抓取国内免费代理绕过拦截（基于改进版 freeproxy，找到可用即停，免配置）
- 新增签到状态校验：点击领取奖励后轮询检查按钮是否变为“已完成”，检测验证码加载框（三个点）防止网络慢导致误判
- 修复密码错误检测遗漏：密码错误时 toast 弹出后仅存在约 5 秒，但代码先等验证码超时后才检测，导致 toast 早已消失。改为验证码等待期间每 0.5 秒同时轮询 toast 错误提示，使用精确 XPath 定位 Vue-Toastification toast 元素，密码错误时秒级捕获
- 修复签到按钮 XPath：去掉末尾 `/a`，签到完成后按钮变为“已完成”时不再抛 `NoSuchElementException`
- 修复慢代理登录超时：用 `WebDriverWait` 轮询 URL 跳转替换固定 `sleep(5)`，最长等待 30 秒，避免代理慢导致误判“账号密码错误”
- 修复重试代理复用：重试时复用上次代理 IP，避免换 IP 导致服务器 Cookie 失效进而被迫走密码登录
- 修复截图并发竞争：多账号同秒截图时临时 PNG 文件名带账号标识，避免互相覆盖导致压缩失败
- 修复截图压缩失败回退逻辑：压缩失败时不再回退原始 PNG（避免邮件体积过大），改为放弃截图
- 优化登录失败诊断：区分“未配置账号密码”/“账号密码错误”/“跳转异常”，提示检查环境变量/GitHub Secrets
- 修复签到失败时 Actions 仍显示绿色成功的问题（补 `sys.exit(1)`）
- 精确化领取奖励按钮 xpath，避免误匹配“关注雨云”旁的同名按钮
- 推送通知响应超时从 10 秒延长到 30 秒

### 2026-03-30

- CI环境下隐藏积分信息
- 修复通知内容超长被截断问题，自动降级报告格式
- 增加截图嵌入策略配置（all / failed_only / none）

### 2026-02-04

- 支持多账号并发执行
- 优化日志输出，增加用户标识，提升多账号管理的可读性
- 关闭无图模式
- 调整Action默认执行时间

### 2026-02-03

- 优化点击逻辑，避免重复签到时报错显示异常
- 支持截图发送到通知功能中
- 压缩图片，减少通知大小

### 2026-01-31

- 根据账号随机浏览器指纹，增加反爬虫机制。
- 增加Cookie持久化功能，避免重复登录。
- 无图模式，减少资源占用。
- 新增代理IP支持，每个账号可独立使用不同代理IP。

### 2026-01-30

- 增加通知功能，支持PushPlus、WXPusher、钉钉、邮件通知。

### 2026-01-29

- 修复因前端弹窗导致的签到失败问题，优化自动化交互逻辑。
- 增强安全性与易用性，支持通过 `.env` 配置账号密码及运行参数，并完善文档说明。

</details>

## 常见问题

### Q: ARM 开发板 / 低内存设备报错 `Timed out receiving message from renderer` 或 `页面渲染无响应（本机 CPU/内存不足）`？

这不是雨云连不上，也不是代理坏了，而是**浏览器渲染进程在本机没抢到足够的 CPU/内存**，Chromedriver 等不到渲染进程回包就抛了这个超时。排查顺序：

1. **去掉容器 CPU 限额**：旧版 `docker-compose.yml` 给 `rainyun-once` 限了 `cpus: '0.3'`、`rainyun-schedule` 限了 `0.5`，在桌面 x86 上够用，但在 RK3566（Cortex-A55）这类低功耗 ARM 核上连 DOMContentLoaded 都跑不完。升级到 v3.7 的 compose（默认**不设 CPU 上限**，由调度器动态分配所有空闲核心），删掉本地 `docker-compose.override.yml` 里残留的 `cpus` 配置，再执行 `docker compose up -d` 重建容器。
2. **超时自适应或手动调大**：`PAGE_LOAD_TIMEOUT`（页面加载）和 `CAP_TIMEOUT`（Cap PoW 与结果确认，范围 45 至 240s）默认都是 `auto`（启动时实测浏览器 JS 跑分，快核缩短、弱核/被限流机器放宽，日志里会打印 `CPU 实测性能: JS基准耗时 xx ms，算力系数 x.xx`）；若仍嫌短可在 `.env` 里显式设 `PAGE_LOAD_TIMEOUT=120`、`CAP_TIMEOUT=180`。
3. **开启低资源参数**：`LOW_RESOURCE_MODE` 默认 `auto`（内存上限 ≤1536MB 或 CPU 配额 <1 核时自动开启），也可在 `.env` 显式设 `LOW_RESOURCE_MODE=true`。
4. **检查是否 OOM、被限额限流或宿主机无 swap**：v3.7 超时时诊断日志会打印容器 CPU 配额、内存上限、`CPU配额限流`（`nr_throttled`）和 cgroup `OOM kill` 次数：
   - `CPU配额限流` 次数持续上涨 → 容器 `cpus` 限额仍太紧（检查是否有旧的 compose 或 `docker-compose.override.yml` 残留 `cpus`）；
   - `CPU配额限流` 为 0 但 `算力系数` 很低 → CPU 本身单核性能弱，代码已自动放宽超时，可用 `PAGE_LOAD_TIMEOUT` / `CAP_TIMEOUT` 再手动加余量；
   - `oom_kill` 在增长 → 内存不够，把 `DOCKER_MEM_LIMIT` 调到 `1.5g` 并给开发板配置 swap。

### Q: 日志里的 CPU 实测性能、算力系数、MAX_WORKERS=auto 是什么意思？为什么改了 `auto` 没生效？

- **CPU 实测性能（算力系数）**：启动浏览器后在页面引擎（V8）里跑一段固定 JS 负载，与桌面 x86 参考基准对比得出的相对速度。约 `1.0` 为主流桌面单核水平，`>1` 更快（如锐龙 9），`<1` 偏弱（如老至强或 Cortex-A55，或被容器 CPU 限额拖慢）。它只是用来缩放超时秒数，**不代表给容器分配了几个核**。
- **CPU 核心分配**：默认 compose **不设 `cpus` 上限**，容器能用多少核由 Linux 调度器按宿主机实时空闲情况自动分配；`MAX_WORKERS` 只管同时开几个浏览器签到（`auto` 时会先扣除宿主机当前繁忙 CPU 负载，再看内存预算，范围 1 至 4）。
- **从旧版本升级后 `auto` 没生效？** 检查本地 `.env`：旧 `.env` 里如果已经写了 `TIMEOUT=30000` 或 `MAX_WORKERS=1` 这类固定数值，优先级高于代码默认的 `auto`。把对应行改成 `auto`（或删掉该行用默认值）后执行 `docker compose up -d` 重建容器即可。

### Q: 从 v3.6 或更早版本升级 Docker 后，CPU 限额或超时配置没变化？

`docker compose pull` 只更新镜像，不会改容器现有的资源限制；`up -d` 在 compose 配置没变时也不会重建容器。升级 v3.7 时请同步新的 `docker-compose.yml`（v3.7 默认移除了 `cpus` 硬上限），检查同目录 `docker-compose.override.yml` 里是否残留 `cpus`，然后在项目目录执行：

```bash
sudo docker compose up -d --force-recreate
```

重建后容器就会去掉旧的 0.3 / 0.5 核限额。若只是 `.env` 参数（如 `TIMEOUT`、`MAX_WORKERS`）未生效，检查其中是否写了固定数值覆盖了 `auto`，详见上方日志说明那条问答。

### Q: git clone / git pull 连不上 GitHub 或很慢怎么办？

默认拉取项目的命令走了国内 GitHub 加速镜像 `ghproxy.net`（已实测可正常 clone 本仓库并保留完整历史；备用可用 `gh-proxy.com`）。注意不要加 `--depth 1` 做浅克隆：后续 `git pull` 更新和仓库内置的 Fork 自动同步上游 workflow 都需要完整的提交历史。

第三方镜像可能出现临时不可用、缓存延迟或完整历史包（约 18MB）下载较慢，遇到 clone / pull 失败或太慢时可以：

- 确认命令是在**服务器 / NAS 的项目目录**里执行，先试一次 `git pull` 或重新 clone；
- 服务器能直连 GitHub 或已配置 git 代理时，改用官方地址 `git clone https://github.com/LeapYa/Rainyun-Qiandao.git`（速度通常比免费加速镜像快），或对已有仓库执行 `git remote set-url origin https://github.com/LeapYa/Rainyun-Qiandao.git` 切回官方源；
- 切回官方源后仍是同一个仓库，后续 `git pull` 不会丢失已修改的 `.env` 和本地文件。

### Q: Docker 镜像源怎么选？和 ghcr.io 有什么区别？

**默认使用国内镜像 `ghcr.nju.edu.cn`**

v3.7 起 `docker-compose.yml` 默认拉取 `ghcr.nju.edu.cn/leapya/rainyun-qiandao:latest`（南京大学 GHCR 镜像站），国内网络可直接 `docker compose pull`，无需代理或本地编译。实测该镜像与官方 `ghcr.io` 的镜像清单摘要一致，且 `linux/amd64` 与 `linux/arm64` 双架构齐全；它是第三方公益镜像站，可能有同步延迟或临时限流。

- **切回官方 `ghcr.io` 源**：海外服务器、需要第一时间拿到 GitHub Actions 刚推送的版本，或国内镜像站临时不可用时，在 `.env` 中设置 `GHCR_IMAGE=ghcr.io/leapya/rainyun-qiandao:latest`，再执行 `sudo docker compose pull && sudo docker compose up -d`。官方源由 Actions 直接推送、最权威且无第三方依赖，但国内直连时镜像层会跳转到 `pkg-containers.githubusercontent.com`，实测大层下载很慢甚至超时。
- **关于 `ghcr.m.daocloud.io`**：DaoCloud 的公共镜像站有项目白名单限制，实测拉取本仓库镜像会返回 `not in the allowlist`（未加入白名单），因此不推荐。
- 不想改 `.env` 也可以在 `docker-compose.override.yml` 中覆盖对应服务的 `image`，长期生效且不影响 `git pull`。

**本地编译源码（不走预构建镜像）**

本地编译走 `docker-compose.yml` 保留的 `build: .` 回退，在 compose 目录执行 `sudo docker compose up -d --build` 即可。本地构建使用 `debian:trixie-slim` 加 Debian 官方 `chromium` 与 `chromium-driver`（压缩体积约 450MB），apt 和 pip 默认走清华源，无需访问 GitHub 或 Google 下载浏览器。

本地编译只需先从 Docker Hub 拉约 28.5MB 的基础镜像 `debian:trixie-slim`：
- 常规做法是给 Docker 配置镜像加速器。
- 如果 `auth.docker.io` 连接 EOF 拉不动，可先用可用的公共镜像代理拉取再改成本地同名标签（实测 DaoCloud 的 Docker Hub 代理可用）：

  ```bash
  docker pull docker.m.daocloud.io/library/debian:trixie-slim
  docker tag docker.m.daocloud.io/library/debian:trixie-slim debian:trixie-slim
  sudo docker compose up -d --build
  ```


### Q: Chromium 下 Cap 验证码不通过，如何切换回官方 Chrome 镜像？

仓库备了 `Dockerfile.selenium`（基于 `selenium/standalone-chrome:4.55.0` 多架构镜像，约 1GB）。把 `docker-compose.yml` 中对应服务的 `build: .` 改为 `build: { context: ., dockerfile: Dockerfile.selenium }`，然后执行 `sudo docker compose up -d --build` 在本地构建运行即可。

### Q: 青龙面板也跑在 Docker 里，v3.6 换了 Dockerfile 会影响青龙吗？

不会。青龙容器虽然基于 Docker，但签到用的是**青龙镜像自身的 Python 环境**直接运行 `rainyun.py`（依赖装在青龙容器内，浏览器用 `apt` 装 Chromium），**不使用本项目的 `Dockerfile` 或 `docker-compose.yml`**。因此镜像基础层更换为 `debian:trixie-slim` 对青龙无影响，`requirements.txt` 未改动，原 `xvfb-run` / `task` 任务命令和环境变量保持不变。同步代码后照常运行即可。

### Q: GitHub Actions / 海外 VPS 环境下签到失败，提示“代理过慢导致登录超时”或浏览器显示 This site can't be reached？

雨云于 2026 年 8 月更新了海外 IP 拦截策略，海外环境（GitHub Actions、海外 VPS、Docker 等）访问 `app.rainyun.com` 会被拒绝连接。程序会自动检测拦截并抓取国内免费代理绕过。免费代理质量参差不齐，慢代理可能导致登录请求未在 30 秒内完成。程序会自动标记失败代理并换新代理重试，最多重试 3 次。如果所有代理都太慢，可以尝试：

- 重新触发一次运行（每次抓取的代理不同）
- 自行配置优质代理（设置环境变量 `HTTP_PROXY` / `HTTPS_PROXY`）

### Q: 提示“账号或密码错误”但我的密码没问题？

请先到 [雨云登录页](https://app.rainyun.com/auth/login) 手动登录确认账号密码是否正确。如果手动登录正常但签到仍报错，请提 [Issue](https://github.com/LeapYa/Rainyun-Qiandao/issues)。

### Q: 日志显示“代理过慢”但实际上是密码错误？

代理太慢时，登录 API 请求无法完成，页面既不跳转也不弹出错误提示，程序无法区分是代理问题还是密码问题。只有代理够快时，API 返回 400 后页面才会弹出 toast 错误提示，程序才能捕获并报告“账号或密码错误”。这种情况下多试几次（或换好代理）就能看到真正的错误原因。

### Q: 提示“未配置雨云账号密码”？

说明 `RAINYUN_USERNAME` 或 `RAINYUN_PASSWORD` 环境变量为空。请按 [食用方法](#食用方法) 中的步骤配置 GitHub Secrets。

### Q: 签到成功但 Actions 显示红色失败？

这通常是因为签到过程中出现了非致命异常（如截图保存失败），但签到本身已成功。查看日志中是否有“签到成功”字样即可确认。如果确实签到失败，日志会明确标注失败原因。

### Q: 报错 `NoSuchElementException` / `TimeoutException`，提示找不到元素或等待超时？

网页加载缓慢导致元素未及时渲染。可尝试延长超时等待时间，或更换连接性更好的国内主机。

若日志显示“未找到签到入口”且按钮文字变为“去签到”，说明雨云页面已改版，请将代码更新到 v3.2 及以上。

### Q: Fork 后定时任务不执行？

GitHub 对 Fork 仓库的定时任务有限制，需要手动激活：

1. 进入 Fork 仓库的 **Actions** 页面
2. 点击 **I understand my workflows, go ahead and enable**
3. 首次需要手动触发一次运行，之后定时任务才会生效

另外注意：GitHub 规定**公开仓库 60 天内没有 commit 推送，会自动禁用 scheduled workflow**（定时签到每天在跑也不算仓库活动，只有提交才算）。被禁用前 GitHub 会发邮件提醒，届时到 Actions 页面手动 **Enable** 即可恢复。本项目已内置仓库保活机制（最后提交距今 ≥45 天时自动推送 keepalive 提交），只要定时任务还在正常运行就不会触线；若你的 Fork 停用过，手动 Enable 一次后保活机制会继续生效。

### Q: Fork 后还需要手动 Sync fork 获取更新吗？

v3.1 起不需要。仓库内置同步上游仓库 workflow，每天北京时间 6:30 自动检查上游并合并更新到你的 Fork（你本地的修改在冲突时优先保留）。唯一的例外：v3.1 之前 Fork 的老仓库还没有这个 workflow，需手动 Sync fork 一次把 v3.1 拉下来，之后即全自动。

需要知道的几点：

- Fork 出来的仓库 workflow 默认是禁用的，要到 Actions 页面点一次 **Enable** 才会开始同步。
- 本地提交如果都已包含在上游（按 patch-id 判定），且工作树与上游完全一致，workflow 会直接对齐上游，不需要手动操作；此时只重写历史，不会改动任何文件内容。
- 本地分叉提交的作者如果全部来自上游（说明本地没有你自己的改动，只是持有上游旧版本），也会对齐到上游并给出警告；如果作者是你自己，则保留本地改动、只合并上游更新。
- 冲突时优先保留本地意味着上游对同一处代码的修复合不进你的 Fork：同步会显示成功，但你运行的仍是自己那一版，此时 workflow 会列出没合进来的上游改动。
- 如果你的 PR 被上游 squash 合并，你的提交不会出现在上游历史里，之后同步无法快进、只能走冲突保留本地那条路，上游后续改动同样可能合不进来。
- 上游历史被重写过的老 Fork 与上游没有共同祖先，同步会直接失败，并在日志里给出两种手动处理命令。
- 自动合并或推送失败时 workflow 会标红并给你发邮件（见 Actions 页面），不会静默跳过。

同步失败、或想彻底对齐上游时，到 Actions 页面手动触发同步上游仓库并勾选 **force_sync**：会丢弃本地 main 的所有改动、强制对齐上游，有本地修改请先备份。

### Q: 点了“500 积分”后一直停在弹窗 / 日志显示“等待签到完成中...”？

雨云签到已改用 Cap 验证码，Cap 会检测 Selenium 的 `cdc_`、`navigator.webdriver` 以及 stealth/指纹篡改。`CLEAN_BROWSER` 默认开启（Docker 镜像自行启动 Xvfb，Actions 用 `xvfb-run`），无需设置；VPS/青龙等无桌面 Linux 只需用 `xvfb-run` 运行。旧模式（headless + stealth + 指纹）已无法通过 Cap，该变量仅在调试对比时设为 `false`。

## 致谢

感谢以下开源项目、贡献者与反馈者的支持。

**上游与参考项目**

| 项目 | 作者 | 关联说明 |
| --- | --- | --- |
| [Rainyun-Qiandao](https://github.com/SerendipityR-2022/Rainyun-Qiandao) | [@SerendipityR-2022](https://github.com/SerendipityR-2022) | 本项目上游与开发基础 |
| [RainyunCheckIn](https://github.com/FalseHappiness/RainyunCheckIn) | [@FalseHappiness](https://github.com/FalseHappiness) | 验证码识别模块（ICR）思路来源，经上游移植引入 |
| [freeproxy](https://github.com/CharlesPikachu/freeproxy) | [@CharlesPikachu](https://github.com/CharlesPikachu) | 免费代理源选取参考 |

**代码贡献**

| 贡献者 | 贡献内容 | 链接 |
| --- | --- | --- |
| [@3259006402](https://github.com/3259006402) | 每日签到奖励选择（`DAILY_REWARD`） | [PR #4](https://github.com/LeapYa/Rainyun-Qiandao/pull/4) |
| [@qiuxtao](https://github.com/qiuxtao) | QQ 开放平台机器人推送（含截图上传与素材清理）、通知账号备注（`RAINYUN_ACCOUNT_LABELS`）、报告 HTML/Markdown 转义，以及 Docker 缺少 X server 根因定位 | [PR #8](https://github.com/LeapYa/Rainyun-Qiandao/pull/8) |

**问题反馈与建议**

| 反馈者 | 反馈或建议内容 | 链接 |
| --- | --- | --- |
| [@zizaiweiwo](https://github.com/zizaiweiwo) | 反馈签到页面结构改动并指出新按钮位置 | [issue #3](https://github.com/LeapYa/Rainyun-Qiandao/issues/3) |
| [@acmsz](https://github.com/acmsz) | 反馈 ARM64 设备部署需求，推动多架构支持 | [issue #13](https://github.com/LeapYa/Rainyun-Qiandao/issues/13) |
| [@CHminggao](https://github.com/CHminggao) | 反馈低功耗 ARM 设备超时问题并提出超时时间环境变量化的建议 | [issue #14](https://github.com/LeapYa/Rainyun-Qiandao/issues/14) |

> [!NOTE]
> **免责声明与使用须知**
>
> - ⚠️ 本项目仅供技术交流与学习参考，请严格遵守相关法律法规，切勿将其用于任何商业或非法用途。
> - 🚫 将本项目分享到任何雨云官方相关讨论社区/群组是极其不明智的行为，请不要这么做！
> - 💡 开源不易，在您进行分发、搬运或二次开源时，请务必保留原项目出处及致谢信息，感谢您的理解与尊重！
