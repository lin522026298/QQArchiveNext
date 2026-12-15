# QQArchiveNext · QQ 本地聊天档案

Windows QQ 聊天归档工具：本地持续采集、历史记录统一浏览、搜索与时间线、原始字段和版本保留、媒体关联、完整去重备份和新目录恢复。

桌面 App 与 Web UI 共用界面，GUI 与 Agent 共用后台操作。没有内置大模型；你可以让有本地执行权限的 Agent 使用 JSON CLI，全程无需模拟键鼠。

## 下载与首次使用

从 [v1.1.5 Release](https://github.com/lin522026298/QQArchiveNext/releases/tag/v1.1.5) 下载 **QQArchiveNext-1.1.5-Windows-x64.zip** 和 SHA256SUMS.txt，核对 SHA-256 后完整解压。需要 Windows x64、.NET Framework 4.8 和 Microsoft WebView2 Runtime；运行便携程序不需要安装 Python。

**程序包不含任何聊天、账号数据或源密钥。** 双击 QQArchiveNext.exe，可选择已有档案或自己的完整迁移包。已有迁移包的 Start.cmd 可打开图形验证、恢复助手。恢复写新目录，默认执行完整文件和记录校验。

新建采集档案：准备你本人授权的 QQ 数据库、对应的 **原始 16 字节密钥文件**、QQ.exe 和可选 nt_data 媒体目录，然后在解压目录打开 PowerShell：

```powershell
.\Configure-QQArchive.ps1 -StateRoot D:\QQArchive `
  -Database D:\QQData\nt_msg.db -KeyFile D:\LocalSecrets\source.key `
  -ClientExe 'C:\Program Files\Tencent\QQNT\QQ.exe' `
  -MediaRoot D:\QQData\nt_data -AccountAlias account
```

StateRoot 必须是尚不存在的新目录，与原数据和解压程序目录分开。配置工具复制程序、只读验证首次采集，并保留原来源。随后打开 **D:\QQArchive\application\QQArchiveNext.exe**，在界面中开启持续归档。登录自启默认关闭，可在设置中选择开启。

**本版本仅验证 Windows QQ 9.9.19.34467 的输入布局。** 不自动发现密钥、不读取 QQ 进程内存、不代替 QQ 登录。没有对应密钥时不能新建采集；已有完整档案的浏览和恢复不需要 QQ 登录。执行策略拦截脚本时，先检查脚本内容，再按自己的 Windows 策略允许本次脚本运行。

## 日常使用

- 关闭窗口默认留在托盘；“安全退出整个工具”才停止采集。设置中可调整关窗行为、自启、重要通知及巡检间隔。
- 普通重试静默退避，重要故障持久去重限频，点击通知直达具体原因和处理入口。
- 聊天页提供会话、搜索、时间线和日期定位；单条记录可查看来源、原生字段、已观测版本及媒体。
- 备份页可创建、固定及验证备份点，恢复到新目录，导出包含自己资料和恢复材料的完整迁移包。将私人迁移包完整复制到另一台 Windows 电脑后恢复。
- 媒体默认每 30 分钟检查，后台 CPU 较低优先级。耗时随文件数量、源盘和整机状态变化，不承诺固定 30 秒。

完整档案、备份及迁移包可能包含源密钥、私人聊天和媒体，请自行保管，**不要上传到公开仓库或 Release**。该工具保存已成功观测到的本地资料，不承诺手机/云端全部历史、已消失的中间变化或任意未来 QQ 版本。

[使用说明](docs/usage.md) · [Agent 接口](docs/agent.md) · [源码构建](docs/build.md) · [验证与边界](docs/verification.md) · [安全说明](SECURITY.md)

## 上游项目与资料来源

- Windows／Android 数据库密钥外部工具由 QQBackup 独立维护，按设备与客户端版本核对其说明。 [qq-win-db-key](https://github.com/QQBackup/qq-win-db-key) · [QQDecrypt](https://github.com/QQBackup/QQDecrypt)
- NTQQ 消息结构化组件的上游及授权说明。 [nt_msg_db_util](https://github.com/QQBackup/nt_msg_db_util) · [QQNT_Export（历史导出参考）](https://github.com/Tealina28/QQNT_Export) · [本项目第三方来源](qq_archive_next/ORIGIN.md)
- 手机 QQ 的聊天记录迁移与备份可以整理原始资料。QQArchiveNext 处理已取得且可验证的输入，官方 `MsgBackup` 文件须先走对应的恢复流程。 [QQ 聊天记录迁移、备份与恢复](https://consumer.huawei.com/cn/support/content/zh-cn01118495/)

## 开源与来源

GPL-3.0。第三方许可和对应源码随包保留，详见 [第三方来源](qq_archive_next/ORIGIN.md)。与腾讯没有隶属或背书关系；仅用于本人数据或明确获得授权的数据。

## 1.1.0：滚动恢复点

新建仓库默认只保留最近两个成功点和全部固定点，存在退役数据时每七天验证整理一次。需要长期留存的点请先固定。旧仓须显式成功执行一次验证整理才启用滚动保留，安装升级本身不会淘汰旧点。失败或取消的备份保留原可用点。详见 [仓库整理](docs/repository.md)。GUI、CLI 和 Agent 共用 `repository.status`、`repository.compact`、`repository.recover`；切换有落盘日志、互斥锁和崩溃回退，原始资料、版本及附件关联保留。

1.1.1 补齐迁移包与恢复目录的整理保护、长结构校验的取消检查点和便携文档链接；独立新仓先顺序写入，再一次建立摘要索引，减少临时写入，发布前仍执行完整校验和落盘。

## 1.1.2 大账号采集

缩短读取保护的持有时间，将可在稳定截面外完成的核验移到保护外。保留 30 秒保护上限和一致性检查，超时会安全退出，已成功归档的数据仍可使用。源库频繁变化时仍可能重试。现有档案和备份格式沿用。

## 1.1.3 采集收尾校验

主库修改时间发生变化时，在同一个 30 秒保护预算内流式复核完整主库字节和 WAL，再确认来源状态稳定。只有全部复核通过才提交，内容变化、持续变化和超限仍会安全退出。现有档案可直接使用。

## 1.1.4 群名查找

会话列表可按归档里已有的群名筛选。名称来自所选账号随备份保留的群资料快照，群号和会话标识照常可用。未保存名称的会话继续显示群号或 UID。群名反映快照时间。

## 1.1.5 高频写入与自动补采

高频写入时，主库修改时间反复变化会触发有次数上限的完整哈希复核。只有主库字节、文件身份、长度、WAL 提交前缀及读取保护均通过校验才接收切面。保留 30 秒保护上限。采集期间的新写入会触发后续检查，暂时失败后自动补采来源中仍可读取的记录。

普通重试保持静默。默认采集间隔下，来源繁忙时等待 30、60、120 秒再试，随后每次等待 120 秒。读取保护超时后至少等待 60 秒。实际间隔还包括采集、排队和轮询时间。状态与处理可查原因、下次重试和重新检查入口。连续失败至少 3 次且持续 2 小时才升级普通故障，认证、版本、完整性和磁盘空间等严重故障立即列为重要。系统通知全局至少间隔 15 分钟，同一故障 6 小时内最多一次。
