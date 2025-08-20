import os
import json
import asyncio
from typing import List, Optional, Dict, Any, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field, ValidationError
from jinja2 import Template
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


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
    confidence_score: Optional[float] = Field(
        description="提取结果的置信度分数(0-1)",
        default=1.0
    )


class AdvancedStockRatingExtractor:
    """高级股票评级变动信息提取器"""
    
    def __init__(self, openai_api_key: str, model_name: str = "gpt-4", max_workers: int = 5):
        """
        初始化提取器
        
        Args:
            openai_api_key: OpenAI API密钥
            model_name: 使用的模型名称
            max_workers: 最大并发工作线程数
        """
        self.openai_api_key = openai_api_key
        self.model_name = model_name
        self.max_workers = max_workers
        
        # 初始化LLM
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
        
        # 统计信息
        self.stats = {
            "total_processed": 0,
            "successful_extractions": 0,
            "failed_extractions": 0,
            "errors": []
        }
    
    def _load_prompt_template(self) -> str:
        """加载prompt模板"""
        try:
            with open("stock_rating_extractor_prompt.j2", "r", encoding="utf-8") as f:
                template_content = f.read()
            
            # 添加格式说明
            template_content += "\n\n{format_instructions}"
            return template_content
        except FileNotFoundError:
            logger.error("找不到prompt模板文件: stock_rating_extractor_prompt.j2")
            raise
    
    def extract_rating_changes(self, title: str, content: str, time: str = None) -> Optional[StockRatingChange]:
        """
        从单篇新闻中提取股票评级变动信息
        
        Args:
            title: 新闻标题
            content: 新闻内容
            time: 新闻时间（可选）
            
        Returns:
            结构化的评级变动信息，失败时返回None
        """
        self.stats["total_processed"] += 1
        
        try:
            # 如果没有提供时间，使用默认值
            if time is None:
                time = "Not specified"
                
            result = self.chain.invoke({
                "title": title,
                "content": content,
                "time": time
            })
            
            # 验证结果
            if self._validate_result(result):
                self.stats["successful_extractions"] += 1
                return result
            else:
                self.stats["failed_extractions"] += 1
                logger.warning(f"提取结果验证失败: {title}")
                return None
                
        except ValidationError as e:
            self.stats["failed_extractions"] += 1
            self.stats["errors"].append({
                "type": "validation_error",
                "title": title,
                "error": str(e)
            })
            logger.error(f"数据验证错误: {title} - {e}")
            return None
            
        except Exception as e:
            self.stats["failed_extractions"] += 1
            self.stats["errors"].append({
                "type": "extraction_error",
                "title": title,
                "error": str(e)
            })
            logger.error(f"提取过程中出现错误: {title} - {e}")
            return None
    
    def _validate_result(self, result: StockRatingChange) -> bool:
        """
        验证提取结果的合理性
        
        Args:
            result: 提取结果
            
        Returns:
            验证是否通过
        """
        # 检查必要字段
        if not result.stock_info.get("symbol") or not result.stock_info.get("company_name"):
            return False
        
        if not result.rating_change.get("new_rating"):
            return False
        
        # 检查评级变动类型的合理性
        change_type = result.rating_change.get("change_type")
        if change_type and change_type not in ["upgrade", "downgrade", "maintain", "initiate", "suspend"]:
            return False
        
        return True
    
    def extract_multiple_articles(self, articles: List[Dict[str, str]], 
                                use_parallel: bool = True) -> List[StockRatingChange]:
        """
        批量提取多篇新闻的评级变动信息
        
        Args:
            articles: 新闻列表，每个元素包含title、content和time（可选）
            use_parallel: 是否使用并行处理
            
        Returns:
            评级变动信息列表
        """
        if use_parallel and len(articles) > 1:
            return self._extract_parallel(articles)
        else:
            return self._extract_sequential(articles)
    
    def _extract_sequential(self, articles: List[Dict[str, str]]) -> List[StockRatingChange]:
        """顺序处理"""
        results = []
        for i, article in enumerate(articles):
            logger.info(f"处理第 {i+1}/{len(articles)} 篇新闻: {article.get('title', '')[:50]}...")
            
            result = self.extract_rating_changes(
                title=article.get("title", ""),
                content=article.get("content", ""),
                time=article.get("time")
            )
            if result:
                results.append(result)
        
        return results
    
    def _extract_parallel(self, articles: List[Dict[str, str]]) -> List[StockRatingChange]:
        """并行处理"""
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_article = {
                executor.submit(
                    self.extract_rating_changes,
                    article.get("title", ""),
                    article.get("content", ""),
                    article.get("time")
                ): article for article in articles
            }
            
            # 收集结果
            for i, future in enumerate(as_completed(future_to_article)):
                article = future_to_article[future]
                logger.info(f"完成第 {i+1}/{len(articles)} 篇新闻: {article.get('title', '')[:50]}...")
                
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                except Exception as e:
                    logger.error(f"并行处理出错: {e}")
        
        return results
    
    def analyze_results(self, results: List[StockRatingChange]) -> Dict[str, Any]:
        """
        分析提取结果
        
        Args:
            results: 提取结果列表
            
        Returns:
            分析报告
        """
        if not results:
            return {"message": "没有可分析的结果"}
        
        # 转换为DataFrame进行分析
        df_data = []
        for result in results:
            df_data.append({
                "analyst_name": result.analyst_info.get("name"),
                "institution": result.analyst_info.get("institution"),
                "stock_symbol": result.stock_info.get("symbol"),
                "company_name": result.stock_info.get("company_name"),
                "previous_rating": result.rating_change.get("previous_rating"),
                "new_rating": result.rating_change.get("new_rating"),
                "change_type": result.rating_change.get("change_type"),
                "new_target_price": result.price_target.get("new_target"),
                "previous_target_price": result.price_target.get("previous_target"),
                "change_percentage": result.price_target.get("change_percentage"),
                "rationale": result.rationale,
                "market_impact": result.market_impact,
                "timestamp": result.timestamp,
                "confidence_score": result.confidence_score
            })
        
        df = pd.DataFrame(df_data)
        
        # 生成分析报告
        analysis = {
            "summary": {
                "total_ratings": len(results),
                "unique_analysts": df["analyst_name"].nunique(),
                "unique_institutions": df["institution"].nunique(),
                "unique_stocks": df["stock_symbol"].nunique(),
                "success_rate": self.stats["successful_extractions"] / max(self.stats["total_processed"], 1)
            },
            "rating_distribution": {
                "upgrades": len(df[df["change_type"] == "upgrade"]),
                "downgrades": len(df[df["change_type"] == "downgrade"]),
                "maintains": len(df[df["change_type"] == "maintain"]),
                "initiates": len(df[df["change_type"] == "initiate"]),
                "suspends": len(df[df["change_type"] == "suspend"])
            },
            "top_analysts": df["analyst_name"].value_counts().head(5).to_dict(),
            "top_institutions": df["institution"].value_counts().head(5).to_dict(),
            "top_stocks": df["stock_symbol"].value_counts().head(5).to_dict(),
            "rating_changes": df["new_rating"].value_counts().to_dict()
        }
        
        return analysis
    
    def save_results(self, results: List[StockRatingChange], output_file: str, 
                    include_analysis: bool = True):
        """
        保存提取结果到JSON文件
        
        Args:
            results: 提取结果列表
            output_file: 输出文件路径
            include_analysis: 是否包含分析报告
        """
        # 转换为字典格式
        data = {
            "extraction_time": datetime.now().isoformat(),
            "statistics": self.stats,
            "results": [result.model_dump() for result in results]
        }
        
        # 添加分析报告
        if include_analysis:
            data["analysis"] = self.analyze_results(results)
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"结果已保存到: {output_file}")
        logger.info(f"处理统计: 总计 {self.stats['total_processed']} 篇, "
                   f"成功 {self.stats['successful_extractions']} 篇, "
                   f"失败 {self.stats['failed_extractions']} 篇")
    
    def export_to_excel(self, results: List[StockRatingChange], output_file: str):
        """
        导出结果到Excel文件
        
        Args:
            results: 提取结果列表
            output_file: 输出文件路径
        """
        if not results:
            logger.warning("没有结果可导出")
            return
        
        # 转换为DataFrame
        df_data = []
        for result in results:
            df_data.append({
                "分析师姓名": result.analyst_info.get("name"),
                "所属机构": result.analyst_info.get("institution"),
                "股票代码": result.stock_info.get("symbol"),
                "公司名称": result.stock_info.get("company_name"),
                "原评级": result.rating_change.get("previous_rating"),
                "新评级": result.rating_change.get("new_rating"),
                "变动类型": result.rating_change.get("change_type"),
                "新目标价格": result.price_target.get("new_target"),
                "原目标价格": result.price_target.get("previous_target"),
                "价格变动百分比": result.price_target.get("change_percentage"),
                "评级理由": result.rationale,
                "市场影响": result.market_impact,
                "发布时间": result.timestamp,
                "置信度": result.confidence_score
            })
        
        df = pd.DataFrame(df_data)
        
        # 保存到Excel
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='评级变动数据', index=False)
            
            # 添加分析报告
            analysis = self.analyze_results(results)
            analysis_df = pd.DataFrame([analysis["summary"]])
            analysis_df.to_excel(writer, sheet_name='统计摘要', index=False)
        
        logger.info(f"结果已导出到Excel: {output_file}")


def main():
    """主函数示例"""
    # 设置OpenAI API密钥
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        print("请设置OPENAI_API_KEY环境变量")
        return
    
    # 初始化提取器
    extractor = AdvancedStockRatingExtractor(openai_api_key, max_workers=3)
    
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
        },
        {
            "title": "UBS Analyst Upgrades Apple from Hold to Buy",
            "content": "UBS analyst David Vogt today upgraded Apple Inc. (AAPL) stock rating from 'Hold' to 'Buy', while raising the target price from $180 to $210. Vogt believes that Apple's strong growth in services business and positive feedback from iPhone 15 series will drive the company's performance improvement.",
            "time": "2024-01-15 11:00:00"
        }
    ]
    
    # 提取评级变动信息
    print("开始提取股票评级变动信息...")
    results = extractor.extract_multiple_articles(sample_articles, use_parallel=True)
    
    # 输出结果
    for i, result in enumerate(results):
        print(f"\n=== 第{i+1}篇新闻提取结果 ===")
        print(f"分析师: {result.analyst_info.get('name')} ({result.analyst_info.get('institution')})")
        print(f"股票: {result.stock_info.get('company_name')} ({result.stock_info.get('symbol')})")
        print(f"评级变动: {result.rating_change.get('previous_rating')} -> {result.rating_change.get('new_rating')}")
        print(f"目标价格: {result.price_target.get('new_target')}")
        print(f"变动理由: {result.rationale}")
    
    # 保存结果
    extractor.save_results(results, "advanced_stock_rating_changes.json")
    extractor.export_to_excel(results, "stock_rating_changes.xlsx")


if __name__ == "__main__":
    main()
