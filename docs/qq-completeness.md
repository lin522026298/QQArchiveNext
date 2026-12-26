# QQ Archive Next 1.1.6 本地维护说明

- 普通检索和会话上下文补充显示群公告正文、私聊与群聊文件名。原始行、已记录的解析结果与原全文索引保留。首次检索生成 cache/card-search-v2.sqlite，旧档案首次查询可能较慢。换电脑只需保留完整正式归档，缓存可重建。
- search 参数 conversation 使用 conversations 返回的 key，在分页之前限定会话。media 加 diagnostics=true 返回 items 和 reason，缺省仍返回数组。无可识别媒体段不代表原始消息一定没有附件。
- 同账号 Pic 下 Thumb 目录中与消息 MD5 同名的 _720.jpg 仅供预览。名称关联不能证明原件内容。按 SHA-256 复制预览时也不能把它标为原图。
- 正式采集不会遍历个人下载目录。对已选定的一条原生附件，可在退出归档后台后用项目 Python 环境运行以下命令。目录限可信的本地文件夹，按消息附件原名定位，MD5 不符则拒绝。已入库的对象由既有备份流程覆盖。不要手动改动数据库或对象。

```powershell
python scripts/qq_import_download.py --state <归档目录> --source <来源ID> --message <发布消息ID> --segment <段号> --folder <下载目录绝对路径>
```

可用 tests/test_qq_supplement.py 与 tests/test_qq_next_reader.py 验证增量变更、旧版本回归、会话隔离、文件取件与缩略图边界。大库采集视图须使用项目的 decoded_connection 在稳定截面检查，标准 SQLite 的锁字节页约定与 NTQQ 不同。
