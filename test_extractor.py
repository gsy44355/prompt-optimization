#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票评级提取器测试文件
"""

import os
import json
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


def test_prompt_template():
    """测试prompt模板加载"""
    print("测试prompt模板加载...")
    
    try:
        with open("stock_rating_extractor_prompt.j2", "r", encoding="utf-8") as f:
            content = f.read()
        
        # 检查关键内容
        assert "stock rating change" in content.lower()
        assert "analyst" in content.lower()
        assert "rating" in content.lower()
        assert "{{ title }}" in content
        assert "{{ content }}" in content
        assert "{{ time }}" in content
        
        print("✅ Prompt模板加载成功")
        return True
        
    except Exception as e:
        print(f"❌ Prompt模板加载失败: {e}")
        return False


def test_imports():
    """测试模块导入"""
    print("测试模块导入...")
    
    try:
        from stock_rating_extractor import StockRatingExtractor
        from advanced_stock_rating_extractor import AdvancedStockRatingExtractor
        print("✅ 模块导入成功")
        return True
        
    except ImportError as e:
        print(f"❌ 模块导入失败: {e}")
        print("请确保已安装所有依赖: pip install -r requirements.txt")
        return False


def test_environment():
    """测试环境配置"""
    print("测试环境配置...")
    
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if openai_api_key:
        print("✅ OpenAI API密钥已配置")
        return True
    else:
        print("❌ OpenAI API密钥未配置")
        print("请设置OPENAI_API_KEY环境变量或在.env文件中配置")
        return False


def test_sample_data():
    """测试示例数据"""
    print("测试示例数据...")
    
    sample_articles = [
        {
            "title": "Morgan Stanley Analyst Downgrades Tesla from Buy to Hold",
            "content": "Morgan Stanley analyst Adam Jonas today released a research report downgrading Tesla (TSLA) stock rating from 'Buy' to 'Hold', while lowering the target price from $250 to $220. Jonas stated that the main reasons for the downgrade are increased competition in the electric vehicle market and slowing demand growth.",
            "time": "2024-01-15 09:30:00"
        },
        {
            "title": "Goldman Sachs Initiates Coverage on Alibaba with Buy Rating",
            "content": "Goldman Sachs analyst Piyush Mubayi today initiated coverage on Alibaba (BABA) with a 'Buy' rating and target price of $120. Mubayi believes that Alibaba's leading position in e-commerce and cloud computing will bring sustained growth opportunities for the company.",
            "time": "2024-01-15 10:15:00"
        }
    ]
    
    # 验证数据结构
    for i, article in enumerate(sample_articles):
        assert "title" in article
        assert "content" in article
        assert len(article["title"]) > 0
        assert len(article["content"]) > 0
        print(f"✅ 示例数据 {i+1} 验证通过")
    
    return True


def run_basic_test():
    """运行基础测试"""
    print("=" * 50)
    print("开始运行基础测试...")
    print("=" * 50)
    
    tests = [
        test_prompt_template,
        test_imports,
        test_environment,
        test_sample_data
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ 测试 {test.__name__} 出现异常: {e}")
    
    print("=" * 50)
    print(f"测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有基础测试通过！可以开始使用提取器了。")
        return True
    else:
        print("⚠️  部分测试失败，请检查配置和依赖。")
        return False


def main():
    """主函数"""
    print("股票评级提取器测试程序")
    print("=" * 50)
    
    # 运行基础测试
    if run_basic_test():
        print("\n建议下一步:")
        print("1. 运行 python example_usage.py 查看使用示例")
        print("2. 运行 python stock_rating_extractor.py 测试基础版本")
        print("3. 运行 python advanced_stock_rating_extractor.py 测试高级版本")
    else:
        print("\n请先解决测试中发现的问题，然后再继续使用。")


if __name__ == "__main__":
    main()
