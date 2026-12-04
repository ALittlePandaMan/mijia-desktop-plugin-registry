# 米家 Desktop 插件目录

商店从 main 分支读取 `registry-v1.json`。已审核条目通过名称、简介、仓库名和分类参与搜索。

1. 在自己的公开仓库创建稳定的 GitHub Release，上传 `mijia-plugin.zip`。
2. 新增或更新目录条目，填写 ID、名称、版本、仓库、标签与下载资产的 SHA-256。
3. 运行 `python validate.py --archive 路径/mijia-plugin.zip`。在 PR 中附上 Release 链接、声明权限、离线验证结果与许可证。
4. 维护者核对源码、发布包和权限，合并后打开客户端插件商店即可搜索。

`reviewedHidDigests` 用于需要受限 HID 集合的插件。维护者应按具体版本核对设备匹配、输入输出报告及命令范围，再接受对应摘要。每个版本单独审核。目录收录和官方发布者身份分开校验。
