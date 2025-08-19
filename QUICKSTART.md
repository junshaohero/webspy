# WebSpy 快速启动指南

## 快速开始（3步）

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 启动应用

**Linux/Mac:**
```bash
./run.sh
```

**Windows:**
```bash
run.bat
```

**或直接运行:**
```bash
python app.py
```

### 3. 访问Web界面
打开浏览器访问: http://localhost:5000

## 首次使用

1. **添加网站**
   - 点击"添加网站"
   - 输入域名（如: hix.ai）
   - 勾选"立即进行初始分析"
   - 点击"添加网站"

2. **查看分析结果**
   - 在"网站管理"页面点击"查看"
   - 查看搜索趋势图表
   - 阅读AI生成的分析总结

3. **设置自动分析**
   - 在仪表板页面点击"启动调度器"
   - 系统将每天凌晨2点自动分析所有活跃网站

## 核心功能

- **搜索监控**: 自动搜索网站在搜索引擎的收录情况
- **AI分析**: 使用Ollama模型生成详细分析报告
- **趋势图表**: 可视化展示收录数量变化
- **定时任务**: 每日自动执行分析
- **批量管理**: 同时监控多个网站

## 配置说明

复制 `.env.example` 到 `.env` 并根据需要修改：

```bash
cp .env.example .env
```

主要配置项：
- `OLLAMA_API_URL`: Ollama服务地址
- `OLLAMA_MODEL`: 使用的AI模型
- `SCHEDULE_HOUR`: 每日运行时间（小时）

## 常见问题

**Q: 如何修改每日分析时间？**
A: 编辑 `.env` 文件中的 `SCHEDULE_HOUR` 和 `SCHEDULE_MINUTE`

**Q: 如何手动触发分析？**
A: 在网站详情页点击"立即分析"按钮

**Q: 数据保存在哪里？**
A: 默认保存在 `webspy.db` SQLite数据库文件中

## 获取帮助

查看完整文档: [README.md](README.md)