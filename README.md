# 股票评级变动信息提取器

基于LangChain和OpenAI的智能股票评级变动信息提取工具，能够从金融新闻中自动提取分析师评级变动的结构化信息。

## 功能特点

- 🎯 **精准提取**: 使用专门优化的英文prompt模板，准确提取评级变动信息
- 📊 **结构化输出**: 基于Pydantic的结构化数据模型，确保输出格式一致
- ⚡ **高效处理**: 支持批量处理和并行处理，提高处理效率
- 🔍 **智能分析**: 内置数据分析功能，生成统计报告
- 📈 **多格式导出**: 支持JSON和Excel格式输出
- 🛡️ **错误处理**: 完善的错误处理和验证机制
- 🌍 **国际化**: 支持英文新闻内容处理

## 安装依赖

```bash
pip install -r requirements.txt
```

## 环境配置

1. 设置OpenAI API密钥：
```bash
export OPENAI_API_KEY="your_openai_api_key_here"
```

2. 或者创建`.env`文件：
```
OPENAI_API_KEY=your_openai_api_key_here
```

## 快速开始

### 基础版本

```python
from stock_rating_extractor import StockRatingExtractor

# 初始化提取器
extractor = StockRatingExtractor(openai_api_key)

# 提取单篇新闻
result = extractor.extract_rating_changes(
    title="Morgan Stanley Analyst Downgrades Tesla from Buy to Hold",
    content="Morgan Stanley analyst Adam Jonas today released a research report...",
    time="2024-01-15 09:30:00"
)

# 查看结果
print(f"Analyst: {result.analyst_info.get('name')}")
print(f"Stock: {result.stock_info.get('symbol')}")
print(f"Rating Change: {result.rating_change.get('new_rating')}")
```

### 高级版本

```python
from advanced_stock_rating_extractor import AdvancedStockRatingExtractor

# 初始化高级提取器
extractor = AdvancedStockRatingExtractor(openai_api_key, max_workers=5)

# 批量处理新闻
articles = [
    {"title": "News Title 1", "content": "News Content 1", "time": "2024-01-15 09:30:00"},
    {"title": "News Title 2", "content": "News Content 2", "time": "2024-01-15 10:15:00"},
    # ...
]

# 并行提取
results = extractor.extract_multiple_articles(articles, use_parallel=True)

# 保存结果
extractor.save_results(results, "results.json")
extractor.export_to_excel(results, "results.xlsx")
```

## 数据结构

提取的信息包含以下字段：

```python
{
    "analyst_info": {
        "name": "Analyst Name",
        "institution": "Affiliated Institution"
    },
    "stock_info": {
        "symbol": "Stock Symbol",
        "company_name": "Company Name"
    },
    "rating_change": {
        "previous_rating": "Previous Rating",
        "new_rating": "New Rating",
        "change_type": "Change Type"  # upgrade/downgrade/maintain/initiate/suspend
    },
    "price_target": {
        "new_target": "New Target Price",
        "previous_target": "Previous Target Price",
        "change_percentage": "Price Change Percentage"
    },
    "rationale": "Rating Change Rationale",
    "market_impact": "Market Impact",
    "timestamp": "Publication Time",
    "confidence_score": "Confidence Score"
}
```

## 支持的评级类型

- **Upgrade**: Analysts raise stock ratings from lower to higher levels
- **Downgrade**: Analysts lower stock ratings from higher to lower levels
- **Maintain**: Analysts keep existing ratings unchanged
- **Initiate**: Analysts initiate coverage for the first time
- **Suspend**: Analysts suspend ratings temporarily

## 评级体系

- **Buy/Outperform/Strong Buy**: Strong buy recommendation
- **Hold/Neutral/Market Perform**: Hold recommendation, neither buy nor sell
- **Sell/Underperform/Strong Sell**: Sell recommendation

## 使用示例

运行示例程序：

```bash
python example_usage.py
```

这将启动一个交互式菜单，包含：
1. Basic version example
2. Advanced version example
3. Custom news example

## 文件说明

- `stock_rating_extractor_prompt.j2`: 专门优化的英文prompt模板
- `stock_rating_extractor.py`: 基础版本提取器
- `advanced_stock_rating_extractor.py`: 高级版本提取器（推荐）
- `example_usage.py`: 使用示例
- `requirements.txt`: 项目依赖

## 高级功能

### 批量处理
支持批量处理多篇新闻，可选择顺序处理或并行处理。

### 数据分析
自动生成统计报告，包括：
- Rating distribution statistics
- Analyst and institution rankings
- Success rate statistics
- Error analysis

### 多格式导出
- JSON格式：包含完整数据和统计信息
- Excel格式：便于数据分析和可视化

### 错误处理
- 完善的异常处理机制
- 结果验证和置信度评估
- 详细的错误日志

## 性能优化

- 使用并行处理提高批量处理效率
- 智能缓存和重试机制
- 可配置的并发线程数

## 注意事项

1. 确保新闻内容包含评级变动信息
2. 建议使用GPT-4模型以获得最佳效果
3. 批量处理时注意API调用频率限制
4. 定期检查提取结果的准确性
5. 系统使用英文prompt，适合处理英文金融新闻

## 贡献

欢迎提交Issue和Pull Request来改进这个项目！

## 许可证

MIT License
