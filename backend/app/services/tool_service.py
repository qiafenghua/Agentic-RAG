import ast
import contextlib
import io
import re
from textwrap import shorten
from typing import Any

import httpx
from bs4 import BeautifulSoup

from app.core.settings import get_settings

try:
    from tavily import TavilyClient
except Exception:  # pragma: no cover
    TavilyClient = None


class ToolService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def run_tools(self, query: str, planner: dict[str, Any]) -> list[dict[str, Any]]:
        outputs: list[dict[str, Any]] = []
        if planner.get("should_use_web_search"):
            web_result = await self._tavily_search(query)
            if web_result:
                outputs.append(web_result)

        if planner.get("should_scrape_url"):
            url = self._extract_url(query)
            if url:
                scrape_result = await self._scrape_webpage(url)
                if scrape_result:
                    outputs.append(scrape_result)

        if planner.get("should_run_python"):
            python_result = self._execute_python(query)
            if python_result:
                outputs.append(python_result)

        return outputs

    async def _tavily_search(self, query: str) -> dict[str, Any] | None:
        if not self.settings.tavily_api_key or TavilyClient is None:
            return None
        client = TavilyClient(api_key=self.settings.tavily_api_key)
        response = client.search(query=query, max_results=5, include_answer=True)
        content = "\n".join(
            f"- {item['title']}: {item['content']}" for item in response.get("results", [])
        )
        return {
            "tool_name": "tavily_search",
            "summary": response.get("answer", "已完成 Tavily 搜索"),
            "content": content,
            "raw": response,
        }

    async def _scrape_webpage(self, url: str) -> dict[str, Any] | None:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.title.text.strip() if soup.title else url
        paragraphs = [item.get_text(" ", strip=True) for item in soup.select("p")]
        content = "\n".join(paragraphs[:12])
        return {
            "tool_name": "web_scraper",
            "summary": f"抓取网页：{title}",
            "content": content,
            "raw": {"url": url, "title": title},
        }

    def _execute_python(self, query: str) -> dict[str, Any] | None:
        code = self._extract_python_block(query)
        if not code:
            return None

        try:
            ast.parse(code)
        except SyntaxError as exc:
            return {
                "tool_name": "python_executor",
                "summary": "Python 代码存在语法错误",
                "content": str(exc),
                "raw": {},
            }

        safe_globals = {
            "__builtins__": {
                "abs": abs,
                "len": len,
                "min": min,
                "max": max,
                "sum": sum,
                "sorted": sorted,
                "range": range,
                "round": round,
            }
        }
        safe_locals: dict[str, Any] = {}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            try:
                exec(code, safe_globals, safe_locals)
            except Exception as exc:
                return {
                    "tool_name": "python_executor",
                    "summary": "Python 执行失败",
                    "content": str(exc),
                    "raw": {},
                }
        return {
            "tool_name": "python_executor",
            "summary": "已执行 Python 代码",
            "content": shorten(output.getvalue() or "代码已执行，但没有打印输出。", width=1200),
            "raw": {"locals": list(safe_locals.keys())},
        }

    def _extract_url(self, text: str) -> str | None:
        match = re.search(r"https?://\S+", text)
        return match.group(0) if match else None

    def _extract_python_block(self, text: str) -> str:
        match = re.search(r"```python\s+(.+?)```", text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return ""


tool_service = ToolService()
