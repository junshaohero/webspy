# WebSpy - 网站分析工具

WebSpy 是一个自动化的网站分析工具，用于监控和分析网站在搜索引擎中的收录情况，并使用 AI 模型生成详细的分析报告。

## 功能特点

- 🔍 **自动搜索监控**：定期搜索指定域名的收录情况
- 🤖 **AI 智能分析**：使用 Ollama 模型生成详细的分析总结
- 📊 **数据可视化**：展示搜索结果趋势图表
- ⏰ **定时任务**：支持每日自动分析
- 🌐 **Web 界面**：友好的管理界面
- 📝 **详细日志**：记录所有操作和分析过程
- 🔄 **批量处理**：支持多个网站同时管理

## 系统架构

```
webspy/
├── app.py              # Flask Web应用主文件
├── config.py           # 配置管理模块
├── database.py         # SQLite数据库模型和操作
├── search_client.py    # 搜索API客户端
├── ollama_client.py    # Ollama AI模型客户端
├── scheduler.py        # 任务调度系统
├── templates/          # HTML模板文件
│   ├── base.html
│   ├── index.html
│   ├── websites.html
│   ├── add_website.html
│   ├── edit_website.html
│   ├── website_detail.html
│   ├── logs.html
│   ├── 404.html
│   └── 500.html
├── static/             # 静态资源文件
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
├── requirements.txt    # Python依赖包
└── README.md          # 项目文档
```

## 安装指南

### 系统要求

- Python 3.8+
- SQLite3（Python内置）
- 网络连接（用于访问搜索API和Ollama服务）

### 安装步骤

1. **克隆或下载项目**
```bash
git clone <repository-url>
cd webspy
```

2. **创建虚拟环境（推荐）**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **配置环境变量（可选）**

创建 `.env` 文件配置自定义设置：
```env
# 数据库路径
DATABASE_PATH=webspy.db

# 搜索API配置
SEARCH_API_URL=https://ss2.upix.site/search
SEARCH_TIME_RANGE=week
SEARCH_LANGUAGE=en

# Ollama配置
OLLAMA_API_URL=http://65.21.230.250:11434
OLLAMA_MODEL=gemma3n:e4b

# 调度器配置（每日运行时间）
SCHEDULE_HOUR=2
SCHEDULE_MINUTE=0

# Flask配置
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
FLASK_DEBUG=False
SECRET_KEY=your-secret-key-here

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=webspy.log
```

5. **初始化数据库**
```bash
python app.py
```
首次运行会自动创建数据库。

## 使用说明

### 启动应用

```bash
python app.py
```

应用将在 http://localhost:5000 启动。

### Web界面功能

1. **仪表板**
   - 查看系统统计信息
   - 监控调度器状态
   - 查看最近的分析日志

2. **网站管理**
   - 添加新网站：输入域名、名称和描述
   - 编辑网站：修改网站信息和激活状态
   - 删除网站：删除网站及其所有数据

3. **分析功能**
   - 手动分析：立即对单个或所有网站进行分析
   - 查看结果：查看搜索结果趋势和AI生成的总结
   - 历史记录：查看历史分析数据

4. **调度器**
   - 启动/停止自动调度
   - 设置每日运行时间
   - 查看下次运行时间

### API接口

应用提供RESTful API接口，支持程序化访问：

#### 网站管理
- `GET /api/websites` - 获取网站列表
- `POST /api/websites` - 添加新网站
- `GET /api/websites/<id>` - 获取网站详情
- `PUT /api/websites/<id>` - 更新网站信息
- `DELETE /api/websites/<id>` - 删除网站

#### 分析操作
- `POST /api/analyze/<id>` - 分析单个网站
- `POST /api/analyze/all` - 分析所有网站

#### 调度器
- `POST /api/scheduler/start` - 启动调度器
- `POST /api/scheduler/stop` - 停止调度器
- `GET /api/scheduler/status` - 获取调度器状态

#### 其他
- `GET /api/dashboard` - 获取仪表板数据
- `GET /api/logs` - 获取分析日志

### 命令行操作

```bash
# 初始化数据库
flask init-db

# 运行一次分析
flask run-analysis
```

## 数据库结构

### 表结构

1. **websites** - 网站信息表
   - id: 主键
   - domain: 域名（唯一）
   - name: 网站名称
   - description: 描述
   - is_active: 激活状态
   - created_at: 创建时间
   - updated_at: 更新时间

2. **search_results** - 搜索结果表
   - id: 主键
   - website_id: 网站ID（外键）
   - search_date: 搜索日期
   - total_results: 结果总数
   - raw_data: 原始数据（JSON）
   - created_at: 创建时间

3. **summaries** - 分析总结表
   - id: 主键
   - website_id: 网站ID（外键）
   - summary_date: 总结日期
   - summary_text: 总结内容
   - model_used: 使用的模型
   - search_result_id: 搜索结果ID（外键）
   - created_at: 创建时间

4. **analysis_logs** - 分析日志表
   - id: 主键
   - website_id: 网站ID（外键）
   - action: 操作类型
   - status: 状态
   - message: 消息
   - created_at: 创建时间

## 配置说明

### 搜索API配置

- `SEARCH_API_URL`: 搜索服务的基础URL
- `SEARCH_TIME_RANGE`: 搜索时间范围（day/week/month/year）
- `SEARCH_LANGUAGE`: 搜索语言设置
- `SEARCH_SAFESEARCH`: 安全搜索级别（0/1/2）
- `SEARCH_CATEGORIES`: 搜索类别

### Ollama配置

- `OLLAMA_API_URL`: Ollama服务地址
- `OLLAMA_MODEL`: 使用的模型名称（如 gemma3n:e4b）

### 调度器配置

- `SCHEDULE_HOUR`: 每日运行的小时（0-23）
- `SCHEDULE_MINUTE`: 每日运行的分钟（0-59）

## 故障排查

### 常见问题

1. **数据库错误**
   - 确保有写入权限
   - 检查数据库文件路径是否正确

2. **搜索API连接失败**
   - 检查网络连接
   - 验证API URL是否正确
   - 确认防火墙设置

3. **Ollama连接失败**
   - 确认Ollama服务正在运行
   - 检查API地址和端口
   - 验证模型是否已下载

4. **调度器不工作**
   - 确认调度器已启动
   - 检查系统时间设置
   - 查看日志文件

### 日志查看

日志文件默认保存在 `webspy.log`，可通过以下方式查看：

```bash
# 查看最新日志
tail -f webspy.log

# 查看错误日志
grep ERROR webspy.log
```

## 性能优化建议

1. **数据库优化**
   - 定期清理旧数据
   - 使用索引提高查询速度

2. **API调用优化**
   - 合理设置请求间隔
   - 使用批量操作减少请求次数

3. **内存管理**
   - 限制同时分析的网站数量
   - 定期重启应用释放内存

## 安全建议

1. **生产环境部署**
   - 修改默认的 SECRET_KEY
   - 使用 HTTPS
   - 限制API访问

2. **数据保护**
   - 定期备份数据库
   - 限制数据库文件访问权限

3. **访问控制**
   - 添加用户认证（需要额外开发）
   - 使用防火墙限制访问

## 扩展开发

### 添加新的搜索引擎

修改 `search_client.py`，实现新的搜索方法：

```python
def search_custom_engine(self, domain: str) -> Dict:
    # 实现自定义搜索逻辑
    pass
```

### 支持更多AI模型

修改 `ollama_client.py`，添加新的模型支持：

```python
def generate_with_custom_model(self, content: str) -> str:
    # 实现自定义模型调用
    pass
```

### 添加新的分析维度

在 `scheduler.py` 的 `WebAnalyzer` 类中添加新的分析方法。

## 贡献指南

欢迎提交问题报告和功能建议。如需贡献代码：

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建 Pull Request

## 许可证

本项目采用 MIT 许可证。

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交 Issue
- 发送邮件至项目维护者

## 更新日志

### v1.0.0 (2024-01)
- 初始版本发布
- 基础功能实现
- Web界面完成
- API接口实现