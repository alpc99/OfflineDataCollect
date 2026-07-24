# 离线数据采集软件 (Offline Data Collector)

基于 BS 架构的离线数据采集工具，跨平台适配 **ARM64+Linux**、**amd64+Linux**、**amd64+Windows**。

## 功能特性

| 功能 | 说明 |
|------|------|
| 📥 导入任务数据格式 | 支持 `.et` / `.xls` / `.xlsx` 格式表格，读取结构化模板 |
| 📦 导入/导出数据包 | ZIP 压缩包格式，包含填报数据和附件文件 |
| 📋 动态表单 | 根据模板自动生成分类板块，支持文本/数据/附件三种字段 |
| 📎 附件上传 | 单个字段支持多文件上传 |
| 💾 数据暂存 | 页面填报数据可随时暂存，防止数据丢失 |

## 快速开始

### 环境要求

- **Python 3.8+**
- 操作系统：Linux (ARM64/amd64) / Windows (amd64)

### 启动方式

**Linux:**
```bash
# 赋予执行权限
chmod +x start.sh
# 启动服务
./start.sh
```

**Windows:**
```cmd
# 双击运行
start.bat
# 或在命令行中运行
start.bat
```

启动后，打开浏览器访问 **http://127.0.0.1:8765**

### 手动启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python app.py --host 127.0.0.1 --port 8765
```

## 使用指南

### 1. 准备任务数据格式表格

创建一个包含以下三列的 Excel 表格（`.xlsx` / `.xls` / `.et`）：

| 字段分类 | 字段名称 | 数据类别 |
|---------|---------|---------|
| 基本信息 | 项目名称 | 文本 |
| 基本信息 | 项目编号 | 数据 |
| 附件材料 | 现场照片 | 附件 |

- **字段分类**: 用于在采集页面上分组展示
- **字段名称**: 每个字段的唯一标识
- **数据类别**: 只能是 `文本`、`数据`、`附件` 三个选项
  - `文本` — 多行文本输入框
  - `数据` — 单行文本输入框（支持数值格式读取）
  - `附件` — 文件上传按钮，支持多文件

可使用 `create_sample_template.py` 生成示例模板：
```bash
python create_sample_template.py
```

### 2. 导入模板并填报数据

1. 打开软件主界面，点击 **📥 导入任务数据格式**
2. 选择准备好的表格文件
3. 系统自动生成数据填报界面，按字段分类展示
4. 逐一填写字段内容、上传附件
5. 点击 **💾 暂存数据** 可随时保存（或按 `Ctrl+S`）

### 3. 导出数据包

点击 **💾 导出数据包**，系统会将所有填报数据和附件打包为 ZIP 文件下载。

### 4. 导入数据包

点击 **📦 导入数据包**，选择之前导出的 ZIP 文件，可恢复之前的填报状态继续编辑。

## 数据包结构

导出的 `.zip` 数据包包含：

```
data_package_YYYYMMDD_HHMMSS.zip
├── metadata.json        # 模板元数据
├── data.json            # 所有填报数据
└── attachments/         # 上传的附件文件
    └── {字段分类}|{字段名称}/
        └── 原始文件名
```

## 项目结构

```
offline-data-collector/
├── app.py                       # Flask 后端主程序
├── requirements.txt             # Python 依赖
├── start.sh                     # Linux 启动脚本
├── start.bat                    # Windows 启动脚本
├── create_sample_template.py    # 示例模板生成脚本
├── templates/
│   └── index.html               # 前端页面
├── static/
│   ├── css/style.css            # 样式
│   └── js/main.js               # 前端逻辑
├── uploads/                     # 临时上传目录
├── attachments/                 # 附件存储目录
└── exports/                     # 导出数据包目录
```

## 技术栈

| 层 | 技术 | 说明 |
|---|------|------|
| 后端 | Python Flask | 轻量级 Web 框架，跨平台 |
| Excel 解析 | openpyxl + xlrd | 支持 `.xlsx`/`.xls`/`.et` 格式 |
| 前端 | 原生 HTML/CSS/JS | 无框架依赖，离线运行 |
| 数据包 | ZIP + JSON | 通用格式，易于交换 |

## 常见问题

**Q: 为什么选择 Python 而不是 Node.js？**  
A: `.et`（WPS Office）文件格式在 Node.js 生态中基本无支持，而 Python 的 xlrd 库可原生读取该格式。

**Q: 数据存储在哪里？**  
A: 服务运行期间数据暂存在内存中，导出为 ZIP 包后数据持久化到本地文件。附件存储在 `attachments/` 目录。

**Q: 如何部署到无 Python 环境的机器？**  
A: 可使用 PyInstaller 打包为独立可执行文件：
```bash
pip install pyinstaller
pyinstaller --onefile --add-data "templates:templates" --add-data "static:static" app.py
```
