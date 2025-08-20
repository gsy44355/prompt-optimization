#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票评级变动信息提取器使用示例
"""

import os
import json
from dotenv import load_dotenv
from stock_rating_extractor import StockRatingExtractor
from advanced_stock_rating_extractor import AdvancedStockRatingExtractor

# 加载环境变量
load_dotenv()


def basic_example():
    """基础版本使用示例"""
    print("=== 基础版本使用示例 ===")
    
    # 设置OpenAI API密钥
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        print("请设置OPENAI_API_KEY环境变量")
        return
    
    # 初始化提取器
    extractor = StockRatingExtractor(openai_api_key)
    
    # 示例新闻
    news_title = "Morgan Stanley Analyst Downgrades Tesla from Buy to Hold"
    news_content = """
    Morgan Stanley analyst Adam Jonas today released a research report downgrading Tesla (TSLA) stock rating from 'Buy' to 'Hold',
    while lowering the target price from $250 to $220. Jonas stated that the main reasons for the downgrade are increased competition in the electric vehicle market and slowing demand growth,
    which are expected to affect Tesla's market share and profitability. Additionally, supply chain issues and rising raw material costs are also factors affecting the rating.
    """
    
    # 提取信息
    result = extractor.extract_rating_changes(news_title, news_content)
    
    if result:
        print("提取成功！")
        print(f"分析师: {result.analyst_info.get('name')} ({result.analyst_info.get('institution')})")
        print(f"股票: {result.stock_info.get('company_name')} ({result.stock_info.get('symbol')})")
        print(f"评级变动: {result.rating_change.get('previous_rating')} -> {result.rating_change.get('new_rating')}")
        print(f"目标价格: {result.price_target.get('new_target')}")
        print(f"变动理由: {result.rationale}")
    else:
        print("提取失败")


def advanced_example():
    """高级版本使用示例"""
    print("\n=== 高级版本使用示例 ===")
    
    # 设置OpenAI API密钥
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        print("请设置OPENAI_API_KEY环境变量")
        return
    
    # 初始化高级提取器
    extractor = AdvancedStockRatingExtractor(openai_api_key, max_workers=3)
    
    # 批量新闻数据
    articles = [
        {
            "title": "Goldman Sachs Analyst Upgrades Apple from Hold to Buy",
            "content": "Goldman Sachs analyst Rod Hall today upgraded Apple Inc. (AAPL) stock rating from 'Hold' to 'Buy', while raising the target price from $180 to $210. Hall believes that Apple's strong growth in services business and positive feedback from iPhone 15 series will drive the company's performance improvement.",
            "time": "2024-01-15 09:30:00"
        },
        {
            "title": "UBS Initiates Coverage on Alibaba with Buy Rating",
            "content": "UBS analyst Jerry Liu today initiated coverage on Alibaba (BABA) with a 'Buy' rating and target price of $120. Liu believes that Alibaba's leading position in e-commerce and cloud computing, along with the long-term trend of digital transformation, will bring sustained growth opportunities for the company.",
            "time": "2024-01-15 10:15:00"
        },
        {
            "title": "JPMorgan Analyst Downgrades Microsoft from Buy to Hold",
            "content": "JPMorgan analyst Mark Murphy today downgraded Microsoft (MSFT) stock rating from 'Buy' to 'Hold', while lowering the target price from $350 to $320. Murphy stated that the main reasons for the downgrade are slowing growth in cloud computing business and reduced enterprise spending.",
            "time": "2024-01-15 11:00:00"
        }
    ]
    
    # 批量提取（使用并行处理）
    print("开始批量提取...")
    results = extractor.extract_multiple_articles(articles, use_parallel=True)
    
    # 输出结果
    print(f"\n成功提取 {len(results)} 条评级变动信息:")
    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result.stock_info.get('company_name')} ({result.stock_info.get('symbol')})")
        print(f"   分析师: {result.analyst_info.get('name')} ({result.analyst_info.get('institution')})")
        print(f"   评级变动: {result.rating_change.get('previous_rating')} -> {result.rating_change.get('new_rating')}")
        print(f"   目标价格: {result.price_target.get('new_target')}")
        print(f"   变动理由: {result.rationale}")
    
    # 保存结果
    extractor.save_results(results, "example_results.json")
    extractor.export_to_excel(results, "example_results.xlsx")
    
    # 显示统计信息
    print(f"\n处理统计:")
    print(f"总计处理: {extractor.stats['total_processed']} 篇")
    print(f"成功提取: {extractor.stats['successful_extractions']} 篇")
    print(f"提取失败: {extractor.stats['failed_extractions']} 篇")
    print(f"成功率: {extractor.stats['successful_extractions'] / max(extractor.stats['total_processed'], 1) * 100:.1f}%")


def custom_news_example():
    """自定义新闻示例"""
    print("\n=== 自定义新闻示例 ===")
    
    # 设置OpenAI API密钥
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        print("请设置OPENAI_API_KEY环境变量")
        return
    
    # 初始化提取器
    extractor = AdvancedStockRatingExtractor(openai_api_key)
    
    # 用户自定义新闻
    custom_news = {
        "title": input("Please enter news title: "),
        "content": input("Please enter news content: "),
        "time": input("Please enter news time (optional, press Enter to skip): ")
    }
    
    # 提取信息
    result = extractor.extract_rating_changes(
        custom_news["title"], 
        custom_news["content"], 
        custom_news["time"] if custom_news["time"] else None
    )
    
    if result:
        print("\n提取结果:")
        print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))
    else:
        print("提取失败，请检查新闻内容是否包含评级变动信息")


def main():
    """主函数"""
    print("股票评级变动信息提取器使用示例")
    print("=" * 50)
    
    while True:
        print("\n请选择示例:")
        print("1. 基础版本示例")
        print("2. 高级版本示例")
        print("3. 自定义新闻示例")
        print("4. 退出")
        
        choice = input("\n请输入选择 (1-4): ").strip()
        
        if choice == "1":
            basic_example()
        elif choice == "2":
            advanced_example()
        elif choice == "3":
            custom_news_example()
        elif choice == "4":
            print("再见！")
            break
        else:
            print("无效选择，请重新输入")


if __name__ == "__main__":
    main()
