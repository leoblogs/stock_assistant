#!/usr/bin/env python3
import asyncio
import json
import os
import sys
import time
import traceback
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from backend.config import load_config
from backend.mcp_client import MCPManager

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_test.log")

STOCK_CODE_SZ = "300750.SZ"
STOCK_CODE_SH = "688041.SH"
STOCK_CODE_PURE = "688041"
STOCK_SYMBOL = "300750.SZ"


class DualLogger:

    def __init__(self, log_path: str):
        self._file = open(log_path, "w", encoding="utf-8")
        self._start = time.time()

    def close(self):
        self._file.close()

    def _ts(self) -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def console(self, msg: str):
        print(msg)
        self._file.write(f"[{self._ts()}] {msg}\n")
        self._file.flush()

    def detail(self, msg: str):
        self._file.write(f"[{self._ts()}] {msg}\n")
        self._file.flush()


class MCPTestRunner:

    def __init__(self):
        self.config = load_config()
        self.mcp = MCPManager()
        self.log = DualLogger(LOG_FILE)
        self.results: List[Tuple[str, str, bool]] = []

        now = datetime.now()
        self._today = now.strftime("%Y-%m-%d")
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)
        three_months_ago = now - timedelta(days=90)
        self._week_ago = week_ago.strftime("%Y-%m-%d")
        self._month_ago = month_ago.strftime("%Y-%m-%d")
        self._three_months_ago = three_months_ago.strftime("%Y-%m-%d")

    def _record(self, server: str, tool: str, success: bool):
        self.results.append((server, tool, success))
        status = "✅" if success else "❌"
        self.log.console(f"  {status} {tool}")

    async def _call(self, server: str, tool: str, args: Dict[str, Any]) -> Optional[Dict]:
        self.log.detail(f">>> CALL {server}/{tool} args={json.dumps(args, ensure_ascii=False)}")
        try:
            result = await self.mcp.call_mcp_tool(server, tool, args)
            self.log.detail(f"<<< RESULT {server}/{tool}: {json.dumps(result, ensure_ascii=False, default=str)[:2000]}")

            is_error = result.get("isError", False)
            content = result.get("content", [])
            has_content = bool(content)

            if is_error:
                self.log.detail(f"    [ERROR FLAG] isError=True")
                return None

            if has_content:
                return result
            return result
        except Exception as exc:
            self.log.detail(f"<<< EXCEPTION {server}/{tool}: {exc}\n{traceback.format_exc()}")
            return None

    async def test_config(self):
        self.log.console("\n[配置检查]")
        self.log.detail(f"模型数量: {len(self.config.models)}")
        self.log.detail(f"MCP 服务器数量: {len(self.config.mcp_servers)}")
        for s in self.config.mcp_servers:
            self.log.detail(f"  - {s.name} type={s.type} command={s.command} args={s.args}")
        self.log.console(f"  ✅ 配置加载正常 (模型: {len(self.config.models)}, 服务器: {len(self.config.mcp_servers)})")

    async def test_tool_list(self):
        self.log.console("\n[工具列表]")
        try:
            tools = await self.mcp.get_all_tools()
            by_server: Dict[str, list] = {}
            for t in tools:
                by_server.setdefault(t["server"], []).append(t)

            for server, server_tools in by_server.items():
                self.log.console(f"  ✅ {server}: {len(server_tools)} 个工具")
                for t in server_tools:
                    self.log.detail(f"    - {t['name']}: {t.get('description', '')}: {t.get('inputSchema', '')}")
            return by_server
        except Exception as exc:
            self.log.console(f"  ❌ 获取工具列表失败: {exc}")
            self.log.detail(traceback.format_exc())
            return {}

    async def test_real_time_stock_mcp(self):
        server = "real-time-stock-mcp"
        self.log.console(f"\n[{server}] 工具测试")

        r = await self._call(server, "get_stock_search", {"keyword": "宁德时代"})
        self._record(server, "get_stock_search", r is not None)

        r = await self._call(server, "get_last_trading_day", {})
        self._record(server, "get_last_trading_day", r is not None)

        r = await self._call(server, "get_real_time_data", {"symbol": STOCK_CODE_SZ})
        self._record(server, "get_real_time_data", r is not None)

        r = await self._call(server, "get_real_time_market_indices", {})
        self._record(server, "get_real_time_market_indices", r is not None)

        r = await self._call(server, "get_kline", {
            "stock_code": STOCK_CODE_SZ,
            "start_date": self._three_months_ago,
            "end_date": self._today,
            "frequency": "d",
        })
        self._record(server, "get_kline", r is not None)

        r = await self._call(server, "get_technical_indicators", {
            "stock_code": STOCK_CODE_SZ,
            "page_size": 5,
        })
        self._record(server, "get_technical_indicators", r is not None)

        r = await self._call(server, "get_intraday_changes", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_intraday_changes", r is not None)

        r = await self._call(server, "get_business_scope", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_business_scope", r is not None)

        r = await self._call(server, "get_main_business", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_main_business", r is not None)

        r = await self._call(server, "get_business_review", {"stock_code": STOCK_CODE_SH})
        self._record(server, "get_business_review", r is not None)

        r = await self._call(server, "get_main_financial_data", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_main_financial_data", r is not None)

        r = await self._call(server, "get_institutional_rating", {
            "stock_code": STOCK_CODE_PURE,
            "begin_time": self._three_months_ago,
            "end_time": self._today,
        })
        self._record(server, "get_institutional_rating", r is not None)

        r = await self._call(server, "get_valuation_analysis", {
            "stock_code": STOCK_CODE_SZ,
            "date_type": 3,
        })
        self._record(server, "get_valuation_analysis", r is not None)

        r = await self._call(server, "get_growth_comparison", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_growth_comparison", r is not None)

        r = await self._call(server, "get_dupont_analysis_comparison", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_dupont_analysis_comparison", r is not None)

        r = await self._call(server, "get_valuation_comparison", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_valuation_comparison", r is not None)

        r = await self._call(server, "get_financial_summary", {
            "stock_code": STOCK_CODE_SH,
            "date_type_code": "004",
        })
        self._record(server, "get_financial_summary", r is not None)

        r = await self._call(server, "get_holder_number", {"stock_code": STOCK_CODE_SH})
        self._record(server, "get_holder_number", r is not None)

        r = await self._call(server, "get_industry_profit_comparison", {"stock_code": STOCK_CODE_SH})
        self._record(server, "get_industry_profit_comparison", r is not None)

        r = await self._call(server, "get_financial_ratios", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_financial_ratios", r is not None)

        r = await self._call(server, "get_plate_quotation", {"plate_type": 2, "page_size": 5})
        self._record(server, "get_plate_quotation", r is not None)

        r = await self._call(server, "get_historical_fund_flow", {
            "stock_code": STOCK_CODE_SH,
            "limit": 5,
        })
        self._record(server, "get_historical_fund_flow", r is not None)

        r = await self._call(server, "get_billboard_data", {
            "trade_date": self._week_ago,
            "page_size": 5,
        })
        self._record(server, "get_billboard_data", r is not None)

        r = await self._call(server, "get_stock_billboard_data", {
            "stock_code": STOCK_CODE_SH,
            "page_size": 5,
        })
        self._record(server, "get_stock_billboard_data", r is not None)

        r = await self._call(server, "get_market_performance", {"secucode": STOCK_CODE_SZ})
        self._record(server, "get_market_performance", r is not None)

        r = await self._call(server, "get_plate_fund_flow", {"plate_type": 2, "page_size": 5})
        self._record(server, "get_plate_fund_flow", r is not None)

        r = await self._call(server, "get_current_plate_changes", {"page_size": 5})
        self._record(server, "get_current_plate_changes", r is not None)

        r = await self._call(server, "get_current_count_changes", {})
        self._record(server, "get_current_count_changes", r is not None)

        r = await self._call(server, "get_macroeconomic_research", {
            "begin_time": self._month_ago,
            "end_time": self._today,
        })
        self._record(server, "get_macroeconomic_research", r is not None)

        r = await self._call(server, "get_participation_wish", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_participation_wish", r is not None)

        r = await self._call(server, "get_main_force_control", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_main_force_control", r is not None)

        r = await self._call(server, "get_smart_score", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_smart_score", r is not None)

        r = await self._call(server, "get_smart_score_rank", {"stock_code": STOCK_CODE_SZ})
        self._record(server, "get_smart_score_rank", r is not None)

        r = await self._call(server, "get_top_rated_stocks", {"page_size": 5})
        self._record(server, "get_top_rated_stocks", r is not None)

    def print_summary(self):
        self.log.console("\n" + "=" * 50)
        self.log.console("测试结果汇总")
        self.log.console("=" * 50)

        by_server: Dict[str, List[Tuple[str, bool]]] = {}
        for server, tool, ok in self.results:
            by_server.setdefault(server, []).append((tool, ok))

        total = len(self.results)
        passed = sum(1 for _, _, ok in self.results if ok)
        failed = total - passed

        for server, items in by_server.items():
            s_passed = sum(1 for _, ok in items if ok)
            s_total = len(items)
            status = "✅" if s_passed == s_total else "⚠️"
            self.log.console(f"  {status} {server}: {s_passed}/{s_total}")
            for tool, ok in items:
                if not ok:
                    self.log.console(f"      ❌ {tool}")

        self.log.console(f"\n总计: {passed}/{total} 通过, {failed} 失败, 成功率 {passed / total * 100:.1f}%")

        if failed == 0:
            self.log.console("🎉 所有测试通过！")
        else:
            self.log.console(f"⚠️  {failed} 个工具测试失败，详见 {LOG_FILE}")

    async def run(self):
        self.log.console("=" * 50)
        self.log.console("MCP 全量工具测试")
        self.log.console(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.log.console(f"详细日志: {LOG_FILE}")
        self.log.console("=" * 50)

        await self.test_config()
        await self.test_tool_list()
        await self.test_real_time_stock_mcp()
        self.print_summary()
        self.log.close()

        failed = sum(1 for _, _, ok in self.results if not ok)
        return failed == 0


def main():
    runner = MCPTestRunner()
    try:
        success = asyncio.run(runner.run())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⚠️ 测试被用户中断")
        sys.exit(1)
    except Exception as exc:
        print(f"\n❌ 发生错误: {exc}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
