import os
import json
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from jinja2 import Template


@dataclass
class AnalystInfo:
    """分析师信息"""
    name: Optional[str] = None
    institution: Optional[str] = None


@dataclass
class StockInfo:
    """股票信息"""
    symbol: Optional[str] = None
    company_name: Optional[str] = None


@dataclass
class RatingChange:
    """评级变动信息"""
    previous_rating: Optional[str] = None
    new_rating: Optional[str] = None
    change_type: Optional[str] = None  # upgrade/downgrade/maintain/initiate/suspend


@dataclass
class PriceTarget:
    """目标价格信息"""
    new_target: Optional[str] = None
    previous_target: Optional[str] = None
    change_percentage: Optional[str] = None


class StockRatingChange(BaseModel):
    """股票评级变动结构化数据模型"""
    analyst_info: Dict[str, Optional[str]] = Field(
        description="分析师信息，包含姓名和所属机构"
    )
    stock_info: Dict[str, Optional[str]] = Field(
        description="股票信息，包含股票代码和公司名称"
    )
    rating_change: Dict[str, Optional[str]] = Field(
        description="评级变动信息，包含原评级、新评级和变动类型"
    )
    price_target: Dict[str, Optional[str]] = Field(
        description="目标价格信息，包含新目标价格、原目标价格和变动百分比"
    )
    rationale: Optional[str] = Field(
        description="评级变动的理由和原因"
    )
    market_impact: Optional[str] = Field(
        description="对股价的预期影响"
    )
    timestamp: Optional[str] = Field(
        description="评级发布时间"
    )


class StockRatingExtractor:
    """股票评级变动信息提取器"""
    
    def __init__(self, openai_api_key: str, model_name: str = "gpt-4"):
        """
        初始化提取器
        
        Args:
            openai_api_key: OpenAI API密钥
            model_name: 使用的模型名称
        """
        self.llm = ChatOpenAI(
            api_key=openai_api_key,
            model=model_name,
            temperature=0
        )
        
        # 初始化输出解析器
        self.output_parser = PydanticOutputParser(pydantic_object=StockRatingChange)
        
        # 加载prompt模板
        self.prompt_template = self._load_prompt_template()
        
        # 创建LangChain prompt
        self.prompt = PromptTemplate(
            template=self.prompt_template,
            input_variables=["title", "content", "time"],
            partial_variables={"format_instructions": self.output_parser.get_format_instructions()}
        )
        
        # 创建chain
        self.chain = self.prompt | self.llm | self.output_parser
    
    def _load_prompt_template(self) -> str:
        """加载prompt模板"""
        with open("stock_rating_extractor_prompt.j2", "r", encoding="utf-8") as f:
            template_content = f.read()
        
        # 添加格式说明
        template_content += "\n\n{format_instructions}"
        return template_content
    
    def extract_rating_changes(self, title: str, content: str, time: str = None) -> StockRatingChange:
        """
        从新闻中提取股票评级变动信息
        
        Args:
            title: 新闻标题
            content: 新闻内容
            time: 新闻时间（可选）
            
        Returns:
            结构化的评级变动信息
        """
        try:
            # 如果没有提供时间，使用默认值
            if time is None:
                time = "Not specified"
                
            result = self.chain.invoke({
                "title": title,
                "content": content,
                "time": time
            })
            return result
        except Exception as e:
            print(f"提取过程中出现错误: {e}")
            return None
    
    def extract_multiple_articles(self, articles: List[Dict[str, str]]) -> List[StockRatingChange]:
        """
        批量提取多篇新闻的评级变动信息
        
        Args:
            articles: 新闻列表，每个元素包含title、content和time（可选）
            
        Returns:
            评级变动信息列表
        """
        results = []
        for article in articles:
            result = self.extract_rating_changes(
                title=article.get("title", ""),
                content=article.get("content", ""),
                time=article.get("time")
            )
            if result:
                results.append(result)
        return results
    
    def save_results(self, results: List[StockRatingChange], output_file: str):
        """
        保存提取结果到JSON文件
        
        Args:
            results: 提取结果列表
            output_file: 输出文件路径
        """
        # 转换为字典格式
        data = []
        for result in results:
            data.append(result.model_dump())
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"结果已保存到: {output_file}")


def main():
    """主函数示例"""
    # 设置OpenAI API密钥
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        print("请设置OPENAI_API_KEY环境变量")
        return
    
    # 初始化提取器
    extractor = StockRatingExtractor(openai_api_key)
    
    # 示例新闻数据
    sample_articles = [
        {
            "title": "Morgan Stanley Analyst Downgrades Tesla from Buy to Hold",
            "content": "Morgan Stanley analyst Adam Jonas today released a research report downgrading Tesla (TSLA) stock rating from 'Buy' to 'Hold', while lowering the target price from $250 to $220. Jonas stated that the main reasons for the downgrade are increased competition in the electric vehicle market and slowing demand growth, which are expected to affect Tesla's market share and profitability.",
            "time": "2024-01-15 09:30:00"
        },
        {
            "title": "Goldman Sachs Initiates Coverage on Alibaba with Buy Rating",
            "content": "Goldman Sachs analyst Piyush Mubayi today initiated coverage on Alibaba (BABA) with a 'Buy' rating and target price of $120. Mubayi believes that Alibaba's leading position in e-commerce and cloud computing, along with the long-term trend of digital transformation, will bring sustained growth opportunities for the company.",
            "time": "2024-01-15 10:15:00"
        }
    ]
    
    # 提取评级变动信息
    print("开始提取股票评级变动信息...")
    results = extractor.extract_multiple_articles(sample_articles)
    
    # 输出结果
    for i, result in enumerate(results):
        print(f"\n=== 第{i+1}篇新闻提取结果 ===")
        print(f"分析师: {result.analyst_info.get('name')} ({result.analyst_info.get('institution')})")
        print(f"股票: {result.stock_info.get('company_name')} ({result.stock_info.get('symbol')})")
        print(f"评级变动: {result.rating_change.get('previous_rating')} -> {result.rating_change.get('new_rating')}")
        print(f"目标价格: {result.price_target.get('new_target')}")
        print(f"变动理由: {result.rationale}")
        print(f"市场影响: {result.market_impact}")
    
    # 保存结果
    extractor.save_results(results, "stock_rating_changes.json")


if __name__ == "__main__":
    main()
