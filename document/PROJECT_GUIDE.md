# NSP 资源与脚本逆向项目完整文档

## 1. 是什么

### 1.1 项目定义

这是一个针对 Nintendo Switch 游戏资源的静态分析与资源提取项目。  
项目目标不是“只把文件解出来”，而是建立一套从零开始、可重复执行、可继续扩展的完整工作流。

本项目当前处理对象位于：

- `C:\Users\Kino\Desktop\nsp`

当前目录中的关键输入包括：

- `NEKOPARA Vol 3 [010045000E418000][v0].nsp`
- `NEKOPARA+Vol+3[010045000E418800][US][v65536].nsp`
- `prod.keys`
- `title.keys`
- `hactool.exe`

当前项目已经产出的关键目录包括：

- `base_exefs`
- `base_romfs`
- `update_exefs`
- `_out`
- `_tools`

这说明项目已经进入“资源结构确认 + 批量提取 + 脚本结构分析”的阶段。

### 1.2 项目目标

本项目的目标分成四层：

1. 从 `NSP` 中提取出可分析的可执行文件和资源文件。
2. 识别游戏资源容器格式，提取图片、脚本、音频等实际资源。
3. 识别脚本的真实格式，判断是明文、压缩包、加密数据还是字节码。
4. 建立一套零基础也能重复执行的工程化流程。

### 1.3 本项目最终希望得到什么

最终希望得到以下成果：

- 一套可重复的解包流程
- 一套可重复的资源提取流程
- 一套对游戏加密与脚本结构的理解模型
- 一套可直接使用的脚本工具
- 一份零基础可操作文档

---

## 2. 为什么

### 2.1 为什么不能只靠“随便打开文件看看”

因为 Switch 游戏的资源通常不是直接裸露的。

常见情况包括：

- 程序本体在 `ExeFS` 中，不在 `romfs`
- 资源包往往不是自描述格式
- 同名资源可能还要依赖配套的 `info` 文件
- 某些脚本、图片、音频资源可能是二次封包
- 某些文件扩展名并不能说明真实格式

如果一开始没有结构化方法，常见后果是：

- 把资源文件误认为可执行文件
- 把容器文件误认为目标数据
- 把二级封包误认为“损坏”
- 在错误方向上浪费大量时间

### 2.2 为什么先分析 `main`

因为程序本体决定：

- 资源如何命名
- 资源如何挂载
- 资源是否加密
- 加密用什么 key / seed
- 资源包如何索引

不先看 `main`，你只能盲猜格式。  
先看 `main` 的意义是：把“猜”变成“验证”。

### 2.3 为什么需要把流程写成文档

因为逆向不是一次性动作，而是反复试错、修正、扩展。

写文档的意义有三层：

1. 防止自己几天后忘记关键判断链。
2. 让别人能从零复现。
3. 让后续新增内容有稳定基线。

---

## 3. 怎么做

这一部分是项目的核心。  
下面按照真正可执行的顺序，从零开始说明。

---

## 4. 阶段一：准备环境

### 4.1 需要什么工具

最小工具集建议如下：

- `hactool.exe`
- `prod.keys`
- `title.keys`
- `IDA`
- `nx2elf.exe`
- `FreeMote / PsbDecompile`
- `Python 3`

### 4.2 每个工具的作用

`hactool.exe`

- 用来解 `NSP / NCA / RomFS / ExeFS`

`prod.keys` / `title.keys`

- 用来提供 Switch 内容解密所需密钥

`nx2elf.exe`

- 用来把 `ExeFS/main` 这类 NSO 转成 ELF，方便 IDA 分析

`IDA`

- 用来分析主程序逻辑
- 用来追资源挂载、资源解密、脚本处理

`FreeMote / PsbDecompile`

- 用来处理 `PSB / PSB.m / MDF` 类资源

`Python`

- 用来写批量提取、格式解析、字节码导出等自动化脚本

### 4.3 为什么这些工具是必要的

因为这个项目不是单一格式。

它同时包含：

- Nintendo Switch 容器格式
- NSO/ELF 可执行
- `MDF / PSB.m` 资源容器
- Squirrel 字节码脚本

没有统一工具能一步完成全部流程，所以必须拆开处理。

---

## 5. 阶段二：从 NSP 提取基础内容

### 5.1 输入文件

本项目基础目录：

- `C:\Users\Kino\Desktop\nsp`

核心输入：

- `NEKOPARA Vol 3 [010045000E418000][v0].nsp`
- `NEKOPARA+Vol+3[010045000E418800][US][v65536].nsp`

### 5.2 目标输出

需要得到：

- `base_nca`
- `base_exefs`
- `base_romfs`
- `update_nca`
- `update_exefs`

### 5.3 这样做的意义

这是把“商店分发包”变成“程序与资源”的第一步。

只有拆出：

- `ExeFS`
- `RomFS`

后续才有分析价值。

### 5.4 判断是否成功

成功标志包括：

- `base_exefs\main` 存在
- `base_romfs` 下有实际资源文件
- 能看到 `*_body.bin`、`*_info.psb.m` 这类资源对

---

## 6. 阶段三：识别真正的主程序

### 6.1 错误做法

不要把下面这些资源文件当成主程序：

- `base_romfs\bin\image_body.bin`
- `base_romfs\bin\script_body.bin`

这些是资源，不是可执行。

### 6.2 正确做法

真正要分析的是：

- `C:\Users\Kino\Desktop\nsp\base_exefs\main`

必要时也可以分析更新版：

- `C:\Users\Kino\Desktop\nsp\update_exefs\main`

### 6.3 为什么是它

因为 `base_exefs\main` 的头是 `NSO0`。  
这说明它是 Switch 可执行文件。

### 6.4 把 main 转 ELF

命令示例：

```cmd
"C:\Users\Kino\Desktop\nsp\base_romfs\bin\nx2elf.exe" "C:\Users\Kino\Desktop\nsp\base_exefs\main" "C:\Users\Kino\Desktop\nsp\base_exefs\main.elf"
```

### 6.5 这样做的意义

IDA 对 ELF 的支持通常比对原始 NSO 更方便。  
这样做的目标是提升后续静态分析效率。

---

## 7. 阶段四：在 IDA 中建立静态分析入口

### 7.1 导入建议

打开：

- `C:\Users\Kino\Desktop\nsp\base_exefs\main.elf`

文件类型选择：

- `ELF64 for ARM64`

处理器选择：

- `ARM little-endian`

### 7.2 为什么这样选

Nintendo Switch 主程序架构是：

- `ARM64`
- `little-endian`

### 7.3 常见警告

可能出现：

- `The SHT is corrupt and has some overlapping sections`

这通常不是致命错误，多见于 `nx2elf` 产物。

### 7.4 判断能否继续分析

如果满足以下条件，一般可以继续：

- 能进入反汇编视图
- 函数数量正常
- 字符串可读
- 交叉引用可用

如果出现以下情况，需要换方案：

- 函数极少
- 段结构错乱
- 字符串完全异常

---

## 8. 阶段五：通过 IDA 找到资源系统关键逻辑

### 8.1 为什么先看资源系统

因为资源提取的真实答案不在文件名上，而在主程序逻辑里。

需要搞清楚：

- 资源怎么挂载
- `info` 文件和 `body` 文件如何配合
- 加密密钥从哪里来
- 脚本是不是明文

### 8.2 本项目中确认到的关键函数

通过 IDA 分析确认了这些关键逻辑：

- `MFile::SetCryptSetting`
- `MFile::GetCryptSetting`
- `MFileReadTask::Decrypt`
- `MFile::MountArchive`
- `MFile::ResolveMount`
- `SQSystem::mountArchive`

### 8.3 为什么这些函数重要

`MFile::SetCryptSetting`

- 决定全局资源解密参数

`MFileReadTask::Decrypt`

- 决定文件主体是如何被解密的

`MFile::MountArchive`

- 决定资源是如何注册为归档

`MFile::ResolveMount`

- 决定文件名如何映射到 `body.bin` 中的 offset / size

### 8.4 项目中确认出的关键参数

通过分析 `M2Main`，确认：

- `crypt_string = 38757621acf82`
- `crypt_uint = 131`

### 8.5 这样做的意义

这一步把“可能有 key”变成了“已经拿到 key 规则”。  
这是整个项目从盲试进入可重复提取的分界点。

---

## 9. 阶段六：识别 romfs 中的资源组织结构

### 9.1 在 `base_romfs` 中发现的资源模式

确认存在成对文件：

- `config_body.bin` + `config_info.psb.m`
- `font_body.bin` + `font_info.psb.m`
- `image_body.bin` + `image_info.psb.m`
- `motion_body.bin` + `motion_info.psb.m`
- `scenario_body.bin` + `scenario_info.psb.m`
- `script_body.bin` + `script_info.psb.m`
- `sound_body.bin` + `sound_info.psb.m`
- `voice_body.bin` + `voice_info.psb.m`

### 9.2 这说明了什么

说明这些资源不是单文件格式，而是：

- `info` 提供文件名和索引
- `body` 提供真实数据块

### 9.3 为什么不能只解 `body.bin`

因为 `body.bin` 通常不保存文件名和逻辑结构。  
你必须先解 `info.psb.m` 才能知道：

- 有哪些文件
- 每个文件的偏移
- 每个文件的长度

### 9.4 这样做的意义

这一步建立了资源系统的核心理解：

- `body` 不是最终资源
- `info` 才是目录索引

---

## 10. 阶段七：解 `*_info.psb.m` 并提取归档内容

### 10.1 本项目使用的工具

使用了 `FreeMote` 的 `PsbDecompile.exe`。

本地路径：

- `C:\Users\Kino\Desktop\nsp\_tools\freemote_release\app\PsbDecompile.exe`

### 10.2 提取 image 归档的实际命令

```cmd
"C:\Users\Kino\Desktop\nsp\_tools\freemote_release\app\PsbDecompile.exe" info-psb -k "38757621acf82" -l 131 -o "C:\Users\Kino\Desktop\nsp\_out\image" "C:\Users\Kino\Desktop\nsp\base_romfs\image_info.psb.m"
```

### 10.3 结果

成功从：

- `image_info.psb.m`
- `image_body.bin`

提取出了：

- `837` 个文件

输出目录：

- `C:\Users\Kino\Desktop\nsp\_out\image`

### 10.4 提取 script 归档

同样方法可用于：

- `script_info.psb.m`
- `script_body.bin`

并得到：

- `C:\Users\Kino\Desktop\nsp\_out\script`

### 10.5 为什么这里 key 只传前缀，不传完整文件名

因为 `PsbDecompile info-psb` 会根据归档内文件名规则自动推导完整 seed。  
这比手工拼接更稳。

### 10.6 这样做的意义

这一步把归档容器拆成了“单个资源文件”。  
没有这一步，后续图片、脚本都无从谈起。

---

## 11. 阶段八：处理 image 目录中的第二层资源

### 11.1 提取后的 image 目录是什么

提取后发现：

- `C:\Users\Kino\Desktop\nsp\_out\image\image`

内部全是：

- `*.psb.m`

例如：

- `bg_00a.psb.m`
- `cg3_01.psb.m`
- `angry_mark.psb.m`

### 11.2 这说明什么

说明 `image_body.bin` 解出来的并不是最终图片，  
而是“图片资源包的第二层”。

### 11.3 如何继续转出 PNG

可直接对单个资源执行：

```cmd
"C:\Users\Kino\Desktop\nsp\_tools\freemote_release\app\PsbDecompile.exe" image -o "C:\Users\Kino\Desktop\nsp\_out\image_png_test" "C:\Users\Kino\Desktop\nsp\_out\image\image\angry_mark.psb.m"
```

### 11.4 批量处理脚本

本项目写了批量脚本：

- `C:\Users\Kino\Desktop\nsp\extract_psb_images.py`

可用命令：

```cmd
python C:\Users\Kino\Desktop\nsp\extract_psb_images.py C:\Users\Kino\Desktop\nsp\_out\image\image -o C:\Users\Kino\Desktop\nsp\_out\image_png
```

### 11.5 这样做的意义

这一步把二级图片容器转成了真正可浏览的图片文件。  
项目从“资源结构理解”进入“实际内容浏览”阶段。

---

## 12. 阶段九：处理 script 目录中的第二层脚本资源

### 12.1 script 目录中提取后的内容

在：

- `C:\Users\Kino\Desktop\nsp\_out\script\script`

中，发现了大量：

- `*.nut.m`

例如：

- `main.nut.m`
- `envplayer.nut.m`
- `system.nut.m`

### 12.2 为什么这一步很关键

脚本是游戏逻辑层。  
图片只能说明“资源内容”，脚本才能说明：

- 游戏入口
- UI逻辑
- 状态机
- 文本处理
- 事件系统

### 12.3 先做文件头识别

通过查看头部，确认它不是明文脚本，而是：

- `Squirrel` 字节码

关键特征：

- `FA FA`
- `RIQS / SQIR`
- `TRAP`

### 12.4 这说明了什么

说明 `*.nut.m` 不是还差一层 MDF，  
而是编译后的脚本虚拟机字节码。

也就是说：

- 不能用文本编辑器直接看源码
- 也不能继续按 `PSB/MDF` 思路处理

### 12.5 已完成的处理

本项目写了字节码结构解析脚本：

- `C:\Users\Kino\Desktop\nsp\dump_nut_bytecode.py`
- `C:\Users\Kino\Desktop\nsp\dump_all_nut_bytecode.py`

### 12.6 批量导出命令

```cmd
python C:\Users\Kino\Desktop\nsp\dump_all_nut_bytecode.py C:\Users\Kino\Desktop\nsp\_out\script\script -o C:\Users\Kino\Desktop\nsp\_out\script_dump
```

### 12.7 输出内容是什么

每个脚本都导出成：

- `*.txt`
- `*.json`

内容包括：

- 函数名
- 源文件路径
- 参数列表
- 局部变量
- 常量池
- 指令流

### 12.8 示例

例如 `main.nut.m` 已能看到：

- `script/include.nut`
- `script/title.nut`
- `script/spec.nut`
- `script/exception.nut`
- `script/util.nut`
- `script/init.nut`
- `gameMain`

这已经足够说明程序入口流程。

### 12.9 这样做的意义

即使还没有完整“反编译成源码”，  
也已经能从结构级理解脚本逻辑。

这比只得到一个二进制文件有高得多的分析价值。

---

## 13. 阶段十：IDA MCP 联动的作用

### 13.1 什么是 MCP 联动

本项目中，IDA 开了本地 MCP 服务：

- `http://127.0.0.1:13337/mcp`

### 13.2 它的作用

允许通过脚本方式从 IDA 拉取：

- 函数
- xref
- 反编译结果
- 字节数据
- 字符串

### 13.3 为什么这一步有价值

因为它让静态分析不再只依赖人工点击。  
一旦接入 MCP，就可以：

- 自动查某个函数
- 自动查某个字符串引用
- 自动生成结论链

### 13.4 本项目中它实际帮助确认了什么

通过 MCP，实际确认了：

- `MFileReadTask::Decrypt`
- `MFile::SetCryptSetting`
- `MFile::ResolveMount`
- `M2Main` 中设置的 crypt key

### 13.5 这样做的意义

它显著减少了人工来回点选函数的成本，  
使项目更接近“半自动逆向流程”。

---

## 14. 阶段十一：项目中的常见误区与修正

### 14.1 误区一：把 `image_body.bin` 当主程序

错误原因：

- 文件在 `romfs`
- 名字像“核心内容”

修正：

- 主程序应从 `base_exefs\main` 获取

### 14.2 误区二：把 `body.bin` 当最终资源

错误原因：

- 看到大文件就以为里面是内容本体

修正：

- 先看对应的 `info.psb.m`

### 14.3 误区三：把 `*.nut.m` 当加密文本

错误原因：

- 文件名像脚本
- 后缀仍带 `.m`

修正：

- 实际是 `Squirrel` 字节码

### 14.4 误区四：看到 MDF 头就直接 zlib 解压

错误原因：

- 把容器压缩和 MT19937 异或层混在一起

修正：

- 必须先按 seed/key 处理，再考虑 shell 解包

---

## 15. 这样做有什么意义

### 15.1 对项目本身的意义

你现在已经得到一条完整链路：

- `NSP`
- `NCA`
- `ExeFS / RomFS`
- `main`
- `加密规则`
- `archive 索引`
- `图片资源`
- `脚本字节码`

这不是单点成功，而是整体工作流已经建立。

### 15.2 对后续扩展的意义

这套方法可以继续用于：

- `sound`
- `voice`
- `motion`
- `scenario`

因为它们都服从相同的归档组织思路。

### 15.3 对逆向分析的意义

现在你不仅有资源，还具备：

- 程序入口路径
- 资源组织模型
- 解密参数来源
- 二层封包的处理方式
- 脚本执行形式

这意味着后续做：

- 文本提取
- 逻辑分析
- UI行为分析
- 场景流程分析

都会快很多。

### 15.4 对零基础人员的意义

零基础最难的不是“不会下命令”，  
而是不知道下一步应该信什么、怀疑什么、放弃什么。

这份文档的意义就在于：

- 告诉你每一步面对的对象到底是什么
- 告诉你为什么这一步不能跳过
- 告诉你如何判断自己是否走在正确方向上

---

## 16. 当前项目产物总览

### 16.1 已有目录

- `C:\Users\Kino\Desktop\nsp\base_exefs`
- `C:\Users\Kino\Desktop\nsp\base_romfs`
- `C:\Users\Kino\Desktop\nsp\update_exefs`
- `C:\Users\Kino\Desktop\nsp\_out\image`
- `C:\Users\Kino\Desktop\nsp\_out\script`
- `C:\Users\Kino\Desktop\nsp\_out\script_dump`

### 16.2 已有脚本工具

- `C:\Users\Kino\Desktop\nsp\extract_m2_archive.py`
- `C:\Users\Kino\Desktop\nsp\extract_psb_images.py`
- `C:\Users\Kino\Desktop\nsp\dump_nut_bytecode.py`
- `C:\Users\Kino\Desktop\nsp\dump_all_nut_bytecode.py`

### 16.3 已确认的重要结论

- 主程序是 `base_exefs\main`
- 资源归档依赖 `*_info.psb.m + *_body.bin`
- 图片资源是二层 `*.psb.m`
- 脚本资源是 `Squirrel SQIR` 字节码
- 资源解密关键前缀是 `38757621acf82`
- 关键长度参数是 `131`

---

## 17. 零基础执行清单

如果完全从零开始，建议严格按下面顺序执行：

1. 准备 `hactool.exe`、`prod.keys`、`title.keys`
2. 从 `NSP` 提取 `base_exefs` 和 `base_romfs`
3. 确认 `base_exefs\main` 存在
4. 用 `nx2elf` 转 `main.elf`
5. 在 IDA 中分析 `main.elf`
6. 确认资源挂载与 crypt setting
7. 用 `PsbDecompile info-psb` 提取 `image_info.psb.m`
8. 用同方法提取 `script_info.psb.m`
9. 用 `extract_psb_images.py` 把 `image\*.psb.m` 转成图片
10. 用 `dump_all_nut_bytecode.py` 把 `script\*.nut.m` 转成可读字节码清单

---

## 18. 后续建议

当前最值得继续做的三件事：

1. 把 `scenario` 目录也按同样方法提出来，确认剧情文本组织方式。
2. 给 `script_dump` 增加检索脚本，自动搜索关键函数名和关键字符串。
3. 补齐 Squirrel 反编译环境，把 `*.nut.m` 进一步还原成接近源码的伪代码。

---

## 19. 总结

这个项目真正的核心不是“解出某个文件”，  
而是建立一条可靠的分析链：

- 从容器到可执行
- 从可执行到加密规则
- 从加密规则到归档提取
- 从归档提取到二层资源处理
- 从二层资源处理到脚本结构理解

一旦这条链建立起来，后续任何单个资源问题都不再是孤立问题。  
你面对的不是一堆杂乱文件，而是一个已经被拆成可理解阶段的系统。

