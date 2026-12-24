#!/usr/bin/env python3
"""Read-only, privacy-first local coding-agent session metadata collector.

Collects ONLY structural metadata (timestamps, session/turn counts, model names,
deduplicated token counts, tool names, and one-way hashed project buckets) from
local AI coding-agent harnesses. Never reads, retains, logs, or emits message
bodies, prompts, replies, code snippets, tool arguments/outputs, or raw paths.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone, tzinfo
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Iterator, Mapping
import urllib.error
import urllib.parse
import urllib.request

SCHEMA_VERSION = "1.1"
COLLECTOR_VERSION = "0.2.0"
SESSION_GAP_SECONDS = 3600
MAX_SINGLE_SPAN_HOURS = 12
NIGHT_START_HOUR = 21
NIGHT_END_HOUR = 4
MORNING_START_HOUR = 5
MORNING_END_HOUR = 11
MAX_PUBLIC_VERIFY_CANDIDATES = 50
MAX_PUBLIC_ENRICH_REPOS = 10
GITHUB_VERIFY_TIMEOUT_SECONDS = 6.0
GITHUB_VERIFY_MAX_RETRIES = 2
GITHUB_VERIFY_RETRY_BACKOFF_SECONDS = 0.25
GITHUB_SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
VALID_SCOPES = ("metadata", "prompts", "deep")
VALID_PROJECTS_MODES = ("public-github", "none", "all")
VALID_PROFILES = ("full", "letter")
MAX_SESSION_HIGHLIGHTS = 48
HIGHLIGHTS_PER_MONTH = 4
MIN_HIGHLIGHTS_PER_MONTH = 1
MAX_HIGHLIGHTS_PER_MONTH_LIMIT = 12
MAX_LOCAL_PROJECTS = 30
MAX_SNIPPET_CHARS = 90
MIN_SNIPPET_CHARS = 30
MAX_SNIPPET_CHARS_LIMIT = 240
MAX_OPENER_CHARS = 12
LONG_PASTE_CHARS = 4000
DEVIN_LARGE_DB_BYTES = 250 * 1024 * 1024
LETTER_SNIPPET_CHARS = 220
LETTER_THREAD_TURN_CHARS = 180
LETTER_MAX_STANDARDS = 12
LETTER_MAX_GLIMPSES = 12
LETTER_MAX_THREADS = 8

# Public API pricing in USD per 1M tokens:
# (lowercase substring pattern, input_usd, output_usd, cache_read_usd, cache_write_usd)
# Ordered from most specific to general.
PRICING_PER_MILLION: tuple[tuple[str, float, float, float, float], ...] = (
    # Anthropic Claude
    ("claude-opus-4-6", 5.00, 25.00, 0.50, 6.25),
    ("claude-opus-4.6", 5.00, 25.00, 0.50, 6.25),
    ("claude-opus-4-5", 5.00, 25.00, 0.50, 6.25),
    ("claude-opus-4.5", 5.00, 25.00, 0.50, 6.25),
    ("claude-opus-4", 15.00, 75.00, 1.50, 18.75),
    ("claude-3-opus", 15.00, 75.00, 1.50, 18.75),
    ("claude-sonnet-4", 3.00, 15.00, 0.30, 3.75),
    ("claude-3-7-sonnet", 3.00, 15.00, 0.30, 3.75),
    ("claude-3.7-sonnet", 3.00, 15.00, 0.30, 3.75),
    ("claude-3-5-sonnet", 3.00, 15.00, 0.30, 3.75),
    ("claude-3.5-sonnet", 3.00, 15.00, 0.30, 3.75),
    ("claude-haiku-4-5", 1.00, 5.00, 0.10, 1.25),
    ("claude-haiku-4.5", 1.00, 5.00, 0.10, 1.25),
    ("claude-3-5-haiku", 0.80, 4.00, 0.08, 1.00),
    ("claude-3.5-haiku", 0.80, 4.00, 0.08, 1.00),
    # OpenAI GPT / Codex / o-series
    ("gpt-5.4", 2.50, 15.00, 0.25, 0.0),
    ("gpt-5.3", 1.75, 14.00, 0.175, 0.0),
    ("gpt-5.2", 1.75, 14.00, 0.175, 0.0),
    ("gpt-5.1", 1.25, 10.00, 0.125, 0.0),
    ("gpt-5-mini", 0.25, 2.00, 0.025, 0.0),
    ("gpt-5-nano", 0.05, 0.40, 0.005, 0.0),
    ("gpt-5", 1.25, 10.00, 0.125, 0.0),
    ("gpt-4.1-mini", 0.40, 1.60, 0.10, 0.0),
    ("gpt-4.1-nano", 0.10, 0.40, 0.025, 0.0),
    ("gpt-4.1", 2.00, 8.00, 0.50, 0.0),
    ("gpt-4o-mini", 0.15, 0.60, 0.075, 0.0),
    ("gpt-4o", 2.50, 10.00, 1.25, 0.0),
    ("o4-mini", 1.10, 4.40, 0.275, 0.0),
    ("o3-mini", 1.10, 4.40, 0.275, 0.0),
    ("o3", 2.00, 8.00, 0.50, 0.0),
    # Google Gemini
    ("gemini-3.1-pro", 2.00, 12.00, 0.50, 0.0),
    ("gemini-3-pro", 2.00, 12.00, 0.50, 0.0),
    ("gemini-3-flash", 0.30, 2.50, 0.075, 0.0),
    ("gemini-2.5-pro", 1.25, 10.00, 0.3125, 0.0),
    ("gemini-2.5-flash", 0.30, 2.50, 0.075, 0.0),
    ("gemini-2.0-flash", 0.10, 0.40, 0.025, 0.0),
    # DeepSeek
    ("deepseek-reasoner", 0.55, 2.19, 0.14, 0.0),
    ("deepseek-r1", 0.55, 2.19, 0.14, 0.0),
    ("deepseek-chat", 0.27, 1.10, 0.07, 0.0),
    ("deepseek-v3", 0.27, 1.10, 0.07, 0.0),
    # Kimi / Moonshot
    ("kimi-for-coding", 0.60, 2.50, 0.15, 0.0),
    ("kimi-k2", 0.60, 2.50, 0.15, 0.0),
    # xAI Grok
    ("grok-code-fast", 0.20, 1.50, 0.05, 0.0),
    ("grok-4-fast", 0.20, 1.50, 0.05, 0.0),
    ("grok-4", 3.00, 15.00, 0.75, 0.0),
    ("grok-3-mini", 0.30, 0.50, 0.075, 0.0),
    ("grok-3", 3.00, 15.00, 0.75, 0.0),
    # MiniMax
    ("minimax-m2", 0.30, 1.20, 0.03, 0.0),
    ("minimax-m1", 0.40, 2.20, 0.04, 0.0),
    # Zhipu GLM
    ("glm-5", 0.60, 2.20, 0.11, 0.0),
    ("glm-4.7", 0.60, 2.20, 0.11, 0.0),
    ("glm-4.6", 0.60, 2.20, 0.11, 0.0),
    ("glm-4.5", 0.60, 2.20, 0.11, 0.0),
    # Qwen
    ("qwen3-coder", 0.30, 1.20, 0.08, 0.0),
)

WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


# ---------------------------------------------------------------------------
# Privacy, sanitization, and low-level helpers
# ---------------------------------------------------------------------------


class ProjectHasher:
    """One-way per-run salted hasher for project/workspace identifiers."""

    def __init__(self, salt: bytes | None = None) -> None:
        self._salt = salt if salt is not None else secrets.token_bytes(16)

    def hash(self, raw_value: Any) -> str | None:
        """Return a 16-char one-way hex digest, discarding the raw value."""
        if not isinstance(raw_value, str):
            return None
        cleaned = raw_value.strip()
        if not cleaned or cleaned in {".", "/", "\\", "unknown", "none", "null"}:
            return None
        normalized = os.path.normcase(os.path.normpath(cleaned))
        digest = hashlib.sha256(self._salt + normalized.encode("utf-8", errors="ignore")).hexdigest()
        return digest[:16]


def sanitize_tool_name(name: Any) -> str | None:
    """Keep only clean tool identifier strings; reject paths, URLs, or text."""
    if not isinstance(name, str):
        return None
    cleaned = name.strip()
    if not cleaned or len(cleaned) > 80:
        return None
    if any(ch.isspace() for ch in cleaned):
        return None
    if "://" in cleaned or "\\" in cleaned or "/" in cleaned:
        return None
    if len(cleaned) >= 2 and cleaned[1] == ":" and cleaned[0].isalpha():
        return None
    return cleaned


def sanitize_model_name(name: Any) -> str | None:
    """Keep only valid model identifier strings; reject prose or file paths."""
    if not isinstance(name, str):
        return None
    cleaned = name.strip()
    if not cleaned or len(cleaned) > 100:
        return None
    if any(ch.isspace() for ch in cleaned):
        return None
    if "\\" in cleaned or ".." in cleaned or "://" in cleaned:
        return None
    if cleaned.startswith("/") or cleaned.count("/") > 2:
        return None
    if cleaned.lower() in {"unknown", "none", "null", "auto", "default"}:
        return None
    return cleaned


def infer_provider(model: str) -> str | None:
    """Infer model provider label from a sanitized model name."""
    low = model.lower()
    if "/" in low:
        prefix = low.split("/", 1)[0]
        if prefix in {"anthropic", "openai", "google", "deepseek", "xai", "moonshot", "minimax", "zhipu", "qwen", "meta"}:
            return prefix
    if "claude" in low:
        return "anthropic"
    if low.startswith(("gpt-", "o1", "o3", "o4", "codex")):
        return "openai"
    if "gemini" in low:
        return "google"
    if "deepseek" in low:
        return "deepseek"
    if "kimi" in low or "moonshot" in low:
        return "moonshot"
    if "grok" in low:
        return "xai"
    if "minimax" in low:
        return "minimax"
    if "glm" in low:
        return "zhipu"
    if "qwen" in low:
        return "qwen"
    return None


def safe_error_label(exc: Exception) -> str:
    """Return exception class name only so local paths in messages are never emitted."""
    return f"error:{type(exc).__name__}"


# ---------------------------------------------------------------------------
# Structural secret / PII / code scrubbing & prompt analytics (scope != metadata)
# ---------------------------------------------------------------------------

_SYSTEM_TAG_BLOCKS_RE = re.compile(
    r"<(?P<tag>system-reminder|system-message|system_message|environment_context|user_instructions|"
    r"permissions\s+instructions|INSTRUCTIONS|app-context|agent-context|environment_details|"
    r"local-command-stdout|local-command-stderr|local-command-caveat|command-message|"
    r"command-name|command-args|command-output|task-notification|user-prompt-submit-hook|"
    r"ide_opened_file|ide_selection|attached_files|user_info|ADDITIONAL_METADATA|"
    r"USER_SETTINGS_CHANGE|EXTREMELY_IMPORTANT|context_metadata|workspace_context|"
    r"skill_content|tool_output|memories|timestamp|background-task-finished)\b"
    r"(?:[^>]|(?<=/)>)*?(?<!/)>[\s\S]*?</(?P=tag)\s*>",
    flags=re.IGNORECASE,
)
_TASK_TAG_RE = re.compile(
    r"</?(?:task|USER_REQUEST|user_query|system-reminder|background-task-finished|timestamp)\b[^>]*>",
    flags=re.IGNORECASE,
)
_FENCED_CODE_BACKTICK_RE = re.compile(r"```[\s\S]*?(?:```|$)")
_FENCED_CODE_TILDE_RE = re.compile(r"~~~[\s\S]*?(?:~~~|$)")
_LONG_INLINE_CODE_DOUBLE_RE = re.compile(r"``[^`\n]{24,}``")
_LONG_INLINE_CODE_RE = re.compile(r"`[^`\n]{24,}`")

_PEM_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|$)",
    flags=re.IGNORECASE,
)
_URL_USERINFO_RE = re.compile(
    r"([a-zA-Z][a-zA-Z0-9+.-]*://)[^/\s:@]+:[^/\s@]+@"
)
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{6,}")
_SECRET_ASSIGN_QUOTED_RE = re.compile(
    r"(?i)\b(api[_-]?key|access[_-]?token|auth[_-]?token|refresh[_-]?token|client[_-]?secret|"
    r"secret[_-]?key|private[_-]?key|api[_-]?secret|token|secret|password|passwd|pwd)"
    r"\s*([:=])\s*([\"'])[^\"'\n]+\3"
)
_SECRET_ASSIGN_UNQUOTED_RE = re.compile(
    r"(?i)\b(api[_-]?key|access[_-]?token|auth[_-]?token|refresh[_-]?token|client[_-]?secret|"
    r"secret[_-]?key|private[_-]?key|api[_-]?secret|token|secret|password|passwd|pwd)"
    r"\s*([:=])\s*[^\s\"';,)}\]]+"
)
_KNOWN_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_-])(?:"
    r"sk-[A-Za-z0-9_-]{6,}|"
    r"gh[opusr]_[A-Za-z0-9_]{6,}|"
    r"github_pat_[A-Za-z0-9_]{6,}|"
    r"xox[baprs]-[A-Za-z0-9-]{6,}|"
    r"AIza[0-9A-Za-z_-]{10,}|"
    r"A(?:KIA|SIA)[0-9A-Z]{10,}|"
    r"eyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}(?:\.[A-Za-z0-9_-]*)?|"
    r"eyJ[A-Za-z0-9_.-]{16,}"
    r")"
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_WIN_QUOTED_PATH_RE = re.compile(r"([\"'])[A-Za-z]:[/\\][^\"'\n]+\1")
_WIN_PATH_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:(?:[/\\][^\s\"'`<>|*?,;)\]]*)+")
_UNC_PATH_RE = re.compile(r"\\\\[A-Za-z0-9_.-]+\\[^\s\"'`<>|*?,;)\]]*")
_ENV_PATH_RE = re.compile(r"%[A-Za-z0-9_]+%(?:[/\\][^\s\"'`<>|*?,;)\]]*)*|\$HOME(?:/[^\s\"'`<>|*?,;)\]]*)*")
_UNIX_PATH_RE = re.compile(
    r"(?:^|(?<=[\s(\[\"'=,]))(?:"
    r"/(?:Users|home|etc|var|tmp|opt|root|private|Volumes|mnt)(?:/[^\s\"'`<>|*?,;)\]]*)?|"
    r"~(?:/[^\s\"'`<>|*?,;)\]]*)?"
    r")"
)
_APPDATA_PATH_RE = re.compile(r"(?i)\bAppData(?:[/\\][^\s\"'`<>|*?,;)\]]*)*")

_PLACEHOLDER_RE = re.compile(r"\[(?:REDACTED|PATH|EMAIL)\]")
_CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf\u3040-\u30ff\uac00-\ud7af]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")
_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
_CJK_PARTICLE_SPLIT_RE = re.compile(
    r"[的了是在和与或把被给让将对从到向往吗呢吧啊呀着过很太也都就才再又还不没我你他她它这那个些里中上下]+"
)
_LATIN_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]{1,31}")
_LEADING_BULLET_RE = re.compile(r"^(?:[-*•]+|\d+[.)])\s*")

_LATIN_STOPWORDS = frozenset({
    "the", "and", "for", "with", "this", "that", "from", "have", "has", "had",
    "just", "like", "make", "want", "need", "please", "help", "can", "you", "your",
    "yours", "are", "was", "were", "been", "being", "will", "would", "could",
    "should", "what", "when", "where", "which", "who", "whom", "how", "why",
    "into", "onto", "upon", "about", "after", "before", "between", "through",
    "during", "under", "above", "below", "only", "also", "then", "than", "some",
    "more", "most", "other", "such", "here", "there", "they", "them", "their",
    "our", "ours", "out", "off", "over", "all", "any", "but", "not", "yes", "now",
    "use", "using", "used", "let", "lets", "see", "way", "one", "two", "get", "got",
    "set", "put", "add", "run", "try", "does", "did", "done", "doing", "its", "it",
    "is", "be", "to", "of", "in", "on", "at", "by", "or", "an", "as", "we", "do",
    "if", "my", "so", "no", "up", "me", "he", "she", "us", "hi", "hello", "hey",
    "ok", "okay", "thanks", "thank", "true", "false", "null", "none", "undefined",
    "redacted", "path", "email", "code", "file", "files", "line", "lines", "http",
    "https", "www", "com", "org", "net", "io",
})

_CJK_STOPWORDS = frozenset({
    "一下", "一些", "一个", "一样", "一直", "一起", "已经", "可以", "可能", "不是",
    "没有", "这个", "那个", "这些", "那些", "这里", "那里", "什么", "怎么", "为什么",
    "如何", "能否", "是否", "帮我", "帮忙", "麻烦", "请问", "现在", "目前", "然后",
    "因为", "所以", "如果", "但是", "而且", "或者", "以及", "关于", "需要", "应该",
    "直接", "重新", "继续", "还是", "或者", "自己", "我们", "你们", "他们", "问题",
    "东西", "地方", "时候", "看看", "看下", "确认", "检查", "处理", "进行", "使用",
})

_LETTER_NOISE_CJK_TERMS = frozenset({
    "用户", "结果", "默认", "范围", "推进", "明确", "自主", "输出", "执行", "当前",
    "任务", "步骤", "方案", "实现", "代码", "文件", "内容", "信息", "规则", "配置",
    "模式", "工具", "系统", "项目", "仓库", "接口", "逻辑", "状态", "测试", "修复",
    "调整", "更新", "支持", "添加", "修改", "查看", "确保", "注意", "要求", "相关",
    "对应", "部分", "字段", "数据", "日志", "错误", "报错", "提示", "文档", "版本",
    "提交", "分支", "合并", "目录", "路径", "脚本", "命令", "函数", "方法", "变量",
})

_LETTER_NOISE_LATIN_TERMS = frozenset({
    "message", "sent", "background", "agent", "finished", "exit", "timestamp",
    "job", "status", "pwsh", "output", "completed", "error", "task", "tasks",
    "session", "tool", "tools", "result", "results", "working", "directory",
    "approval", "branch", "commit", "merge", "build", "test", "tests", "check",
    "fix", "update", "issue", "repo", "main", "dev", "head", "stdout", "stderr",
    "command", "local", "shell", "process", "running", "failed", "passed",
    "prompt", "context", "system", "user", "assistant", "pr", "ci", "git",
    "subagent", "closing", "further", "send", "work", "unless", "finishing",
    "omitted", "call", "again", "briefly", "image", "model",
    "arguments", "different", "repeating", "needed", "reply", "msg",
})

_AUTOMATED_PROMPT_PREFIX_RE = re.compile(
    r"^(?:"
    r"\[(?:system\s+crontask|crontask|cron|runaway\s+guard|request\s+interrupted|"
    r"interleaved|message|background|agent|time\s+sampled|checkpoint|auto[- ]?compact|"
    r"heartbeat|subagent|hook|system|agy-fast)\b|"
    r"\[image(?:\s+#?\d+)?\]\s*$|"
    r"(?:time\s+sampled|background\s+(?:task|job|process|command|shell)|"
    r"local\s+background\s+tasks\s+have\s+finished|"
    r"task\s+id\s+\"|tool\s+execution\s+was|sessionstart\b|检查点|定时任务|系统提醒)\b|"
    r"agent\s+(?:session-[0-9a-f-]+|lead|[a-z0-9_-]{2,24})\s+sent\s+a\s+message:|"
    r"@agent\s+继续\b|"
    r"msg\s*[:#]|"
    r"pr\s*#\d+\s+当前\s*head\b|"
    r"parent\s+(?:full\s+run|tray|build|session|thread)\b|"
    r"(?:用户刚明确|用户已授权|主线程已让|托管源码已经按|更新：\s*#\d+|恢复流程重新请求批准|再明确仓库合入边界)|"
    r"briefly\s+inform\s+the\s+user\s+about\s+the\s+task\s+result\b|"
    r"the\s+(?:working\s+directory|approval\s+(?:policy|mode|setting))\b|"
    r"#\s*agents\.md\b|agents\.md\s+instructions\b|"
    r"the\s+team\s+instructions\s+for\s+this\s+conversation\b|"
    r"this\s+session\s+is\s+being\s+continued\s+from\s+a\s+previous\s+conversation\b|"
    r"you\s+are\s+(?:working\s+in\s+the\s+repo|acting\s+as\s+a\s+subagent|"
    r"an\s+autonomous)\b|"
    r"base\s+directory\s+for\s+this\s+skill:|"
    r"launching\s+skill:|"
    r"continue\s+(?:from\s+where\s+you\s+left\s+off|if\s+you\s+have\s+next\s+steps)\b|"
    r"caveat:\s+the\s+messages\s+below\s+were\s+generated\b"
    r")",
    flags=re.IGNORECASE,
)

_AUTOMATED_PROMPT_MARKER_RE = re.compile(
    r"(?:"
    r"resultDelivery:\s*runtime-managed|"
    r"parentSessionId:\s*\S+|"
    r"Do not send a separate message to the parent session|"
    r"This is a temporary runtime reminder for the current Turn only|"
    r"The following is a <SYSTEM_MESSAGE>|"
    r"NOT part of the user's request|"
    r"\[agy-fast startup snapshot\]|"
    r"Summary of previous conversation:|"
    r"Local background tasks have finished in this conversation|"
    r"Use task_output with each task_id|"
    r"^agent\s+\S+\s+sent a message:\s|"
    r"\bbackground\s+job\s+\S+\s+(?:finished|completed|failed)\b|"
    r"\bsubagent\b.{0,40}\b(?:closing|finishing|further\s+work)\b|"
    r"当前\s*head\s+[0-9a-f]{7,}|"
    r"由\s*Host\s*提交|"
    r"^Implement\s+.{8,140}\bScope:\s"
    r")",
    flags=re.IGNORECASE,
)

# Exclude explicit NSFW / extreme gore snippets from sampled highlights & letter excerpts
# so private or graphic creative-writing prompts never ambush the user or break model safety filters.
_UNSAFE_EXCERPT_RE = re.compile(
    r"(?:R18G|r18g|秀色(?:小说|题材|R18|猎奇|烹饪)|强奸|轮奸|奸杀|虐杀(?:烹饪|分尸)|肢解|烹尸|屠宰嘉年华|性交|做爱|"
    r"\b(?:rape|guro|snuff\s+film|necrophilia|dismember(?:ment)?|cannibal(?:ism)?)\b)",
    flags=re.IGNORECASE,
)


_RAW_SUBAGENT_SESSION_RE = re.compile(
    r"<agent-context\b[^>]*>[\s\S]*?(?:parentSessionId:\s*\S+|resultDelivery:\s*runtime-managed)[\s\S]*?</agent-context>|"
    r"resultDelivery:\s*runtime-managed",
    flags=re.IGNORECASE,
)

_RAW_AUTOMATED_TURN_RE = re.compile(
    r"(?:^\s*\[dot\s+notice\]|^\s*#\s*Work\s+order\b)",
    flags=re.IGNORECASE,
)

_TEST_SANDBOX_CWD_RE = re.compile(
    r"(?:^|/)(?:e2e|__fixtures__|testdata|test-sandbox|test-output|e2e-out|playwright-report)(?:/|$)",
    flags=re.IGNORECASE,
)

_NON_HUMAN_SESSION_KINDS = frozenset({"task", "subagent", "cron", "background", "worker", "automation", "system"})
_DSH_AUTOMATED_PRESETS = frozenset({"cordis", "dot-reflection", "evolution"})


def _is_test_sandbox_cwd(raw_cwd: Any) -> bool:
    """Return True if cwd points inside an automated E2E or test-fixture sandbox directory."""
    if not isinstance(raw_cwd, str) or not raw_cwd.strip():
        return False
    norm = raw_cwd.replace("\\", "/")
    return bool(_TEST_SANDBOX_CWD_RE.search(norm))


def _is_unsafe_excerpt(text: str) -> bool:
    return bool(text and _UNSAFE_EXCERPT_RE.search(text))

_PASTE_SIGNAL_RE = re.compile(
    r"(?:"
    r"Traceback \(most recent call last\)|"
    r"\bdiff --git\b|"
    r"@@ -\d+,\d+ \+\d+,\d+ @@|"
    r"Exception in thread|"
    r"\bnpm ERR!\b|"
    r"^\s*[\[{]\s*\"[A-Za-z0-9_.-]+\"\s*:"
    r")"
)

_TRIVIAL_ACK_RE = re.compile(
    r"^(?:/[a-z0-9_:-]+(?:\s+\S{1,20})?|"
    r"(?:ok|okay|yes|no|y|n|go|done|continue|next|sure|thanks|thx|lgtm|retry|push|commit|"
    r"好的|好|行|嗯|继续|可以|收到|开始|做吧|改吧|推吧|提交|合并|确认|知道了|没事)[.!?。！？~～]*)$",
    flags=re.IGNORECASE,
)

_PUSHBACK_SIGNAL_RE = re.compile(
    r"(?:"
    r"不要|别这么|别写|别用|别搞|别吹|别煽情|别敷衍|不对|不是这样|不是这个|不能|必须|应该|"
    r"要求|太糙|太丑|太垃圾|太长|太慢|太水|太假|不行|没用|重来|重写|推翻|撤回|打回|"
    r"信达雅|实机|真机|上手点|审美|质感|克制|说人话|AI味|套话|边界|严谨|不接受|我要的是|禁止|"
    r"\b(?:don't|do not|never|wrong|actually|instead|must|stop|too verbose|too long|"
    r"ugly|slop|redo|revert|not what i|don't want|no fluff|be honest|real device)\b"
    r")",
    flags=re.IGNORECASE,
)

_GLIMPSE_SIGNAL_RE = re.compile(
    r"(?:"
    r"我想|我觉得|我在想|我在思考|我发现|其实|感觉|有点|突然|好奇|灵感|算了|放弃|纠结|迷茫|"
    r"崩溃|破防|好累|太累|困了|熬夜|睡觉|搞笑|离谱|好玩|有趣|喜欢|讨厌|垃圾|无语|吐槽|"
    r"小说|故事|剧情|游戏|电影|音乐|视频|画|猫|狗|咖啡|翻译|汉化|生活|朋友|家人|为什么总是|怎么会|"
    r"\b(?:honestly|i feel|i think|i wonder|i realized|weird|tired|exhausted|give up|"
    r"hilarious|funny|love|hate|novel|story|game|movie|music|sleep|coffee|why do i)\b"
    r")",
    flags=re.IGNORECASE,
)

_WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _is_automated_user_prompt(scrubbed: str) -> bool:
    """Return True if a scrubbed user-role text is harness/cron/subagent/system boilerplate."""
    if not scrubbed:
        return True
    stripped = scrubbed.strip()
    if not stripped:
        return True
    meaningful = _PLACEHOLDER_RE.sub("", stripped)
    meaningful = re.sub(r"[\s\-_=*`~<>#\[\](){}:;,.!?/\\|]+", "", meaningful)
    if not meaningful:
        return True
    if _AUTOMATED_PROMPT_PREFIX_RE.search(stripped):
        return True
    if _AUTOMATED_PROMPT_MARKER_RE.search(stripped):
        return True
    return False


def _is_paste_like_prompt(scrubbed: str) -> bool:
    """Return True if a scrubbed prompt looks like a pasted log, traceback, diff, or raw dump."""
    if not scrubbed:
        return True
    if len(scrubbed) > 600:
        return True
    if _PASTE_SIGNAL_RE.search(scrubbed):
        return True
    placeholders = _PLACEHOLDER_RE.findall(scrubbed)
    if len(placeholders) >= 3 and len(scrubbed) < 220:
        return True
    if placeholders and (sum(len(p) for p in placeholders) / max(1, len(scrubbed))) > 0.30:
        return True
    if len(re.findall(r"https?://", scrubbed)) >= 4:
        return True
    return False


def _is_trivial_prompt(scrubbed: str) -> bool:
    """Return True if a prompt is a bare ack or slash command with no narrative signal."""
    s = scrubbed.strip()
    if not s:
        return True
    if _TRIVIAL_ACK_RE.match(s):
        return True
    if _PUSHBACK_SIGNAL_RE.search(s) or _GLIMPSE_SIGNAL_RE.search(s):
        return len(s) < 3
    if _CJK_CHAR_RE.search(s):
        return len(s) < 6
    return len(s) < 12


def _clip_snippet(text: str, max_chars: int) -> str:
    snip = re.sub(r"\s+", " ", text).strip()
    if len(snip) <= max_chars:
        return snip
    cut = snip[: max_chars - 3].rstrip()
    if " " in cut and not _CJK_CHAR_RE.search(cut[-4:]):
        sp = cut.rfind(" ")
        if sp >= max(12, (max_chars * 4) // 9):
            cut = cut[:sp].rstrip()
    return f"{cut}..."


def _conversational_human_score(text: str) -> float:
    """Score how expressive and human-typed (vs. mechanical spec/log) a prompt is."""
    s = text.strip()
    ln = len(s)
    score = 0.0
    if 18 <= ln <= 180:
        score += 3.0
    elif 10 <= ln <= 260:
        score += 1.5
    if _CJK_CHAR_RE.search(s):
        score += 0.5
    # Reward natural conversational punctuation
    if any(ch in s for ch in ("？", "?", "！", "!", "……", "—", "，", ",")):
        score += 1.0
    # Penalize spec/prompt-dump formatting
    if re.search(r"(?:^|\s)(?:##|###|1\.|2\.|3\.)\s", s):
        score -= 2.0
    if s.count("`") >= 4 or s.count("/") >= 5 or s.count("_") >= 5:
        score -= 2.0
    if "[PATH]" in s or "[REDACTED]" in s:
        score -= 0.8
    return score


def strip_code_and_system_blocks(text: str) -> str:
    """Strip fenced code blocks, harness XML blocks, and long inline code spans."""
    if not text:
        return ""
    cleaned = _FENCED_CODE_BACKTICK_RE.sub(" ", text)
    cleaned = _FENCED_CODE_TILDE_RE.sub(" ", cleaned)
    cleaned = _SYSTEM_TAG_BLOCKS_RE.sub(" ", cleaned)
    cleaned = _TASK_TAG_RE.sub(" ", cleaned)
    cleaned = _LONG_INLINE_CODE_DOUBLE_RE.sub(" ", cleaned)
    cleaned = _LONG_INLINE_CODE_RE.sub(" ", cleaned)
    return cleaned


def redact_secrets_and_pii(text: str) -> str:
    """Redact API keys, JWTs, Bearer/PEM secrets, URL userinfo, emails, and local paths."""
    if not text:
        return ""
    cleaned = _PEM_PRIVATE_KEY_RE.sub("[REDACTED]", text)
    cleaned = _URL_USERINFO_RE.sub(r"\1[REDACTED]@", cleaned)
    cleaned = _BEARER_RE.sub("[REDACTED]", cleaned)
    cleaned = _SECRET_ASSIGN_QUOTED_RE.sub(r"\1\2[REDACTED]", cleaned)
    cleaned = _SECRET_ASSIGN_UNQUOTED_RE.sub(r"\1\2[REDACTED]", cleaned)
    cleaned = _KNOWN_TOKEN_RE.sub("[REDACTED]", cleaned)
    cleaned = _EMAIL_RE.sub("[EMAIL]", cleaned)
    cleaned = _WIN_QUOTED_PATH_RE.sub(r"\1[PATH]\1", cleaned)
    cleaned = _WIN_PATH_RE.sub("[PATH]", cleaned)
    cleaned = _UNC_PATH_RE.sub("[PATH]", cleaned)
    cleaned = _ENV_PATH_RE.sub("[PATH]", cleaned)
    cleaned = _UNIX_PATH_RE.sub("[PATH]", cleaned)
    cleaned = _APPDATA_PATH_RE.sub("[PATH]", cleaned)
    return cleaned


def scrub_prompt_text(text: Any) -> str:
    """Fully scrub a user prompt: strip code/system blocks, redact secrets/PII/paths, collapse whitespace."""
    if not isinstance(text, str) or not text.strip():
        return ""
    stripped = strip_code_and_system_blocks(text)
    redacted = redact_secrets_and_pii(stripped)
    return re.sub(r"\s+", " ", redacted).strip()


def sanitize_project_basename(raw: Any, *, home: Path | None = None) -> str | None:
    """Return strictly the sanitized leaf basename of a project path, never parent paths."""
    if not isinstance(raw, str):
        return None
    cleaned = raw.strip().rstrip("/\\")
    if not cleaned or cleaned in {".", "/", "\\", "unknown", "none", "null"}:
        return None
    if "://" in cleaned:
        if cleaned.lower().startswith("file://"):
            try:
                parsed = urllib.parse.urlsplit(cleaned)
                cleaned = urllib.parse.unquote(parsed.path).rstrip("/\\")
                # Strip leading slash before Windows drive letter in file:///C:/...
                if re.match(r"^/[A-Za-z]:", cleaned):
                    cleaned = cleaned[1:]
            except ValueError:
                return None
        else:
            return None
    if not cleaned:
        return None
    # Reject Claude/DSH encoded drive-path slugs like C--Users-alice-Code-app
    if re.match(r"^[A-Za-z]--", cleaned) or re.match(r"^--(?:Users|home)-", cleaned, flags=re.IGNORECASE):
        return None
    # Reject opaque hex directory hashes (VS Code / Gemini / Kimi)
    if re.fullmatch(r"[0-9a-fA-F]{16,}", cleaned):
        return None
    # Never expose OS username if cwd is the home directory itself
    if home is not None:
        try:
            if os.path.normcase(os.path.normpath(cleaned)) == os.path.normcase(os.path.normpath(str(home))):
                return "(home)"
        except (OSError, ValueError):
            pass
    norm_slash = cleaned.replace("\\", "/")
    if re.fullmatch(r"(?:[A-Za-z]:)?/(?:Users|home)/[^/]+", norm_slash, flags=re.IGNORECASE):
        return "(home)"
    if re.search(r"(?:^|/)AppData(?:/|$)", norm_slash, flags=re.IGNORECASE):
        return None
    leaf = norm_slash.split("/")[-1].strip()
    if not leaf or leaf in {".", ".."} or re.fullmatch(r"[A-Za-z]:", leaf):
        return None
    leaf = redact_secrets_and_pii(leaf)
    if not leaf or leaf in {"[REDACTED]", "[PATH]", "[EMAIL]"}:
        return None
    if len(leaf) > 80:
        leaf = leaf[:80]
    return leaf


def _extract_user_text(raw: Any) -> str | None:
    """Extract plain text from user message content, skipping tool results and binary blocks."""
    if isinstance(raw, str):
        s = raw.strip()
        return s if s else None
    if isinstance(raw, dict):
        rtype = raw.get("type")
        if rtype in ("tool_result", "image", "image_url", "file", "thinking", "tool_use", "toolCall"):
            return None
        for key in ("text", "content", "value", "user_input"):
            val = raw.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        return None
    if isinstance(raw, list):
        parts: list[str] = []
        for item in raw:
            if isinstance(item, str):
                if item.strip():
                    parts.append(item.strip())
            elif isinstance(item, dict):
                itype = item.get("type")
                if itype in ("tool_result", "image", "image_url", "file", "thinking", "tool_use", "toolCall"):
                    continue
                if itype in (None, "text", "input_text", "output_text"):
                    txt = item.get("text") or item.get("content")
                    if isinstance(txt, str) and txt.strip():
                        parts.append(txt.strip())
        joined = "\n".join(parts).strip()
        return joined if joined else None
    return None


# ---------------------------------------------------------------------------
# Git remote discovery (read-only) & fail-closed public GitHub verification
# ---------------------------------------------------------------------------


def parse_github_slug_from_url(raw_url: Any) -> str | None:
    """Extract and validate a github.com 'owner/repo' slug, stripping credentials."""
    if not isinstance(raw_url, str):
        return None
    cleaned = raw_url.strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return None

    slug: str | None = None
    # SCP-like SSH: [user@]github.com:owner/repo[.git]
    scp_match = re.match(r"^(?:[^@/:]+@)?([^/:]+):(.+)$", cleaned)
    if scp_match and "://" not in cleaned:
        host, path_part = scp_match.group(1), scp_match.group(2)
        if host.lower() != "github.com":
            return None
        slug = path_part
    else:
        try:
            parsed = urllib.parse.urlsplit(cleaned)
        except ValueError:
            return None
        if not parsed.hostname or parsed.hostname.lower() != "github.com":
            return None
        slug = parsed.path

    slug = slug.strip("/")
    if slug.lower().endswith(".git"):
        slug = slug[:-4]
    if not GITHUB_SLUG_RE.fullmatch(slug):
        return None
    owner, repo = slug.split("/", 1)
    if owner in {".", ".."} or repo in {".", ".."}:
        return None
    return slug


def parse_git_config_github_repo(config_path: Path) -> str | None:
    """Read only remote URLs from .git/config; prefer 'origin', fallback to any github.com."""
    try:
        text = config_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None

    current_remote: str | None = None
    origin_slug: str | None = None
    fallback_slug: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            sec = line[1:-1].strip()
            m = re.match(r'^remote\s+"([^"]+)"$', sec, flags=re.IGNORECASE)
            current_remote = m.group(1) if m else None
            continue
        if current_remote is not None and "=" in line:
            key, _, val = line.partition("=")
            if key.strip().lower() == "url":
                slug = parse_github_slug_from_url(val.strip().strip('"').strip("'"))
                if slug:
                    if current_remote == "origin":
                        origin_slug = slug
                        break
                    if fallback_slug is None:
                        fallback_slug = slug

    return origin_slug or fallback_slug


class GitRemoteResolver:
    """Read-only, cached resolver from local cwd to candidate github.com owner/repo."""

    def __init__(self) -> None:
        self._cache: dict[str, str | None] = {}

    def resolve_cwd(self, raw_cwd: Any) -> str | None:
        if not isinstance(raw_cwd, str):
            return None
        cleaned = raw_cwd.strip()
        if not cleaned or cleaned in {".", "/", "\\"}:
            return None
        norm_key = os.path.normcase(os.path.normpath(cleaned))
        if norm_key in self._cache:
            return self._cache[norm_key]

        try:
            start_path = Path(cleaned)
            if not start_path.is_dir():
                self._cache[norm_key] = None
                return None
        except OSError:
            self._cache[norm_key] = None
            return None

        result: str | None = None
        visited: list[str] = []
        candidates = [start_path, *list(start_path.parents)[:20]]
        for curr in candidates:
            ckey = os.path.normcase(os.path.normpath(str(curr)))
            if ckey in self._cache:
                result = self._cache[ckey]
                break
            visited.append(ckey)
            try:
                dot_git = curr / ".git"
                cfg_path = dot_git / "config"
                if cfg_path.is_file():
                    result = parse_git_config_github_repo(cfg_path)
                    break
                if dot_git.is_file():
                    first = dot_git.read_text(encoding="utf-8", errors="replace").splitlines()[0].strip()
                    if first.lower().startswith("gitdir:"):
                        gitdir_raw = first.split(":", 1)[1].strip()
                        gitdir = Path(gitdir_raw)
                        if not gitdir.is_absolute():
                            gitdir = (curr / gitdir).resolve()
                        if (gitdir / "config").is_file():
                            result = parse_git_config_github_repo(gitdir / "config")
                        elif (gitdir / "commondir").is_file():
                            cdir_raw = (gitdir / "commondir").read_text(encoding="utf-8", errors="replace").strip()
                            cdir = (gitdir / cdir_raw).resolve()
                            if (cdir / "config").is_file():
                                result = parse_git_config_github_repo(cdir / "config")
                        break
            except (OSError, IndexError):
                break

        for k in visited:
            self._cache[k] = result
        self._cache[norm_key] = result
        return result


HttpFetchFn = Callable[[str, str, float], tuple[int, str, bytes]]


def _unauthenticated_http_fetch(method: str, url: str, timeout: float) -> tuple[int, str, bytes]:
    """Perform a strictly unauthenticated HTTPS request (no auth tokens/cookies)."""
    req = urllib.request.Request(
        url,
        method=method,
        headers={
            "User-Agent": f"year-of-agents/{COLLECTOR_VERSION}",
            "Accept": "application/vnd.github+json",
        },
    )
    # Build opener without cookie/auth handlers; never inject credentials
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler())
    with opener.open(req, timeout=timeout) as resp:
        status = int(getattr(resp, "status", 200))
        final_url = str(resp.geturl())
        body = resp.read(65536) if method.upper() == "GET" else b""
        return status, final_url, body


def _fetch_with_retry(
    fetch_fn: HttpFetchFn,
    method: str,
    url: str,
    timeout: float,
    *,
    max_retries: int = GITHUB_VERIFY_MAX_RETRIES,
) -> tuple[int, str, bytes] | None:
    """Invoke fetch_fn with bounded retries on timeout/transient network errors ONLY.

    Immediately fails closed (returns None without retrying) on HTTPError (404, 403, etc.)
    or ValueError.
    """
    for attempt in range(max_retries + 1):
        try:
            return fetch_fn(method, url, timeout)
        except (urllib.error.HTTPError, ValueError):
            return None
        except (TimeoutError, urllib.error.URLError, OSError):
            if attempt >= max_retries:
                return None
            time.sleep(GITHUB_VERIFY_RETRY_BACKOFF_SECONDS * (attempt + 1))
    return None


def _verify_single_public_repo(slug: str, fetch_fn: HttpFetchFn) -> bool:
    """Return True iff unauthenticated HEAD https://github.com/<slug> returns 200 without /login redirect."""
    target = f"https://github.com/{slug}"
    resp = _fetch_with_retry(fetch_fn, "HEAD", target, GITHUB_VERIFY_TIMEOUT_SECONDS)
    if resp is None:
        return False
    status, final_url, _ = resp
    if status != 200:
        return False
    low_final = final_url.lower().rstrip("/")
    low_target = target.lower().rstrip("/")
    if "/login" in low_final:
        return False
    return low_final == low_target or low_final.startswith(low_target + "/")


def _enrich_public_repo(slug: str, fetch_fn: HttpFetchFn) -> tuple[str, str | None, int | None] | None:
    """Optionally enrich a verified public repo via unauthenticated GitHub REST API.

    Returns (canonical_slug, language, stars) or None if unreachable/rate-limited.
    If API explicitly reports private=True, returns ('__PRIVATE__', None, None).
    """
    api_url = f"https://api.github.com/repos/{slug}"
    resp = _fetch_with_retry(fetch_fn, "GET", api_url, GITHUB_VERIFY_TIMEOUT_SECONDS)
    if resp is None:
        return None
    status, _final_url, body = resp
    if status != 200 or not body:
        return None
    try:
        data = json.loads(body.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    if data.get("private") is not False:
        return ("__PRIVATE__", None, None)
    canon = data.get("full_name")
    canon_slug = canon if isinstance(canon, str) and GITHUB_SLUG_RE.fullmatch(canon) else slug
    lang = data.get("language") if isinstance(data.get("language"), str) else None
    stars_raw = data.get("stargazers_count")
    stars = int(stars_raw) if isinstance(stars_raw, int) and not isinstance(stars_raw, bool) and stars_raw >= 0 else None
    return (canon_slug, lang, stars)


def verify_public_github_repos(
    candidate_counts: Counter[str],
    *,
    offline: bool,
    http_fetch: HttpFetchFn | None = None,
) -> dict[str, dict[str, Any]]:
    """Verify top candidate owner/repo slugs fail-closed without credentials."""
    if offline or not candidate_counts:
        return {}

    fetch_fn = http_fetch or _unauthenticated_http_fetch
    # Deduplicate case-insensitively while preserving highest-frequency casing
    ranked_slugs: list[str] = []
    seen_lower: set[str] = set()
    for slug, _cnt in candidate_counts.most_common():
        low = slug.lower()
        if low in seen_lower:
            continue
        seen_lower.add(low)
        ranked_slugs.append(slug)
        if len(ranked_slugs) >= MAX_PUBLIC_VERIFY_CANDIDATES:
            break

    verified: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=min(8, max(1, len(ranked_slugs)))) as pool:
        results = list(pool.map(lambda s: (s, _verify_single_public_repo(s, fetch_fn)), ranked_slugs))

    verified_ranked = [s for s, ok in results if ok]
    for slug in verified_ranked:
        verified[slug.lower()] = {
            "repo": slug,
            "url": f"https://github.com/{slug}",
            "language": None,
            "stars": None,
        }

    top_to_enrich = verified_ranked[:MAX_PUBLIC_ENRICH_REPOS]
    if top_to_enrich:
        with ThreadPoolExecutor(max_workers=min(5, len(top_to_enrich))) as pool:
            enrich_results = list(pool.map(lambda s: (s, _enrich_public_repo(s, fetch_fn)), top_to_enrich))
        for slug, info in enrich_results:
            if info is None:
                continue
            canon, lang, stars = info
            if canon == "__PRIVATE__":
                verified.pop(slug.lower(), None)
                continue
            verified[slug.lower()] = {
                "repo": canon,
                "url": f"https://github.com/{canon}",
                "language": lang,
                "stars": stars,
            }

    return verified


def _as_int(val: Any) -> int:
    if isinstance(val, bool):
        return 0
    if isinstance(val, (int, float)):
        return int(val) if val > 0 else 0
    return 0


def _as_float(val: Any) -> float | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    return None


def parse_timestamp(value: Any) -> datetime | None:
    """Parse ISO-8601 strings or epoch timestamps (s/ms/us/ns) into UTC datetime."""
    if value is None or isinstance(value, bool):
        return None
    dt: datetime | None = None
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts <= 0:
            return None
        if ts > 1e17:
            ts /= 1e9
        elif ts > 1e14:
            ts /= 1e6
        elif ts > 1e11:
            ts /= 1e3
        try:
            dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        except (OSError, OverflowError, ValueError):
            return None
    elif isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        # Numeric string
        if re.fullmatch(r"\d+(\.\d+)?", raw):
            return parse_timestamp(float(raw))
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(raw)
        except ValueError:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
                try:
                    dt = datetime.strptime(raw[:19], fmt)
                    break
                except ValueError:
                    continue
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
    if dt is None or dt.year < 2020 or dt.year > 2100:
        return None
    return dt


def mtime_utc(path: Path) -> datetime | None:
    try:
        return parse_timestamp(path.stat().st_mtime)
    except OSError:
        return None


def iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    """Stream JSON objects from a JSONL file without loading it all into memory."""
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                stripped = line.strip()
                if not stripped or not stripped.startswith("{"):
                    continue
                try:
                    obj = json.loads(stripped)
                except json.JSONDecodeError:
                    continue
                if isinstance(obj, dict):
                    yield obj
    except OSError:
        return


def read_json_safe(path: Path) -> Any:
    """Safely read a JSON file with UTF-8 encoding."""
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


@contextmanager
def open_sqlite_copy(db_path: Path, *, prefer_direct_over_bytes: int = 50 * 1024 * 1024, max_copy_bytes: int = 500 * 1024 * 1024) -> Iterator[sqlite3.Connection]:
    """Safely open a potentially locked SQLite DB read-only.

    For DBs <= 50 MB, copies .db + -wal + -shm to a temp dir so live write locks
    never block and WAL frames are included. For larger DBs (up to multi-GB),
    tries direct URI ?mode=ro first to avoid filling temp disk space, falling
    back to temp copy only if locked and <= 500 MB.
    """
    try:
        db_size = db_path.stat().st_size
    except OSError:
        db_size = 0

    if db_size > prefer_direct_over_bytes:
        try:
            conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=2.0)
            try:
                # Verify queryability right away
                conn.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
                yield conn
                return
            finally:
                conn.close()
        except sqlite3.Error:
            if db_size > max_copy_bytes:
                raise

    with tempfile.TemporaryDirectory(prefix="year_of_agents_") as tmpdir:
        tmp_dir = Path(tmpdir)
        dst_db = tmp_dir / db_path.name
        shutil.copy2(db_path, dst_db)
        for suffix in ("-wal", "-shm"):
            sidecar = Path(f"{db_path}{suffix}")
            if sidecar.exists():
                try:
                    shutil.copy2(sidecar, Path(f"{dst_db}{suffix}"))
                except OSError:
                    pass
        conn = sqlite3.connect(str(dst_db))
        try:
            yield conn
        finally:
            conn.close()


def sqlite_tables(conn: sqlite3.Connection) -> set[str]:
    try:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        return {str(r[0]) for r in rows}
    except sqlite3.Error:
        return set()


def sqlite_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    if not re.fullmatch(r"[A-Za-z0-9_]+", table):
        return set()
    try:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
        return {str(r[1]) for r in rows}
    except sqlite3.Error:
        return set()


# ---------------------------------------------------------------------------
# Normalized data model & pricing
# ---------------------------------------------------------------------------


@dataclass
class TokenUsage:
    input: int = 0
    output: int = 0
    cache_read: int = 0
    cache_write: int = 0
    has_usage: bool = False

    @property
    def total(self) -> int:
        return self.input + self.output + self.cache_read + self.cache_write

    def add(
        self,
        *,
        inp: int = 0,
        out: int = 0,
        cache_read: int = 0,
        cache_write: int = 0,
        input_includes_cache: bool = False,
    ) -> None:
        cr = max(0, cache_read)
        cw = max(0, cache_write)
        raw_in = max(0, inp)
        uncached_in = max(0, raw_in - cr) if input_includes_cache else raw_in
        out_val = max(0, out)
        if uncached_in or out_val or cr or cw:
            self.has_usage = True
        self.input += uncached_in
        self.output += out_val
        self.cache_read += cr
        self.cache_write += cw

    def merge(self, other: TokenUsage) -> None:
        if not other.has_usage:
            return
        self.has_usage = True
        self.input += other.input
        self.output += other.output
        self.cache_read += other.cache_read
        self.cache_write += other.cache_write


@dataclass
class SessionRecord:
    harness: str
    session_key: str
    started_at: datetime | None = None
    ended_at: datetime | None = None
    event_timestamps: list[datetime] = field(default_factory=list)
    user_turns: int = 0
    assistant_turns: int = 0
    has_turns: bool = False
    project_hash: str | None = None
    project_name: str | None = None
    candidate_repo: str | None = None
    is_automated_session: bool = False
    user_prompts: list[str] = field(default_factory=list)
    tokens: TokenUsage = field(default_factory=TokenUsage)
    model_tokens: dict[str, TokenUsage] = field(default_factory=dict)
    model_turns: Counter[str] = field(default_factory=Counter)
    tools: Counter[str] = field(default_factory=Counter)
    explicit_duration_minutes: float | None = None
    explicit_cost_usd: float | None = None

    def record_ts(self, dt: datetime | None) -> None:
        if dt is None:
            return
        self.event_timestamps.append(dt)
        if self.started_at is None or dt < self.started_at:
            self.started_at = dt
        if self.ended_at is None or dt > self.ended_at:
            self.ended_at = dt

    def add_usage(
        self,
        model: str | None,
        *,
        inp: int = 0,
        out: int = 0,
        cache_read: int = 0,
        cache_write: int = 0,
        input_includes_cache: bool = False,
    ) -> None:
        before_tot = self.tokens.total
        self.tokens.add(
            inp=inp,
            out=out,
            cache_read=cache_read,
            cache_write=cache_write,
            input_includes_cache=input_includes_cache,
        )
        if model:
            mt = self.model_tokens.setdefault(model, TokenUsage())
            mt.add(
                inp=inp,
                out=out,
                cache_read=cache_read,
                cache_write=cache_write,
                input_includes_cache=input_includes_cache,
            )
            if self.tokens.total == before_tot and (inp or out or cache_read or cache_write):
                mt.has_usage = True

    def add_turn(self, role: str, model: str | None = None) -> None:
        self.has_turns = True
        if role == "user":
            self.user_turns += 1
        elif role == "assistant":
            self.assistant_turns += 1
        if model:
            self.model_turns[model] += 1

    def add_tool(self, raw_name: Any) -> None:
        clean = sanitize_tool_name(raw_name)
        if clean:
            self.tools[clean] += 1

    def mark_automated_session(self) -> None:
        self.is_automated_session = True
        if self.user_prompts:
            self.user_prompts.clear()

    def add_user_prompt(self, raw_text: Any, *, scope: str) -> None:
        if scope == "metadata" or self.is_automated_session:
            return
        extracted = _extract_user_text(raw_text)
        if not extracted:
            return
        # Check raw structural subagent/automated envelopes BEFORE scrub_prompt_text strips XML tags.
        if _RAW_SUBAGENT_SESSION_RE.search(extracted):
            self.mark_automated_session()
            return
        if _RAW_AUTOMATED_TURN_RE.search(extracted):
            return
        scrubbed = scrub_prompt_text(extracted)
        if scrubbed:
            self.user_prompts.append(scrubbed)

    def set_project_cwd(self, raw_cwd: Any, ctx: AdapterContext) -> None:
        if _is_test_sandbox_cwd(raw_cwd):
            self.mark_automated_session()
        if ctx.projects_mode == "all" and self.project_name is None:
            name = sanitize_project_basename(raw_cwd, home=ctx.home)
            if name:
                self.project_name = name

    @property
    def total_turns(self) -> int | None:
        if not self.has_turns:
            return None
        return self.user_turns + self.assistant_turns

    def duration_minutes(self) -> float | None:
        if self.explicit_duration_minutes is not None and 0 <= self.explicit_duration_minutes <= 24 * 60:
            return round(self.explicit_duration_minutes, 2)
        if len(self.event_timestamps) >= 2:
            ordered = sorted(self.event_timestamps)
            active_sec = 0.0
            for prev, curr in zip(ordered, ordered[1:]):
                delta = (curr - prev).total_seconds()
                if 0 <= delta <= SESSION_GAP_SECONDS:
                    active_sec += delta
            if active_sec > 0:
                return round(active_sec / 60.0, 2)
        if self.started_at is not None and self.ended_at is not None:
            delta_min = (self.ended_at - self.started_at).total_seconds() / 60.0
            if 0 <= delta_min <= MAX_SINGLE_SPAN_HOURS * 60:
                return round(delta_min, 2)
        return None


def lookup_pricing(model: str | None) -> tuple[float, float, float, float] | None:
    if not model:
        return None
    low = model.lower()
    for pattern, inp, out, cr, cw in PRICING_PER_MILLION:
        if pattern in low:
            return (inp, out, cr, cw)
    return None


def estimate_usage_usd(model: str | None, usage: TokenUsage) -> float | None:
    if not usage.has_usage:
        return None
    rates = lookup_pricing(model)
    if rates is None:
        return None
    inp_r, out_r, cr_r, cw_r = rates
    usd = (
        usage.input * inp_r
        + usage.output * out_r
        + usage.cache_read * cr_r
        + usage.cache_write * cw_r
    ) / 1_000_000.0
    return usd


def estimate_session_usd(session: SessionRecord) -> float | None:
    if session.explicit_cost_usd is not None and session.explicit_cost_usd > 0:
        return session.explicit_cost_usd
    if not session.tokens.has_usage:
        return None
    if session.model_tokens:
        total = 0.0
        any_priced = False
        for model_name, mt in session.model_tokens.items():
            est = estimate_usage_usd(model_name, mt)
            if est is not None:
                total += est
                any_priced = True
        return total if any_priced else None
    if session.model_turns:
        top_model = session.model_turns.most_common(1)[0][0]
        return estimate_usage_usd(top_model, session.tokens)
    return None


# ---------------------------------------------------------------------------
# Cross-platform directory resolution & adapter registry
# ---------------------------------------------------------------------------


@dataclass
class AdapterContext:
    platform_name: str
    home: Path
    env: Mapping[str, str]
    hasher: ProjectHasher
    local_tz: tzinfo
    scope: str = "metadata"
    projects_mode: str = "public-github"
    git_resolver: GitRemoteResolver = field(default_factory=GitRemoteResolver)
    _ws_name_cache: dict[Path, str | None] = field(default_factory=dict)

    def resolve_workspace_json_name(self, ws_dir: Path) -> str | None:
        if self.projects_mode != "all":
            return None
        if ws_dir in self._ws_name_cache:
            return self._ws_name_cache[ws_dir]
        ws_fp = ws_dir / "workspace.json"
        resolved: str | None = None
        if ws_fp.is_file():
            data = read_json_safe(ws_fp)
            if isinstance(data, dict):
                resolved = sanitize_project_basename(data.get("folder") or data.get("workspace"), home=self.home)
        self._ws_name_cache[ws_dir] = resolved
        return resolved

    def appdata(self) -> Path | None:
        if self.platform_name == "windows":
            val = self.env.get("APPDATA")
            return Path(val) if val else self.home / "AppData" / "Roaming"
        if self.platform_name == "macos":
            return self.home / "Library" / "Application Support"
        val = self.env.get("XDG_CONFIG_HOME")
        return Path(val) if val else self.home / ".config"

    def local_appdata(self) -> Path | None:
        if self.platform_name == "windows":
            val = self.env.get("LOCALAPPDATA")
            return Path(val) if val else self.home / "AppData" / "Local"
        if self.platform_name == "macos":
            return self.home / "Library" / "Application Support"
        val = self.env.get("XDG_DATA_HOME")
        return Path(val) if val else self.home / ".local" / "share"

    def xdg_data(self) -> Path:
        val = self.env.get("XDG_DATA_HOME")
        return Path(val) if val else self.home / ".local" / "share"

    def xdg_config(self) -> Path:
        val = self.env.get("XDG_CONFIG_HOME")
        return Path(val) if val else self.home / ".config"


@dataclass
class AdapterResult:
    sessions: list[SessionRecord] = field(default_factory=list)
    files_scanned: int = 0
    status: str = "not_found"


@dataclass(frozen=True)
class AdapterSpec:
    harness: str
    display_name: str
    capabilities: dict[str, bool]
    collect_fn: Callable[[AdapterContext], AdapterResult]
    default_enabled: bool = True


ADAPTER_REGISTRY: dict[str, AdapterSpec] = {}


def register_adapter(
    harness: str,
    display_name: str,
    *,
    tokens: bool = False,
    cache_tokens: bool = False,
    models: bool = False,
    tools: bool = False,
    projects: bool = False,
    default_enabled: bool = True,
) -> Callable[[Callable[[AdapterContext], AdapterResult]], Callable[[AdapterContext], AdapterResult]]:
    def decorator(fn: Callable[[AdapterContext], AdapterResult]) -> Callable[[AdapterContext], AdapterResult]:
        ADAPTER_REGISTRY[harness] = AdapterSpec(
            harness=harness,
            display_name=display_name,
            capabilities={
                "tokens": tokens,
                "cache_tokens": cache_tokens,
                "models": models,
                "tools": tools,
                "projects": projects,
            },
            collect_fn=fn,
            default_enabled=default_enabled,
        )
        return fn

    return decorator


def _status_from(sessions: list[SessionRecord], files_scanned: int) -> str:
    if sessions:
        return "collected"
    if files_scanned > 0:
        return "empty"
    return "not_found"


# ---------------------------------------------------------------------------
# Individual Harness Adapters
# ---------------------------------------------------------------------------


@register_adapter(
    "claude_code",
    "Claude Code",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_claude_code(ctx: AdapterContext) -> AdapterResult:
    roots: list[Path] = []
    if ctx.env.get("CLAUDE_CONFIG_DIR"):
        roots.append(Path(ctx.env["CLAUDE_CONFIG_DIR"]) / "projects")
    roots.append(ctx.home / ".claude" / "projects")
    roots.append(ctx.home / ".config" / "claude" / "projects")

    existing_roots = [r for r in dict.fromkeys(roots) if r.is_dir()]
    if not existing_roots:
        return AdapterResult(status="not_found")

    sessions_map: dict[str, SessionRecord] = {}
    # Dedup key: (session_id, message.id) -> (model, inp, out, cr, cw)
    seen_messages: dict[tuple[str, str], tuple[str | None, int, int, int, int]] = {}
    files_scanned = 0

    for root in existing_roots:
        try:
            proj_dirs = [p for p in root.iterdir() if p.is_dir()]
        except OSError:
            continue
        for proj_dir in proj_dirs:
            proj_hash = ctx.hasher.hash(proj_dir.name)
            try:
                jsonl_files = list(proj_dir.rglob("*.jsonl"))
            except OSError:
                continue
            for fp in jsonl_files:
                files_scanned += 1
                try:
                    rel_parts = fp.relative_to(proj_dir).parts
                except ValueError:
                    rel_parts = fp.parts
                is_subagent_file = "subagents" in rel_parts
                fallback_sid = fp.parent.parent.name if is_subagent_file else fp.stem
                for obj in iter_jsonl(fp):
                    if obj.get("isApiErrorMessage") is True:
                        continue
                    sid = obj.get("sessionId")
                    if not isinstance(sid, str) or not sid.strip():
                        sid = fallback_sid
                    sess = sessions_map.get(sid)
                    if sess is None:
                        sess = SessionRecord(harness="claude_code", session_key=sid)
                        sessions_map[sid] = sess
                    if sess.project_hash is None:
                        sess.project_hash = ctx.hasher.hash(obj.get("cwd")) or proj_hash
                    if obj.get("cwd"):
                        sess.set_project_cwd(obj.get("cwd"), ctx)
                    if sess.candidate_repo is None and obj.get("cwd"):
                        sess.candidate_repo = ctx.git_resolver.resolve_cwd(obj.get("cwd"))

                    dt = parse_timestamp(obj.get("timestamp"))
                    sess.record_ts(dt)

                    rtype = obj.get("type")
                    if rtype == "user":
                        if not obj.get("isSidechain"):
                            sess.add_turn("user")
                            if (
                                ctx.scope != "metadata"
                                and not is_subagent_file
                                and not obj.get("isMeta")
                                and not obj.get("isCompactSummary")
                            ):
                                msg = obj.get("message")
                                if isinstance(msg, dict):
                                    sess.add_user_prompt(msg.get("content"), scope=ctx.scope)
                                elif isinstance(obj.get("content"), (str, list)):
                                    sess.add_user_prompt(obj.get("content"), scope=ctx.scope)
                    elif rtype == "assistant":
                        msg = obj.get("message")
                        if not isinstance(msg, dict):
                            continue
                        model = sanitize_model_name(msg.get("model"))
                        if not obj.get("isSidechain"):
                            # Count assistant turn once per unique message.id if available
                            mid = msg.get("id")
                            if isinstance(mid, str) and mid:
                                if (sid, mid) not in seen_messages:
                                    sess.add_turn("assistant", model)
                            else:
                                sess.add_turn("assistant", model)

                        content = msg.get("content")
                        if isinstance(content, list):
                            for item in content:
                                if isinstance(item, dict) and item.get("type") == "tool_use":
                                    sess.add_tool(item.get("name"))

                        usage = msg.get("usage")
                        if isinstance(usage, dict):
                            inp = _as_int(usage.get("input_tokens"))
                            out = _as_int(usage.get("output_tokens"))
                            cr = _as_int(usage.get("cache_read_input_tokens"))
                            cw = _as_int(usage.get("cache_creation_input_tokens"))
                            mid = msg.get("id")
                            if isinstance(mid, str) and mid:
                                prev = seen_messages.get((sid, mid))
                                if prev is None:
                                    seen_messages[(sid, mid)] = (model, inp, out, cr, cw)
                                else:
                                    p_model, p_in, p_out, p_cr, p_cw = prev
                                    seen_messages[(sid, mid)] = (
                                        model or p_model,
                                        max(p_in, inp),
                                        max(p_out, out),
                                        max(p_cr, cr),
                                        max(p_cw, cw),
                                    )
                            else:
                                sess.add_usage(model, inp=inp, out=out, cache_read=cr, cache_write=cw)

    for (sid, _mid), (model, inp, out, cr, cw) in seen_messages.items():
        sess = sessions_map[sid]
        sess.add_usage(model, inp=inp, out=out, cache_read=cr, cache_write=cw)

    sessions = list(sessions_map.values())
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "codex",
    "Codex",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_codex(ctx: AdapterContext) -> AdapterResult:
    codex_home = Path(ctx.env["CODEX_HOME"]) if ctx.env.get("CODEX_HOME") else ctx.home / ".codex"
    search_dirs = [codex_home / "sessions", codex_home / "archived_sessions"]
    existing_dirs = [d for d in search_dirs if d.is_dir()]
    if not existing_dirs:
        return AdapterResult(status="not_found")

    files_scanned = 0
    seen_sids: set[str] = set()
    sessions: list[SessionRecord] = []

    for sdir in existing_dirs:
        try:
            rollout_files = sorted(sdir.rglob("rollout-*.jsonl"))
        except OSError:
            continue
        for fp in rollout_files:
            files_scanned += 1
            sess = SessionRecord(harness="codex", session_key=fp.stem)
            current_model: str | None = None
            has_usage_records = False
            seen_resp_ids: set[str] = set()
            record_usages: list[tuple[str | None, int, int, int, int]] = []
            event_deltas: list[tuple[str | None, int, int, int, int]] = []
            prev_total_snapshot: tuple[int, int, int, int] | None = None

            for obj in iter_jsonl(fp):
                dt = parse_timestamp(obj.get("timestamp"))
                sess.record_ts(dt)
                rtype = obj.get("type")
                payload = obj.get("payload")
                if not isinstance(payload, dict):
                    continue

                if rtype == "session_meta":
                    sid = payload.get("id") or payload.get("session_id")
                    if isinstance(sid, str) and sid.strip():
                        sess.session_key = sid.strip()
                    src_meta = payload.get("source")
                    originator = str(payload.get("originator") or "").strip().lower()
                    is_subagent_dict = isinstance(src_meta, dict) and any(
                        k in src_meta for k in ("subagent", "sub_agent", "cron", "automation")
                    )
                    if (
                        is_subagent_dict
                        or (isinstance(src_meta, str) and src_meta.strip().lower() in ("exec", "subagent", "cron", "automation"))
                        or bool(payload.get("parent_thread_id"))
                        or originator in ("codex_exec", "subagent")
                    ):
                        sess.mark_automated_session()
                    if sess.project_hash is None:
                        sess.project_hash = ctx.hasher.hash(payload.get("cwd"))
                    if payload.get("cwd"):
                        sess.set_project_cwd(payload.get("cwd"), ctx)
                    if sess.candidate_repo is None and payload.get("cwd"):
                        sess.candidate_repo = ctx.git_resolver.resolve_cwd(payload.get("cwd"))
                elif rtype == "world_state":
                    st = payload.get("state")
                    if isinstance(st, dict):
                        current_model = sanitize_model_name(st.get("model")) or current_model
                elif rtype == "response_item":
                    ptype = payload.get("type")
                    if ptype == "message":
                        role = payload.get("role")
                        if role in ("user", "assistant"):
                            sess.add_turn(role, current_model if role == "assistant" else None)
                            if role == "user" and ctx.scope != "metadata":
                                sess.add_user_prompt(payload.get("content"), scope=ctx.scope)
                    elif ptype == "function_call":
                        sess.add_tool(payload.get("name"))
                elif rtype == "token_usage_record":
                    has_usage_records = True
                    resp_id = payload.get("response_id")
                    if isinstance(resp_id, str) and resp_id:
                        if resp_id in seen_resp_ids:
                            continue
                        seen_resp_ids.add(resp_id)
                    m = sanitize_model_name(payload.get("model")) or current_model
                    if m:
                        current_model = m
                    u = payload.get("usage")
                    if isinstance(u, dict):
                        record_usages.append(
                            (
                                m,
                                _as_int(u.get("input_tokens")),
                                _as_int(u.get("output_tokens")),
                                _as_int(u.get("cached_input_tokens")),
                                _as_int(u.get("cache_write_input_tokens")),
                            )
                        )
                elif rtype == "event_msg":
                    ptype = payload.get("type")
                    if ptype == "thread_settings_applied":
                        ts = payload.get("thread_settings")
                        if isinstance(ts, dict):
                            current_model = sanitize_model_name(ts.get("model")) or current_model
                    elif ptype == "token_count":
                        info = payload.get("info")
                        if not isinstance(info, dict):
                            continue
                        tot = info.get("total_token_usage")
                        last = info.get("last_token_usage")
                        tot_sig: tuple[int, int, int, int] | None = None
                        if isinstance(tot, dict):
                            tot_sig = (
                                _as_int(tot.get("input_tokens")),
                                _as_int(tot.get("output_tokens")),
                                _as_int(tot.get("cached_input_tokens")),
                                _as_int(tot.get("cache_write_input_tokens")),
                            )
                            if tot_sig == prev_total_snapshot:
                                continue
                        if isinstance(last, dict):
                            event_deltas.append(
                                (
                                    current_model,
                                    _as_int(last.get("input_tokens")),
                                    _as_int(last.get("output_tokens")),
                                    _as_int(last.get("cached_input_tokens")),
                                    _as_int(last.get("cache_write_input_tokens")),
                                )
                            )
                        elif tot_sig is not None:
                            prev = prev_total_snapshot or (0, 0, 0, 0)
                            event_deltas.append(
                                (
                                    current_model,
                                    max(0, tot_sig[0] - prev[0]),
                                    max(0, tot_sig[1] - prev[1]),
                                    max(0, tot_sig[2] - prev[2]),
                                    max(0, tot_sig[3] - prev[3]),
                                )
                            )
                        if tot_sig is not None:
                            prev_total_snapshot = tot_sig

            if sess.session_key in seen_sids:
                continue
            seen_sids.add(sess.session_key)

            if sess.started_at is None:
                sess.record_ts(mtime_utc(fp))

            chosen = record_usages if has_usage_records else event_deltas
            for m, inp, out, cr, cw in chosen:
                sess.add_usage(m, inp=inp, out=out, cache_read=cr, cache_write=cw, input_includes_cache=True)

            if sess.has_turns or sess.tokens.has_usage or sess.started_at is not None:
                sessions.append(sess)

    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "opencode",
    "OpenCode",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_opencode(ctx: AdapterContext) -> AdapterResult:
    db_candidates: list[Path] = []
    if ctx.env.get("OPENCODE_DB"):
        db_candidates.append(Path(ctx.env["OPENCODE_DB"]))
    if ctx.env.get("OPENCODE_DATA_DIR"):
        db_candidates.append(Path(ctx.env["OPENCODE_DATA_DIR"]) / "opencode.db")
    local_app = ctx.local_appdata()
    if local_app:
        db_candidates.append(local_app / "opencode" / "opencode.db")
    db_candidates.append(ctx.xdg_data() / "opencode" / "opencode.db")
    db_candidates.append(ctx.home / ".local" / "share" / "opencode" / "opencode.db")

    db_path = next((p for p in dict.fromkeys(db_candidates) if p.is_file()), None)
    if db_path is not None:
        sessions_map: dict[str, SessionRecord] = {}
        try:
            with open_sqlite_copy(db_path) as conn:
                tables = sqlite_tables(conn)
                if "session" in tables:
                    cols = sqlite_columns(conn, "session")
                    has_pid = "project_id" in cols
                    has_dir = "directory" in cols
                    has_parent = "parent_id" in cols
                    sel_cols = ["id", "time_created", "time_updated"]
                    if has_pid:
                        sel_cols.append("project_id")
                    if has_dir:
                        sel_cols.append("directory")
                    if has_parent:
                        sel_cols.append("parent_id")
                    for row in conn.execute(f"SELECT {', '.join(sel_cols)} FROM session"):
                        rec = dict(zip(sel_cols, row))
                        sid = str(rec["id"])
                        sess = SessionRecord(harness="opencode", session_key=sid)
                        if isinstance(rec.get("parent_id"), str) and rec["parent_id"].strip():
                            sess.mark_automated_session()
                        sess.record_ts(parse_timestamp(rec.get("time_created")))
                        sess.record_ts(parse_timestamp(rec.get("time_updated")))
                        sess.project_hash = ctx.hasher.hash(rec.get("project_id") or rec.get("directory"))
                        if rec.get("directory"):
                            sess.set_project_cwd(rec.get("directory"), ctx)
                            sess.candidate_repo = ctx.git_resolver.resolve_cwd(rec.get("directory"))
                        sessions_map[sid] = sess

                msgs_with_tokens: set[str] = set()
                user_msg_keys: set[str] = set()
                if "message" in tables:
                    msg_cols = sqlite_columns(conn, "message")
                    has_msg_id = "id" in msg_cols
                    sel_msg = "id, session_id, time_created, data" if has_msg_id else "NULL, session_id, time_created, data"
                    for mid_col, sid_raw, t_created, raw_data in conn.execute(
                        f"SELECT {sel_msg} FROM message"
                    ):
                        sid = str(sid_raw)
                        sess = sessions_map.setdefault(sid, SessionRecord(harness="opencode", session_key=sid))
                        sess.record_ts(parse_timestamp(t_created))
                        try:
                            data = json.loads(raw_data) if isinstance(raw_data, str) else {}
                        except json.JSONDecodeError:
                            continue
                        if not isinstance(data, dict):
                            continue
                        role = data.get("role")
                        model = sanitize_model_name(
                            data.get("modelID")
                            or (data.get("model") or {}).get("modelID")
                            if isinstance(data.get("model"), dict)
                            else data.get("modelID")
                        )
                        if role in ("user", "assistant"):
                            sess.add_turn(role, model if role == "assistant" else None)
                        if role == "user" and ctx.scope != "metadata":
                            msg_id = str(data.get("id") or mid_col or "")
                            if msg_id:
                                user_msg_keys.add(f"{sid}:{msg_id}")
                            if data.get("content") or data.get("text"):
                                sess.add_user_prompt(data.get("content") or data.get("text"), scope=ctx.scope)
                        t_obj = data.get("time")
                        if isinstance(t_obj, dict):
                            sess.record_ts(parse_timestamp(t_obj.get("created")))
                            sess.record_ts(parse_timestamp(t_obj.get("completed")))
                        tok = data.get("tokens")
                        if isinstance(tok, dict):
                            # Record presence of tokens on this message to avoid double-counting step-finish
                            cache = tok.get("cache") if isinstance(tok.get("cache"), dict) else {}
                            inp = _as_int(tok.get("input"))
                            out = _as_int(tok.get("output")) + _as_int(tok.get("reasoning"))
                            cr = _as_int(cache.get("read"))
                            cw = _as_int(cache.get("write"))
                            if inp or out or cr or cw:
                                msgs_with_tokens.add(f"{sid}:{data.get('id', '')}")
                                sess.add_usage(model, inp=inp, out=out, cache_read=cr, cache_write=cw)

                if "part" in tables:
                    for mid_raw, sid_raw, raw_data in conn.execute(
                        "SELECT message_id, session_id, data FROM part"
                    ):
                        sid = str(sid_raw)
                        sess = sessions_map.get(sid)
                        if sess is None:
                            continue
                        try:
                            data = json.loads(raw_data) if isinstance(raw_data, str) else {}
                        except json.JSONDecodeError:
                            continue
                        if not isinstance(data, dict):
                            continue
                        ptype = data.get("type")
                        if ptype == "tool":
                            sess.add_tool(data.get("tool"))
                        elif ptype == "text" and ctx.scope != "metadata" and f"{sid}:{mid_raw}" in user_msg_keys:
                            sess.add_user_prompt(data.get("text"), scope=ctx.scope)
                        elif ptype == "step-finish" and f"{sid}:{mid_raw}" not in msgs_with_tokens:
                            tok = data.get("tokens")
                            if isinstance(tok, dict):
                                cache = tok.get("cache") if isinstance(tok.get("cache"), dict) else {}
                                sess.add_usage(
                                    None,
                                    inp=_as_int(tok.get("input")),
                                    out=_as_int(tok.get("output")) + _as_int(tok.get("reasoning")),
                                    cache_read=_as_int(cache.get("read")),
                                    cache_write=_as_int(cache.get("write")),
                                )
        except (OSError, sqlite3.Error) as exc:
            return AdapterResult(files_scanned=1, status=safe_error_label(exc))

        sessions = list(sessions_map.values())
        return AdapterResult(sessions=sessions, files_scanned=1, status=_status_from(sessions, 1))

    # Legacy JSON directory fallback
    storage_candidates = [
        ctx.xdg_data() / "opencode" / "storage",
        ctx.home / ".local" / "share" / "opencode" / "storage",
    ]
    if local_app:
        storage_candidates.insert(0, local_app / "opencode" / "storage")
    storage_dir = next((p for p in storage_candidates if p.is_dir()), None)
    if storage_dir is None:
        return AdapterResult(status="not_found")

    sessions_map = {}
    files_scanned = 0
    sess_dir = storage_dir / "session"
    if sess_dir.is_dir():
        for fp in sess_dir.rglob("*.json"):
            files_scanned += 1
            d = read_json_safe(fp)
            if not isinstance(d, dict):
                continue
            sid = str(d.get("id") or fp.stem)
            sess = SessionRecord(harness="opencode", session_key=sid)
            if isinstance(d.get("parentID") or d.get("parent_id"), str) and str(d.get("parentID") or d.get("parent_id")).strip():
                sess.mark_automated_session()
            t = d.get("time") if isinstance(d.get("time"), dict) else {}
            sess.record_ts(parse_timestamp(t.get("created") or d.get("time_created")))
            sess.record_ts(parse_timestamp(t.get("updated") or d.get("time_updated")))
            sess.project_hash = ctx.hasher.hash(d.get("projectID") or d.get("directory"))
            if d.get("directory"):
                sess.set_project_cwd(d.get("directory"), ctx)
                sess.candidate_repo = ctx.git_resolver.resolve_cwd(d.get("directory"))
            sessions_map[sid] = sess

    msg_dir = storage_dir / "message"
    legacy_user_msg_keys: set[str] = set()
    if msg_dir.is_dir():
        for fp in msg_dir.rglob("msg_*.json"):
            files_scanned += 1
            d = read_json_safe(fp)
            if not isinstance(d, dict):
                continue
            sid = str(d.get("sessionID") or fp.parent.name)
            sess = sessions_map.setdefault(sid, SessionRecord(harness="opencode", session_key=sid))
            t = d.get("time") if isinstance(d.get("time"), dict) else {}
            sess.record_ts(parse_timestamp(t.get("created")))
            sess.record_ts(parse_timestamp(t.get("completed")))
            model = sanitize_model_name(d.get("modelID"))
            role = d.get("role")
            if role in ("user", "assistant"):
                sess.add_turn(role, model if role == "assistant" else None)
            if role == "user" and ctx.scope != "metadata":
                mid = str(d.get("id") or fp.stem)
                legacy_user_msg_keys.add(f"{sid}:{mid}")
                if d.get("content") or d.get("text"):
                    sess.add_user_prompt(d.get("content") or d.get("text"), scope=ctx.scope)
            tok = d.get("tokens")
            if isinstance(tok, dict):
                cache = tok.get("cache") if isinstance(tok.get("cache"), dict) else {}
                sess.add_usage(
                    model,
                    inp=_as_int(tok.get("input")),
                    out=_as_int(tok.get("output")) + _as_int(tok.get("reasoning")),
                    cache_read=_as_int(cache.get("read")),
                    cache_write=_as_int(cache.get("write")),
                )

    part_dir = storage_dir / "part"
    if part_dir.is_dir():
        for fp in part_dir.rglob("prt_*.json"):
            files_scanned += 1
            d = read_json_safe(fp)
            if not isinstance(d, dict):
                continue
            sid = str(d.get("sessionID") or "")
            sess = sessions_map.get(sid)
            if sess and d.get("type") == "tool":
                sess.add_tool(d.get("tool"))
            elif sess and d.get("type") == "text" and ctx.scope != "metadata":
                mid = str(d.get("messageID") or "")
                if f"{sid}:{mid}" in legacy_user_msg_keys:
                    sess.add_user_prompt(d.get("text"), scope=ctx.scope)

    sessions = list(sessions_map.values())
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "gemini_cli",
    "Gemini CLI",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_gemini_cli(ctx: AdapterContext) -> AdapterResult:
    base = Path(ctx.env["GEMINI_CLI_HOME"]) if ctx.env.get("GEMINI_CLI_HOME") else ctx.home / ".gemini"
    tmp_dir = base / "tmp"
    if not tmp_dir.is_dir():
        return AdapterResult(status="not_found")

    sessions_map: dict[str, SessionRecord] = {}
    files_scanned = 0

    for fp in tmp_dir.glob("*/chats/session-*.jsonl"):
        files_scanned += 1
        proj_hash = ctx.hasher.hash(fp.parent.parent.name)
        sess: SessionRecord | None = None
        for obj in iter_jsonl(fp):
            if "sessionId" in obj and ("startTime" in obj or "messages" in obj or "kind" in obj):
                sid = str(obj.get("sessionId") or fp.stem)
                sess = sessions_map.setdefault(sid, SessionRecord(harness="gemini_cli", session_key=sid))
                sess.project_hash = ctx.hasher.hash(obj.get("projectHash")) or proj_hash
                sess.record_ts(parse_timestamp(obj.get("startTime")))
                sess.record_ts(parse_timestamp(obj.get("lastUpdated")))
                continue
            if sess is None:
                sess = sessions_map.setdefault(fp.stem, SessionRecord(harness="gemini_cli", session_key=fp.stem))
                sess.project_hash = proj_hash
            sess.record_ts(parse_timestamp(obj.get("timestamp")))
            mtype = obj.get("type")
            model = sanitize_model_name(obj.get("model"))
            if mtype == "user":
                sess.add_turn("user")
                if ctx.scope != "metadata":
                    sess.add_user_prompt(obj.get("content") or obj.get("text"), scope=ctx.scope)
            elif mtype == "gemini":
                sess.add_turn("assistant", model)
            tok = obj.get("tokens")
            if isinstance(tok, dict):
                out = _as_int(tok.get("output")) + _as_int(tok.get("thoughts")) + _as_int(tok.get("tool"))
                sess.add_usage(
                    model,
                    inp=_as_int(tok.get("input")),
                    out=out,
                    cache_read=_as_int(tok.get("cached")),
                    input_includes_cache=True,
                )
            tcs = obj.get("toolCalls")
            if isinstance(tcs, list):
                for tc in tcs:
                    if isinstance(tc, dict):
                        sess.add_tool(tc.get("name"))

    for fp in tmp_dir.glob("*/chats/session-*.json"):
        files_scanned += 1
        d = read_json_safe(fp)
        if not isinstance(d, dict):
            continue
        sid = str(d.get("sessionId") or fp.stem)
        if sid in sessions_map:
            continue
        proj_hash = ctx.hasher.hash(d.get("projectHash")) or ctx.hasher.hash(fp.parent.parent.name)
        sess = SessionRecord(harness="gemini_cli", session_key=sid, project_hash=proj_hash)
        sess.record_ts(parse_timestamp(d.get("startTime")))
        sess.record_ts(parse_timestamp(d.get("lastUpdated")))
        msgs = d.get("messages")
        if isinstance(msgs, list):
            for m in msgs:
                if not isinstance(m, dict):
                    continue
                sess.record_ts(parse_timestamp(m.get("timestamp")))
                mtype = m.get("type")
                model = sanitize_model_name(m.get("model"))
                if mtype == "user":
                    sess.add_turn("user")
                    if ctx.scope != "metadata":
                        sess.add_user_prompt(m.get("content") or m.get("text"), scope=ctx.scope)
                elif mtype == "gemini":
                    sess.add_turn("assistant", model)
                tok = m.get("tokens")
                if isinstance(tok, dict):
                    out = _as_int(tok.get("output")) + _as_int(tok.get("thoughts")) + _as_int(tok.get("tool"))
                    sess.add_usage(
                        model,
                        inp=_as_int(tok.get("input")),
                        out=out,
                        cache_read=_as_int(tok.get("cached")),
                        input_includes_cache=True,
                    )
                tcs = m.get("toolCalls")
                if isinstance(tcs, list):
                    for tc in tcs:
                        if isinstance(tc, dict):
                            sess.add_tool(tc.get("name"))
        if sess.started_at is None:
            sess.record_ts(mtime_utc(fp))
        sessions_map[sid] = sess

    sessions = list(sessions_map.values())
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "copilot_cli",
    "GitHub Copilot CLI",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_copilot_cli(ctx: AdapterContext) -> AdapterResult:
    state_dir = ctx.home / ".copilot" / "session-state"
    if not state_dir.is_dir():
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    files_scanned = 0

    for sess_dir in state_dir.iterdir():
        if not sess_dir.is_dir():
            continue
        events_fp = sess_dir / "events.jsonl"
        if not events_fp.is_file():
            continue
        files_scanned += 1
        sess = SessionRecord(harness="copilot_cli", session_key=sess_dir.name)
        seen_usage_ids: set[str] = set()
        has_usage_record = False
        fallback_output_records: list[tuple[str | None, int]] = []
        exec_tools: list[str] = []
        req_tools: list[str] = []
        selected_model: str | None = None

        for obj in iter_jsonl(events_fp):
            sess.record_ts(parse_timestamp(obj.get("timestamp")))
            etype = obj.get("type")
            data = obj.get("data")
            if not isinstance(data, dict):
                continue

            if etype == "session.start":
                if isinstance(data.get("sessionId"), str):
                    sess.session_key = data["sessionId"]
                sess.record_ts(parse_timestamp(data.get("startTime")))
                selected_model = sanitize_model_name(data.get("selectedModel")) or selected_model
                c = data.get("context")
                if isinstance(c, dict):
                    if sess.project_hash is None:
                        sess.project_hash = ctx.hasher.hash(c.get("cwd") or c.get("repository"))
                    if c.get("cwd") or c.get("repository"):
                        sess.set_project_cwd(c.get("cwd") or c.get("repository"), ctx)
                    if sess.candidate_repo is None and c.get("cwd"):
                        sess.candidate_repo = ctx.git_resolver.resolve_cwd(c.get("cwd"))
            elif etype == "user.message":
                sess.add_turn("user")
                if ctx.scope != "metadata":
                    sess.add_user_prompt(data.get("content"), scope=ctx.scope)
            elif etype == "assistant.message":
                m = sanitize_model_name(data.get("model")) or selected_model
                sess.add_turn("assistant", m)
                out_tok = _as_int(data.get("outputTokens"))
                if out_tok > 0:
                    fallback_output_records.append((m, out_tok))
                trs = data.get("toolRequests")
                if isinstance(trs, list):
                    for tr in trs:
                        if isinstance(tr, dict) and isinstance(tr.get("name"), str):
                            req_tools.append(tr["name"])
            elif etype == "tool.execution_start":
                tname = data.get("toolName")
                if isinstance(tname, str):
                    exec_tools.append(tname)
            elif etype == "session.usage_record":
                u = data.get("usage")
                if not isinstance(u, dict):
                    continue
                acct = u.get("accounting")
                uid = acct.get("usageId") if isinstance(acct, dict) else None
                if isinstance(uid, str) and uid:
                    if uid in seen_usage_ids:
                        continue
                    seen_usage_ids.add(uid)
                has_usage_record = True
                m = sanitize_model_name(u.get("model")) or selected_model
                sess.add_usage(
                    m,
                    inp=_as_int(u.get("inputTokens")),
                    out=_as_int(u.get("outputTokens")),
                    cache_read=_as_int(u.get("cacheReadTokens")),
                    cache_write=_as_int(u.get("cacheWriteTokens")),
                    input_includes_cache=True,
                )

        if not has_usage_record:
            for m, out_tok in fallback_output_records:
                sess.add_usage(m, out=out_tok)

        for tname in (exec_tools if exec_tools else req_tools):
            sess.add_tool(tname)

        # Fallback project hash / cwd from workspace.yaml if needed
        ws_yaml = sess_dir / "workspace.yaml"
        if (sess.project_hash is None or sess.candidate_repo is None) and ws_yaml.is_file():
            try:
                for line in ws_yaml.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if line.startswith("cwd:"):
                        _, _, val = line.partition(":")
                        val = val.strip().strip("'\"")
                        if sess.project_hash is None:
                            sess.project_hash = ctx.hasher.hash(val)
                        sess.set_project_cwd(val, ctx)
                        if sess.candidate_repo is None:
                            sess.candidate_repo = ctx.git_resolver.resolve_cwd(val)
                    elif line.startswith("repository:"):
                        _, _, val = line.partition(":")
                        val = val.strip().strip("'\"")
                        if sess.project_hash is None:
                            sess.project_hash = ctx.hasher.hash(val)
                        sess.set_project_cwd(val, ctx)
            except OSError:
                pass

        if sess.started_at is None:
            sess.record_ts(mtime_utc(events_fp))
        if sess.has_turns or sess.tokens.has_usage or sess.started_at is not None:
            sessions.append(sess)

    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


def _parse_vscode_request_item(
    sess: SessionRecord,
    req: dict[str, Any],
    seen_reqs: set[str],
    *,
    scope: str = "metadata",
) -> None:
    req_id = req.get("requestId") or req.get("modelMessageId")
    if isinstance(req_id, str) and req_id:
        if req_id in seen_reqs:
            return
        seen_reqs.add(req_id)
    sess.record_ts(parse_timestamp(req.get("timestamp")))
    sess.record_ts(parse_timestamp(req.get("responseTimestamp")))
    model = sanitize_model_name(req.get("modelId"))
    res = req.get("result")
    meta = res.get("metadata") if isinstance(res, dict) else None
    if isinstance(meta, dict):
        model = sanitize_model_name(meta.get("resolvedModel")) or model
        p_tok = _as_int(meta.get("promptTokens"))
        o_tok = _as_int(meta.get("outputTokens"))
        if p_tok or o_tok:
            sess.add_usage(model, inp=p_tok, out=o_tok)
        rounds = meta.get("toolCallRounds")
        if isinstance(rounds, list):
            for rnd in rounds:
                if isinstance(rnd, dict):
                    tcs = rnd.get("toolCalls")
                    if isinstance(tcs, list):
                        for tc in tcs:
                            if isinstance(tc, dict):
                                sess.add_tool(tc.get("name"))
    sess.add_turn("user")
    if scope != "metadata":
        sess.add_user_prompt(req.get("message"), scope=scope)
    if model or isinstance(res, dict):
        sess.add_turn("assistant", model)


@register_adapter(
    "vscode_copilot",
    "VS Code Copilot",
    tokens=True,
    cache_tokens=False,
    models=True,
    tools=True,
    projects=True,
)
def collect_vscode_copilot(ctx: AdapterContext) -> AdapterResult:
    app = ctx.appdata()
    if app is None:
        return AdapterResult(status="not_found")

    roots = [
        app / "Code" / "User" / "workspaceStorage",
        app / "Code - Insiders" / "User" / "workspaceStorage",
        app / "VSCodium" / "User" / "workspaceStorage",
    ]
    existing = [r for r in roots if r.is_dir()]
    if not existing:
        return AdapterResult(status="not_found")

    sessions_map: dict[str, SessionRecord] = {}
    seen_reqs: set[str] = set()
    files_scanned = 0

    for root in existing:
        for fp in root.glob("*/chatSessions/*.jsonl"):
            files_scanned += 1
            proj_hash = ctx.hasher.hash(fp.parent.parent.name)
            ws_name = ctx.resolve_workspace_json_name(fp.parent.parent)
            sess: SessionRecord | None = None
            try:
                fh_ctx = fp.open("r", encoding="utf-8", errors="replace")
            except OSError:
                continue
            with fh_ctx as fh:
                for line in fh:
                    s = line.strip()
                    if not s.startswith("{"):
                        continue
                    if not ("creationDate" in s or "request" in s or "metadata" in s or '"kind":0' in s or '"kind": 0' in s):
                        continue
                    try:
                        obj = json.loads(s)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(obj, dict):
                        continue
                    kind = obj.get("kind")
                    v = obj.get("v")
                    if kind == 0 and isinstance(v, dict):
                        sid = str(v.get("sessionId") or fp.stem)
                        sess = sessions_map.setdefault(
                            sid, SessionRecord(harness="vscode_copilot", session_key=sid, project_hash=proj_hash, project_name=ws_name)
                        )
                        if sess.project_name is None and ws_name:
                            sess.project_name = ws_name
                        sess.record_ts(parse_timestamp(v.get("creationDate")))
                        reqs = v.get("requests")
                        if isinstance(reqs, list):
                            for req in reqs:
                                if isinstance(req, dict):
                                    _parse_vscode_request_item(sess, req, seen_reqs, scope=ctx.scope)
                    elif isinstance(v, dict):
                        if sess is None:
                            sess = sessions_map.setdefault(
                                fp.stem, SessionRecord(harness="vscode_copilot", session_key=fp.stem, project_hash=proj_hash, project_name=ws_name)
                            )
                        if "requestId" in v or "timestamp" in v or "modelId" in v:
                            _parse_vscode_request_item(sess, v, seen_reqs, scope=ctx.scope)
                        elif "metadata" in v and isinstance(v.get("metadata"), dict):
                            meta = v["metadata"]
                            m = sanitize_model_name(meta.get("resolvedModel"))
                            p_tok = _as_int(meta.get("promptTokens"))
                            o_tok = _as_int(meta.get("outputTokens"))
                            rid = meta.get("modelMessageId") or meta.get("responseId")
                            if (p_tok or o_tok) and (not isinstance(rid, str) or rid not in seen_reqs):
                                if isinstance(rid, str):
                                    seen_reqs.add(rid)
                                sess.add_usage(m, inp=p_tok, out=o_tok)
                    elif isinstance(v, list) and obj.get("k") == ["requests"]:
                        if sess is None:
                            sess = sessions_map.setdefault(
                                fp.stem, SessionRecord(harness="vscode_copilot", session_key=fp.stem, project_hash=proj_hash, project_name=ws_name)
                            )
                        for item in v:
                            if isinstance(item, dict):
                                _parse_vscode_request_item(sess, item, seen_reqs, scope=ctx.scope)
            if sess is not None and sess.started_at is None:
                sess.record_ts(mtime_utc(fp))

        for fp in root.glob("*/chatSessions/*.json"):
            files_scanned += 1
            d = read_json_safe(fp)
            if not isinstance(d, dict):
                continue
            sid = str(d.get("sessionId") or fp.stem)
            if sid in sessions_map:
                continue
            proj_hash = ctx.hasher.hash(fp.parent.parent.name)
            ws_name = ctx.resolve_workspace_json_name(fp.parent.parent)
            sess = SessionRecord(harness="vscode_copilot", session_key=sid, project_hash=proj_hash, project_name=ws_name)
            sess.record_ts(parse_timestamp(d.get("creationDate")))
            reqs = d.get("requests")
            if isinstance(reqs, list):
                for req in reqs:
                    if isinstance(req, dict):
                        _parse_vscode_request_item(sess, req, seen_reqs, scope=ctx.scope)
            if sess.started_at is None:
                sess.record_ts(mtime_utc(fp))
            sessions_map[sid] = sess

    sessions = list(sessions_map.values())
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "cursor",
    "Cursor",
    tokens=True,
    cache_tokens=False,
    models=True,
    tools=True,
    projects=True,
)
def collect_cursor(ctx: AdapterContext) -> AdapterResult:
    app = ctx.appdata()
    dot_cursor = ctx.home / ".cursor"
    vscdb_paths: list[Path] = []
    if app:
        g_db = app / "Cursor" / "User" / "globalStorage" / "state.vscdb"
        if g_db.is_file():
            vscdb_paths.append(g_db)
        ws_dir = app / "Cursor" / "User" / "workspaceStorage"
        if ws_dir.is_dir():
            vscdb_paths.extend(ws_dir.glob("*/state.vscdb"))

    chat_dbs = list((dot_cursor / "chats").glob("*/*/store.db")) if (dot_cursor / "chats").is_dir() else []
    tracking_db = dot_cursor / "ai-tracking" / "ai-code-tracking.db"
    transcripts = list((dot_cursor / "projects").glob("*/agent-transcripts/*/*.jsonl")) if (dot_cursor / "projects").is_dir() else []

    if not (vscdb_paths or chat_dbs or tracking_db.is_file() or transcripts):
        return AdapterResult(status="not_found")

    sessions_map: dict[str, SessionRecord] = {}
    files_scanned = 0

    for dbp in vscdb_paths:
        files_scanned += 1
        is_ws = dbp.parent.parent.name == "workspaceStorage"
        proj_hash = ctx.hasher.hash(dbp.parent.name) if is_ws else None
        ws_name = ctx.resolve_workspace_json_name(dbp.parent) if is_ws else None
        try:
            with open_sqlite_copy(dbp) as conn:
                tables = sqlite_tables(conn)
                if "cursorDiskKV" in tables:
                    for key, raw in conn.execute(
                        "SELECT key, value FROM cursorDiskKV WHERE key LIKE 'composerData:%'"
                    ):
                        cid = str(key).split(":", 1)[1]
                        try:
                            val = json.loads(raw) if isinstance(raw, str) else {}
                        except json.JSONDecodeError:
                            val = {}
                        if not isinstance(val, dict):
                            continue
                        sess = sessions_map.setdefault(
                            cid, SessionRecord(harness="cursor", session_key=cid, project_hash=proj_hash, project_name=ws_name)
                        )
                        if sess.project_name is None and ws_name:
                            sess.project_name = ws_name
                        sess.record_ts(parse_timestamp(val.get("createdAt")))
                        sess.record_ts(parse_timestamp(val.get("lastUpdatedAt")))
                        mc = val.get("modelConfig")
                        if isinstance(mc, dict):
                            m = sanitize_model_name(mc.get("modelName"))
                            if m:
                                sess.model_turns[m] += 0

                    for key, raw in conn.execute(
                        "SELECT key, value FROM cursorDiskKV WHERE key LIKE 'bubbleId:%'"
                    ):
                        parts = str(key).split(":", 2)
                        if len(parts) < 2:
                            continue
                        cid = parts[1]
                        try:
                            val = json.loads(raw) if isinstance(raw, str) else {}
                        except json.JSONDecodeError:
                            continue
                        if not isinstance(val, dict):
                            continue
                        sess = sessions_map.setdefault(
                            cid, SessionRecord(harness="cursor", session_key=cid, project_hash=proj_hash, project_name=ws_name)
                        )
                        if sess.project_name is None and ws_name:
                            sess.project_name = ws_name
                        sess.record_ts(parse_timestamp(val.get("createdAt")))
                        btype = val.get("type")
                        mi = val.get("modelInfo")
                        model = sanitize_model_name(mi.get("modelName")) if isinstance(mi, dict) else None
                        if btype == 1:
                            sess.add_turn("user")
                            if ctx.scope != "metadata":
                                sess.add_user_prompt(val.get("text") or val.get("rawText"), scope=ctx.scope)
                        elif btype == 2:
                            sess.add_turn("assistant", model)
                        tc = val.get("tokenCount")
                        if isinstance(tc, dict):
                            sess.add_usage(
                                model,
                                inp=_as_int(tc.get("inputTokens")),
                                out=_as_int(tc.get("outputTokens")),
                            )
                        tfd = val.get("toolFormerData")
                        if isinstance(tfd, dict):
                            sess.add_tool(tfd.get("name"))
        except (OSError, sqlite3.Error):
            continue

    for cdb in chat_dbs:
        files_scanned += 1
        proj_hash = ctx.hasher.hash(cdb.parent.parent.name)
        try:
            with open_sqlite_copy(cdb) as conn:
                if "meta" not in sqlite_tables(conn):
                    continue
                row = conn.execute("SELECT value FROM meta WHERE key='0' LIMIT 1").fetchone()
                if not row or not row[0]:
                    continue
                raw_val = row[0]
                if isinstance(raw_val, bytes):
                    raw_val = raw_val.decode("utf-8", errors="ignore")
                decoded = bytes.fromhex(raw_val).decode("utf-8", errors="ignore") if re.fullmatch(r"[0-9a-fA-F]+", str(raw_val)) else str(raw_val)
                meta = json.loads(decoded)
                if not isinstance(meta, dict):
                    continue
                aid = str(meta.get("agentId") or cdb.parent.name)
                sess = sessions_map.setdefault(
                    aid, SessionRecord(harness="cursor", session_key=aid, project_hash=proj_hash)
                )
                sess.record_ts(parse_timestamp(meta.get("createdAt")))
                if sess.started_at is None:
                    sess.record_ts(mtime_utc(cdb))
        except (OSError, sqlite3.Error, ValueError):
            continue

    if tracking_db.is_file():
        files_scanned += 1
        try:
            with open_sqlite_copy(tracking_db) as conn:
                tables = sqlite_tables(conn)
                if "conversation_summaries" in tables:
                    for cid, model_raw, upd in conn.execute(
                        "SELECT conversationId, model, updatedAt FROM conversation_summaries"
                    ):
                        if not cid:
                            continue
                        sid = str(cid)
                        sess = sessions_map.setdefault(sid, SessionRecord(harness="cursor", session_key=sid))
                        sess.record_ts(parse_timestamp(upd))
                        m = sanitize_model_name(model_raw)
                        if m and m not in sess.model_turns:
                            sess.model_turns[m] += 1
                if "ai_code_hashes" in tables:
                    for cid, ts_min, ts_max, model_raw in conn.execute(
                        "SELECT conversationId, MIN(timestamp), MAX(timestamp), MAX(model) "
                        "FROM ai_code_hashes WHERE conversationId IS NOT NULL GROUP BY conversationId"
                    ):
                        sid = str(cid)
                        sess = sessions_map.setdefault(sid, SessionRecord(harness="cursor", session_key=sid))
                        sess.record_ts(parse_timestamp(ts_min))
                        sess.record_ts(parse_timestamp(ts_max))
                        m = sanitize_model_name(model_raw)
                        if m and m not in sess.model_turns:
                            sess.model_turns[m] += 1
        except (OSError, sqlite3.Error):
            pass

    for fp in transcripts:
        files_scanned += 1
        try:
            rel_parts = fp.relative_to(dot_cursor / "projects").parts
        except ValueError:
            rel_parts = fp.parts
        is_subagent_fp = "subagents" in rel_parts
        sid = fp.stem if fp.stem != "transcript" else fp.parent.name
        proj_hash = ctx.hasher.hash(fp.parent.parent.parent.name)
        sess = sessions_map.setdefault(
            sid, SessionRecord(harness="cursor", session_key=sid, project_hash=proj_hash)
        )
        if is_subagent_fp:
            sess.mark_automated_session()
        need_turns = not sess.has_turns
        if need_turns or ctx.scope != "metadata":
            for obj in iter_jsonl(fp):
                role = obj.get("role")
                if role in ("user", "assistant"):
                    if need_turns:
                        sess.add_turn(role)
                    if role == "user" and ctx.scope != "metadata" and not is_subagent_fp:
                        msg_obj = obj.get("message") if isinstance(obj.get("message"), dict) else {}
                        sess.add_user_prompt(obj.get("content") or obj.get("text") or msg_obj.get("content"), scope=ctx.scope)
        if sess.started_at is None:
            sess.record_ts(mtime_utc(fp))

    sessions = list(sessions_map.values())
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "kimi",
    "Kimi",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_kimi(ctx: AdapterContext) -> AdapterResult:
    sessions_root = ctx.home / ".kimi" / "sessions"
    if not sessions_root.is_dir():
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    files_scanned = 0

    for wire_fp in sessions_root.glob("*/*/wire.jsonl"):
        files_scanned += 1
        sess_dir = wire_fp.parent
        proj_hash = ctx.hasher.hash(sess_dir.parent.name)
        sess = SessionRecord(harness="kimi", session_key=sess_dir.name, project_hash=proj_hash)

        state_model: str | None = None
        state_fp = sess_dir / "state.json"
        if state_fp.is_file():
            st = read_json_safe(state_fp)
            if isinstance(st, dict):
                state_model = sanitize_model_name(st.get("model") or st.get("model_name"))

        # Deduplicate StatusUpdate by message_id (keep max/latest)
        msg_usage: dict[str, tuple[int, int, int, int]] = {}
        anon_usage: list[tuple[int, int, int, int]] = []

        for obj in iter_jsonl(wire_fp):
            sess.record_ts(parse_timestamp(obj.get("timestamp")))
            msg = obj.get("message")
            if not isinstance(msg, dict):
                continue
            mtype = msg.get("type")
            payload = msg.get("payload")
            if mtype == "TurnBegin":
                sess.add_turn("user")
                if ctx.scope != "metadata" and isinstance(payload, dict):
                    sess.add_user_prompt(payload.get("user_input"), scope=ctx.scope)
            elif mtype == "StepBegin":
                sess.add_turn("assistant", state_model)
            elif mtype == "ToolCall" and isinstance(payload, dict):
                fn = payload.get("function")
                if isinstance(fn, dict):
                    sess.add_tool(fn.get("name"))
            elif mtype == "StatusUpdate" and isinstance(payload, dict):
                tu = payload.get("token_usage")
                if isinstance(tu, dict):
                    vals = (
                        _as_int(tu.get("input_other")),
                        _as_int(tu.get("output")),
                        _as_int(tu.get("input_cache_read")),
                        _as_int(tu.get("input_cache_creation")),
                    )
                    mid = payload.get("message_id")
                    if isinstance(mid, str) and mid:
                        prev = msg_usage.get(mid)
                        if prev is None:
                            msg_usage[mid] = vals
                        else:
                            msg_usage[mid] = (
                                max(prev[0], vals[0]),
                                max(prev[1], vals[1]),
                                max(prev[2], vals[2]),
                                max(prev[3], vals[3]),
                            )
                    else:
                        anon_usage.append(vals)

        for inp, out, cr, cw in list(msg_usage.values()) + anon_usage:
            sess.add_usage(state_model, inp=inp, out=out, cache_read=cr, cache_write=cw)

        if sess.started_at is None:
            sess.record_ts(mtime_utc(wire_fp))
        if sess.has_turns or sess.tokens.has_usage or sess.started_at is not None:
            sessions.append(sess)

    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "grok",
    "Grok",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_grok(ctx: AdapterContext) -> AdapterResult:
    base = Path(ctx.env["GROK_HOME"]) if ctx.env.get("GROK_HOME") else ctx.home / ".grok"
    sess_root = base / "sessions"
    if not sess_root.is_dir():
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    files_scanned = 0

    for agent_dir in sess_root.iterdir():
        if not agent_dir.is_dir():
            continue
        for sess_dir in agent_dir.iterdir():
            if not sess_dir.is_dir():
                continue
            sum_fp = sess_dir / "summary.json"
            usage_fp = sess_dir / "usage.json"
            sig_fp = sess_dir / "signals.json"
            events_fp = sess_dir / "events.jsonl"
            if not (sum_fp.is_file() or usage_fp.is_file() or sig_fp.is_file() or events_fp.is_file()):
                continue

            sess = SessionRecord(harness="grok", session_key=sess_dir.name)
            primary_model: str | None = None

            if sum_fp.is_file():
                files_scanned += 1
                sd = read_json_safe(sum_fp)
                if isinstance(sd, dict):
                    info = sd.get("info") if isinstance(sd.get("info"), dict) else {}
                    if isinstance(info.get("id"), str):
                        sess.session_key = info["id"]
                    sess.project_hash = ctx.hasher.hash(info.get("cwd"))
                    if info.get("cwd"):
                        sess.set_project_cwd(info.get("cwd"), ctx)
                        sess.candidate_repo = ctx.git_resolver.resolve_cwd(info.get("cwd"))
                    sess.record_ts(parse_timestamp(sd.get("created_at")))
                    sess.record_ts(parse_timestamp(sd.get("updated_at")))
                    sess.record_ts(parse_timestamp(sd.get("last_active_at")))
                    primary_model = sanitize_model_name(sd.get("current_model_id"))

            if sig_fp.is_file():
                files_scanned += 1
                sg = read_json_safe(sig_fp)
                if isinstance(sg, dict):
                    primary_model = sanitize_model_name(sg.get("primaryModelId")) or primary_model
                    u_cnt = _as_int(sg.get("userMessageCount"))
                    a_cnt = _as_int(sg.get("assistantMessageCount"))
                    t_cnt = _as_int(sg.get("turnCount"))
                    if u_cnt or a_cnt:
                        sess.has_turns = True
                        sess.user_turns = u_cnt
                        sess.assistant_turns = a_cnt
                    elif t_cnt:
                        sess.has_turns = True
                        sess.user_turns = t_cnt
                        sess.assistant_turns = t_cnt
                    tools_used = sg.get("toolsUsed")
                    if isinstance(tools_used, dict):
                        for tname, cnt in tools_used.items():
                            clean = sanitize_tool_name(tname)
                            if clean:
                                sess.tools[clean] += max(1, _as_int(cnt))
                    elif isinstance(tools_used, list):
                        for tname in tools_used:
                            sess.add_tool(tname)

            if usage_fp.is_file():
                files_scanned += 1
                ud = read_json_safe(usage_fp)
                su = ud.get("session") if isinstance(ud, dict) and isinstance(ud.get("session"), dict) else None
                if su:
                    primary_model = sanitize_model_name(su.get("primaryModelId")) or primary_model
                    mu = su.get("modelUsage")
                    if isinstance(mu, dict) and mu:
                        for m_raw, m_stats in mu.items():
                            if not isinstance(m_stats, dict):
                                continue
                            m = sanitize_model_name(m_raw) or primary_model
                            sess.add_usage(
                                m,
                                inp=_as_int(m_stats.get("inputTokens")),
                                out=_as_int(m_stats.get("outputTokens")),
                                cache_read=_as_int(m_stats.get("cachedReadTokens")),
                                cache_write=_as_int(m_stats.get("cacheCreationTokens")),
                                input_includes_cache=True,
                            )
                    else:
                        sess.add_usage(
                            primary_model,
                            inp=_as_int(su.get("inputTokens")),
                            out=_as_int(su.get("outputTokens")),
                            cache_read=_as_int(su.get("cachedReadTokens")),
                            cache_write=_as_int(su.get("cacheCreationTokens")),
                            input_includes_cache=True,
                        )
                    if not sess.has_turns and _as_int(su.get("turnCount")) > 0:
                        tc = _as_int(su.get("turnCount"))
                        sess.has_turns = True
                        sess.user_turns = tc
                        sess.assistant_turns = tc

            need_events_meta = sess.started_at is None or (not sess.has_turns and not sess.tokens.has_usage)
            if events_fp.is_file() and (need_events_meta or ctx.scope != "metadata"):
                if need_events_meta:
                    files_scanned += 1
                for obj in iter_jsonl(events_fp):
                    if need_events_meta:
                        sess.record_ts(parse_timestamp(obj.get("ts") or obj.get("timestamp")))
                        if obj.get("type") == "turn_started":
                            m = sanitize_model_name(obj.get("model_id")) or primary_model
                            if m:
                                sess.model_turns[m] += 1
                    if ctx.scope != "metadata":
                        if obj.get("type") in ("user_message", "user") or obj.get("role") == "user":
                            sess.add_user_prompt(obj.get("content") or obj.get("text") or obj.get("message"), scope=ctx.scope)

            if primary_model and not sess.model_turns and sess.has_turns:
                sess.model_turns[primary_model] = sess.assistant_turns or sess.user_turns

            if sess.started_at is None:
                for cand in (sum_fp, usage_fp, sig_fp, events_fp):
                    if cand.is_file():
                        sess.record_ts(mtime_utc(cand))
                        break
            if sess.started_at is not None or sess.tokens.has_usage or sess.has_turns:
                sessions.append(sess)

    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


def _parse_minimax_v2_messages(
    fp: Path,
    sess: SessionRecord,
    *,
    scope: str = "metadata",
) -> None:
    """Parse MiniMax v2 messages.jsonl (pi-agent message envelope) into SessionRecord."""
    seen_msg_ids: set[str] = set()
    seen_tool_ids: set[str] = set()
    for obj in iter_jsonl(fp):
        mid = obj.get("message_id")
        msg = obj.get("message") if isinstance(obj.get("message"), dict) else obj
        ts = parse_timestamp(msg.get("timestamp") or obj.get("timestamp") or obj.get("ts"))
        sess.record_ts(ts)

        role = msg.get("role")
        if role == "user":
            if isinstance(mid, str) and mid:
                if mid in seen_msg_ids:
                    continue
                seen_msg_ids.add(mid)
            sess.add_turn("user")
            if scope != "metadata":
                sess.add_user_prompt(msg.get("content") or msg.get("text"), scope=scope)
        elif role == "assistant":
            dedup_key = mid if isinstance(mid, str) and mid else msg.get("responseId")
            if isinstance(dedup_key, str) and dedup_key:
                if dedup_key in seen_msg_ids:
                    continue
                seen_msg_ids.add(dedup_key)

            model = sanitize_model_name(msg.get("model") or obj.get("model"))
            sess.add_turn("assistant", model)

            content = msg.get("content")
            if isinstance(content, list):
                for blk in content:
                    if isinstance(blk, dict) and blk.get("type") in ("toolCall", "tool_use"):
                        tid = blk.get("id")
                        if isinstance(tid, str) and tid:
                            seen_tool_ids.add(tid)
                        sess.add_tool(blk.get("name"))

            u = msg.get("usage")
            if isinstance(u, dict):
                inp = _as_int(u.get("input") if "input" in u else u.get("input_tokens"))
                out = _as_int(u.get("output") if "output" in u else u.get("output_tokens"))
                cr = _as_int(u.get("cacheRead") if "cacheRead" in u else u.get("cache_read_tokens"))
                cw = _as_int(u.get("cacheWrite") if "cacheWrite" in u else u.get("cache_write_tokens"))
                if inp or out or cr or cw:
                    sess.add_usage(
                        model,
                        inp=inp,
                        out=out,
                        cache_read=cr,
                        cache_write=cw,
                        input_includes_cache=False,
                    )
        elif role == "toolResult":
            tcid = msg.get("toolCallId")
            if isinstance(tcid, str) and tcid and tcid in seen_tool_ids:
                continue
            if isinstance(tcid, str) and tcid:
                seen_tool_ids.add(tcid)
            sess.add_tool(msg.get("toolName"))


@register_adapter(
    "minimax",
    "MiniMax",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_minimax(ctx: AdapterContext) -> AdapterResult:
    mm_root = ctx.home / ".minimax"
    sess_root = mm_root / "sessions"
    v2_sess_root = mm_root / "v2" / "sessions"
    v2_db_path = mm_root / "v2" / "sqlite" / "runtime-state.sqlite"
    legacy_db_path = mm_root / "sqlite.db"

    if not sess_root.is_dir() and not v2_sess_root.is_dir() and not legacy_db_path.is_file():
        return AdapterResult(status="not_found")

    sessions_by_key: dict[str, SessionRecord] = {}
    files_scanned = 0

    # Optional metadata lookup from v2 runtime-state.sqlite (workspace_dir, subagent/cron provenance & legacy migrations)
    v2_workspaces: dict[str, str] = {}
    v2_automated_sids: set[str] = set()
    migrated_legacy_to_local: dict[str, str] = {}
    if v2_db_path.is_file():
        try:
            with open_sqlite_copy(v2_db_path) as conn:
                tables = sqlite_tables(conn)
                if "local_runtime_sessions" in tables:
                    cols = sqlite_columns(conn, "local_runtime_sessions")
                    if "session_id" in cols:
                        sel_cols = ["session_id"]
                        for opt_col in (
                            "workspace_dir",
                            "project_workspace_dir",
                            "parent_session_id",
                            "origin_cron_id",
                            "session_kind",
                            "purpose_kind",
                        ):
                            if opt_col in cols:
                                sel_cols.append(opt_col)
                        for row in conn.execute(f"SELECT {', '.join(sel_cols)} FROM local_runtime_sessions"):
                            rec = dict(zip(sel_cols, row))
                            sid_raw = rec.get("session_id")
                            if not isinstance(sid_raw, str) or not sid_raw:
                                continue
                            proj_ws = rec.get("project_workspace_dir")
                            ws_dir = rec.get("workspace_dir")
                            chosen = proj_ws if isinstance(proj_ws, str) and proj_ws.strip() else ws_dir
                            if isinstance(chosen, str) and chosen.strip():
                                v2_workspaces[sid_raw] = chosen.strip()
                            parent_sid = rec.get("parent_session_id")
                            cron_id = rec.get("origin_cron_id")
                            s_kind = str(rec.get("session_kind") or "").strip().lower()
                            p_kind = str(rec.get("purpose_kind") or "").strip().lower()
                            if (
                                (isinstance(parent_sid, str) and parent_sid.strip())
                                or (isinstance(cron_id, str) and cron_id.strip())
                                or s_kind in _NON_HUMAN_SESSION_KINDS
                                or p_kind in _NON_HUMAN_SESSION_KINDS
                            ):
                                v2_automated_sids.add(sid_raw)
                if "local_runtime_legacy_migrations" in tables:
                    cols = sqlite_columns(conn, "local_runtime_legacy_migrations")
                    if {"legacy_session_id", "local_session_id"}.issubset(cols):
                        for leg_id, loc_id in conn.execute(
                            "SELECT legacy_session_id, local_session_id FROM local_runtime_legacy_migrations"
                        ):
                            if isinstance(leg_id, str) and isinstance(loc_id, str):
                                migrated_legacy_to_local[leg_id] = loc_id
        except (OSError, sqlite3.Error):
            pass

    def _apply_workspace(sess: SessionRecord, sid: str) -> None:
        if sid in v2_automated_sids:
            sess.mark_automated_session()
        ws = v2_workspaces.get(sid)
        if ws:
            if sess.project_hash is None:
                sess.project_hash = ctx.hasher.hash(ws)
            sess.set_project_cwd(ws, ctx)
            if sess.candidate_repo is None:
                sess.candidate_repo = ctx.git_resolver.resolve_cwd(ws)

    # 1. MiniMax v2 dated session layout (~/.minimax/v2/sessions/YYYY/MM/DD/<ts>-session_<b64>/messages.jsonl)
    if v2_sess_root.is_dir():
        try:
            msg_files = list(v2_sess_root.rglob("messages.jsonl"))
        except OSError:
            msg_files = []
        for fp in msg_files:
            try:
                rel_parts = fp.relative_to(v2_sess_root).parts
            except ValueError:
                continue
            if any(
                part in ("snapshots", "reports", "workspace") or part.startswith(".history-mutation-")
                for part in rel_parts
            ):
                continue
            files_scanned += 1
            manifest = read_json_safe(fp.parent / "manifest.json")
            sid = (
                manifest.get("sessionId").strip()
                if isinstance(manifest, dict) and isinstance(manifest.get("sessionId"), str) and manifest["sessionId"].strip()
                else fp.parent.name
            )
            if sid in sessions_by_key:
                continue
            sess = SessionRecord(harness="minimax", session_key=sid)
            _parse_minimax_v2_messages(fp, sess, scope=ctx.scope)
            if isinstance(manifest, dict):
                if sess.started_at is None:
                    sess.record_ts(parse_timestamp(manifest.get("createdAtMs")))
                    sess.record_ts(parse_timestamp(manifest.get("updatedAtMs")))
            if sess.started_at is None:
                sess.record_ts(mtime_utc(fp))
            _apply_workspace(sess, sid)
            if sess.has_turns or sess.tokens.has_usage or sess.started_at is not None:
                sessions_by_key[sid] = sess

    # 2. Direct ~/.minimax/sessions/mvs_* layout (if messages.jsonl/manifest.json/events.jsonl live directly inside mvs_*)
    if sess_root.is_dir():
        try:
            direct_dirs = [d for d in sess_root.iterdir() if d.is_dir()]
        except OSError:
            direct_dirs = []
        for d in direct_dirs:
            if not d.name.startswith("mvs_"):
                continue
            msg_fp = d / "messages.jsonl"
            if msg_fp.is_file():
                files_scanned += 1
                manifest = read_json_safe(d / "manifest.json")
                sid = (
                    manifest.get("sessionId").strip()
                    if isinstance(manifest, dict) and isinstance(manifest.get("sessionId"), str) and manifest["sessionId"].strip()
                    else d.name
                )
                if sid not in sessions_by_key:
                    sess = SessionRecord(harness="minimax", session_key=sid)
                    _parse_minimax_v2_messages(msg_fp, sess, scope=ctx.scope)
                    if isinstance(manifest, dict) and sess.started_at is None:
                        sess.record_ts(parse_timestamp(manifest.get("createdAtMs")))
                        sess.record_ts(parse_timestamp(manifest.get("updatedAtMs")))
                    if sess.started_at is None:
                        sess.record_ts(mtime_utc(msg_fp))
                    _apply_workspace(sess, sid)
                    if sess.has_turns or sess.tokens.has_usage or sess.started_at is not None:
                        sessions_by_key[sid] = sess

        # 3. Legacy ~/.minimax/sessions/**/events.jsonl (skip workspace/ artifacts inside mvs_*/workspace)
        try:
            event_files = list(sess_root.rglob("events.jsonl"))
        except OSError:
            event_files = []
        for fp in event_files:
            try:
                rel_parts = fp.relative_to(sess_root).parts
            except ValueError:
                continue
            if "workspace" in rel_parts:
                continue
            files_scanned += 1
            sess = SessionRecord(harness="minimax", session_key=fp.parent.name)
            for obj in iter_jsonl(fp):
                sess.record_ts(parse_timestamp(obj.get("timestamp") or obj.get("ts")))
                etype = obj.get("type")
                if etype == "thread.started" and isinstance(obj.get("thread_id"), str):
                    sess.session_key = obj["thread_id"]
                elif etype == "turn.started":
                    sess.add_turn("user")
                    if ctx.scope != "metadata":
                        sess.add_user_prompt(obj.get("prompt") or obj.get("input") or obj.get("message"), scope=ctx.scope)
                elif etype == "turn.completed":
                    sess.add_turn("assistant")
                    u = obj.get("usage")
                    if isinstance(u, dict):
                        sess.add_usage(
                            None,
                            inp=_as_int(u.get("input_tokens")),
                            out=_as_int(u.get("output_tokens")),
                            cache_read=_as_int(u.get("cached_input_tokens")),
                            cache_write=_as_int(u.get("cache_write_input_tokens")),
                            input_includes_cache=True,
                        )
            if sess.session_key in sessions_by_key:
                continue
            if sess.started_at is None:
                sess.record_ts(mtime_utc(fp))
            _apply_workspace(sess, sess.session_key)
            if sess.has_turns or sess.tokens.has_usage or sess.started_at is not None:
                sessions_by_key[sess.session_key] = sess

    # 4. Legacy ~/.minimax/sqlite.db (pre-v2 sessions not already collected from v2/sessions)
    if legacy_db_path.is_file():
        files_scanned += 1
        try:
            with open_sqlite_copy(legacy_db_path) as conn:
                tables = sqlite_tables(conn)
                legacy_sessions: dict[str, SessionRecord] = {}
                if "sessions" in tables:
                    cols = sqlite_columns(conn, "sessions")
                    has_ws = "workspace_dir" in cols
                    has_model = "effective_model" in cols
                    sel_cols = ["session_id", "created_at", "updated_at"]
                    if has_ws:
                        sel_cols.append("workspace_dir")
                    if has_model:
                        sel_cols.append("effective_model")
                    for row in conn.execute(f"SELECT {', '.join(sel_cols)} FROM sessions"):
                        rec = dict(zip(sel_cols, row))
                        sid = str(rec["session_id"])
                        mapped = migrated_legacy_to_local.get(sid)
                        if sid in sessions_by_key or (mapped and mapped in sessions_by_key):
                            continue
                        sess = SessionRecord(harness="minimax", session_key=sid)
                        if sid in v2_automated_sids or (mapped and mapped in v2_automated_sids):
                            sess.mark_automated_session()
                        sess.record_ts(parse_timestamp(rec.get("created_at")))
                        sess.record_ts(parse_timestamp(rec.get("updated_at")))
                        ws = rec.get("workspace_dir")
                        if isinstance(ws, str) and ws.strip():
                            sess.project_hash = ctx.hasher.hash(ws)
                            sess.set_project_cwd(ws, ctx)
                            sess.candidate_repo = ctx.git_resolver.resolve_cwd(ws)
                        else:
                            _apply_workspace(sess, sid)
                        legacy_sessions[sid] = sess

                if "session_messages" in tables:
                    cols = sqlite_columns(conn, "session_messages")
                    if {"session_id", "role", "timestamp"}.issubset(cols):
                        text_col = "content" if "content" in cols else ("text" if "text" in cols else None)
                        sel_msgs = (
                            f"SELECT session_id, role, timestamp, {text_col} FROM session_messages"
                            if (ctx.scope != "metadata" and text_col)
                            else "SELECT session_id, role, timestamp, NULL FROM session_messages"
                        )
                        for sid_raw, role, ts_raw, raw_msg in conn.execute(sel_msgs):
                            if not isinstance(sid_raw, str):
                                continue
                            mapped = migrated_legacy_to_local.get(sid_raw)
                            if sid_raw in sessions_by_key or (mapped and mapped in sessions_by_key):
                                continue
                            sess = legacy_sessions.setdefault(
                                sid_raw, SessionRecord(harness="minimax", session_key=sid_raw)
                            )
                            sess.record_ts(parse_timestamp(ts_raw))
                            if role in ("user", "assistant"):
                                sess.add_turn(role)
                            if role == "user" and ctx.scope != "metadata" and raw_msg:
                                sess.add_user_prompt(raw_msg, scope=ctx.scope)

                if "token_usage" in tables:
                    cols = sqlite_columns(conn, "token_usage")
                    req = {"session_id", "model", "ts", "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"}
                    if req.issubset(cols):
                        for sid_raw, model_raw, ts_raw, inp, out, cr, cw in conn.execute(
                            "SELECT session_id, model, ts, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens FROM token_usage"
                        ):
                            if not isinstance(sid_raw, str):
                                continue
                            mapped = migrated_legacy_to_local.get(sid_raw)
                            if sid_raw in sessions_by_key or (mapped and mapped in sessions_by_key):
                                continue
                            sess = legacy_sessions.setdefault(
                                sid_raw, SessionRecord(harness="minimax", session_key=sid_raw)
                            )
                            sess.record_ts(parse_timestamp(ts_raw))
                            model = sanitize_model_name(model_raw)
                            sess.add_usage(
                                model,
                                inp=_as_int(inp),
                                out=_as_int(out),
                                cache_read=_as_int(cr),
                                cache_write=_as_int(cw),
                                input_includes_cache=False,
                            )

                for sid, sess in legacy_sessions.items():
                    if sess.has_turns or sess.tokens.has_usage or sess.started_at is not None:
                        sessions_by_key[sid] = sess
        except (OSError, sqlite3.Error):
            pass

    sessions = list(sessions_by_key.values())
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "devin",
    "Devin",
    tokens=False,
    cache_tokens=False,
    models=True,
    tools=True,
    projects=True,
)
def collect_devin(ctx: AdapterContext) -> AdapterResult:
    candidates: list[Path] = []
    app = ctx.appdata()
    if app:
        candidates.append(app / "devin" / "cli" / "sessions.db")
    candidates.append(ctx.xdg_config() / "devin" / "cli" / "sessions.db")
    candidates.append(ctx.xdg_data() / "devin" / "cli" / "sessions.db")

    db_path = next((p for p in dict.fromkeys(candidates) if p.is_file()), None)
    if db_path is None:
        return AdapterResult(status="not_found")

    sessions_map: dict[str, SessionRecord] = {}
    large_db = db_path.stat().st_size > DEVIN_LARGE_DB_BYTES
    try:
        with open_sqlite_copy(db_path) as conn:
            tables = sqlite_tables(conn)
            if "sessions" in tables:
                cols = sqlite_columns(conn, "sessions")
                wd_col = "working_directory" if "working_directory" in cols else None
                model_col = "model" if "model" in cols else None
                sel = "id, created_at, last_activity_at"
                if wd_col:
                    sel += f", {wd_col}"
                if model_col:
                    sel += f", {model_col}"
                for row in conn.execute(f"SELECT {sel} FROM sessions"):
                    sid = str(row[0])
                    sess = SessionRecord(harness="devin", session_key=sid)
                    sess.record_ts(parse_timestamp(row[1]))
                    sess.record_ts(parse_timestamp(row[2]))
                    idx = 3
                    if wd_col:
                        sess.project_hash = ctx.hasher.hash(row[idx])
                        if row[idx]:
                            sess.set_project_cwd(row[idx], ctx)
                            sess.candidate_repo = ctx.git_resolver.resolve_cwd(row[idx])
                        idx += 1
                    if model_col:
                        m = sanitize_model_name(row[idx])
                        if m:
                            sess.model_turns[m] += 0
                    sessions_map[sid] = sess

            if "message_nodes" in tables:
                if large_db:
                    # Raw message_nodes rows include tool calls/results, so COUNT(*) inflates turns ~10x.
                    # The FTS docsize table only indexes real user-input/assistant text rows (row_id
                    # matches message_nodes.row_id), giving an index-only count without reading blobs.
                    # Sessions missing from the index keep honest null turns instead of inflated ones.
                    if "message_search_docsize" in tables:
                        for sid_raw, cnt in conn.execute(
                            "SELECT mn.session_id, COUNT(*) FROM message_search_docsize d "
                            "JOIN message_nodes mn ON mn.row_id = d.id GROUP BY mn.session_id"
                        ):
                            sess = sessions_map.get(str(sid_raw))
                            if sess is not None and cnt > 0:
                                sess.has_turns = True
                                sess.assistant_turns = (cnt + 1) // 2
                                sess.user_turns = cnt - sess.assistant_turns
                else:
                    for sid_raw, raw_cm, created_at in conn.execute(
                        "SELECT session_id, chat_message, created_at FROM message_nodes"
                    ):
                        sid = str(sid_raw)
                        sess = sessions_map.get(sid)
                        if sess is None:
                            continue
                        sess.record_ts(parse_timestamp(created_at))
                        try:
                            cm = json.loads(raw_cm) if isinstance(raw_cm, str) else {}
                        except json.JSONDecodeError:
                            continue
                        if isinstance(cm, dict):
                            role = cm.get("role")
                            if role in ("user", "assistant"):
                                m = next(iter(sess.model_turns), None) if role == "assistant" else None
                                sess.add_turn(role, m)
                                if role == "user" and ctx.scope != "metadata":
                                    sess.add_user_prompt(cm.get("content"), scope=ctx.scope)

            if "tool_call_state" in tables and not large_db:
                for sid_raw, raw_tc in conn.execute("SELECT session_id, tool_call_json FROM tool_call_state"):
                    sess = sessions_map.get(str(sid_raw))
                    if sess is None:
                        continue
                    try:
                        tc = json.loads(raw_tc) if isinstance(raw_tc, str) else {}
                    except json.JSONDecodeError:
                        continue
                    if isinstance(tc, dict):
                        meta = tc.get("_meta")
                        tname = meta.get("cognition.ai/inferenceToolName") if isinstance(meta, dict) else None
                        sess.add_tool(tname or tc.get("kind"))
    except (OSError, sqlite3.Error) as exc:
        return AdapterResult(files_scanned=1, status=safe_error_label(exc))

    sessions = list(sessions_map.values())
    return AdapterResult(sessions=sessions, files_scanned=1, status=_status_from(sessions, 1))


@register_adapter(
    "workbuddy",
    "WorkBuddy",
    tokens=False,
    cache_tokens=False,
    models=True,
    tools=False,
    projects=True,
)
def collect_workbuddy(ctx: AdapterContext) -> AdapterResult:
    db_path = ctx.home / ".workbuddy" / "workbuddy.db"
    if not db_path.is_file():
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    try:
        with open_sqlite_copy(db_path) as conn:
            if "sessions" not in sqlite_tables(conn):
                return AdapterResult(files_scanned=1, status="empty")
            for sid_raw, cwd, model_raw, created, last_act in conn.execute(
                "SELECT id, cwd, model, created_at, last_activity_at FROM sessions"
            ):
                sess = SessionRecord(
                    harness="workbuddy",
                    session_key=str(sid_raw),
                    project_hash=ctx.hasher.hash(cwd),
                    candidate_repo=ctx.git_resolver.resolve_cwd(cwd),
                )
                sess.set_project_cwd(cwd, ctx)
                sess.record_ts(parse_timestamp(created))
                sess.record_ts(parse_timestamp(last_act))
                m = sanitize_model_name(model_raw)
                if m:
                    sess.model_turns[m] += 1
                sessions.append(sess)
    except (OSError, sqlite3.Error) as exc:
        return AdapterResult(files_scanned=1, status=safe_error_label(exc))

    return AdapterResult(sessions=sessions, files_scanned=1, status=_status_from(sessions, 1))


@register_adapter(
    "zcode",
    "ZCode",
    tokens=False,
    cache_tokens=False,
    models=True,
    tools=False,
    projects=True,
)
def collect_zcode(ctx: AdapterContext) -> AdapterResult:
    db_path = ctx.home / ".zcode" / "v2" / "tasks-index.sqlite"
    if not db_path.is_file():
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    try:
        with open_sqlite_copy(db_path) as conn:
            if "tasks" not in sqlite_tables(conn):
                return AdapterResult(files_scanned=1, status="empty")
            cols = sqlite_columns(conn, "tasks")
            deleted_filter = "WHERE COALESCE(deleted, 0) = 0" if "deleted" in cols else ""
            for tid, ws_key, model_raw, c_at, u_at, cli_c, cli_u in conn.execute(
                f"SELECT task_id, workspace_key, model, created_at, updated_at, cli_created_at, cli_updated_at FROM tasks {deleted_filter}"
            ):
                sess = SessionRecord(
                    harness="zcode",
                    session_key=str(tid),
                    project_hash=ctx.hasher.hash(ws_key),
                )
                sess.set_project_cwd(ws_key, ctx)
                for ts in (c_at, u_at, cli_c, cli_u):
                    sess.record_ts(parse_timestamp(ts))
                m = sanitize_model_name(model_raw)
                if m:
                    sess.model_turns[m] += 1
                sessions.append(sess)
    except (OSError, sqlite3.Error) as exc:
        return AdapterResult(files_scanned=1, status=safe_error_label(exc))

    return AdapterResult(sessions=sessions, files_scanned=1, status=_status_from(sessions, 1))


@register_adapter(
    "trae_cn",
    "Trae CN",
    tokens=True,
    cache_tokens=False,
    models=True,
    tools=True,
    projects=True,
)
def collect_trae_cn(ctx: AdapterContext) -> AdapterResult:
    app = ctx.appdata()
    if app is None:
        return AdapterResult(status="not_found")
    trae_user = app / "Trae CN" / "User"
    if not trae_user.is_dir():
        return AdapterResult(status="not_found")

    sessions_map: dict[str, SessionRecord] = {}
    seen_reqs: set[str] = set()
    files_scanned = 0

    ws_dir = trae_user / "workspaceStorage"
    if ws_dir.is_dir():
        for fp in ws_dir.glob("*/chatSessions/*.json"):
            files_scanned += 1
            d = read_json_safe(fp)
            if not isinstance(d, dict):
                continue
            sid = str(d.get("sessionId") or fp.stem)
            ws_name = ctx.resolve_workspace_json_name(fp.parent.parent)
            sess = sessions_map.setdefault(
                sid,
                SessionRecord(harness="trae_cn", session_key=sid, project_hash=ctx.hasher.hash(fp.parent.parent.name), project_name=ws_name),
            )
            if sess.project_name is None and ws_name:
                sess.project_name = ws_name
            sess.record_ts(parse_timestamp(d.get("creationDate")))
            reqs = d.get("requests")
            if isinstance(reqs, list):
                for req in reqs:
                    if isinstance(req, dict):
                        _parse_vscode_request_item(sess, req, seen_reqs, scope=ctx.scope)
            if sess.started_at is None:
                sess.record_ts(mtime_utc(fp))

    g_db = trae_user / "globalStorage" / "state.vscdb"
    if g_db.is_file():
        files_scanned += 1
        try:
            with open_sqlite_copy(g_db) as conn:
                if "ItemTable" in sqlite_tables(conn):
                    row = conn.execute(
                        "SELECT value FROM ItemTable WHERE key='chat.ChatSessionStore.index' LIMIT 1"
                    ).fetchone()
                    if row and row[0]:
                        idx = json.loads(row[0])
                        entries = idx.get("entries") if isinstance(idx, dict) else None
                        if isinstance(entries, dict):
                            for sid, entry in entries.items():
                                if not isinstance(entry, dict):
                                    continue
                                sess = sessions_map.setdefault(
                                    str(sid), SessionRecord(harness="trae_cn", session_key=str(sid))
                                )
                                sess.record_ts(parse_timestamp(entry.get("lastMessageDate") or entry.get("creationDate")))
        except (OSError, sqlite3.Error, json.JSONDecodeError):
            pass

    sessions = list(sessions_map.values())
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


def _parse_jsonl_objects(lines: Any) -> list[dict[str, Any]]:
    objs: list[dict[str, Any]] = []
    for line in lines:
        s = line.strip()
        if s.startswith("{"):
            try:
                obj = json.loads(s)
                if isinstance(obj, dict):
                    objs.append(obj)
            except json.JSONDecodeError:
                continue
    return objs


def _decompress_zstd_lines(fp: Path) -> Iterator[dict[str, Any]] | None:
    """Decompress a .zstd JSONL file using Python 3.14+ stdlib, zstandard, or zstd CLI."""
    try:
        import compression.zstd as zstd_mod  # type: ignore[import-not-found]

        with zstd_mod.open(fp, mode="rt", encoding="utf-8", errors="replace") as fh:
            return iter(_parse_jsonl_objects(fh))
    except ImportError:
        pass
    except OSError:
        return None

    try:
        import zstandard  # type: ignore[import-not-found]

        dctx = zstandard.ZstdDecompressor()
        with fp.open("rb") as fh:
            with dctx.stream_reader(fh) as reader:
                text_stream = io.TextIOWrapper(reader, encoding="utf-8", errors="replace")
                return iter(_parse_jsonl_objects(text_stream))
    except ImportError:
        pass
    except Exception:
        return None

    zstd_bin = shutil.which("zstd")
    if not zstd_bin:
        return None
    try:
        proc = subprocess.run(
            [zstd_bin, "-dc", "--", str(fp)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
        if proc.returncode != 0:
            return None
        return iter(_parse_jsonl_objects(proc.stdout.splitlines()))
    except (OSError, subprocess.SubprocessError):
        return None


@register_adapter(
    "dsh",
    "DeepSeek Harness (DSH)",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_dsh(ctx: AdapterContext) -> AdapterResult:
    sess_root = ctx.home / ".dsh" / "sessions"
    if not sess_root.is_dir():
        return AdapterResult(status="not_found")

    zstd_files = list(sess_root.rglob("*.zstd"))
    if not zstd_files:
        return AdapterResult(status="empty")

    can_decompress = False
    try:
        import compression.zstd  # type: ignore[import-not-found]  # noqa: F401

        can_decompress = True
    except ImportError:
        try:
            import zstandard  # type: ignore[import-not-found]  # noqa: F401

            can_decompress = True
        except ImportError:
            can_decompress = shutil.which("zstd") is not None

    sessions: list[SessionRecord] = []
    files_scanned = 0

    for fp in zstd_files:
        files_scanned += 1
        fallback_proj_hash = ctx.hasher.hash(fp.parent.parent.name)
        sess = SessionRecord(harness="dsh", session_key=fp.parent.name)
        if can_decompress:
            objs = _decompress_zstd_lines(fp)
            if objs is not None:
                current_model: str | None = None
                seen_user_ids: set[str] = set()
                seen_asst_turn_ids: set[str] = set()
                # Dedup assistant usage by message.id (keeping max) or apply directly if no id
                asst_usage_by_id: dict[str, tuple[str | None, int, int, int, int]] = {}
                seen_tool_call_ids: set[str] = set()
                usage_steps: set[tuple[Any, Any]] = set()
                chunk_usage_by_step: dict[tuple[Any, Any], tuple[str | None, int, int, int, int]] = {}

                for obj in objs:
                    sess.record_ts(
                        parse_timestamp(
                            obj.get("time")
                            or obj.get("createdAt")
                            or obj.get("timestamp")
                            or obj.get("ts")
                            or obj.get("created_at")
                        )
                    )
                    etype = obj.get("type")
                    data = obj.get("data") if isinstance(obj.get("data"), dict) else {}

                    if etype == "session":
                        sid = obj.get("id")
                        if isinstance(sid, str) and sid.strip():
                            sess.session_key = sid.strip()
                        s_origin = str(obj.get("origin") or "").strip().lower()
                        s_preset = str(obj.get("agentPreset") or "").strip().lower()
                        has_parent_sess = bool(
                            obj.get("parentSession") or obj.get("parentSessionId") or obj.get("parentId")
                        )
                        if (
                            has_parent_sess
                            or _as_int(obj.get("delegationDepth")) > 0
                            or obj.get("isSeeded") is True
                            or s_preset in _DSH_AUTOMATED_PRESETS
                            or (s_origin in _NON_HUMAN_SESSION_KINDS and not (s_origin == "subagent" and s_preset == "dot"))
                        ):
                            sess.mark_automated_session()
                        cwd = obj.get("cwd") or data.get("cwd")
                        if isinstance(cwd, str) and cwd.strip():
                            h = ctx.hasher.hash(cwd)
                            if h:
                                sess.project_hash = h
                            sess.set_project_cwd(cwd, ctx)
                            if sess.candidate_repo is None:
                                sess.candidate_repo = ctx.git_resolver.resolve_cwd(cwd)
                        continue

                    if etype in ("model/selection", "request/context"):
                        m = sanitize_model_name(data.get("model"))
                        if m:
                            current_model = m
                        continue

                    if etype == "request/header":
                        hdr = data.get("header") if isinstance(data.get("header"), dict) else {}
                        cfg = hdr.get("config") if isinstance(hdr.get("config"), dict) else {}
                        m = sanitize_model_name(cfg.get("model"))
                        if m:
                            current_model = m
                        continue

                    if etype == "user/message":
                        uid = data.get("id")
                        if isinstance(uid, str) and uid:
                            if uid in seen_user_ids:
                                continue
                            seen_user_ids.add(uid)
                        sess.add_turn("user")
                        if ctx.scope != "metadata" and not sess.is_automated_session:
                            has_src = "source" in data and data.get("source") is not None
                            src = data.get("source")
                            is_human_source = True
                            if has_src:
                                if not isinstance(src, dict):
                                    is_human_source = False
                                else:
                                    kind = str(src.get("kind") or "").strip().lower()
                                    rpc_id = str(src.get("rpcId") or "").strip().lower()
                                    if kind != "user" or rpc_id.startswith("req-run-"):
                                        is_human_source = False
                            if is_human_source:
                                sess.add_user_prompt(data.get("content") or data.get("text"), scope=ctx.scope)
                        continue

                    if etype == "assistant/message":
                        msg = data.get("message") if isinstance(data.get("message"), dict) else {}
                        src = msg.get("source") if isinstance(msg.get("source"), dict) else {}
                        replay = src.get("replayState") if isinstance(src.get("replayState"), dict) else {}
                        resp = replay.get("response") if isinstance(replay.get("response"), dict) else {}
                        m = sanitize_model_name(
                            src.get("model")
                            or resp.get("model")
                            or resp.get("responseModel")
                            or msg.get("model")
                            or data.get("model")
                            or current_model
                        )
                        mid = msg.get("id")
                        if isinstance(mid, str) and mid:
                            if mid not in seen_asst_turn_ids:
                                seen_asst_turn_ids.add(mid)
                                sess.add_turn("assistant", m)
                        else:
                            sess.add_turn("assistant", m)

                        u = data.get("usage") if isinstance(data.get("usage"), dict) else msg.get("usage")
                        if isinstance(u, dict):
                            inp = _as_int(u.get("inputTokens") or u.get("input_tokens") or u.get("prompt_tokens"))
                            out = _as_int(u.get("outputTokens") or u.get("output_tokens") or u.get("completion_tokens"))
                            cr = _as_int(
                                u.get("cacheReadTokens") or u.get("cache_read_input_tokens") or u.get("cached_tokens")
                            )
                            cw = _as_int(u.get("cacheWriteTokens") or u.get("cache_creation_input_tokens"))
                            if inp or out or cr or cw:
                                turn_step = (data.get("turn"), data.get("step"))
                                if turn_step != (None, None):
                                    usage_steps.add(turn_step)
                                if isinstance(mid, str) and mid:
                                    prev = asst_usage_by_id.get(mid)
                                    if prev is None:
                                        asst_usage_by_id[mid] = (m, inp, out, cr, cw)
                                    else:
                                        pm, pi, po, pcr, pcw = prev
                                        asst_usage_by_id[mid] = (
                                            m or pm,
                                            max(pi, inp),
                                            max(po, out),
                                            max(pcr, cr),
                                            max(pcw, cw),
                                        )
                                else:
                                    sess.add_usage(
                                        m,
                                        inp=inp,
                                        out=out,
                                        cache_read=cr,
                                        cache_write=cw,
                                        input_includes_cache=False,
                                    )
                        continue

                    if etype == "assistant/chunk":
                        ch = data.get("chunk") if isinstance(data.get("chunk"), dict) else {}
                        rs = ch.get("replayState") if isinstance(ch.get("replayState"), dict) else {}
                        resp = rs.get("response") if isinstance(rs.get("response"), dict) else {}
                        cm = sanitize_model_name(resp.get("model") or ch.get("model") or current_model)
                        cu = ch.get("usage")
                        if isinstance(cu, dict):
                            inp = _as_int(cu.get("inputTokens") or cu.get("input_tokens") or cu.get("prompt_tokens"))
                            out = _as_int(cu.get("outputTokens") or cu.get("output_tokens") or cu.get("completion_tokens"))
                            cr = _as_int(
                                cu.get("cacheReadTokens") or cu.get("cache_read_input_tokens") or cu.get("cached_tokens")
                            )
                            cw = _as_int(cu.get("cacheWriteTokens") or cu.get("cache_creation_input_tokens"))
                            if inp or out or cr or cw:
                                turn_step = (data.get("turn"), data.get("step"))
                                prev = chunk_usage_by_step.get(turn_step)
                                if prev is None:
                                    chunk_usage_by_step[turn_step] = (cm, inp, out, cr, cw)
                                else:
                                    pm, pi, po, pcr, pcw = prev
                                    chunk_usage_by_step[turn_step] = (
                                        cm or pm,
                                        max(pi, inp),
                                        max(po, out),
                                        max(pcr, cr),
                                        max(pcw, cw),
                                    )
                        continue

                    if etype == "tool/call":
                        cid = data.get("callId")
                        if isinstance(cid, str) and cid:
                            if cid in seen_tool_call_ids:
                                continue
                            seen_tool_call_ids.add(cid)
                        sess.add_tool(data.get("name"))
                        continue

                    # Legacy flat-event fallback
                    role = obj.get("role") or etype
                    m = sanitize_model_name(obj.get("model"))
                    if role in ("user", "assistant"):
                        sess.add_turn(role, m if role == "assistant" else None)
                        if role == "user" and ctx.scope != "metadata":
                            sess.add_user_prompt(obj.get("content") or obj.get("text"), scope=ctx.scope)
                    u = obj.get("usage")
                    if isinstance(u, dict):
                        sess.add_usage(
                            m,
                            inp=_as_int(u.get("input_tokens") or u.get("prompt_tokens")),
                            out=_as_int(u.get("output_tokens") or u.get("completion_tokens")),
                            cache_read=_as_int(u.get("cache_read_input_tokens") or u.get("cached_tokens")),
                            cache_write=_as_int(u.get("cache_creation_input_tokens")),
                            input_includes_cache=False,
                        )

                for m, inp, out, cr, cw in asst_usage_by_id.values():
                    sess.add_usage(m, inp=inp, out=out, cache_read=cr, cache_write=cw, input_includes_cache=False)

                for turn_step, (cm, inp, out, cr, cw) in chunk_usage_by_step.items():
                    if turn_step != (None, None) and turn_step in usage_steps:
                        continue
                    sess.add_usage(cm, inp=inp, out=out, cache_read=cr, cache_write=cw, input_includes_cache=False)

        if sess.project_hash is None:
            sess.project_hash = fallback_proj_hash
        if sess.started_at is None:
            sess.record_ts(mtime_utc(fp))
        if sess.started_at is not None:
            sessions.append(sess)

    status = "collected" if can_decompress else "partial_missing_zstd"
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=status)


@register_adapter(
    "antigravity",
    "Antigravity",
    tokens=False,
    cache_tokens=False,
    models=False,
    tools=False,
    projects=False,
)
def collect_antigravity(ctx: AdapterContext) -> AdapterResult:
    ag_root = ctx.home / ".gemini" / "antigravity"
    conv_dir = ag_root / "conversations"
    brain_dir = ag_root / "brain"
    if not conv_dir.is_dir() and not brain_dir.is_dir():
        return AdapterResult(status="not_found")

    sessions_map: dict[str, SessionRecord] = {}
    files_scanned = 0

    if brain_dir.is_dir():
        for bdir in brain_dir.iterdir():
            if not bdir.is_dir():
                continue
            sid = bdir.name
            for mfp in bdir.glob("*.metadata.json"):
                files_scanned += 1
                md = read_json_safe(mfp)
                if isinstance(md, dict) and md.get("updatedAt"):
                    sess = sessions_map.setdefault(sid, SessionRecord(harness="antigravity", session_key=sid))
                    sess.record_ts(parse_timestamp(md.get("updatedAt")))

    if conv_dir.is_dir():
        for dbp in conv_dir.glob("*.db"):
            files_scanned += 1
            sid = dbp.stem
            sess = sessions_map.setdefault(sid, SessionRecord(harness="antigravity", session_key=sid))
            try:
                with open_sqlite_copy(dbp, prefer_direct_over_bytes=0) as conn:
                    if "steps" in sqlite_tables(conn):
                        cnt_row = conn.execute("SELECT COUNT(*) FROM steps").fetchone()
                        steps_cnt = _as_int(cnt_row[0]) if cnt_row else 0
                        if steps_cnt > 0:
                            sess.has_turns = True
                            sess.assistant_turns = steps_cnt
            except (OSError, sqlite3.Error):
                pass
            if sess.started_at is None:
                sess.record_ts(mtime_utc(dbp))

    sessions = [s for s in sessions_map.values() if s.started_at is not None]
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


def _collect_cline_family(ctx: AdapterContext, harness: str, ext_id: str) -> AdapterResult:
    roots: list[Path] = []
    app = ctx.appdata()
    if app:
        for ide in ("Code", "Code - Insiders", "Cursor", "Windsurf", "Trae"):
            roots.append(app / ide / "User" / "globalStorage" / ext_id / "tasks")
    existing = [r for r in roots if r.is_dir()]
    if not existing:
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    files_scanned = 0

    for tasks_dir in existing:
        for task_dir in tasks_dir.iterdir():
            if not task_dir.is_dir():
                continue
            ui_fp = task_dir / "ui_messages.json"
            hist_fp = task_dir / "api_conversation_history.json"
            meta_fp = task_dir / "task_metadata.json"
            if not (ui_fp.is_file() or hist_fp.is_file()):
                continue

            sess = SessionRecord(harness=harness, session_key=task_dir.name)
            task_model: str | None = None

            if meta_fp.is_file():
                files_scanned += 1
                md = read_json_safe(meta_fp)
                if isinstance(md, dict):
                    mu = md.get("model_usage")
                    if isinstance(mu, list) and mu and isinstance(mu[0], dict):
                        task_model = sanitize_model_name(mu[0].get("model_id") or mu[0].get("model"))

            if ui_fp.is_file():
                files_scanned += 1
                ui_data = read_json_safe(ui_fp)
                if isinstance(ui_data, list):
                    for item in ui_data:
                        if not isinstance(item, dict):
                            continue
                        sess.record_ts(parse_timestamp(item.get("ts")))
                        if item.get("say") == "api_req_started" and isinstance(item.get("text"), str):
                            try:
                                req_info = json.loads(item["text"])
                            except json.JSONDecodeError:
                                continue
                            if isinstance(req_info, dict):
                                sess.add_usage(
                                    task_model,
                                    inp=_as_int(req_info.get("tokensIn")),
                                    out=_as_int(req_info.get("tokensOut")),
                                    cache_read=_as_int(req_info.get("cacheReads")),
                                    cache_write=_as_int(req_info.get("cacheWrites")),
                                )
                                cost_val = _as_float(req_info.get("cost"))
                                if cost_val and cost_val > 0:
                                    sess.explicit_cost_usd = (sess.explicit_cost_usd or 0.0) + cost_val

            if hist_fp.is_file():
                files_scanned += 1
                hist = read_json_safe(hist_fp)
                if isinstance(hist, list):
                    for msg in hist:
                        if not isinstance(msg, dict):
                            continue
                        role = msg.get("role")
                        if role in ("user", "assistant"):
                            sess.add_turn(role, task_model if role == "assistant" else None)
                        content = msg.get("content")
                        if role == "user" and ctx.scope != "metadata":
                            sess.add_user_prompt(content, scope=ctx.scope)
                        if isinstance(content, list):
                            for block in content:
                                if isinstance(block, dict) and block.get("type") == "tool_use":
                                    sess.add_tool(block.get("name"))

            if sess.started_at is None:
                sess.record_ts(mtime_utc(ui_fp if ui_fp.is_file() else hist_fp))
            if sess.started_at is not None or sess.tokens.has_usage or sess.has_turns:
                sessions.append(sess)

    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "cline",
    "Cline",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=False,
)
def collect_cline(ctx: AdapterContext) -> AdapterResult:
    return _collect_cline_family(ctx, "cline", "saoudrizwan.claude-dev")


@register_adapter(
    "roo_code",
    "Roo Code",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=False,
)
def collect_roo_code(ctx: AdapterContext) -> AdapterResult:
    return _collect_cline_family(ctx, "roo_code", "rooveterinaryinc.roo-cline")


@register_adapter(
    "kilo_code",
    "Kilo Code",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=False,
)
def collect_kilo_code(ctx: AdapterContext) -> AdapterResult:
    return _collect_cline_family(ctx, "kilo_code", "kilocode.kilo-code")


@register_adapter(
    "pi",
    "Pi",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_pi(ctx: AdapterContext) -> AdapterResult:
    pi_dir = Path(ctx.env["PI_AGENT_DIR"]) if ctx.env.get("PI_AGENT_DIR") else ctx.home / ".pi" / "agent"
    sess_dir = pi_dir / "sessions"
    if not sess_dir.is_dir():
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    files_scanned = 0

    for fp in sess_dir.rglob("*.jsonl"):
        files_scanned += 1
        proj_hash = ctx.hasher.hash(fp.parent.name)
        sess = SessionRecord(harness="pi", session_key=fp.stem, project_hash=proj_hash)
        for obj in iter_jsonl(fp):
            sess.record_ts(parse_timestamp(obj.get("timestamp")))
            if obj.get("type") == "session" and obj.get("cwd"):
                sess.project_hash = ctx.hasher.hash(obj.get("cwd")) or sess.project_hash
                sess.set_project_cwd(obj.get("cwd"), ctx)
                if sess.candidate_repo is None:
                    sess.candidate_repo = ctx.git_resolver.resolve_cwd(obj.get("cwd"))
                continue
            if obj.get("type") != "message":
                continue
            msg = obj.get("message")
            if not isinstance(msg, dict):
                continue
            role = msg.get("role")
            m = sanitize_model_name(msg.get("model"))
            if role in ("user", "assistant"):
                sess.add_turn(role, m if role == "assistant" else None)
                if role == "user" and ctx.scope != "metadata":
                    sess.add_user_prompt(msg.get("content"), scope=ctx.scope)
            u = msg.get("usage")
            if isinstance(u, dict):
                sess.add_usage(
                    m,
                    inp=_as_int(u.get("input")),
                    out=_as_int(u.get("output")),
                    cache_read=_as_int(u.get("cacheRead")),
                    cache_write=_as_int(u.get("cacheWrite")),
                )
                c = u.get("cost")
                if isinstance(c, dict):
                    cv = _as_float(c.get("total"))
                    if cv and cv > 0:
                        sess.explicit_cost_usd = (sess.explicit_cost_usd or 0.0) + cv
            content = msg.get("content")
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "toolCall":
                        sess.add_tool(item.get("name"))
        if sess.started_at is None:
            sess.record_ts(mtime_utc(fp))
        if sess.has_turns or sess.tokens.has_usage or sess.started_at is not None:
            sessions.append(sess)

    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "droid",
    "Factory Droid",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=True,
    projects=True,
)
def collect_droid(ctx: AdapterContext) -> AdapterResult:
    roots = [ctx.home / ".factory" / "sessions", ctx.home / ".factory" / "projects"]
    existing = [r for r in roots if r.is_dir()]
    if not existing:
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    files_scanned = 0

    for root in existing:
        for fp in root.rglob("*.jsonl"):
            files_scanned += 1
            proj_hash = ctx.hasher.hash(fp.parent.name) if root.name == "projects" else None
            sess = SessionRecord(harness="droid", session_key=fp.stem, project_hash=proj_hash)
            for obj in iter_jsonl(fp):
                sess.record_ts(parse_timestamp(obj.get("timestamp") or obj.get("created_at")))
                if obj.get("cwd"):
                    sess.set_project_cwd(obj.get("cwd"), ctx)
                role = obj.get("role")
                m = sanitize_model_name(obj.get("model"))
                if role in ("user", "assistant"):
                    sess.add_turn(role, m if role == "assistant" else None)
                    if role == "user" and ctx.scope != "metadata":
                        sess.add_user_prompt(obj.get("content") or obj.get("text"), scope=ctx.scope)
                u = obj.get("usage")
                if isinstance(u, dict):
                    sess.add_usage(
                        m,
                        inp=_as_int(u.get("input_tokens") or u.get("input")),
                        out=_as_int(u.get("output_tokens") or u.get("output")),
                        cache_read=_as_int(u.get("cache_read_input_tokens") or u.get("cache_read")),
                        cache_write=_as_int(u.get("cache_creation_input_tokens") or u.get("cache_write")),
                    )
            if sess.started_at is None:
                sess.record_ts(mtime_utc(fp))
            if sess.started_at is not None:
                sessions.append(sess)

    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "goose",
    "Goose",
    tokens=True,
    cache_tokens=False,
    models=True,
    tools=False,
    projects=True,
)
def collect_goose(ctx: AdapterContext) -> AdapterResult:
    candidates: list[Path] = []
    if ctx.platform_name == "windows":
        for root in (ctx.appdata(), ctx.local_appdata()):
            if root:
                candidates.append(root / "Block" / "goose" / "data" / "sessions" / "sessions.db")
    elif ctx.platform_name == "macos":
        candidates.append(ctx.home / ".local" / "share" / "goose" / "sessions" / "sessions.db")
        app = ctx.appdata()
        if app:
            candidates.append(app / "Block" / "goose" / "data" / "sessions" / "sessions.db")
    else:
        candidates.append(ctx.xdg_data() / "goose" / "sessions" / "sessions.db")

    db_path = next((p for p in dict.fromkeys(candidates) if p.is_file()), None)
    if db_path is not None:
        sessions: list[SessionRecord] = []
        try:
            with open_sqlite_copy(db_path) as conn:
                tables = sqlite_tables(conn)
                if "sessions" in tables:
                    cols = sqlite_columns(conn, "sessions")
                    sel_cols = ["id"]
                    for opt in ("created_at", "updated_at", "working_dir", "model", "total_tokens", "input_tokens", "output_tokens"):
                        if opt in cols:
                            sel_cols.append(opt)
                    sess_map_goose: dict[str, SessionRecord] = {}
                    for row in conn.execute(f"SELECT {', '.join(sel_cols)} FROM sessions"):
                        rec = dict(zip(sel_cols, row))
                        sid = str(rec["id"])
                        sess = SessionRecord(harness="goose", session_key=sid)
                        sess.record_ts(parse_timestamp(rec.get("created_at")))
                        sess.record_ts(parse_timestamp(rec.get("updated_at")))
                        sess.project_hash = ctx.hasher.hash(rec.get("working_dir"))
                        if rec.get("working_dir"):
                            sess.set_project_cwd(rec.get("working_dir"), ctx)
                            sess.candidate_repo = ctx.git_resolver.resolve_cwd(rec.get("working_dir"))
                        m = sanitize_model_name(rec.get("model"))
                        if m:
                            sess.model_turns[m] += 1
                        inp = _as_int(rec.get("input_tokens"))
                        out = _as_int(rec.get("output_tokens"))
                        if inp or out:
                            sess.add_usage(m, inp=inp, out=out)
                        sess_map_goose[sid] = sess
                        sessions.append(sess)
                if ctx.scope != "metadata" and "messages" in tables:
                    mcols = sqlite_columns(conn, "messages")
                    if {"session_id", "role"}.issubset(mcols):
                        c_col = next((c for c in ("content_json", "content", "text") if c in mcols), None)
                        if c_col:
                            for sid_raw, role_raw, raw_c in conn.execute(
                                f"SELECT session_id, role, {c_col} FROM messages WHERE role = 'user'"
                            ):
                                gs = sess_map_goose.get(str(sid_raw))
                                if gs is not None and raw_c:
                                    parsed_c: Any = raw_c
                                    if isinstance(raw_c, str) and raw_c.lstrip().startswith(("[", "{")):
                                        try:
                                            parsed_c = json.loads(raw_c)
                                        except json.JSONDecodeError:
                                            parsed_c = raw_c
                                    gs.add_user_prompt(parsed_c, scope=ctx.scope)
        except (OSError, sqlite3.Error) as exc:
            return AdapterResult(files_scanned=1, status=safe_error_label(exc))
        return AdapterResult(sessions=sessions, files_scanned=1, status=_status_from(sessions, 1))

    # Pre-v1.10 JSONL fallback
    sess_dir = ctx.xdg_data() / "goose" / "sessions"
    if not sess_dir.is_dir():
        return AdapterResult(status="not_found")
    sessions = []
    files_scanned = 0
    for fp in sess_dir.glob("*.jsonl"):
        files_scanned += 1
        sess = SessionRecord(harness="goose", session_key=fp.stem)
        for obj in iter_jsonl(fp):
            sess.record_ts(parse_timestamp(obj.get("created") or obj.get("timestamp")))
            role = obj.get("role")
            if role in ("user", "assistant"):
                sess.add_turn(role)
                if role == "user" and ctx.scope != "metadata":
                    sess.add_user_prompt(obj.get("content") or obj.get("text"), scope=ctx.scope)
            if sess.project_hash is None:
                sess.project_hash = ctx.hasher.hash(obj.get("working_dir"))
            if obj.get("working_dir"):
                sess.set_project_cwd(obj.get("working_dir"), ctx)
            if sess.candidate_repo is None and obj.get("working_dir"):
                sess.candidate_repo = ctx.git_resolver.resolve_cwd(obj.get("working_dir"))
        if sess.started_at is None:
            sess.record_ts(mtime_utc(fp))
        if sess.started_at is not None:
            sessions.append(sess)
    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "windsurf",
    "Windsurf",
    tokens=False,
    cache_tokens=False,
    models=False,
    tools=False,
    projects=False,
)
def collect_windsurf(ctx: AdapterContext) -> AdapterResult:
    cascade_dir = ctx.home / ".codeium" / "windsurf" / "cascade"
    if not cascade_dir.is_dir():
        return AdapterResult(status="not_found")

    sessions: list[SessionRecord] = []
    files_scanned = 0
    for fp in cascade_dir.glob("*.pb"):
        files_scanned += 1
        dt = mtime_utc(fp)
        if dt is not None:
            sess = SessionRecord(harness="windsurf", session_key=fp.stem)
            sess.record_ts(dt)
            sessions.append(sess)

    return AdapterResult(sessions=sessions, files_scanned=files_scanned, status=_status_from(sessions, files_scanned))


@register_adapter(
    "aider",
    "Aider",
    tokens=False,
    cache_tokens=False,
    models=False,
    tools=False,
    projects=False,
)
def collect_aider(ctx: AdapterContext) -> AdapterResult:
    hist_fp = ctx.home / ".aider.chat.history.md"
    if not hist_fp.is_file():
        return AdapterResult(status="not_found")

    header_re = re.compile(r"^#\s*aider chat started at\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})")
    sessions: list[SessionRecord] = []
    curr: SessionRecord | None = None
    try:
        with hist_fp.open("r", encoding="utf-8", errors="replace") as fh:
            for idx, line in enumerate(fh):
                m = header_re.match(line)
                if m:
                    # Aider writes local wall-clock time without tz; interpret in local_tz -> UTC
                    try:
                        naive = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
                        dt = naive.replace(tzinfo=ctx.local_tz).astimezone(timezone.utc)
                    except ValueError:
                        dt = None
                    curr = SessionRecord(harness="aider", session_key=f"aider-{idx}")
                    curr.record_ts(dt)
                    sessions.append(curr)
                elif curr is not None and line.startswith("#### "):
                    curr.add_turn("user")
                    if ctx.scope != "metadata":
                        curr.add_user_prompt(line[5:], scope=ctx.scope)
    except OSError as exc:
        return AdapterResult(files_scanned=1, status=safe_error_label(exc))

    return AdapterResult(sessions=sessions, files_scanned=1, status=_status_from(sessions, 1))


@register_adapter(
    "magpie_gateway",
    "Magpie Gateway",
    tokens=True,
    cache_tokens=True,
    models=True,
    tools=False,
    projects=False,
    default_enabled=False,
)
def collect_magpie_gateway(ctx: AdapterContext) -> AdapterResult:
    usage_fp = ctx.xdg_config() / "magpie" / "usage.jsonl"
    if not usage_fp.is_file():
        return AdapterResult(status="not_found")

    # Group gateway calls by (local_date, agent) into synthetic daily agent sessions
    grouped: dict[tuple[str, str], SessionRecord] = {}
    seen_resp_ids: set[str] = set()

    for obj in iter_jsonl(usage_fp):
        dt = parse_timestamp(obj.get("t"))
        if dt is None:
            continue
        rid = obj.get("response_id")
        if isinstance(rid, str) and rid:
            if rid in seen_resp_ids:
                continue
            seen_resp_ids.add(rid)
        agent = str(obj.get("agent") or "unknown").strip() or "unknown"
        local_day = dt.astimezone(ctx.local_tz).strftime("%Y-%m-%d")
        key = (local_day, agent)
        sess = grouped.get(key)
        if sess is None:
            sess = SessionRecord(harness="magpie_gateway", session_key=f"{local_day}:{agent}")
            grouped[key] = sess
        sess.record_ts(dt)
        model = sanitize_model_name(obj.get("model"))
        sess.add_turn("assistant", model)
        sess.add_usage(
            model,
            inp=_as_int(obj.get("in")),
            out=_as_int(obj.get("out")) + _as_int(obj.get("reasoning")),
            cache_read=_as_int(obj.get("cache_read")),
            input_includes_cache=True,
        )

    sessions = list(grouped.values())
    return AdapterResult(sessions=sessions, files_scanned=1, status=_status_from(sessions, 1))


# ---------------------------------------------------------------------------
# Aggregation & stats.json builder
# ---------------------------------------------------------------------------


def _tokens_dict(tok: TokenUsage, *, allow_zero: bool = False) -> dict[str, int | None]:
    if not tok.has_usage and not allow_zero:
        return {"input": None, "output": None, "cache_read": None, "cache_write": None, "total": None}
    return {
        "input": tok.input,
        "output": tok.output,
        "cache_read": tok.cache_read,
        "cache_write": tok.cache_write,
        "total": tok.total,
    }


def _compute_streaks(sorted_dates: list[date], *, target_year: int | None, today: date) -> dict[str, Any]:
    if not sorted_dates:
        return {
            "longest_days": 0,
            "longest_start": None,
            "longest_end": None,
            "current_days": 0,
            "current_start": None,
            "current_end": None,
        }

    runs: list[tuple[date, date, int]] = []
    run_start = sorted_dates[0]
    prev = sorted_dates[0]
    for d in sorted_dates[1:]:
        if (d - prev).days == 1:
            prev = d
        else:
            runs.append((run_start, prev, (prev - run_start).days + 1))
            run_start = d
            prev = d
    runs.append((run_start, prev, (prev - run_start).days + 1))

    longest = max(runs, key=lambda r: (r[2], r[1]))

    current_days = 0
    current_start: str | None = None
    current_end: str | None = None
    if target_year is None or target_year == today.year:
        last_run = runs[-1]
        if (today - last_run[1]).days <= 1:
            current_start = last_run[0].isoformat()
            current_end = last_run[1].isoformat()
            current_days = last_run[2]

    return {
        "longest_days": longest[2],
        "longest_start": longest[0].isoformat(),
        "longest_end": longest[1].isoformat(),
        "current_days": current_days,
        "current_start": current_start,
        "current_end": current_end,
    }


def _round_usd(val: float | None) -> float | None:
    if val is None:
        return None
    return round(val, 2)


def _extract_opener(scrubbed: str) -> str | None:
    """Extract a strictly scrubbed 1-3 word / 2-4 char catchphrase prefix <= 12 chars."""
    clean = _PLACEHOLDER_RE.sub(" ", scrubbed)
    clean = re.sub(r"\s+", " ", clean).strip()
    clean = _LEADING_BULLET_RE.sub("", clean).lstrip(".,;:!?\"'()[]{}—–- ")
    if not clean:
        return None
    if _CJK_CHAR_RE.match(clean[0]):
        m = re.match(r"^[\u4e00-\u9fff]{2,4}", clean)
        if not m:
            return None
        opener = m.group(0)
        return opener if 2 <= len(opener) <= MAX_OPENER_CHARS else None
    if not re.match(r"^/?[A-Za-z0-9]", clean):
        return None
    words = re.findall(r"^/?[A-Za-z0-9][A-Za-z0-9'_-]*|[A-Za-z0-9][A-Za-z0-9'_-]*", clean[:48])
    chosen: list[str] = []
    for raw_w in words[:3]:
        w = raw_w.lower().strip("_-'")
        if not w or re.fullmatch(r"\d+", w) or re.fullmatch(r"[0-9a-f]{10,}", w):
            break
        candidate = " ".join([*chosen, w])
        if len(candidate) > MAX_OPENER_CHARS:
            break
        chosen.append(w)
    if not chosen:
        return None
    opener = " ".join(chosen)
    if len(opener) < 2 or len(opener) > MAX_OPENER_CHARS:
        return None
    if opener in {"a", "i", "the", "an"}:
        return None
    return opener


def _tokenize_terms(scrubbed: str) -> list[str]:
    """Tokenize scrubbed prompt text into meaningful CJK/Latin terms without secrets/paths."""
    clean = _PLACEHOLDER_RE.sub(" ", scrubbed)
    counts_in_prompt: Counter[str] = Counter()

    for raw_tok in _LATIN_TOKEN_RE.findall(clean):
        tok = raw_tok.lower().strip("_-")
        if len(tok) < 2 or tok in _LATIN_STOPWORDS:
            continue
        if tok.isdigit() or re.fullmatch(r"[0-9a-f]{12,}", tok):
            continue
        if tok.startswith(("sk-", "gho_", "ghp_", "github_pat_", "xox", "aiza", "akia", "eyj")):
            continue
        counts_in_prompt[tok] += 1

    for run in _CJK_RUN_RE.findall(clean):
        for sub in _CJK_PARTICLE_SPLIT_RE.split(run):
            if not sub:
                continue
            if 2 <= len(sub) <= 4:
                if sub not in _CJK_STOPWORDS:
                    counts_in_prompt[sub] += 1
            elif len(sub) > 4:
                for i in range(len(sub) - 1):
                    bg = sub[i : i + 2]
                    if bg not in _CJK_STOPWORDS:
                        counts_in_prompt[bg] += 1

    tokens: list[str] = []
    for term, cnt in counts_in_prompt.items():
        tokens.extend([term] * min(cnt, 5))
    return tokens


def _compute_prompt_insights(prompts: list[str]) -> dict[str, Any]:
    """Compute aggregate-only prompt_insights from already-scrubbed human prompts."""
    human_prompts = [p for p in prompts if not _is_automated_user_prompt(p)]
    automated_filtered = len(prompts) - len(human_prompts)
    n = len(human_prompts)
    if n == 0:
        return {
            "prompts_analyzed": 0,
            "automated_prompts_filtered": automated_filtered,
            "avg_chars": 0.0,
            "median_chars": 0.0,
            "max_chars": 0,
            "p95_chars": 0,
            "long_paste_prompts": 0,
            "max_chars_is_paste": False,
            "question_share_pct": 0.0,
            "language_mix": {"cjk_pct": 0.0, "latin_pct": 0.0, "mixed_pct": 0.0},
            "top_terms": [],
            "top_openers": [],
        }

    lengths = [len(p) for p in human_prompts]
    sorted_lengths = sorted(lengths)
    p95_chars = sorted_lengths[min(n - 1, int(math.ceil(0.95 * n)) - 1)]
    long_pastes = sum(1 for ln in lengths if ln > LONG_PASTE_CHARS)
    questions = sum(1 for p in human_prompts if "?" in p or "？" in p)
    cjk_prompts = 0
    latin_prompts = 0
    mixed_prompts = 0
    term_counts: Counter[str] = Counter()
    opener_counts: Counter[str] = Counter()

    for p in human_prompts:
        no_ph = _PLACEHOLDER_RE.sub(" ", p)
        cjk_c = len(_CJK_CHAR_RE.findall(no_ph))
        lat_c = len(_LATIN_CHAR_RE.findall(no_ph))
        if cjk_c > 0 and lat_c > 0:
            tot_c = cjk_c + lat_c
            if (cjk_c / tot_c) >= 0.15 and (lat_c / tot_c) >= 0.15:
                mixed_prompts += 1
            elif cjk_c >= lat_c:
                cjk_prompts += 1
            else:
                latin_prompts += 1
        elif cjk_c > 0:
            cjk_prompts += 1
        else:
            latin_prompts += 1

        if len(p) <= LONG_PASTE_CHARS and not _is_unsafe_excerpt(p):
            term_counts.update(_tokenize_terms(p))
            opener = _extract_opener(p)
            if opener:
                opener_counts[opener] += 1

    top_terms = [
        {"term": term, "count": cnt}
        for term, cnt in sorted(term_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:25]
    ]
    top_openers = [
        {"opener": op, "count": cnt}
        for op, cnt in sorted(opener_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    ]

    return {
        "prompts_analyzed": n,
        "automated_prompts_filtered": automated_filtered,
        "avg_chars": round(sum(lengths) / n, 1),
        "median_chars": round(float(statistics.median(lengths)), 1),
        "max_chars": max(lengths),
        "p95_chars": p95_chars,
        "long_paste_prompts": long_pastes,
        "max_chars_is_paste": max(lengths) > LONG_PASTE_CHARS,
        "question_share_pct": round((questions / n) * 100.0, 1),
        "language_mix": {
            "cjk_pct": round((cjk_prompts / n) * 100.0, 1),
            "latin_pct": round((latin_prompts / n) * 100.0, 1),
            "mixed_pct": round((mixed_prompts / n) * 100.0, 1),
        },
        "top_terms": top_terms,
        "top_openers": top_openers,
    }


def _validate_highlight_options(highlight_chars: int, highlights_per_month: int) -> None:
    if not (MIN_SNIPPET_CHARS <= highlight_chars <= MAX_SNIPPET_CHARS_LIMIT):
        raise ValueError(
            f"highlight_chars must be between {MIN_SNIPPET_CHARS} and {MAX_SNIPPET_CHARS_LIMIT}"
        )
    if not (MIN_HIGHLIGHTS_PER_MONTH <= highlights_per_month <= MAX_HIGHLIGHTS_PER_MONTH_LIMIT):
        raise ValueError(
            f"highlights_per_month must be between {MIN_HIGHLIGHTS_PER_MONTH} and {MAX_HIGHLIGHTS_PER_MONTH_LIMIT}"
        )


def _build_session_highlights(
    matched: list[SessionRecord],
    local_tz: tzinfo,
    *,
    max_snippet_chars: int = MAX_SNIPPET_CHARS,
    highlights_per_month: int = HIGHLIGHTS_PER_MONTH,
) -> list[dict[str, Any]]:
    """Build monthly stratified samples of scrubbed topic snippets."""
    _validate_highlight_options(max_snippet_chars, highlights_per_month)
    by_month: dict[str, list[tuple[tuple[int, int, str, str, str], dict[str, Any]]]] = defaultdict(list)

    for s in matched:
        if not s.user_prompts:
            continue
        human_only = [p for p in s.user_prompts if not _is_automated_user_prompt(p) and not _is_unsafe_excerpt(p)]
        if not human_only:
            continue
        non_paste = [p for p in human_only if not _is_paste_like_prompt(p)]
        pool = non_paste or human_only
        chosen_snip = next(
            (p for p in pool if _PLACEHOLDER_RE.sub("", p).strip()),
            pool[0],
        )
        snip = _clip_snippet(chosen_snip, max_snippet_chars)
        if not snip:
            continue

        anchor = (s.started_at or s.ended_at).astimezone(local_tz)  # type: ignore[union-attr]
        m_str = anchor.strftime("%Y-%m")
        d_str = anchor.date().isoformat()
        sort_key = (
            -(s.total_turns or 0),
            -(s.tokens.total if s.tokens.has_usage else 0),
            d_str,
            s.harness,
            s.session_key,
        )
        entry = {
            "month": m_str,
            "date": d_str,
            "harness": s.harness,
            "turns": s.total_turns,
            "topic_snippet": snip,
        }
        by_month[m_str].append((sort_key, entry))

    per_month_selected: dict[str, list[dict[str, Any]]] = {}
    for m_str, items in sorted(by_month.items()):
        items.sort(key=lambda x: x[0])
        per_month_selected[m_str] = [entry for _, entry in items[:highlights_per_month]]

    max_highlights = max(highlights_per_month * 12, len(per_month_selected))
    selected: list[dict[str, Any]] = []
    total_available = sum(len(v) for v in per_month_selected.values())
    if total_available <= max_highlights:
        for m_str in sorted(per_month_selected):
            selected.extend(per_month_selected[m_str])
    else:
        # Round-robin newest-first so every month gets >=1 entry and recent months keep extra slots.
        for idx in range(highlights_per_month):
            for m_str in sorted(per_month_selected, reverse=True):
                if idx < len(per_month_selected[m_str]):
                    selected.append(per_month_selected[m_str][idx])
                    if len(selected) >= max_highlights:
                        break
            if len(selected) >= max_highlights:
                break

    selected.sort(key=lambda h: (h["month"], h["date"], h["harness"], h["topic_snippet"]))
    return selected


def _stratified_pick(
    by_month: Mapping[str, list[tuple[tuple[Any, ...], dict[str, Any]]]],
    *,
    limit: int,
    seen_norms: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Round-robin stratified selection across months so every season of the year is represented."""
    ordered_months = sorted(by_month.keys())
    ranked: dict[str, list[dict[str, Any]]] = {}
    for m_str in ordered_months:
        items = sorted(by_month[m_str], key=lambda x: x[0])
        ranked[m_str] = [entry for _, entry in items]

    out: list[dict[str, Any]] = []
    local_seen = seen_norms if seen_norms is not None else set()
    cursors = {m_str: 0 for m_str in ordered_months}
    while len(out) < limit:
        progressed = False
        for m_str in ordered_months:
            arr = ranked[m_str]
            while cursors[m_str] < len(arr):
                cand = arr[cursors[m_str]]
                cursors[m_str] += 1
                norm = re.sub(r"\s+", "", cand.get("text", "")).lower()[:48]
                if norm and norm in local_seen:
                    continue
                if norm:
                    local_seen.add(norm)
                out.append(cand)
                progressed = True
                break
            if len(out) >= limit:
                break
        if not progressed:
            break
    out.sort(key=lambda item: (item.get("date", ""), item.get("harness", ""), item.get("text", "")))
    return out


def _build_letter_dossier(
    matched: list[SessionRecord],
    local_tz: tzinfo,
    *,
    disclosed_project_fn: Callable[[SessionRecord], str | None],
    snippet_chars: int = LETTER_SNIPPET_CHARS,
) -> dict[str, Any]:
    """Build a privacy-scrubbed, human-voice dossier for Year-End Letters (scope == 'deep')."""
    human_prompts_total = 0
    automated_filtered = 0
    clean_human_texts: list[str] = []

    first_contact_cand: tuple[datetime, dict[str, Any]] | None = None
    latest_moment_cand: tuple[datetime, dict[str, Any]] | None = None

    pushbacks_by_month: dict[str, list[tuple[tuple[Any, ...], dict[str, Any]]]] = defaultdict(list)
    glimpses_by_month: dict[str, list[tuple[tuple[Any, ...], dict[str, Any]]]] = defaultdict(list)
    threads_by_month: dict[str, list[tuple[tuple[Any, ...], dict[str, Any]]]] = defaultdict(list)

    for s in matched:
        if not s.user_prompts:
            continue
        anchor_raw = s.started_at or s.ended_at
        if anchor_raw is None:
            continue
        anchor = anchor_raw.astimezone(local_tz)
        d_str = anchor.date().isoformat()
        m_str = anchor.strftime("%Y-%m")
        t_label = anchor.strftime("%H:%M")
        wk = _WEEKDAY_NAMES[anchor.weekday()]
        proj = disclosed_project_fn(s)

        human_turns: list[tuple[int, str]] = []
        for p in s.user_prompts:
            if _is_automated_user_prompt(p):
                automated_filtered += 1
                continue
            human_turns.append((len(human_turns), p))
            human_prompts_total += 1

        if not human_turns:
            continue

        # Earliest genuine human contact (even short openings like "你可以帮我做什么")
        safe_human_turns = [(idx, p) for idx, p in human_turns if not _is_unsafe_excerpt(p)]
        if not safe_human_turns:
            continue
        first_p = next((p for _, p in safe_human_turns if not _is_paste_like_prompt(p)), safe_human_turns[0][1])
        first_entry: dict[str, Any] = {
            "date": d_str,
            "time_label": t_label,
            "weekday": wk,
            "harness": s.harness,
            "text": _clip_snippet(first_p, snippet_chars),
        }
        if proj:
            first_entry["project"] = proj
        if first_contact_cand is None or anchor < first_contact_cand[0]:
            first_contact_cand = (anchor, first_entry)

        # Latest expressive human moment
        expressive_turns = [
            (idx, p)
            for idx, p in human_turns
            if not _is_paste_like_prompt(p) and not _is_trivial_prompt(p) and not _is_unsafe_excerpt(p)
        ]
        if expressive_turns:
            last_p = expressive_turns[-1][1]
            last_entry: dict[str, Any] = {
                "date": d_str,
                "time_label": t_label,
                "weekday": wk,
                "harness": s.harness,
                "text": _clip_snippet(last_p, snippet_chars),
            }
            if proj:
                last_entry["project"] = proj
            if latest_moment_cand is None or anchor > latest_moment_cand[0]:
                latest_moment_cand = (anchor, last_entry)

        # Clean human prompts for catchphrases & signals
        for idx, p in expressive_turns:
            if len(p) <= 300:
                clean_human_texts.append(p)
            conv = _conversational_human_score(p)
            clipped = _clip_snippet(p, snippet_chars)
            base_item: dict[str, Any] = {
                "date": d_str,
                "month": m_str,
                "harness": s.harness,
                "turn_position": "open" if idx == 0 else "follow_up",
                "text": clipped,
            }
            if proj:
                base_item["project"] = proj

            if _PUSHBACK_SIGNAL_RE.search(p):
                # Prefer mid-session follow-up corrections/standards
                rank = (0 if idx > 0 else 1, -conv, -min(len(p), 160), d_str, s.session_key)
                pushbacks_by_month[m_str].append((rank, base_item))
            if _GLIMPSE_SIGNAL_RE.search(p):
                rank = (-conv, 0 if idx > 0 else 1, -min(len(p), 160), d_str, s.session_key)
                glimpses_by_month[m_str].append((rank, base_item))

        # Multi-turn human conversation threads (shows opening -> pushback/pivot -> verdict)
        dedup_expr: list[tuple[int, str]] = []
        seen_in_sess: set[str] = set()
        for idx, p in expressive_turns:
            norm = re.sub(r"\s+", "", p).lower()[:40]
            if norm and norm not in seen_in_sess:
                seen_in_sess.add(norm)
                dedup_expr.append((idx, p))
        if len(dedup_expr) >= 3:
            first_t = dedup_expr[0]
            last_t = dedup_expr[-1]
            mid_pool = dedup_expr[1:-1]
            # Pick up to 2 most interesting middle turns (preferring pushbacks/glimpses)
            mid_scored = sorted(
                mid_pool,
                key=lambda pair: (
                    -(2.0 if _PUSHBACK_SIGNAL_RE.search(pair[1]) else 0.0)
                    - (1.5 if _GLIMPSE_SIGNAL_RE.search(pair[1]) else 0.0)
                    - _conversational_human_score(pair[1]),
                    pair[0],
                ),
            )[:2]
            chosen_turns = sorted([first_t, *mid_scored, last_t], key=lambda pair: pair[0])
            labels = ["open", "mid", "late", "close"]
            excerpts = []
            for pos_i, (_, txt) in enumerate(chosen_turns):
                lbl = "open" if pos_i == 0 else ("close" if pos_i == len(chosen_turns) - 1 else labels[min(pos_i, 2)])
                excerpts.append({"pos": lbl, "text": _clip_snippet(txt, LETTER_THREAD_TURN_CHARS)})
            has_pushback = any(_PUSHBACK_SIGNAL_RE.search(t) for _, t in chosen_turns)
            has_glimpse = any(_GLIMPSE_SIGNAL_RE.search(t) for _, t in chosen_turns)
            avg_conv = sum(_conversational_human_score(t) for _, t in chosen_turns) / len(chosen_turns)
            thread_item: dict[str, Any] = {
                "date": d_str,
                "month": m_str,
                "harness": s.harness,
                "human_turns_in_session": len(human_turns),
                "excerpts": excerpts,
            }
            if proj:
                thread_item["project"] = proj
            thread_rank = (
                -(2.5 if has_pushback else 0.0) - (2.0 if has_glimpse else 0.0) - avg_conv,
                -min(len(dedup_expr), 12),
                d_str,
                s.session_key,
            )
            threads_by_month[m_str].append((thread_rank, thread_item))

    used_norms: set[str] = set()
    if first_contact_cand:
        used_norms.add(re.sub(r"\s+", "", first_contact_cand[1]["text"]).lower()[:48])
    if latest_moment_cand:
        used_norms.add(re.sub(r"\s+", "", latest_moment_cand[1]["text"]).lower()[:48])

    standards_out = _stratified_pick(pushbacks_by_month, limit=LETTER_MAX_STANDARDS, seen_norms=used_norms)
    glimpses_out = _stratified_pick(glimpses_by_month, limit=LETTER_MAX_GLIMPSES, seen_norms=used_norms)

    # Pick turning-point threads evenly spaced across the full year (always spanning early -> late months)
    threads_out: list[dict[str, Any]] = []
    ordered_t_months = sorted(threads_by_month.keys())
    ranked_threads = {
        m: [entry for _, entry in sorted(threads_by_month[m], key=lambda x: x[0])]
        for m in ordered_t_months
    }
    if len(ordered_t_months) > LETTER_MAX_THREADS:
        # Evenly sample month indices from 0 to len-1 inclusive so both earliest and latest months are covered
        n_m = len(ordered_t_months)
        sampled_indices = sorted(
            {round(i * (n_m - 1) / (LETTER_MAX_THREADS - 1)) for i in range(LETTER_MAX_THREADS)}
        )
        sampled_months = [ordered_t_months[idx] for idx in sampled_indices]
    else:
        sampled_months = list(ordered_t_months)

    t_cursors = {m: 0 for m in sampled_months}
    while len(threads_out) < LETTER_MAX_THREADS:
        progressed = False
        for m in sampled_months:
            if t_cursors[m] < len(ranked_threads[m]):
                threads_out.append(ranked_threads[m][t_cursors[m]])
                t_cursors[m] += 1
                progressed = True
                if len(threads_out) >= LETTER_MAX_THREADS:
                    break
        if not progressed:
            break
    threads_out.sort(key=lambda item: (item["date"], item["harness"]))

    # Compute human-voice catchphrases strictly from concise human prompts
    opener_counts: Counter[str] = Counter()
    term_counts: Counter[str] = Counter()
    for p in clean_human_texts:
        op = _extract_opener(p)
        if (
            op
            and op not in _LETTER_NOISE_CJK_TERMS
            and op not in _LETTER_NOISE_LATIN_TERMS
            and not any(op.startswith(t) for t in _LETTER_NOISE_CJK_TERMS)
        ):
            opener_counts[op] += 1
        for tok in _tokenize_terms(p):
            if tok not in _LETTER_NOISE_CJK_TERMS and tok not in _LETTER_NOISE_LATIN_TERMS:
                term_counts[tok] += 1

    return {
        "human_prompts_total": human_prompts_total,
        "automated_prompts_filtered": automated_filtered,
        "first_contact": first_contact_cand[1] if first_contact_cand else None,
        "latest_moment": latest_moment_cand[1] if latest_moment_cand else None,
        "standards_and_pushbacks": standards_out,
        "human_glimpses": glimpses_out,
        "turning_point_threads": threads_out,
        "human_catchphrases": {
            "top_openers": [
                {"opener": op, "count": cnt}
                for op, cnt in sorted(opener_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:8]
            ],
            "top_terms": [
                {"term": t, "count": cnt}
                for t, cnt in sorted(term_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
            ],
        },
    }


def _build_letter_profile(full_stats: dict[str, Any]) -> dict[str, Any]:
    """Project full stats into a slim, human-first packet for Year-End Letters (zero BI-audit bloat)."""
    meta = dict(full_stats["meta"])
    meta.pop("sources_discovered", None)
    meta["profile"] = "letter"
    scope = meta["privacy_guarantees"]["scope"]

    hl = full_stats["headline"]
    nr = full_stats["narrative_receipts"]
    ps = nr["period_span"]
    hs = nr["harness_shifts"]
    pl = nr["project_lifecycles"]
    harnesses_bd = full_stats["harnesses"]["breakdown"]
    fun = full_stats["fun_outliers"]

    # Qualitative H1 vs H2 pace label instead of raw audit ratios
    h1, h2 = ps.get("h1_sessions"), ps.get("h2_sessions")
    pace_shift: str | None = None
    if isinstance(h1, int) and isinstance(h2, int) and (h1 + h2) > 0:
        if h1 == 0 and h2 > 0:
            pace_shift = "second_half_surge"
        elif h2 == 0 and h1 > 0:
            pace_shift = "first_half_heavy"
        elif h2 >= h1 * 3:
            pace_shift = "much_busier_second_half"
        elif h2 >= h1 * 1.5:
            pace_shift = "busier_second_half"
        elif h1 >= h2 * 3:
            pace_shift = "much_busier_first_half"
        elif h1 >= h2 * 1.5:
            pace_shift = "busier_first_half"
        else:
            pace_shift = "steady_across_year"

    main_companions = [
        {"name": h["display_name"], "active_days": h["active_days"]}
        for h in harnesses_bd[:4]
    ]
    companion_shifts = [
        {
            "name": d.get("display_name") or d["harness"],
            "from_month": d["from_month"],
            "to_month": d["to_month"],
        }
        for d in hs["dynasties"][:6]
    ]
    quiet_companions = [
        {"name": h["display_name"], "last_date": h["last_date"]}
        for h in hs["abandoned_harnesses"][:4]
    ]

    disclosed_projects = {
        "longest_running": [
            {"name": p["name"], "first_date": p["first_date"], "last_date": p["last_date"]}
            for p in pl["named_longest_running"][:4]
        ],
        "paused_or_abandoned": [
            {"name": p["name"], "first_date": p["first_date"], "last_date": p["last_date"]}
            for p in pl["named_abandoned"][:4]
        ],
    }

    letter_caveats: list[str] = []
    if hl.get("shortest_sleep") or hl.get("nights_active_at_4am"):
        letter_caveats.append(
            "shortest_agent_quiet_gap and nights_active_at_4am reflect when all agents (including background runs) "
            "were quiet/active, not proof the user stayed awake."
        )
    if scope == "metadata":
        letter_caveats.append(
            "scope is metadata-only: zero prompt text was collected; do not invent quotes or specific conversations."
        )

    letter_context: dict[str, Any] = {
        "period_start": ps["first_active_date"],
        "period_end": ps["last_active_date"],
        "active_days": hl["active_days"],
        "harnesses_used": hl["harnesses_used"],
        "main_companions": [c["name"] for c in main_companions[:4]],
        "disclosed_projects": disclosed_projects,
        "rhythm": {
            "h1_vs_h2_pace": pace_shift,
            "peak_hour": (fun.get("busiest_hour_ever") or {}).get("hour"),
            "nights_active_at_4am": hl["nights_active_at_4am"],
            "shortest_agent_quiet_gap": hl["shortest_sleep"],
        },
        "caveats": letter_caveats,
    }

    # Include dynasty & abandoned lists only when prompt scenes are absent (metadata/prompts scope).
    if scope != "deep":
        letter_context["companion_shifts"] = companion_shifts
        letter_context["quiet_companions"] = quiet_companions
        letter_context["many_one_shot_experiments"] = bool(pl["one_session_graveyard"] >= 15)

    # Under metadata-only scope, expose a few extra structural anchors so the letter still has concrete footing.
    if scope == "metadata":
        letter_context["metadata_anchors"] = {
            "sessions": hl["sessions"],
            "peak_day": hl["peak_day"],
            "peak_concurrent_agents": hl["peak_concurrent_agents"],
            "one_session_experiments": pl["one_session_graveyard"],
            "abandoned_projects_count": pl["abandoned_count"],
            "top_model_family": (hl["top_model_family"] or {}).get("family"),
        }

    out: dict[str, Any] = {
        "meta": meta,
        "letter_context": letter_context,
    }
    if scope == "deep":
        out["letter_dossier"] = full_stats["letter_dossier"]
    elif scope == "prompts" and full_stats.get("prompt_insights"):
        pi = full_stats["prompt_insights"]
        out["prompt_voice"] = {
            "prompts_analyzed": pi["prompts_analyzed"],
            "automated_prompts_filtered": pi["automated_prompts_filtered"],
            "question_share_pct": pi["question_share_pct"],
            "language_mix": pi["language_mix"],
            "top_openers": pi["top_openers"][:8],
            "top_terms": pi["top_terms"][:12],
        }
    return out


# ---------------------------------------------------------------------------
# Model families, activity timeline, and share-ready headline
# ---------------------------------------------------------------------------

_MODEL_BRANDS = ("claude", "gpt", "gemini", "deepseek", "kimi", "grok", "minimax", "glm", "qwen")
_MODEL_ROUTER_LEAD_RE = re.compile(r"^(?:auto|group|default|router)[-_]+")
_MODEL_DATE_SUFFIX_RE = re.compile(r"(?<=[a-z0-9])[-_@](?:\d{8}|\d{4}-\d{2}-\d{2}|\d{4})$")
_MODEL_CHANNEL_SUFFIX_RE = re.compile(r"[-_](?:preview|latest|exp|experimental|beta)$")
_MODEL_DASHED_VERSION_RE = re.compile(r"(?<=[-a-z])(\d+)-(\d)(?=-|$)")
_MODEL_BARE_ALIASES = (
    (re.compile(r"^(?:opus|sonnet|haiku)(?:-|$)"), "claude"),
    (re.compile(r"^k\d"), "kimi"),
    (re.compile(r"^m\d"), "minimax"),
)
_MODEL_EMBEDDED_BRAND_RE = re.compile(r"(?:^|-)(" + "|".join(_MODEL_BRANDS) + r")-")

MIN_SLEEP_GAP_MINUTES = 60
MAX_SLEEP_GAP_HOURS = 16
SLEEP_CORE_START_HOUR = 2
SLEEP_CORE_END_HOUR = 6
SIGNATURE_AXIS_ORDER = ("orchestration", "consistency", "volume", "intensity", "breadth")
CREATIVE_MOTIF_COUNT = 36
CREATIVE_TRANSITION_COUNT = 7


def canonical_model_family(model: str) -> str:
    """Collapse router prefixes, casing, date/preview suffixes into one model family id.

    `klarkxy/kimi-k3.1-pro`, `kimi-code-cn~k3.1-pro` and `KIMI-K3.1-Pro-Preview` all
    become `kimi-k3.1-pro`; `claude-opus-4-6-20260101` becomes `claude-opus-4.6`.
    """
    low = model.strip().lower()
    parts = [p for p in re.split(r"[/~]", low) if p]
    if not parts:
        return low
    leaf = _MODEL_ROUTER_LEAD_RE.sub("", parts[-1]) or parts[-1]
    for _ in range(2):
        leaf = _MODEL_DATE_SUFFIX_RE.sub("", leaf)
        leaf = _MODEL_CHANNEL_SUFFIX_RE.sub("", leaf)
    leaf = _MODEL_DASHED_VERSION_RE.sub(r"\1.\2", leaf)
    brand_hit = _MODEL_EMBEDDED_BRAND_RE.search(leaf)
    if brand_hit and brand_hit.start(1) > 0:
        leaf = leaf[brand_hit.start(1):]  # vendor-wrapped names, e.g. kiro-claude-opus-5.5
    if not any(b in leaf for b in _MODEL_BRANDS):
        prefix = " ".join(parts[:-1])
        brand = next((b for b in _MODEL_BRANDS if b in prefix), None)
        if brand is None:
            brand = next((b for pat, b in _MODEL_BARE_ALIASES if pat.match(leaf)), None)
        if brand:
            leaf = f"{brand}-{leaf}"
    return leaf


def session_active_segments(s: SessionRecord) -> list[tuple[datetime, datetime]]:
    """Split a session into continuous active segments (gaps > SESSION_GAP_SECONDS break them).

    Mirrors `SessionRecord.duration_minutes` so segment lengths sum to the same active time.
    """
    anchor = s.started_at or s.ended_at
    if anchor is None:
        return []
    if s.explicit_duration_minutes is not None and 0 < s.explicit_duration_minutes <= 24 * 60:
        return [(anchor, anchor + timedelta(minutes=s.explicit_duration_minutes))]
    if len(s.event_timestamps) >= 2:
        ordered = sorted(s.event_timestamps)
        segs: list[tuple[datetime, datetime]] = []
        seg_start = ordered[0]
        prev = ordered[0]
        for curr in ordered[1:]:
            if (curr - prev).total_seconds() > SESSION_GAP_SECONDS:
                segs.append((seg_start, prev))
                seg_start = curr
            prev = curr
        segs.append((seg_start, prev))
        segs = [(a, b) for a, b in segs if b > a]
        if segs:
            return segs
    if s.started_at is not None and s.ended_at is not None:
        delta_min = (s.ended_at - s.started_at).total_seconds() / 60.0
        if 0 < delta_min <= MAX_SINGLE_SPAN_HOURS * 60:
            return [(s.started_at, s.ended_at)]
    return []


def _analyze_activity_timeline(matched: list[SessionRecord], local_tz: tzinfo) -> dict[str, Any]:
    """Agent-hours vs wall-clock hours, peak concurrency, longest sitting, and real overnight gaps."""
    segs: list[tuple[datetime, datetime, str]] = [
        (a, b, s.harness) for s in matched for a, b in session_active_segments(s)
    ]
    empty = {
        "agent_hours": None,
        "wall_clock_hours": None,
        "parallelism_ratio": None,
        "peak_concurrency": None,
        "longest_continuous": None,
        "shortest_sleep": None,
        "nights_active_at_4am": 0,
    }
    if not segs:
        return empty

    agent_sec = sum((b - a).total_seconds() for a, b, _ in segs)

    merged: list[list[datetime]] = []
    for a, b, _ in sorted(segs, key=lambda x: (x[0], x[1])):
        if merged and a <= merged[-1][1]:
            if b > merged[-1][1]:
                merged[-1][1] = b
        else:
            merged.append([a, b])
    wall_sec = sum((b - a).total_seconds() for a, b in merged)

    # Peak concurrency sweep (ends sort before starts at the same instant)
    events: list[tuple[datetime, int]] = []
    for a, b, _ in segs:
        events.append((a, 1))
        events.append((b, -1))
    events.sort(key=lambda e: (e[0], e[1]))
    cur = 0
    peak = 0
    peak_at: datetime | None = None
    for t, delta in events:
        cur += delta
        if cur > peak:
            peak = cur
            peak_at = t

    longest = max(segs, key=lambda x: ((x[1] - x[0]).total_seconds(), x[0]))
    longest_local = longest[0].astimezone(local_tz)

    # Overnight quiet windows: a gap counts for night D only if it overlaps D+1 02:00-06:00 local;
    # each night keeps its longest such gap (the real "sleep"), nights without one are skipped.
    nights: dict[date, tuple[float, datetime, datetime]] = {}
    for prev_blk, next_blk in zip(merged, merged[1:]):
        gap_start, gap_end = prev_blk[1], next_blk[0]
        gap_sec = (gap_end - gap_start).total_seconds()
        if gap_sec <= 0 or gap_sec > MAX_SLEEP_GAP_HOURS * 3600:
            continue
        gs_l = gap_start.astimezone(local_tz)
        ge_l = gap_end.astimezone(local_tz)
        day = gs_l.date()
        while day <= ge_l.date():
            core_start = datetime(day.year, day.month, day.day, SLEEP_CORE_START_HOUR, 0, tzinfo=local_tz)
            core_end = datetime(day.year, day.month, day.day, SLEEP_CORE_END_HOUR, 0, tzinfo=local_tz)
            if gs_l < core_end and ge_l > core_start:
                night = day - timedelta(days=1)
                if night not in nights or gap_sec > nights[night][0]:
                    nights[night] = (gap_sec, gap_start, gap_end)
            day += timedelta(days=1)

    sleep_candidates = [
        (gap_sec, night, gs, ge)
        for night, (gap_sec, gs, ge) in nights.items()
        if gap_sec >= MIN_SLEEP_GAP_MINUTES * 60
    ]
    shortest_sleep = None
    if sleep_candidates:
        gap_sec, night, gs, ge = min(sleep_candidates, key=lambda x: (x[0], x[1]))
        gs_l = gs.astimezone(local_tz)
        ge_l = ge.astimezone(local_tz)
        shortest_sleep = {
            "night_of": night.isoformat(),
            "quiet_from": gs_l.strftime("%H:%M"),
            "quiet_from_date": gs_l.date().isoformat(),
            "resumed_at": ge_l.strftime("%H:%M"),
            "resumed_date": ge_l.date().isoformat(),
            "minutes": round(gap_sec / 60.0, 1),
        }

    nights_4am: set[date] = set()
    for a, b in merged:
        a_l = a.astimezone(local_tz)
        b_l = b.astimezone(local_tz)
        day = a_l.date()
        while day <= b_l.date():
            four = datetime(day.year, day.month, day.day, 4, 0, tzinfo=local_tz)
            if a_l <= four <= b_l:
                nights_4am.add(day)
            day += timedelta(days=1)

    peak_local = peak_at.astimezone(local_tz) if peak_at else None
    return {
        "agent_hours": round(agent_sec / 3600.0, 1),
        "wall_clock_hours": round(wall_sec / 3600.0, 1),
        "parallelism_ratio": round(agent_sec / wall_sec, 2) if wall_sec > 0 else None,
        "peak_concurrency": (
            {
                "agents": peak,
                "date": peak_local.date().isoformat(),
                "time_label": peak_local.strftime("%H:%M"),
            }
            if peak_local
            else None
        ),
        "longest_continuous": {
            "minutes": round((longest[1] - longest[0]).total_seconds() / 60.0, 1),
            "date": longest_local.date().isoformat(),
            "start_label": longest_local.strftime("%H:%M"),
            "harness": longest[2],
        },
        "shortest_sleep": shortest_sleep,
        "nights_active_at_4am": len(nights_4am),
    }


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _compute_year_signature(
    *,
    tokens_total: int | None,
    sessions: int,
    active_days: int,
    longest_streak: int,
    peak_concurrency: int,
    parallelism_ratio: float | None,
    harness_count: int,
    model_family_count: int,
) -> dict[str, Any]:
    """Personal 5-axis signature: radar values and a decorative energy number. No tiers, no titles.

    The Year Title is deliberately NOT computed here — the agent invents it freely from the data.
    """
    volume = _clamp01((math.log10(tokens_total) - 6.0) / 5.0) if tokens_total else 0.0  # 1M -> 0, 100B -> 1
    intensity = _clamp01(math.log10(sessions) / 4.0) if sessions > 0 else 0.0  # 10k sessions -> 1
    consistency = 0.5 * _clamp01(active_days / 250.0) + 0.5 * _clamp01(longest_streak / 60.0)
    orchestration = 0.6 * _clamp01((peak_concurrency - 1) / 9.0) + 0.4 * _clamp01(((parallelism_ratio or 1.0) - 1.0) / 2.0)
    breadth = 0.5 * _clamp01(harness_count / 8.0) + 0.5 * _clamp01(model_family_count / 12.0)
    axes = {
        "volume": round(volume * 20, 1),
        "intensity": round(intensity * 20, 1),
        "consistency": round(consistency * 20, 1),
        "orchestration": round(orchestration * 20, 1),
        "breadth": round(breadth * 20, 1),
    }
    ranked = sorted(axes, key=lambda k: (-axes[k], SIGNATURE_AXIS_ORDER.index(k)))
    return {
        "energy": int(round(sum(axes.values()))),
        "axes": axes,
        "axes_ranked": ranked,
        "framing": (
            "Celebrate, never rank: no tiers, no 'beat my score', no comparisons with other people. "
            "energy is a personal flourish, not a grade."
        ),
        "formula": (
            "5 axes x 20: volume=log10(tokens) 1M..100B; intensity=log10(sessions) 1..10k; "
            "consistency=active_days/250 + streak/60; orchestration=peak concurrent agents 1..10 + "
            "parallelism 1..3x; breadth=harnesses/8 + model families/12."
        ),
    }


ABANDONED_PROJECT_MIN_SESSIONS = 3
ABANDONED_PROJECT_SILENT_DAYS = 60
ABANDONED_HARNESS_MIN_SESSIONS = 5
ABANDONED_HARNESS_SILENT_DAYS = 45
MAX_NAMED_ABANDONED_PROJECTS = 5
MAX_NAMED_LONGEST_PROJECTS = 3
MAX_ABANDONED_HARNESSES = 5


def _collapse_monthly_leaders(
    monthly_counts: Mapping[str, Counter[str]],
    label_key: str,
    display_fn: Callable[[str], str] | None = None,
) -> list[dict[str, Any]]:
    """Collapse consecutive active-month leaders into dynasty spans (`months` counts active months in span)."""
    dynasties: list[dict[str, Any]] = []
    for m_str in sorted(monthly_counts):
        counts = monthly_counts[m_str]
        if not counts:
            continue
        leader, sess_cnt = min(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        if dynasties and dynasties[-1][label_key] == leader:
            dynasties[-1]["to_month"] = m_str
            dynasties[-1]["months"] += 1
            dynasties[-1]["sessions_in_span"] += sess_cnt
        else:
            entry: dict[str, Any] = {label_key: leader}
            if display_fn is not None:
                entry["display_name"] = display_fn(leader)
            entry["from_month"] = m_str
            entry["to_month"] = m_str
            entry["months"] = 1
            entry["sessions_in_span"] = sess_cnt
            dynasties.append(entry)
    return dynasties


def _build_narrative_receipts(
    *,
    target_year: int | None,
    period_start: str | None,
    period_end: str | None,
    sorted_dates: list[date],
    monthly_out: list[dict[str, Any]],
    monthly_buckets: Mapping[str, Mapping[str, Any]],
    monthly_harness: Mapping[str, Counter[str]],
    monthly_family: Mapping[str, Counter[str]],
    harness_aggs: Mapping[str, Mapping[str, Any]],
    project_sessions: Counter[str],
    project_dates: Mapping[str, set[date]],
    one_session_graveyard: int,
    projects_mode: str,
    public_repos_out: list[dict[str, Any]],
    local_projects_out: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Pre-compute cross-harness behavioral receipts for Year-End Letters and narratives."""
    period_end_date = sorted_dates[-1] if sorted_dates else None

    h1_sessions: int | None = None
    h2_sessions: int | None = None
    if target_year is not None:
        h1_sessions = sum(
            int(b["sessions"]) for m_str, b in monthly_buckets.items() if int(m_str.split("-")[1]) <= 6
        )
        h2_sessions = sum(
            int(b["sessions"]) for m_str, b in monthly_buckets.items() if int(m_str.split("-")[1]) >= 7
        )

    busiest_month = None
    quietest_active_month = None
    if monthly_out:
        bm = max(monthly_out, key=lambda m: (m["sessions"], m["active_days"], m["month"]))
        busiest_month = {"month": bm["month"], "sessions": bm["sessions"], "active_days": bm["active_days"]}
    if len(monthly_out) >= 2:
        qm = min(monthly_out, key=lambda m: (m["sessions"], m["active_days"], m["month"]))
        quietest_active_month = {"month": qm["month"], "sessions": qm["sessions"], "active_days": qm["active_days"]}

    harness_display_map = {h: str(ha["display_name"]) for h, ha in harness_aggs.items()}
    harness_dynasties = _collapse_monthly_leaders(
        monthly_harness,
        "harness",
        display_fn=lambda h: harness_display_map.get(h, h),
    )
    model_dynasties = _collapse_monthly_leaders(monthly_family, "family")

    abandoned_harnesses: list[dict[str, Any]] = []
    if period_end_date is not None:
        for h_id, ha in harness_aggs.items():
            dates = ha.get("dates")
            if not dates or ha["sessions"] < ABANDONED_HARNESS_MIN_SESSIONS:
                continue
            last_d = max(dates)
            silent_days = (period_end_date - last_d).days
            if silent_days >= ABANDONED_HARNESS_SILENT_DAYS:
                abandoned_harnesses.append(
                    {
                        "harness": h_id,
                        "display_name": ha["display_name"],
                        "sessions": ha["sessions"],
                        "first_date": min(dates).isoformat(),
                        "last_date": last_d.isoformat(),
                        "silent_days_before_period_end": silent_days,
                    }
                )
        abandoned_harnesses.sort(key=lambda x: (-x["sessions"], x["last_date"], x["harness"]))
        abandoned_harnesses = abandoned_harnesses[:MAX_ABANDONED_HARNESSES]

    abandoned_project_count = 0
    longest_span_days: int | None = None
    for phash, dates in project_dates.items():
        if not dates:
            continue
        first_d = min(dates)
        last_d = max(dates)
        span = (last_d - first_d).days + 1
        if longest_span_days is None or span > longest_span_days:
            longest_span_days = span
        if (
            period_end_date is not None
            and project_sessions.get(phash, 0) >= ABANDONED_PROJECT_MIN_SESSIONS
            and (period_end_date - last_d).days >= ABANDONED_PROJECT_SILENT_DAYS
        ):
            abandoned_project_count += 1

    disclosed_pool: list[tuple[str, dict[str, Any]]] = []
    if projects_mode == "all" and local_projects_out:
        disclosed_pool = [(p["name"], p) for p in local_projects_out]
    elif projects_mode == "public-github" and public_repos_out:
        disclosed_pool = [(r["repo"], r) for r in public_repos_out]

    named_abandoned: list[dict[str, Any]] = []
    named_longest_running: list[dict[str, Any]] = []
    for name, item in disclosed_pool:
        first_iso = item.get("first_date")
        last_iso = item.get("last_date")
        if not first_iso or not last_iso:
            continue
        first_d = date.fromisoformat(first_iso)
        last_d = date.fromisoformat(last_iso)
        span = (last_d - first_d).days + 1
        if (
            period_end_date is not None
            and item["sessions"] >= ABANDONED_PROJECT_MIN_SESSIONS
            and (period_end_date - last_d).days >= ABANDONED_PROJECT_SILENT_DAYS
        ):
            named_abandoned.append(
                {
                    "name": name,
                    "sessions": item["sessions"],
                    "active_days": item["active_days"],
                    "first_date": first_iso,
                    "last_date": last_iso,
                    "silent_days_before_period_end": (period_end_date - last_d).days,
                }
            )
        if item["active_days"] >= 2:
            named_longest_running.append(
                {
                    "name": name,
                    "sessions": item["sessions"],
                    "active_days": item["active_days"],
                    "first_date": first_iso,
                    "last_date": last_iso,
                    "span_days": span,
                }
            )

    named_abandoned.sort(key=lambda x: (-x["sessions"], x["last_date"], x["name"]))
    named_longest_running.sort(key=lambda x: (-x["span_days"], -x["sessions"], x["name"]))

    return {
        "period_span": {
            "first_active_date": period_start,
            "last_active_date": period_end,
            "h1_sessions": h1_sessions,
            "h2_sessions": h2_sessions,
            "busiest_month": busiest_month,
            "quietest_active_month": quietest_active_month,
        },
        "harness_shifts": {
            "dynasties": harness_dynasties,
            "dynasty_changes": max(0, len(harness_dynasties) - 1),
            "abandoned_harnesses": abandoned_harnesses,
        },
        "model_shifts": {
            "dynasties": model_dynasties,
            "dynasty_changes": max(0, len(model_dynasties) - 1),
        },
        "project_lifecycles": {
            "one_session_graveyard": one_session_graveyard,
            "abandoned_count": abandoned_project_count,
            "longest_running_span_days": longest_span_days,
            "named_abandoned": named_abandoned[:MAX_NAMED_ABANDONED_PROJECTS],
            "named_longest_running": named_longest_running[:MAX_NAMED_LONGEST_PROJECTS],
        },
    }


def _creative_seed(*, period_start: str | None, sessions: int, tokens_total: int | None) -> dict[str, int]:
    """Stable per-user dice roll so different users land on different visual worlds."""
    raw = f"{period_start}|{sessions}|{tokens_total}".encode("utf-8")
    h = int(hashlib.sha256(raw).hexdigest()[:12], 16)
    return {
        "motif": h % CREATIVE_MOTIF_COUNT + 1,
        "alt_motif": (h // CREATIVE_MOTIF_COUNT) % CREATIVE_MOTIF_COUNT + 1,
        "transition": (h // (CREATIVE_MOTIF_COUNT**2)) % CREATIVE_TRANSITION_COUNT + 1,
        "hue": (h // (CREATIVE_MOTIF_COUNT**2 * CREATIVE_TRANSITION_COUNT)) % 360,
    }


def build_stats(
    all_sessions: list[SessionRecord],
    sources_discovered: list[dict[str, Any]],
    *,
    target_year: int | None,
    platform_name: str,
    local_tz: tzinfo,
    now_utc: datetime | None = None,
    offline: bool = False,
    http_fetch: HttpFetchFn | None = None,
    scope: str = "metadata",
    projects_mode: str = "public-github",
    highlight_chars: int = MAX_SNIPPET_CHARS,
    highlights_per_month: int = HIGHLIGHTS_PER_MONTH,
    include_letter_dossier: bool = False,
) -> dict[str, Any]:
    if scope not in VALID_SCOPES:
        raise ValueError(f"Invalid scope '{scope}': expected one of {VALID_SCOPES}")
    if projects_mode not in VALID_PROJECTS_MODES:
        raise ValueError(f"Invalid projects_mode '{projects_mode}': expected one of {VALID_PROJECTS_MODES}")
    _validate_highlight_options(highlight_chars, highlights_per_month)
    now = now_utc or datetime.now(timezone.utc)
    today_local = now.astimezone(local_tz).date()

    # Format timezone offset cleanly
    offset = now.astimezone(local_tz).utcoffset() or timedelta(0)
    total_mins = int(offset.total_seconds() // 60)
    sign = "+" if total_mins >= 0 else "-"
    abs_mins = abs(total_mins)
    tz_label = f"UTC{sign}{abs_mins // 60:02d}:{abs_mins % 60:02d}"

    matched: list[SessionRecord] = []
    for s in all_sessions:
        anchor = s.started_at or s.ended_at
        if anchor is None:
            continue
        local_dt = anchor.astimezone(local_tz)
        if target_year is not None and local_dt.year != target_year:
            continue
        matched.append(s)

    # Update sessions_matched counts per harness in sources_discovered
    matched_by_harness = Counter(s.harness for s in matched)
    for src in sources_discovered:
        src["sessions_matched"] = matched_by_harness.get(src["harness"], 0)

    # Fail-closed unauthenticated verification of candidate public GitHub repos
    if projects_mode == "none":
        verified_public_repos: dict[str, dict[str, Any]] = {}
    else:
        candidate_repo_counts: Counter[str] = Counter(s.candidate_repo for s in matched if s.candidate_repo)
        verified_public_repos = verify_public_github_repos(
            candidate_repo_counts,
            offline=offline,
            http_fetch=http_fetch,
        )
    public_project_hashes: set[str] = set()
    public_repo_aggs: dict[str, dict[str, Any]] = {}
    local_project_aggs: dict[str, dict[str, Any]] = {}

    # Totals & accumulators
    total_tokens = TokenUsage()
    sessions_with_usage = 0
    sessions_with_turns = 0
    total_user_turns = 0
    total_assistant_turns = 0
    total_duration = 0.0
    sessions_with_duration = 0
    total_usd = 0.0
    priced_usage_sessions = 0

    active_dates_set: set[date] = set()
    monthly_buckets: dict[str, dict[str, Any]] = {}
    daily_buckets: dict[str, dict[str, Any]] = {}
    weekday_buckets = [
        {"weekday": WEEKDAY_NAMES[i], "weekday_index": i, "sessions": 0, "turns": 0, "_has_turns": False, "tokens": TokenUsage()}
        for i in range(7)
    ]
    hourly_buckets = [
        {"hour": h, "sessions": 0, "turns": 0, "_has_turns": False, "tokens": TokenUsage()}
        for h in range(24)
    ]

    harness_aggs: dict[str, dict[str, Any]] = {}
    model_aggs: dict[str, dict[str, Any]] = {}
    model_case_map: dict[str, str] = {}
    family_aggs: dict[str, dict[str, Any]] = {}
    monthly_family: dict[str, Counter[str]] = defaultdict(Counter)
    monthly_harness: dict[str, Counter[str]] = defaultdict(Counter)
    monthly_model: dict[str, Counter[str]] = defaultdict(Counter)
    tool_counts: Counter[str] = Counter()
    project_sessions: Counter[str] = Counter()
    project_dates: dict[str, set[date]] = defaultdict(set)
    sessions_with_project = 0

    # Outliers & marathons
    marathon_over_1h = 0
    marathon_over_3h = 0
    longest_session: tuple[float, SessionRecord] | None = None
    latest_night: tuple[tuple[int, int], str, str, str, int, int] | None = None
    earliest_morning: tuple[tuple[int, int], str, str, str] | None = None
    max_tokens_sess: tuple[int, str, str, str | None] | None = None
    max_turns_sess: tuple[int, str, str] | None = None
    weekend_sessions = 0
    night_owl_sessions = 0
    early_bird_sessions = 0

    for s in matched:
        anchor = (s.started_at or s.ended_at).astimezone(local_tz)  # type: ignore[union-attr]
        d_obj = anchor.date()
        d_str = d_obj.isoformat()
        m_str = anchor.strftime("%Y-%m")
        wd_idx = anchor.weekday()
        hr = anchor.hour
        mn = anchor.minute
        t_label = f"{hr:02d}:{mn:02d}"

        active_dates_set.add(d_obj)
        if wd_idx >= 5:
            weekend_sessions += 1
        if hr >= 22 or hr <= 4:
            night_owl_sessions += 1
        if 5 <= hr <= 8:
            early_bird_sessions += 1

        if hr >= NIGHT_START_HOUR or hr <= NIGHT_END_HOUR:
            logical_hr = hr + 24 if hr <= NIGHT_END_HOUR else hr
            night_key = (logical_hr, mn)
            if latest_night is None or night_key > latest_night[0]:
                latest_night = (night_key, t_label, d_str, s.harness, hr, mn)

        if MORNING_START_HOUR <= hr <= MORNING_END_HOUR:
            morn_key = (hr, mn)
            if earliest_morning is None or morn_key < earliest_morning[0]:
                earliest_morning = (morn_key, t_label, d_str, s.harness)

        sturns = s.total_turns
        if sturns is not None:
            sessions_with_turns += 1
            total_user_turns += s.user_turns
            total_assistant_turns += s.assistant_turns
            if max_turns_sess is None or sturns > max_turns_sess[0]:
                max_turns_sess = (sturns, d_str, s.harness)

        dur = s.duration_minutes()
        if dur is not None:
            sessions_with_duration += 1
            total_duration += dur
            if dur >= 60.0:
                marathon_over_1h += 1
            if dur >= 180.0:
                marathon_over_3h += 1
            if longest_session is None or dur > longest_session[0]:
                longest_session = (dur, s)

        if s.tokens.has_usage:
            sessions_with_usage += 1
            total_tokens.merge(s.tokens)
            primary_m = (
                max(s.model_tokens.items(), key=lambda kv: kv[1].total)[0]
                if s.model_tokens
                else (s.model_turns.most_common(1)[0][0] if s.model_turns else None)
            )
            if max_tokens_sess is None or s.tokens.total > max_tokens_sess[0]:
                max_tokens_sess = (s.tokens.total, d_str, s.harness, primary_m)

        s_usd = estimate_session_usd(s)
        if s_usd is not None:
            total_usd += s_usd
            if s.tokens.has_usage:
                priced_usage_sessions += 1

        # Temporal buckets
        mb = monthly_buckets.setdefault(
            m_str,
            {"month": m_str, "sessions": 0, "turns": 0, "_has_turns": False, "dates": set(), "tokens": TokenUsage(), "usd": 0.0, "has_usd": False},
        )
        mb["sessions"] += 1
        mb["dates"].add(d_obj)
        if sturns is not None:
            mb["turns"] += sturns
            mb["_has_turns"] = True
        mb["tokens"].merge(s.tokens)
        if s_usd is not None:
            mb["usd"] += s_usd
            mb["has_usd"] = True

        db = daily_buckets.setdefault(
            d_str,
            {"date": d_str, "sessions": 0, "turns": 0, "_has_turns": False, "tokens": TokenUsage()},
        )
        db["sessions"] += 1
        if sturns is not None:
            db["turns"] += sturns
            db["_has_turns"] = True
        db["tokens"].merge(s.tokens)

        wb = weekday_buckets[wd_idx]
        wb["sessions"] += 1
        if sturns is not None:
            wb["turns"] += sturns
            wb["_has_turns"] = True
        wb["tokens"].merge(s.tokens)

        hb = hourly_buckets[hr]
        hb["sessions"] += 1
        if sturns is not None:
            hb["turns"] += sturns
            hb["_has_turns"] = True
        hb["tokens"].merge(s.tokens)

        # Harness aggregation
        ha = harness_aggs.setdefault(
            s.harness,
            {
                "harness": s.harness,
                "display_name": ADAPTER_REGISTRY[s.harness].display_name if s.harness in ADAPTER_REGISTRY else s.harness,
                "sessions": 0,
                "turns": 0,
                "has_turns": False,
                "dates": set(),
                "tokens": TokenUsage(),
                "usd": 0.0,
                "has_usd": False,
                "models": defaultdict(lambda: {"sessions": 0, "tokens": TokenUsage()}),
            },
        )
        ha["sessions"] += 1
        ha["dates"].add(d_obj)
        if sturns is not None:
            ha["turns"] += sturns
            ha["has_turns"] = True
        ha["tokens"].merge(s.tokens)
        if s_usd is not None:
            ha["usd"] += s_usd
            ha["has_usd"] = True
        monthly_harness[m_str][s.harness] += 1

        # Models aggregation (raw spellings merged case-insensitively so keys never collide)
        session_model_keys: dict[str, list[str]] = {}
        for raw_m in sorted(set(s.model_tokens.keys()) | set(s.model_turns.keys())):
            key = model_case_map.setdefault(raw_m.lower(), raw_m)
            session_model_keys.setdefault(key, []).append(raw_m)
        session_families: set[str] = set()
        for mname, raw_names in session_model_keys.items():
            monthly_model[m_str][mname] += 1
            hm = ha["models"][mname]
            hm["sessions"] += 1
            ma = model_aggs.setdefault(
                mname,
                {
                    "model": mname,
                    "provider": infer_provider(mname),
                    "sessions": 0,
                    "turns": 0,
                    "has_turns": False,
                    "tokens": TokenUsage(),
                    "usd": 0.0,
                    "has_usd": False,
                },
            )
            ma["sessions"] += 1
            fam = canonical_model_family(mname)
            fa = family_aggs.setdefault(
                fam,
                {"family": fam, "provider": infer_provider(fam) or infer_provider(mname), "sessions": 0, "tokens": TokenUsage(), "variants": Counter()},
            )
            fa["variants"][mname] += 1
            if fam not in session_families:
                session_families.add(fam)
                fa["sessions"] += 1
                monthly_family[m_str][fam] += 1
            for raw_m in raw_names:
                if raw_m in s.model_turns and s.model_turns[raw_m] > 0:
                    ma["turns"] += s.model_turns[raw_m]
                    ma["has_turns"] = True
                if raw_m in s.model_tokens:
                    mt = s.model_tokens[raw_m]
                    hm["tokens"].merge(mt)
                    ma["tokens"].merge(mt)
                    fa["tokens"].merge(mt)
                    musd = estimate_usage_usd(raw_m, mt)
                    if musd is not None:
                        ma["usd"] += musd
                        ma["has_usd"] = True

        # Tools & projects
        tool_counts.update(s.tools)
        if s.project_hash:
            sessions_with_project += 1
            project_sessions[s.project_hash] += 1
            project_dates[s.project_hash].add(d_obj)
        if s.candidate_repo:
            v_info = verified_public_repos.get(s.candidate_repo.lower())
            if v_info is not None:
                if s.project_hash:
                    public_project_hashes.add(s.project_hash)
                rkey = v_info["repo"].lower()
                ra = public_repo_aggs.setdefault(
                    rkey,
                    {
                        "info": v_info,
                        "sessions": 0,
                        "turns": 0,
                        "has_turns": False,
                        "dates": set(),
                        "tokens": TokenUsage(),
                        "harnesses": set(),
                    },
                )
                ra["sessions"] += 1
                ra["dates"].add(d_obj)
                ra["harnesses"].add(s.harness)
                if sturns is not None:
                    ra["turns"] += sturns
                    ra["has_turns"] = True
                ra["tokens"].merge(s.tokens)

        if projects_mode == "all" and s.project_hash:
            lp = local_project_aggs.setdefault(
                s.project_hash,
                {
                    "name": None,
                    "sessions": 0,
                    "turns": 0,
                    "has_turns": False,
                    "dates": set(),
                    "tokens": TokenUsage(),
                    "harnesses": set(),
                },
            )
            if lp["name"] is None:
                if s.project_name:
                    lp["name"] = s.project_name
                elif s.candidate_repo and s.candidate_repo.lower() in verified_public_repos:
                    lp["name"] = verified_public_repos[s.candidate_repo.lower()]["repo"].split("/", 1)[-1]
            lp["sessions"] += 1
            lp["dates"].add(d_obj)
            lp["harnesses"].add(s.harness)
            if sturns is not None:
                lp["turns"] += sturns
                lp["has_turns"] = True
            lp["tokens"].merge(s.tokens)

    sorted_dates = sorted(active_dates_set)
    period_start = sorted_dates[0].isoformat() if sorted_dates else None
    period_end = sorted_dates[-1].isoformat() if sorted_dates else None

    cache_denom = total_tokens.input + total_tokens.cache_read
    cache_hit_ratio = (
        round(total_tokens.cache_read / cache_denom, 4)
        if sessions_with_usage > 0 and cache_denom > 0
        else None
    )

    est_usd_global = _round_usd(total_usd) if priced_usage_sessions > 0 else None
    est_usd_cov = (
        round((priced_usage_sessions / sessions_with_usage) * 100.0, 1)
        if sessions_with_usage > 0
        else None
    )

    monthly_out = [
        {
            "month": m_str,
            "sessions": b["sessions"],
            "turns": b["turns"] if b["_has_turns"] else None,
            "active_days": len(b["dates"]),
            "tokens_total": b["tokens"].total if b["tokens"].has_usage else None,
            "estimated_api_usd": _round_usd(b["usd"]) if b["has_usd"] else None,
        }
        for m_str, b in sorted(monthly_buckets.items())
    ]

    daily_out = [
        {
            "date": d_str,
            "sessions": b["sessions"],
            "turns": b["turns"] if b["_has_turns"] else None,
            "tokens_total": b["tokens"].total if b["tokens"].has_usage else None,
        }
        for d_str, b in sorted(daily_buckets.items())
    ]

    weekday_out = [
        {
            "weekday": b["weekday"],
            "weekday_index": b["weekday_index"],
            "sessions": b["sessions"],
            "turns": b["turns"] if b["_has_turns"] else None,
            "tokens_total": b["tokens"].total if b["tokens"].has_usage else None,
        }
        for b in weekday_buckets
    ]

    hourly_out = [
        {
            "hour": b["hour"],
            "sessions": b["sessions"],
            "turns": b["turns"] if b["_has_turns"] else None,
            "tokens_total": b["tokens"].total if b["tokens"].has_usage else None,
        }
        for b in hourly_buckets
    ]

    peak_day = None
    if daily_out:
        best_d = max(daily_out, key=lambda x: (x["sessions"], x["tokens_total"] or 0, x["turns"] or 0))
        peak_day = dict(best_d)

    total_sess_cnt = len(matched)
    harness_breakdown = []
    for ha in sorted(harness_aggs.values(), key=lambda x: (-x["sessions"], x["harness"])):
        top_models = [
            {
                "model": mname,
                "sessions": md["sessions"],
                "tokens_total": md["tokens"].total if md["tokens"].has_usage else None,
            }
            for mname, md in sorted(
                ha["models"].items(),
                key=lambda kv: (-(kv[1]["tokens"].total if kv[1]["tokens"].has_usage else 0), -kv[1]["sessions"], kv[0]),
            )[:5]
        ]
        harness_breakdown.append(
            {
                "harness": ha["harness"],
                "display_name": ha["display_name"],
                "sessions": ha["sessions"],
                "turns": ha["turns"] if ha["has_turns"] else None,
                "active_days": len(ha["dates"]),
                "share_sessions_pct": round((ha["sessions"] / total_sess_cnt) * 100.0, 1) if total_sess_cnt else 0.0,
                "tokens": _tokens_dict(ha["tokens"]),
                "estimated_api_usd": _round_usd(ha["usd"]) if ha["has_usd"] else None,
                "top_models": top_models,
            }
        )

    model_breakdown = [
        {
            "model": ma["model"],
            "provider": ma["provider"],
            "sessions": ma["sessions"],
            "turns": ma["turns"] if ma["has_turns"] else None,
            "tokens": _tokens_dict(ma["tokens"]),
            "estimated_api_usd": _round_usd(ma["usd"]) if ma["has_usd"] else None,
        }
        for ma in sorted(
            model_aggs.values(),
            key=lambda x: (-(x["tokens"].total if x["tokens"].has_usage else 0), -x["sessions"], x["model"]),
        )
    ]

    total_tool_calls = sum(tool_counts.values())
    top_tools = [
        {
            "name": name,
            "calls": cnt,
            "share_pct": round((cnt / total_tool_calls) * 100.0, 1) if total_tool_calls else 0.0,
        }
        for name, cnt in tool_counts.most_common(25)
    ]

    # Anonymized project distribution buckets (never emit hashes/names/paths)
    buckets = {"1_session": 0, "2_to_5_sessions": 0, "6_to_20_sessions": 0, "21_plus_sessions": 0}
    for cnt in project_sessions.values():
        if cnt == 1:
            buckets["1_session"] += 1
        elif cnt <= 5:
            buckets["2_to_5_sessions"] += 1
        elif cnt <= 20:
            buckets["6_to_20_sessions"] += 1
        else:
            buckets["21_plus_sessions"] += 1

    sorted_proj_counts = sorted(project_sessions.values(), reverse=True)
    top_1_share = (
        round((sorted_proj_counts[0] / sessions_with_project) * 100.0, 1)
        if sessions_with_project and sorted_proj_counts
        else None
    )
    top_3_share = (
        round((sum(sorted_proj_counts[:3]) / sessions_with_project) * 100.0, 1)
        if sessions_with_project and sorted_proj_counts
        else None
    )

    public_repos_out = [
        {
            "repo": ra["info"]["repo"],
            "url": ra["info"]["url"],
            "sessions": ra["sessions"],
            "turns": ra["turns"] if ra["has_turns"] else None,
            "active_days": len(ra["dates"]),
            "first_date": min(ra["dates"]).isoformat() if ra["dates"] else None,
            "last_date": max(ra["dates"]).isoformat() if ra["dates"] else None,
            "tokens_total": ra["tokens"].total if ra["tokens"].has_usage else None,
            "harnesses": sorted(ra["harnesses"]),
            "language": ra["info"]["language"],
            "stars": ra["info"]["stars"],
        }
        for ra in sorted(
            public_repo_aggs.values(),
            key=lambda x: (
                -x["sessions"],
                -(x["tokens"].total if x["tokens"].has_usage else 0),
                x["info"]["repo"],
            ),
        )
    ]
    # public_github_count tracks unique verified public GitHub repos (== len(public_repos_out));
    # public_github_workspaces tracks unique local project/workspace hashes mapped to them,
    # so public_github_workspaces + private_or_local_count == unique_count.
    public_github_workspaces = len(public_project_hashes)
    public_github_count = len(public_repos_out)
    private_or_local_count = max(0, len(project_sessions) - public_github_workspaces)

    local_projects_out: list[dict[str, Any]] | None = None
    if projects_mode == "all":
        local_projects_out = [
            {
                "name": lp["name"],
                "sessions": lp["sessions"],
                "turns": lp["turns"] if lp["has_turns"] else None,
                "active_days": len(lp["dates"]),
                "first_date": min(lp["dates"]).isoformat() if lp["dates"] else None,
                "last_date": max(lp["dates"]).isoformat() if lp["dates"] else None,
                "tokens_total": lp["tokens"].total if lp["tokens"].has_usage else None,
                "harnesses": sorted(lp["harnesses"]),
                "is_public_github": phash in public_project_hashes,
            }
            for phash, lp in sorted(
                ((k, v) for k, v in local_project_aggs.items() if v["name"]),
                key=lambda kv: (
                    -kv[1]["sessions"],
                    -(kv[1]["tokens"].total if kv[1]["tokens"].has_usage else 0),
                    kv[1]["name"],
                ),
            )[:MAX_LOCAL_PROJECTS]
        ]

    prompt_insights_out: dict[str, Any] | None = None
    session_highlights_out: list[dict[str, Any]] | None = None
    letter_dossier_out: dict[str, Any] | None = None
    if scope in ("prompts", "deep"):
        all_scrubbed_prompts = [p for s in matched if not s.is_automated_session for p in s.user_prompts]
        prompt_insights_out = _compute_prompt_insights(all_scrubbed_prompts)
    if scope == "deep":
        human_sessions = [s for s in matched if not s.is_automated_session]
        session_highlights_out = _build_session_highlights(
            human_sessions,
            local_tz,
            max_snippet_chars=highlight_chars,
            highlights_per_month=highlights_per_month,
        )

        def _disclosed_project_for_session(s: SessionRecord) -> str | None:
            if projects_mode == "all":
                if s.project_name:
                    return s.project_name
                if s.candidate_repo and s.candidate_repo.lower() in verified_public_repos:
                    return verified_public_repos[s.candidate_repo.lower()]["repo"].split("/", 1)[-1]
                return None
            if projects_mode == "public-github":
                if s.candidate_repo and s.candidate_repo.lower() in verified_public_repos:
                    return verified_public_repos[s.candidate_repo.lower()]["repo"]
                return None
            return None

        if include_letter_dossier:
            letter_dossier_out = _build_letter_dossier(
                human_sessions,
                local_tz,
                disclosed_project_fn=_disclosed_project_for_session,
                snippet_chars=max(highlight_chars, LETTER_SNIPPET_CHARS),
            )

    busiest_hour = max(hourly_out, key=lambda h: (h["sessions"], h["tokens_total"] or 0)) if total_sess_cnt else None
    busiest_weekday = max(weekday_out, key=lambda w: (w["sessions"], w["tokens_total"] or 0)) if total_sess_cnt else None

    total_turns_val = (total_user_turns + total_assistant_turns) if sessions_with_turns > 0 else None

    family_token_sum = sum(fa["tokens"].total for fa in family_aggs.values() if fa["tokens"].has_usage)
    family_breakdown = [
        {
            "family": fa["family"],
            "provider": fa["provider"],
            "sessions": fa["sessions"],
            "share_sessions_pct": round((fa["sessions"] / total_sess_cnt) * 100.0, 1) if total_sess_cnt else 0.0,
            "tokens_total": fa["tokens"].total if fa["tokens"].has_usage else None,
            "share_tokens_pct": (
                round((fa["tokens"].total / family_token_sum) * 100.0, 1)
                if fa["tokens"].has_usage and family_token_sum
                else None
            ),
            "variants": [name for name, _ in fa["variants"].most_common(8)],
        }
        for fa in sorted(
            family_aggs.values(),
            key=lambda x: (-(x["tokens"].total if x["tokens"].has_usage else 0), -x["sessions"], x["family"]),
        )
    ]

    activity = _analyze_activity_timeline(matched, local_tz)
    streaks = _compute_streaks(sorted_dates, target_year=target_year, today=today_local)
    tokens_total_val = total_tokens.total if sessions_with_usage > 0 else None
    peak_conc = (activity["peak_concurrency"] or {}).get("agents") or 0
    top_harness = harness_breakdown[0] if harness_breakdown else None
    top_family = family_breakdown[0] if family_breakdown else None

    caveats: list[str] = []
    if est_usd_global is not None and (est_usd_cov or 0) < 100:
        caveats.append(
            f"estimated_api_usd only prices {est_usd_cov}% of sessions with token usage; present it as a lower bound ('at least')."
        )
    if activity["parallelism_ratio"] and activity["parallelism_ratio"] > 1.2:
        caveats.append(
            "agent_hours sums parallel sessions; use wall_clock_hours for 'time you spent' claims and agent_hours for 'work your agents did'."
        )
    caveats.append(
        "fun_outliers.latest_night_session and earliest_morning_session are usually on different dates; "
        "only temporal.activity.shortest_sleep describes a single real night."
    )
    tokens_fresh_val = (
        total_tokens.input + total_tokens.output + total_tokens.cache_write if sessions_with_usage > 0 else None
    )
    if tokens_total_val and tokens_fresh_val is not None and total_tokens.cache_read > 0.5 * tokens_total_val:
        caveats.append(
            f"{round(total_tokens.cache_read / tokens_total_val * 100)}% of tokens_total is cache re-reads; "
            "use tokens_fresh (input + output + cache_write) for human-scale conversions like novels or books."
        )
    if activity["shortest_sleep"] or activity["nights_active_at_4am"]:
        caveats.append(
            "shortest_sleep and nights_active_at_4am measure when ALL agents were quiet/active, including background "
            "runs; phrase them as 'your agents rested only N minutes', not as proof the user stayed awake."
        )
    if project_sessions:
        caveats.append(
            "projects: public_github_count counts repos, while public_github_workspaces + private_or_local_count "
            "= unique_count counts local workspaces; never add public_github_count to private_or_local_count."
        )
    if prompt_insights_out and prompt_insights_out.get("max_chars_is_paste"):
        caveats.append(
            f"prompt_insights.max_chars is a pasted blob (> {LONG_PASTE_CHARS} chars), not typed text; "
            "use p95_chars for 'longest prompt' jokes, or joke about pasting."
        )

    narrative_receipts = _build_narrative_receipts(
        target_year=target_year,
        period_start=period_start,
        period_end=period_end,
        sorted_dates=sorted_dates,
        monthly_out=monthly_out,
        monthly_buckets=monthly_buckets,
        monthly_harness=monthly_harness,
        monthly_family=monthly_family,
        harness_aggs=harness_aggs,
        project_sessions=project_sessions,
        project_dates=project_dates,
        one_session_graveyard=buckets["1_session"],
        projects_mode=projects_mode,
        public_repos_out=public_repos_out,
        local_projects_out=local_projects_out,
    )

    headline = {
        "year": target_year,
        "sessions": total_sess_cnt,
        "active_days": len(sorted_dates),
        "tokens_total": tokens_total_val,
        "tokens_fresh": tokens_fresh_val,
        "agent_hours": activity["agent_hours"],
        "wall_clock_hours": activity["wall_clock_hours"],
        "parallelism_ratio": activity["parallelism_ratio"],
        "peak_concurrent_agents": activity["peak_concurrency"],
        "longest_streak_days": streaks["longest_days"],
        "peak_day": {"date": peak_day["date"], "sessions": peak_day["sessions"]} if peak_day else None,
        "latest_night": {"time_label": latest_night[1], "date": latest_night[2]} if latest_night else None,
        "shortest_sleep": activity["shortest_sleep"],
        "nights_active_at_4am": activity["nights_active_at_4am"],
        "longest_continuous_minutes": (activity["longest_continuous"] or {}).get("minutes"),
        "harnesses_used": len(harness_breakdown),
        "top_harness": (
            {"name": top_harness["display_name"], "share_sessions_pct": top_harness["share_sessions_pct"]}
            if top_harness
            else None
        ),
        "model_families_used": len(family_breakdown),
        "top_model_family": (
            {
                "family": top_family["family"],
                "share_tokens_pct": top_family["share_tokens_pct"],
                "share_sessions_pct": top_family["share_sessions_pct"],
            }
            if top_family
            else None
        ),
        "estimated_api_usd": (
            {
                "value": est_usd_global,
                "coverage_pct": est_usd_cov,
                "is_lower_bound": (est_usd_cov or 0) < 100,
            }
            if est_usd_global is not None
            else None
        ),
        "year_signature": _compute_year_signature(
            tokens_total=tokens_total_val,
            sessions=total_sess_cnt,
            active_days=len(sorted_dates),
            longest_streak=streaks["longest_days"],
            peak_concurrency=peak_conc,
            parallelism_ratio=activity["parallelism_ratio"],
            harness_count=len(harness_breakdown),
            model_family_count=len(family_breakdown),
        ),
        "creative_seed": _creative_seed(
            period_start=period_start, sessions=total_sess_cnt, tokens_total=tokens_total_val
        ),
        "caveats": caveats,
    }
    return {
        "meta": {
            "schema_version": SCHEMA_VERSION,
            "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "collector_version": COLLECTOR_VERSION,
            "platform": platform_name,
            "timezone": tz_label,
            "coverage": {
                "year": target_year,
                "mode": "year" if target_year is not None else "all_time",
                "period_start": period_start,
                "period_end": period_end,
            },
            "sources_discovered": sources_discovered,
            "privacy_guarantees": {
                "scope": scope,
                "projects_mode": projects_mode,
                "content_stripped": scope == "metadata",
                "secrets_redacted": True,
                "paths_anonymized": True,
                "private_project_names_omitted": projects_mode != "all",
                "public_github_only": projects_mode == "public-github",
                "offline_mode": offline,
            },
        },
        "headline": headline,
        "totals": {
            "sessions": total_sess_cnt,
            "turns": total_turns_val,
            "user_turns": total_user_turns if sessions_with_turns > 0 else None,
            "assistant_turns": total_assistant_turns if sessions_with_turns > 0 else None,
            "active_days": len(sorted_dates),
            "total_duration_minutes": round(total_duration, 1) if sessions_with_duration > 0 else None,
            "agent_hours": activity["agent_hours"],
            "wall_clock_hours": activity["wall_clock_hours"],
            "tokens": {
                **_tokens_dict(total_tokens),
                "sessions_with_usage": sessions_with_usage,
            },
            "cache_hit_ratio": cache_hit_ratio,
            "estimated_api_usd": est_usd_global,
            "estimated_api_usd_coverage_pct": est_usd_cov,
        },
        "temporal": {
            "monthly": monthly_out,
            "daily_heatmap": daily_out,
            "weekday": weekday_out,
            "hourly_24h": hourly_out,
            "streaks": streaks,
            "activity": activity,
            "peak_day": peak_day,
            "latest_night_hour": (
                {
                    "hour": latest_night[4],
                    "minute": latest_night[5],
                    "time_label": latest_night[1],
                    "date": latest_night[2],
                    "harness": latest_night[3],
                }
                if latest_night
                else None
            ),
            "marathon_sessions": {
                "count_over_1h": marathon_over_1h,
                "count_over_3h": marathon_over_3h,
                "longest_minutes": round(longest_session[0], 1) if longest_session else None,
                "longest_harness": longest_session[1].harness if longest_session else None,
                "longest_date": (longest_session[1].started_at or longest_session[1].ended_at).astimezone(local_tz).date().isoformat()
                if longest_session and (longest_session[1].started_at or longest_session[1].ended_at)
                else None,
                "longest_turns": longest_session[1].total_turns if longest_session else None,
            },
        },
        "harnesses": {
            "breakdown": harness_breakdown,
            "monthly_evolution": [
                {"month": m, "by_harness": dict(sorted(c.items()))}
                for m, c in sorted(monthly_harness.items())
            ],
        },
        "models": {
            "breakdown": model_breakdown,
            "monthly_evolution": [
                {"month": m, "by_model": dict(sorted(c.items()))}
                for m, c in sorted(monthly_model.items())
            ],
            "family_breakdown": family_breakdown,
            "family_monthly_evolution": [
                {"month": m, "by_family": dict(sorted(c.items()))}
                for m, c in sorted(monthly_family.items())
            ],
        },
        "tools": {
            "total_calls": total_tool_calls if total_tool_calls > 0 else None,
            "unique_tools": len(tool_counts),
            "top_tools": top_tools,
        },
        "projects": {
            "unique_count": len(project_sessions),
            "sessions_with_project": sessions_with_project,
            "public_github_count": public_github_count,
            "public_github_workspaces": public_github_workspaces,
            "private_or_local_count": private_or_local_count,
            "distribution_buckets": buckets,
            "concentration": {
                "top_1_project_share_pct": top_1_share,
                "top_3_projects_share_pct": top_3_share,
            },
            "public_repos": public_repos_out,
            "local_projects": local_projects_out,
        },
        "prompt_insights": prompt_insights_out,
        "session_highlights": session_highlights_out,
        **({"letter_dossier": letter_dossier_out} if include_letter_dossier else {}),
        "narrative_receipts": narrative_receipts,
        "fun_outliers": {
            "earliest_morning_session": (
                {"time_label": earliest_morning[1], "date": earliest_morning[2], "harness": earliest_morning[3]}
                if earliest_morning
                else None
            ),
            "latest_night_session": (
                {"time_label": latest_night[1], "date": latest_night[2], "harness": latest_night[3]}
                if latest_night
                else None
            ),
            "busiest_hour_ever": (
                {"hour": busiest_hour["hour"], "sessions": busiest_hour["sessions"]}
                if busiest_hour and busiest_hour["sessions"] > 0
                else None
            ),
            "busiest_weekday": (
                {"weekday": busiest_weekday["weekday"], "sessions": busiest_weekday["sessions"]}
                if busiest_weekday and busiest_weekday["sessions"] > 0
                else None
            ),
            "single_session_max_tokens": (
                {
                    "tokens_total": max_tokens_sess[0],
                    "date": max_tokens_sess[1],
                    "harness": max_tokens_sess[2],
                    "model": max_tokens_sess[3],
                }
                if max_tokens_sess
                else None
            ),
            "single_session_max_turns": (
                {"turns": max_turns_sess[0], "date": max_turns_sess[1], "harness": max_turns_sess[2]}
                if max_turns_sess
                else None
            ),
            "weekend_share_pct": round((weekend_sessions / total_sess_cnt) * 100.0, 1) if total_sess_cnt else None,
            "night_owl_share_pct": round((night_owl_sessions / total_sess_cnt) * 100.0, 1) if total_sess_cnt else None,
            "early_bird_share_pct": round((early_bird_sessions / total_sess_cnt) * 100.0, 1) if total_sess_cnt else None,
            "tool_calls_per_turn": (
                round(total_tool_calls / total_turns_val, 2)
                if total_tool_calls > 0 and total_turns_val and total_turns_val > 0
                else None
            ),
            "tokens_per_turn": (
                round(total_tokens.total / total_turns_val, 1)
                if sessions_with_usage > 0 and total_turns_val and total_turns_val > 0
                else None
            ),
        },
    }


def detect_platform_name() -> str:
    sys_name = platform.system().lower()
    if sys_name.startswith("win"):
        return "windows"
    if sys_name == "darwin":
        return "macos"
    return "linux"


def collect_all(
    *,
    target_year: int | None,
    sources: list[str] | None = None,
    home: Path | None = None,
    env: Mapping[str, str] | None = None,
    platform_name: str | None = None,
    local_tz: tzinfo | None = None,
    now_utc: datetime | None = None,
    offline: bool = False,
    http_fetch: HttpFetchFn | None = None,
    scope: str = "metadata",
    projects_mode: str = "public-github",
    highlight_chars: int = MAX_SNIPPET_CHARS,
    highlights_per_month: int = HIGHLIGHTS_PER_MONTH,
    profile: str = "full",
) -> dict[str, Any]:
    if scope not in VALID_SCOPES:
        raise ValueError(f"Invalid scope '{scope}': expected one of {VALID_SCOPES}")
    if projects_mode not in VALID_PROJECTS_MODES:
        raise ValueError(f"Invalid projects_mode '{projects_mode}': expected one of {VALID_PROJECTS_MODES}")
    if profile not in VALID_PROFILES:
        raise ValueError(f"Invalid profile '{profile}': expected one of {VALID_PROFILES}")
    _validate_highlight_options(highlight_chars, highlights_per_month)
    resolved_tz = local_tz or datetime.now().astimezone().tzinfo or timezone.utc
    ctx = AdapterContext(
        platform_name=platform_name or detect_platform_name(),
        home=home or Path.home(),
        env=env if env is not None else os.environ,
        hasher=ProjectHasher(),
        local_tz=resolved_tz,
        scope=scope,
        projects_mode=projects_mode,
    )

    if sources is not None:
        selected = [s for s in sources if s in ADAPTER_REGISTRY]
    else:
        selected = [h for h, spec in ADAPTER_REGISTRY.items() if spec.default_enabled]

    all_sessions: list[SessionRecord] = []
    sources_discovered: list[dict[str, Any]] = []

    for harness, spec in ADAPTER_REGISTRY.items():
        if harness not in selected:
            # Record magpie_gateway as skipped_overlap if present on disk and not explicitly selected
            if not spec.default_enabled and sources is None:
                gw_fp = ctx.xdg_config() / "magpie" / "usage.jsonl"
                if gw_fp.is_file():
                    sources_discovered.append(
                        {
                            "harness": harness,
                            "display_name": spec.display_name,
                            "status": "skipped_overlap",
                            "sessions_matched": 0,
                            "sessions_scanned": 0,
                            "files_scanned": 1,
                            "capabilities": dict(spec.capabilities),
                        }
                    )
            continue

        try:
            res = spec.collect_fn(ctx)
        except Exception as exc:  # pragma: no cover - defensive per-adapter isolation
            res = AdapterResult(status=safe_error_label(exc))

        all_sessions.extend(res.sessions)
        sources_discovered.append(
            {
                "harness": harness,
                "display_name": spec.display_name,
                "status": res.status,
                "sessions_matched": 0,
                "sessions_scanned": len(res.sessions),
                "files_scanned": res.files_scanned,
                "capabilities": dict(spec.capabilities),
            }
        )

    stats = build_stats(
        all_sessions,
        sources_discovered,
        target_year=target_year,
        platform_name=ctx.platform_name,
        local_tz=resolved_tz,
        now_utc=now_utc,
        offline=offline,
        http_fetch=http_fetch,
        scope=scope,
        projects_mode=projects_mode,
        highlight_chars=highlight_chars,
        highlights_per_month=highlights_per_month,
        include_letter_dossier=(profile == "letter"),
    )
    if profile == "letter":
        return _build_letter_profile(stats)
    return stats


def resolve_auto_year(today: date) -> int:
    """Year-in-review season: Jan-Feb still recaps the previous year, otherwise the current one."""
    return today.year - 1 if today.month <= 2 else today.year


def _parse_year_arg(raw: str) -> int | None:
    if raw.strip().lower() == "all":
        return None
    if raw.strip().lower() == "auto":
        return resolve_auto_year(datetime.now().astimezone().date())
    try:
        year = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Invalid --year value '{raw}': expected YYYY, 'auto', or 'all'") from exc
    if year < 2020 or year > 2100:
        raise argparse.ArgumentTypeError(f"Year out of supported range: {year}")
    return year


def _bounded_int_arg(low: int, high: int, label: str) -> Callable[[str], int]:
    def _parse(raw: str) -> int:
        try:
            val = int(raw)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(f"Invalid {label} '{raw}': expected integer") from exc
        if val < low or val > high:
            raise argparse.ArgumentTypeError(f"{label} must be between {low} and {high}, got {val}")
        return val

    return _parse


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    default_year = resolve_auto_year(datetime.now().astimezone().date())
    parser = argparse.ArgumentParser(
        prog="collect.py",
        description="Collect local coding-agent session metadata (zero chat content) into stats.json.",
    )
    parser.add_argument(
        "--year",
        type=_parse_year_arg,
        default=default_year,
        help=(
            "Target calendar year in local time, 'auto' (previous year during Jan-Feb, else current), "
            f"or 'all' (default: auto -> {default_year})"
        ),
    )
    parser.add_argument(
        "--output",
        "-o",
        default="-",
        help="Output JSON file path (default: '-' for stdout)",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON output with 2-space indentation",
    )
    parser.add_argument(
        "--sources",
        default=None,
        help="Comma-separated harness IDs to collect (default: all native harnesses; pass 'magpie_gateway' to include gateway)",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Disable unauthenticated public GitHub verification (treat all projects as private/anonymous)",
    )
    parser.add_argument(
        "--scope",
        choices=VALID_SCOPES,
        default="metadata",
        help=(
            "Data collection scope: metadata (default, zero content), prompts (aggregate prompt_insights), "
            f"or deep (adds stratified session_highlights, default <={MAX_SNIPPET_CHARS} chars; configurable via --highlight-chars/--highlights-per-month)"
        ),
    )
    parser.add_argument(
        "--projects",
        choices=VALID_PROJECTS_MODES,
        default="public-github",
        help="Project disclosure mode: public-github (default), none (disable GitHub checks), or all (include local_projects leaf basenames)",
    )
    parser.add_argument(
        "--highlight-chars",
        type=_bounded_int_arg(MIN_SNIPPET_CHARS, MAX_SNIPPET_CHARS_LIMIT, "--highlight-chars"),
        default=MAX_SNIPPET_CHARS,
        help=f"Max characters per scrubbed --scope deep topic snippet ({MIN_SNIPPET_CHARS}-{MAX_SNIPPET_CHARS_LIMIT}, default: {MAX_SNIPPET_CHARS})",
    )
    parser.add_argument(
        "--highlights-per-month",
        type=_bounded_int_arg(MIN_HIGHLIGHTS_PER_MONTH, MAX_HIGHLIGHTS_PER_MONTH_LIMIT, "--highlights-per-month"),
        default=HIGHLIGHTS_PER_MONTH,
        help=f"Max scrubbed --scope deep snippets per month ({MIN_HIGHLIGHTS_PER_MONTH}-{MAX_HIGHLIGHTS_PER_MONTH_LIMIT}, default: {HIGHLIGHTS_PER_MONTH})",
    )
    parser.add_argument(
        "--profile",
        choices=VALID_PROFILES,
        default="full",
        help="Output profile: full (default, complete stats JSON for slide decks) or letter (slim human-first dossier for Year-End Letters, omitting BI audit tables)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    args = parse_args(argv)
    sources_list: list[str] | None = None
    if args.sources is not None:
        raw_sources = [s.strip() for s in args.sources.split(",") if s.strip()]
        unknown = [s for s in raw_sources if s not in ADAPTER_REGISTRY]
        if unknown:
            print(f"Unknown harness source(s): {', '.join(unknown)}", file=sys.stderr)
            return 2
        sources_list = raw_sources

    stats = collect_all(
        target_year=args.year,
        sources=sources_list,
        offline=args.offline,
        scope=args.scope,
        projects_mode=args.projects,
        highlight_chars=args.highlight_chars,
        highlights_per_month=args.highlights_per_month,
        profile=args.profile,
    )
    payload = json.dumps(stats, indent=2 if args.pretty else None, ensure_ascii=False)

    if args.output == "-":
        sys.stdout.write(payload + "\n")
    else:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(payload + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
