import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error
from datetime import datetime, timezone

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import collect  # noqa: E402


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


class CollectTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.appdata = self.home / "AppData" / "Roaming"
        self.local_appdata = self.home / "AppData" / "Local"
        self.xdg_config = self.home / ".config"
        self.xdg_data = self.home / ".local" / "share"
        self.env = {
            "APPDATA": str(self.appdata),
            "LOCALAPPDATA": str(self.local_appdata),
            "XDG_CONFIG_HOME": str(self.xdg_config),
            "XDG_DATA_HOME": str(self.xdg_data),
        }

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run(
        self,
        *,
        year: int | None = 2026,
        sources: list[str] | None = None,
        offline: bool = True,
        http_fetch: collect.HttpFetchFn | None = None,
        scope: str = "metadata",
        projects_mode: str = "public-github",
    ) -> dict:
        return collect.collect_all(
            target_year=year,
            sources=sources,
            home=self.home,
            env=self.env,
            platform_name="windows",
            local_tz=timezone.utc,
            now_utc=datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc),
            offline=offline,
            http_fetch=http_fetch,
            scope=scope,
            projects_mode=projects_mode,
        )

    def test_claude_code_dedup_and_tools(self) -> None:
        fp = self.home / ".claude" / "projects" / "C--Users-dev-secret-repo" / "sess-1.jsonl"
        _write_jsonl(
            fp,
            [
                {
                    "type": "user",
                    "sessionId": "sess-1",
                    "timestamp": "2026-03-10T10:00:00Z",
                    "cwd": "C:/Users/dev/secret-repo",
                    "message": {"role": "user", "content": "CANARY_SECRET_PROMPT"},
                },
                # Two blocks sharing same message.id -> must deduplicate tokens & turn, keep all tools
                {
                    "type": "assistant",
                    "sessionId": "sess-1",
                    "timestamp": "2026-03-10T10:01:00Z",
                    "message": {
                        "id": "msg_abc",
                        "model": "claude-sonnet-4-5-20250929",
                        "usage": {
                            "input_tokens": 100,
                            "output_tokens": 20,
                            "cache_read_input_tokens": 500,
                            "cache_creation_input_tokens": 50,
                        },
                        "content": [{"type": "thinking", "thinking": "CANARY_THINKING"}],
                    },
                },
                {
                    "type": "assistant",
                    "sessionId": "sess-1",
                    "timestamp": "2026-03-10T10:01:05Z",
                    "message": {
                        "id": "msg_abc",
                        "model": "claude-sonnet-4-5-20250929",
                        "usage": {
                            "input_tokens": 100,
                            "output_tokens": 80,
                            "cache_read_input_tokens": 500,
                            "cache_creation_input_tokens": 50,
                        },
                        "content": [
                            {"type": "tool_use", "name": "Read", "input": {"file_path": "/secret/path.py"}},
                            {"type": "tool_use", "name": "Edit", "input": {"old_string": "CANARY_CODE"}},
                        ],
                    },
                },
            ],
        )

        stats = self._run(year=2026, sources=["claude_code"])
        self.assertEqual(stats["totals"]["sessions"], 1)
        self.assertEqual(stats["totals"]["user_turns"], 1)
        self.assertEqual(stats["totals"]["assistant_turns"], 1)
        self.assertEqual(stats["totals"]["turns"], 2)
        tok = stats["totals"]["tokens"]
        self.assertEqual(tok["input"], 100)
        self.assertEqual(tok["output"], 80)
        self.assertEqual(tok["cache_read"], 500)
        self.assertEqual(tok["cache_write"], 50)
        self.assertEqual(tok["total"], 730)
        self.assertEqual({t["name"]: t["calls"] for t in stats["tools"]["top_tools"]}, {"Read": 1, "Edit": 1})
        self.assertEqual(stats["projects"]["unique_count"], 1)

    def test_codex_dedup_dual_events_and_archive(self) -> None:
        # Both token_usage_record AND event_msg:token_count in same file -> must prefer token_usage_record
        fp1 = self.home / ".codex" / "sessions" / "2026" / "04" / "rollout-uuid-1.jsonl"
        _write_jsonl(
            fp1,
            [
                {
                    "timestamp": "2026-04-01T14:00:00Z",
                    "type": "session_meta",
                    "payload": {"id": "uuid-1", "cwd": "/work/private-app"},
                },
                {
                    "timestamp": "2026-04-01T14:00:05Z",
                    "type": "response_item",
                    "payload": {"type": "message", "role": "user", "content": "CANARY_CODEX_PROMPT"},
                },
                {
                    "timestamp": "2026-04-01T14:00:10Z",
                    "type": "response_item",
                    "payload": {"type": "function_call", "name": "shell_command", "arguments": "{\"cmd\":\"cat /etc/passwd\"}"},
                },
                {
                    "timestamp": "2026-04-01T14:00:20Z",
                    "type": "token_usage_record",
                    "payload": {
                        "response_id": "resp_1",
                        "model": "gpt-5.3-codex",
                        "usage": {"input_tokens": 1000, "cached_input_tokens": 800, "output_tokens": 200},
                    },
                },
                # Duplicate response_id should be ignored
                {
                    "timestamp": "2026-04-01T14:00:21Z",
                    "type": "token_usage_record",
                    "payload": {
                        "response_id": "resp_1",
                        "model": "gpt-5.3-codex",
                        "usage": {"input_tokens": 1000, "cached_input_tokens": 800, "output_tokens": 200},
                    },
                },
                # Overlapping event_msg:token_count must NOT be added on top of token_usage_record
                {
                    "timestamp": "2026-04-01T14:00:22Z",
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {"input_tokens": 1000, "cached_input_tokens": 800, "output_tokens": 200},
                            "total_token_usage": {"input_tokens": 1000, "cached_input_tokens": 800, "output_tokens": 200},
                        },
                    },
                },
            ],
        )
        # Duplicate archived copy of same uuid-1 must be ignored
        fp_arch = self.home / ".codex" / "archived_sessions" / "rollout-uuid-1.jsonl"
        _write_jsonl(
            fp_arch,
            [
                {"timestamp": "2026-04-01T14:00:00Z", "type": "session_meta", "payload": {"id": "uuid-1"}},
            ],
        )
        # Legacy event_msg-only file with duplicate snapshot
        fp2 = self.home / ".codex" / "sessions" / "2026" / "04" / "rollout-uuid-2.jsonl"
        snap = {"input_tokens": 400, "cached_input_tokens": 100, "output_tokens": 50}
        _write_jsonl(
            fp2,
            [
                {"timestamp": "2026-04-02T09:00:00Z", "type": "session_meta", "payload": {"id": "uuid-2"}},
                {
                    "timestamp": "2026-04-02T09:00:05Z",
                    "type": "event_msg",
                    "payload": {"type": "thread_settings_applied", "thread_settings": {"model": "gpt-5.1-codex"}},
                },
                {
                    "timestamp": "2026-04-02T09:01:00Z",
                    "type": "event_msg",
                    "payload": {"type": "token_count", "info": {"last_token_usage": snap, "total_token_usage": snap}},
                },
                {
                    "timestamp": "2026-04-02T09:01:01Z",
                    "type": "event_msg",
                    "payload": {"type": "token_count", "info": {"last_token_usage": snap, "total_token_usage": snap}},
                },
            ],
        )

        stats = self._run(year=2026, sources=["codex"])
        self.assertEqual(stats["totals"]["sessions"], 2)
        tok = stats["totals"]["tokens"]
        # uuid-1: uncached=200, cached=800, out=200; uuid-2: uncached=300, cached=100, out=50
        self.assertEqual(tok["input"], 500)
        self.assertEqual(tok["cache_read"], 900)
        self.assertEqual(tok["output"], 250)
        self.assertEqual(tok["total"], 1650)

    def test_opencode_locked_sqlite_wal_and_step_dedup(self) -> None:
        db_path = self.local_appdata / "opencode" / "opencode.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            "CREATE TABLE session (id TEXT PRIMARY KEY, project_id TEXT, time_created INTEGER, time_updated INTEGER)"
        )
        conn.execute(
            "CREATE TABLE message (id TEXT PRIMARY KEY, session_id TEXT, time_created INTEGER, data TEXT)"
        )
        conn.execute(
            "CREATE TABLE part (id TEXT PRIMARY KEY, message_id TEXT, session_id TEXT, data TEXT)"
        )
        t_ms = int(datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
        conn.execute("INSERT INTO session VALUES ('oc-1', 'proj_secret_dir', ?, ?)", (t_ms, t_ms + 60000))
        msg_data = json.dumps(
            {
                "id": "m1",
                "role": "assistant",
                "modelID": "claude-sonnet-4-5",
                "tokens": {"input": 300, "output": 100, "reasoning": 20, "cache": {"read": 50, "write": 10}},
            }
        )
        conn.execute("INSERT INTO message VALUES ('m1', 'oc-1', ?, ?)", (t_ms + 1000, msg_data))
        # step-finish part overlaps with message.data.tokens -> must NOT be added twice
        conn.execute(
            "INSERT INTO part VALUES ('p1', 'm1', 'oc-1', ?)",
            (json.dumps({"type": "step-finish", "tokens": {"input": 300, "output": 100}}),),
        )
        conn.execute(
            "INSERT INTO part VALUES ('p2', 'm1', 'oc-1', ?)",
            (json.dumps({"type": "tool", "tool": "grep", "state": {"input": "CANARY_SECRET_REGEX"}}),),
        )
        conn.commit()

        # Simulate active write lock on the live DB while collector runs
        lock_conn = sqlite3.connect(str(db_path), timeout=0.1)
        lock_conn.execute("BEGIN IMMEDIATE")
        try:
            stats = self._run(year=2026, sources=["opencode"])
        finally:
            lock_conn.rollback()
            lock_conn.close()
            conn.close()

        self.assertEqual(stats["totals"]["sessions"], 1)
        self.assertEqual(stats["totals"]["tokens"]["input"], 300)
        self.assertEqual(stats["totals"]["tokens"]["output"], 120)
        self.assertEqual(stats["totals"]["tokens"]["cache_read"], 50)
        self.assertEqual(stats["totals"]["tokens"]["cache_write"], 10)
        self.assertEqual(stats["tools"]["top_tools"][0]["name"], "grep")

    def test_kimi_grok_gemini_copilot_vscode_cursor_minimax_devin_cline_pi_aider_antigravity_dsh(self) -> None:
        # Kimi (dedup StatusUpdate by message_id)
        _write_jsonl(
            self.home / ".kimi" / "sessions" / "projhash1" / "k1" / "wire.jsonl",
            [
                {"timestamp": 1775000000.0, "message": {"type": "TurnBegin", "payload": {"user_input": "CANARY_KIMI"}}},
                {"timestamp": 1775000010.0, "message": {"type": "StepBegin", "payload": {}}},
                {
                    "timestamp": 1775000011.0,
                    "message": {"type": "ToolCall", "payload": {"function": {"name": "Shell", "arguments": "secret"}}},
                },
                {
                    "timestamp": 1775000012.0,
                    "message": {
                        "type": "StatusUpdate",
                        "payload": {"message_id": "km1", "token_usage": {"input_other": 10, "output": 5}},
                    },
                },
                {
                    "timestamp": 1775000013.0,
                    "message": {
                        "type": "StatusUpdate",
                        "payload": {
                            "message_id": "km1",
                            "token_usage": {"input_other": 40, "output": 15, "input_cache_read": 20, "input_cache_creation": 5},
                        },
                    },
                },
            ],
        )
        _write_json(self.home / ".kimi" / "sessions" / "projhash1" / "k1" / "state.json", {"model": "kimi-k2"})

        # Grok
        _write_json(
            self.home / ".grok" / "sessions" / "agent1" / "g1" / "summary.json",
            {
                "info": {"id": "g1", "cwd": "/Users/bob/confidential-project"},
                "created_at": "2026-06-01T23:50:00Z",
                "updated_at": "2026-06-02T00:20:00Z",
                "current_model_id": "grok-code-fast",
            },
        )
        _write_json(
            self.home / ".grok" / "sessions" / "agent1" / "g1" / "usage.json",
            {
                "session": {
                    "inputTokens": 200,
                    "cachedReadTokens": 120,
                    "outputTokens": 50,
                    "primaryModelId": "grok-code-fast",
                }
            },
        )
        _write_json(
            self.home / ".grok" / "sessions" / "agent1" / "g1" / "signals.json",
            {"userMessageCount": 2, "assistantMessageCount": 2, "toolsUsed": {"read_file": 3}},
        )

        # Gemini CLI
        _write_jsonl(
            self.home / ".gemini" / "tmp" / "gemhash1" / "chats" / "session-2026-07-01.jsonl",
            [
                {"sessionId": "gem-1", "projectHash": "gemhash1", "startTime": "2026-07-01T05:15:00Z"},
                {"timestamp": "2026-07-01T05:15:01Z", "type": "user", "content": "CANARY_GEMINI_PROMPT"},
                {
                    "timestamp": "2026-07-01T05:16:00Z",
                    "type": "gemini",
                    "model": "gemini-2.5-pro",
                    "tokens": {"input": 500, "cached": 300, "output": 100, "thoughts": 50, "tool": 0},
                    "toolCalls": [{"name": "run_shell", "args": "CANARY_ARG"}],
                },
            ],
        )

        # Copilot CLI
        _write_jsonl(
            self.home / ".copilot" / "session-state" / "cop-1" / "events.jsonl",
            [
                {
                    "type": "session.start",
                    "timestamp": "2026-07-02T02:15:00Z",
                    "data": {"sessionId": "cop-1", "selectedModel": "claude-sonnet-4", "context": {"cwd": "/repo/x"}},
                },
                {"type": "user.message", "timestamp": "2026-07-02T02:15:05Z", "data": {"content": "CANARY_COP"}},
                {
                    "type": "assistant.message",
                    "timestamp": "2026-07-02T02:15:10Z",
                    "data": {"model": "claude-sonnet-4", "outputTokens": 999, "toolRequests": [{"name": "view"}]},
                },
                {
                    "type": "tool.execution_start",
                    "timestamp": "2026-07-02T02:15:11Z",
                    "data": {"toolName": "view", "arguments": {"path": "/secret"}},
                },
                {
                    "type": "session.usage_record",
                    "timestamp": "2026-07-02T02:15:15Z",
                    "data": {
                        "usage": {
                            "model": "claude-sonnet-4",
                            "inputTokens": 250,
                            "cacheReadTokens": 100,
                            "outputTokens": 40,
                            "accounting": {"usageId": "u1"},
                        }
                    },
                },
            ],
        )

        # VS Code Copilot
        _write_jsonl(
            self.appdata / "Code - Insiders" / "User" / "workspaceStorage" / "wshash" / "chatSessions" / "vsc-1.jsonl",
            [
                {
                    "kind": 0,
                    "v": {
                        "sessionId": "vsc-1",
                        "creationDate": 1783000000000,
                        "requests": [
                            {
                                "requestId": "req-1",
                                "timestamp": 1783000010000,
                                "modelId": "gpt-4o",
                                "message": {"text": "CANARY_VSCODE_TEXT"},
                                "result": {
                                    "metadata": {
                                        "promptTokens": 120,
                                        "outputTokens": 30,
                                        "resolvedModel": "gpt-4o",
                                        "toolCallRounds": [{"toolCalls": [{"name": "findFiles"}]}],
                                    }
                                },
                            }
                        ],
                    },
                }
            ],
        )

        # Antigravity (no token fields -> honest omission, step count preserved)
        ag_db = self.home / ".gemini" / "antigravity" / "conversations" / "ag-1.db"
        ag_db.parent.mkdir(parents=True, exist_ok=True)
        ag_conn = sqlite3.connect(str(ag_db))
        ag_conn.execute("CREATE TABLE steps (idx INTEGER, step_type TEXT)")
        ag_conn.execute("INSERT INTO steps VALUES (0, 'x'), (1, 'y'), (2, 'z')")
        ag_conn.commit()
        ag_conn.close()
        _write_json(
            self.home / ".gemini" / "antigravity" / "brain" / "ag-1" / "task.md.metadata.json",
            {"updatedAt": "2026-08-01T10:00:00Z", "summary": "CANARY_AG_SUMMARY"},
        )

        # Cline
        _write_json(
            self.appdata / "Code" / "User" / "globalStorage" / "saoudrizwan.claude-dev" / "tasks" / "t1" / "ui_messages.json",
            [
                {
                    "ts": 1786000000000,
                    "say": "api_req_started",
                    "text": json.dumps({"tokensIn": 60, "tokensOut": 20, "cacheReads": 10, "cacheWrites": 5, "cost": 0.01}),
                },
                {"ts": 1786000010000, "say": "text", "text": "CANARY_CLINE_SECRET"},
            ],
        )
        _write_json(
            self.appdata / "Code" / "User" / "globalStorage" / "saoudrizwan.claude-dev" / "tasks" / "t1" / "api_conversation_history.json",
            [{"role": "user", "content": "CANARY_CLINE_HIST"}, {"role": "assistant", "content": [{"type": "tool_use", "name": "write_to_file"}]}],
        )

        # Aider
        aider_fp = self.home / ".aider.chat.history.md"
        aider_fp.write_text("# aider chat started at 2026-08-05 11:00:00\n#### CANARY_AIDER_PROMPT\n", encoding="utf-8")

        # Magpie gateway (must be skipped_overlap by default!)
        _write_jsonl(
            self.xdg_config / "magpie" / "usage.jsonl",
            [{"t": "2026-08-05T12:00:00Z", "agent": "codex", "model": "gpt-5", "in": 999999, "out": 999999}],
        )

        stats = self._run(year=2026)
        by_harness = {h["harness"]: h for h in stats["harnesses"]["breakdown"]}
        sources = {s["harness"]: s for s in stats["meta"]["sources_discovered"]}

        self.assertEqual(by_harness["kimi"]["tokens"]["total"], 80)  # 40+15+20+5
        self.assertEqual(by_harness["grok"]["tokens"]["input"], 80)  # 200 - 120
        self.assertEqual(by_harness["grok"]["tokens"]["cache_read"], 120)
        self.assertEqual(by_harness["gemini_cli"]["tokens"]["input"], 200)  # 500 - 300
        self.assertEqual(by_harness["gemini_cli"]["tokens"]["output"], 150)  # 100 + 50
        self.assertEqual(by_harness["copilot_cli"]["tokens"]["total"], 290)  # 150+40+100 (ignored 999 overlap)
        self.assertEqual(by_harness["vscode_copilot"]["tokens"]["total"], 150)
        self.assertEqual(by_harness["cline"]["tokens"]["total"], 95)
        self.assertEqual(by_harness["aider"]["sessions"], 1)
        self.assertIsNone(by_harness["antigravity"]["tokens"]["total"])
        self.assertIsNone(by_harness["antigravity"]["estimated_api_usd"])
        self.assertEqual(sources["magpie_gateway"]["status"], "skipped_overlap")
        self.assertEqual(stats["temporal"]["latest_night_hour"]["time_label"], "02:15")
        self.assertEqual(stats["fun_outliers"]["earliest_morning_session"]["time_label"], "05:15")

        # Privacy canary check across entire serialized JSON
        serialized = json.dumps(stats)
        for canary in (
            "CANARY_",
            "secret-repo",
            "confidential-project",
            "/etc/passwd",
            "/secret",
            "projhash1",
        ):
            self.assertNotIn(canary, serialized)

    def test_year_filter_and_honest_nulls(self) -> None:
        # Session in 2025 only, plus 2026 session with NO token usage (aider)
        _write_jsonl(
            self.home / ".claude" / "projects" / "p1" / "old.jsonl",
            [
                {
                    "type": "assistant",
                    "sessionId": "old-1",
                    "timestamp": "2025-11-10T10:00:00Z",
                    "message": {"id": "m_old", "model": "claude-sonnet-4", "usage": {"input_tokens": 500, "output_tokens": 100}},
                }
            ],
        )
        (self.home / ".aider.chat.history.md").write_text(
            "# aider chat started at 2026-01-15 09:00:00\n#### hello\n", encoding="utf-8"
        )

        stats_2026 = self._run(year=2026)
        self.assertEqual(stats_2026["totals"]["sessions"], 1)
        self.assertEqual(stats_2026["totals"]["tokens"]["sessions_with_usage"], 0)
        self.assertIsNone(stats_2026["totals"]["tokens"]["total"])
        self.assertIsNone(stats_2026["totals"]["cache_hit_ratio"])
        self.assertIsNone(stats_2026["totals"]["estimated_api_usd"])

        cc_src = next(s for s in stats_2026["meta"]["sources_discovered"] if s["harness"] == "claude_code")
        self.assertEqual(cc_src["sessions_scanned"], 1)
        self.assertEqual(cc_src["sessions_matched"], 0)

        stats_all = self._run(year=None)
        self.assertEqual(stats_all["totals"]["sessions"], 2)
        self.assertEqual(stats_all["totals"]["tokens"]["total"], 600)

    def test_marathon_and_streaks_ignore_resume_gaps(self) -> None:
        # One session with messages every 30 min for 3.5h -> 210 min marathon,
        # then resumed 5 days later -> must NOT inflate duration to 5 days!
        rows = []
        base = datetime(2026, 9, 10, 10, 0, tzinfo=timezone.utc)
        for i in range(8):
            ts = (base.timestamp() + i * 1800)
            rows.append(
                {
                    "type": "user",
                    "sessionId": "m-1",
                    "timestamp": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
                }
            )
        rows.append(
            {
                "type": "user",
                "sessionId": "m-1",
                "timestamp": "2026-09-15T10:00:00Z",
            }
        )
        _write_jsonl(self.home / ".claude" / "projects" / "p1" / "m1.jsonl", rows)
        # Consecutive days 2026-09-10, 11, 12 for streak = 3
        for day in (11, 12):
            _write_jsonl(
                self.home / ".claude" / "projects" / "p1" / f"s-{day}.jsonl",
                [{"type": "user", "sessionId": f"s-{day}", "timestamp": f"2026-09-{day}T12:00:00Z"}],
            )

        stats = self._run(year=2026, sources=["claude_code"])
        mar = stats["temporal"]["marathon_sessions"]
        self.assertEqual(mar["count_over_1h"], 1)
        self.assertEqual(mar["count_over_3h"], 1)
        self.assertEqual(mar["longest_minutes"], 210.0)
        self.assertEqual(stats["temporal"]["streaks"]["longest_days"], 3)

    def test_cli_output_file_and_pretty(self) -> None:
        out_fp = self.home / "out" / "stats.json"
        rc = collect.main(["--year", "2026", "--output", str(out_fp), "--pretty", "--sources", "aider", "--offline"])
        self.assertEqual(rc, 0)
        self.assertTrue(out_fp.is_file())
        parsed = json.loads(out_fp.read_text(encoding="utf-8"))
        self.assertEqual(parsed["meta"]["schema_version"], "1.1")
        self.assertEqual(parsed["meta"]["coverage"]["year"], 2026)
        self.assertTrue(parsed["meta"]["privacy_guarantees"]["offline_mode"])
        self.assertEqual(parsed["projects"]["public_repos"], [])

    def test_git_remote_parsing_and_credential_stripping(self) -> None:
        cases = {
            "git@github.com:octocat/Hello-World.git": "octocat/Hello-World",
            "https://user:ghp_SUPERSECRET123@github.com/org-1/my.repo.git": "org-1/my.repo",
            "ssh://git@github.com/foo_bar/baz-1": "foo_bar/baz-1",
            "https://github.com/owner/repo/": "owner/repo",
            "git@gitlab.com:group/private-proj.git": None,
            "https://github.enterprise.local/corp/secret.git": None,
            "https://github.com/owner/repo/extra/path": None,
            "not a url": None,
        }
        for url, expected in cases.items():
            self.assertEqual(collect.parse_github_slug_from_url(url), expected, msg=url)

        # Prefer origin; fallback to non-origin github.com when origin is non-GitHub
        repo_a = self.home / "repos" / "repo-a"
        (repo_a / ".git").mkdir(parents=True)
        (repo_a / ".git" / "config").write_text(
            '[core]\n\tbare = false\n[remote "upstream"]\n\turl = git@github.com:up/proj.git\n'
            '[remote "origin"]\n\turl = https://x:ghp_SECRET@github.com/me/oss-tool.git\n',
            encoding="utf-8",
        )
        nested = repo_a / "packages" / "sub"
        nested.mkdir(parents=True)
        resolver = collect.GitRemoteResolver()
        self.assertEqual(resolver.resolve_cwd(str(nested)), "me/oss-tool")
        self.assertIsNone(resolver.resolve_cwd(str(self.home / "repos" / "deleted-dir")))

        repo_b = self.home / "repos" / "repo-b"
        (repo_b / ".git").mkdir(parents=True)
        (repo_b / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = git@gitlab.com:internal/repo.git\n'
            '[remote "mirror"]\n\turl = git@github.com:org/mirror-oss.git\n',
            encoding="utf-8",
        )
        self.assertEqual(resolver.resolve_cwd(str(repo_b)), "org/mirror-oss")

    def test_public_github_fail_closed_and_offline(self) -> None:
        # 1) Public OSS repo (nested subdir cwd, credential-bearing HTTPS remote)
        pub_dir = self.home / "ws" / "oss-proj"
        (pub_dir / ".git").mkdir(parents=True)
        (pub_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = https://alice:ghp_CANARY_CRED@github.com/octocat/hello-world.git\n',
            encoding="utf-8",
        )
        pub_sub = pub_dir / "src"
        pub_sub.mkdir()

        # 2) Private GitHub repo (404 when unauthenticated)
        priv_dir = self.home / "ws" / "secret-corp"
        (priv_dir / ".git").mkdir(parents=True)
        (priv_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = git@github.com:secret-corp/internal-payroll.git\n',
            encoding="utf-8",
        )

        # 3) Login-redirected repo (status 200 on /login -> fail-closed!)
        login_dir = self.home / "ws" / "login-gated"
        (login_dir / ".git").mkdir(parents=True)
        (login_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = git@github.com:gated-org/gated-repo.git\n',
            encoding="utf-8",
        )

        # 4) Rate-limited API enrichment repo (HEAD 200, API 403 -> still public with null lang/stars)
        rl_dir = self.home / "ws" / "ratelimit-oss"
        (rl_dir / ".git").mkdir(parents=True)
        (rl_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = git@github.com:oss-org/cool-lib.git\n',
            encoding="utf-8",
        )

        # 5) Non-GitHub repo (GitLab -> ignored)
        gl_dir = self.home / "ws" / "gitlab-work"
        (gl_dir / ".git").mkdir(parents=True)
        (gl_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = git@gitlab.com:corp/stealth-app.git\n',
            encoding="utf-8",
        )

        _write_jsonl(
            self.home / ".claude" / "projects" / "p-pub" / "s1.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "s-pub",
                    "timestamp": "2026-05-01T10:00:00Z",
                    "cwd": str(pub_sub),
                },
                {
                    "type": "assistant",
                    "sessionId": "s-pub",
                    "timestamp": "2026-05-01T10:05:00Z",
                    "message": {"id": "mp1", "model": "claude-sonnet-4", "usage": {"input_tokens": 100, "output_tokens": 50}},
                },
            ],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-priv" / "s2.jsonl",
            [{"type": "user", "sessionId": "s-priv", "timestamp": "2026-05-02T10:00:00Z", "cwd": str(priv_dir)}],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-login" / "s3.jsonl",
            [{"type": "user", "sessionId": "s-login", "timestamp": "2026-05-03T10:00:00Z", "cwd": str(login_dir)}],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-rl" / "s4.jsonl",
            [{"type": "user", "sessionId": "s-rl", "timestamp": "2026-05-04T10:00:00Z", "cwd": str(rl_dir)}],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-gl" / "s5.jsonl",
            [{"type": "user", "sessionId": "s-gl", "timestamp": "2026-05-05T10:00:00Z", "cwd": str(gl_dir)}],
        )

        calls: list[tuple[str, str]] = []

        def fake_fetch(method: str, url: str, timeout: float) -> tuple[int, str, bytes]:
            calls.append((method, url))
            if method == "HEAD":
                if url == "https://github.com/octocat/hello-world":
                    return (200, url, b"")
                if url == "https://github.com/oss-org/cool-lib":
                    return (200, url, b"")
                if url == "https://github.com/gated-org/gated-repo":
                    return (200, "https://github.com/login?return_to=%2Fgated-org", b"")
                return (404, url, b"")
            if method == "GET":
                if url == "https://api.github.com/repos/octocat/hello-world":
                    body = json.dumps(
                        {"full_name": "octocat/Hello-World", "private": False, "language": "Python", "stargazers_count": 42}
                    ).encode("utf-8")
                    return (200, url, body)
                return (403, url, b"rate limit")
            return (404, url, b"")

        # Online mode with mocked unauthenticated HTTP verifier
        stats = self._run(year=2026, sources=["claude_code"], offline=False, http_fetch=fake_fetch)
        self.assertTrue(len(calls) > 0)
        pg = stats["meta"]["privacy_guarantees"]
        self.assertTrue(pg["public_github_only"])
        self.assertTrue(pg["private_project_names_omitted"])
        self.assertFalse(pg["offline_mode"])

        proj = stats["projects"]
        self.assertEqual(proj["unique_count"], 5)
        self.assertEqual(proj["public_github_count"], len(proj["public_repos"]))
        self.assertEqual(proj["public_github_count"], 2)
        self.assertEqual(proj["public_github_workspaces"], 2)
        self.assertEqual(proj["private_or_local_count"], 3)
        self.assertEqual(
            proj["public_github_workspaces"] + proj["private_or_local_count"],
            proj["unique_count"],
        )
        repos_by_name = {r["repo"]: r for r in proj["public_repos"]}
        self.assertEqual(set(repos_by_name.keys()), {"octocat/Hello-World", "oss-org/cool-lib"})
        self.assertEqual(repos_by_name["octocat/Hello-World"]["language"], "Python")
        self.assertEqual(repos_by_name["octocat/Hello-World"]["stars"], 42)
        self.assertEqual(repos_by_name["octocat/Hello-World"]["tokens_total"], 150)
        self.assertIsNone(repos_by_name["oss-org/cool-lib"]["language"])
        self.assertIsNone(repos_by_name["oss-org/cool-lib"]["stars"])

        serialized = json.dumps(stats)
        for secret in ("internal-payroll", "secret-corp", "stealth-app", "gated-repo", "ghp_CANARY_CRED"):
            self.assertNotIn(secret, serialized)

        # Offline mode: zero HTTP calls, zero public repos
        calls.clear()
        stats_off = self._run(year=2026, sources=["claude_code"], offline=True, http_fetch=fake_fetch)
        self.assertEqual(calls, [])
        self.assertTrue(stats_off["meta"]["privacy_guarantees"]["offline_mode"])
        self.assertEqual(stats_off["projects"]["public_github_count"], 0)
        self.assertEqual(stats_off["projects"]["public_github_workspaces"], 0)
        self.assertEqual(stats_off["projects"]["private_or_local_count"], 5)
        self.assertEqual(stats_off["projects"]["public_repos"], [])

    def test_dsh_v4_nested_events_tokens_dedup_models_tools_and_cwd(self) -> None:
        rows = [
            {
                "type": "session",
                "version": 4,
                "id": "dsh-sess-v4-1",
                "createdAt": 1775000000000,
                "cwd": "/Users/dev/CANARY_DSH_PRIV",
            },
            {
                "type": "model/selection",
                "seq": 1,
                "time": 1775000001000,
                "data": {"provider": "klarkxy", "model": "klarkxy/deepseek-v4.1-flash"},
            },
            {
                "type": "user/message",
                "seq": 2,
                "time": 1775000002000,
                "data": {
                    "id": "u-1",
                    "role": "user",
                    "content": [{"type": "text", "text": "CANARY_DSH_PROMPT"}],
                },
            },
            # Duplicate user/message id -> must deduplicate turn
            {
                "type": "user/message",
                "seq": 3,
                "time": 1775000002500,
                "data": {"id": "u-1", "role": "user", "content": [{"type": "text", "text": "CANARY_DSH_PROMPT"}]},
            },
            {
                "type": "tool/call",
                "seq": 4,
                "time": 1775000003000,
                "data": {
                    "turn": 1,
                    "step": 1,
                    "callId": "call-1",
                    "name": "read",
                    "arguments": "{\"path\":\"/Users/dev/CANARY_TOOL_ARG\"}",
                },
            },
            # Duplicate tool/call callId -> must deduplicate
            {
                "type": "tool/call",
                "seq": 5,
                "time": 1775000003100,
                "data": {"turn": 1, "step": 1, "callId": "call-1", "name": "read", "arguments": "{}"},
            },
            {
                "type": "tool/call",
                "seq": 6,
                "time": 1775000003200,
                "data": {"turn": 1, "step": 1, "callId": "call-2", "name": "pwsh", "arguments": "echo hi"},
            },
            # assistant/message with data.usage (uncached inputTokens)
            {
                "type": "assistant/message",
                "seq": 7,
                "time": 1775000005000,
                "data": {
                    "turn": 1,
                    "step": 1,
                    "message": {
                        "id": "asst-1",
                        "role": "assistant",
                        "content": [{"type": "text", "text": "CANARY_DSH_REPLY"}],
                        "source": {"kind": "llm", "provider": "klarkxy", "model": "klarkxy/deepseek-v4.1-flash"},
                    },
                    "usage": {
                        "inputTokens": 200,
                        "outputTokens": 50,
                        "cacheReadTokens": 1000,
                        "cacheWriteTokens": 20,
                        "totalTokens": 1270,
                    },
                },
            },
            # assistant/chunk for same (turn=1, step=1) -> must NOT double-count!
            {
                "type": "assistant/chunk",
                "seq": 8,
                "time": 1775000005001,
                "data": {
                    "turn": 1,
                    "step": 1,
                    "chunk": {
                        "type": "usage",
                        "usage": {"inputTokens": 999, "outputTokens": 999, "cacheReadTokens": 999},
                    },
                },
            },
            # second step with usage inside data.message.usage
            {
                "type": "assistant/message",
                "seq": 9,
                "time": 1775000010000,
                "data": {
                    "turn": 1,
                    "step": 2,
                    "message": {
                        "id": "asst-2",
                        "role": "assistant",
                        "source": {"model": "klarkxy/swe-2"},
                        "usage": {"inputTokens": 100, "outputTokens": 30, "cacheReadTokens": 500, "totalTokens": 630},
                    },
                },
            },
        ]
        raw_jsonl = "\n".join(json.dumps(r) for r in rows) + "\n"
        fp = self.home / ".dsh" / "sessions" / "proj-slug" / "dsh-sess-v4-1" / "session.v4.jsonl.zstd"
        fp.parent.mkdir(parents=True, exist_ok=True)
        compressed = False
        try:
            import compression.zstd as zstd_mod  # type: ignore[import-not-found]

            with zstd_mod.open(fp, mode="wt", encoding="utf-8") as fh:
                fh.write(raw_jsonl)
            compressed = True
        except ImportError:
            try:
                import zstandard  # type: ignore[import-not-found]

                fp.write_bytes(zstandard.ZstdCompressor().compress(raw_jsonl.encode("utf-8")))
                compressed = True
            except ImportError:
                pass
        if not compressed:
            self.skipTest("Neither compression.zstd nor zstandard available in test environment")

        stats = self._run(year=2026, sources=["dsh"])
        self.assertEqual(stats["totals"]["sessions"], 1)
        self.assertEqual(stats["totals"]["user_turns"], 1)
        self.assertEqual(stats["totals"]["assistant_turns"], 2)
        self.assertEqual(stats["totals"]["turns"], 3)
        toks = stats["totals"]["tokens"]
        self.assertEqual(toks["input"], 300)
        self.assertEqual(toks["output"], 80)
        self.assertEqual(toks["cache_read"], 1500)
        self.assertEqual(toks["cache_write"], 20)
        self.assertEqual(toks["total"], 1900)

        models = {m["model"]: m for m in stats["models"]["breakdown"]}
        self.assertEqual(models["klarkxy/deepseek-v4.1-flash"]["tokens"]["total"], 1270)
        self.assertEqual(models["klarkxy/swe-2"]["tokens"]["total"], 630)

        tools = {t["name"]: t["calls"] for t in stats["tools"]["top_tools"]}
        self.assertEqual(tools, {"read": 1, "pwsh": 1})
        self.assertEqual(stats["projects"]["unique_count"], 1)

        serialized = json.dumps(stats)
        self.assertNotIn("CANARY_", serialized)

    def test_minimax_v2_and_legacy_no_double_counting(self) -> None:
        mm = self.home / ".minimax"
        # 1) MiniMax v2 dated session layout
        v2_dir = mm / "v2" / "sessions" / "2026" / "12" / "10" / "10-00-00-000-session_bXZzX3Yx"
        _write_json(
            v2_dir / "manifest.json",
            {"schemaVersion": 1, "sessionId": "mvs_v2_1", "createdAtMs": 1796896800000, "updatedAtMs": 1796896900000},
        )
        _write_jsonl(
            v2_dir / "messages.jsonl",
            [
                {
                    "message_id": "mm-u1",
                    "turn_id": "t1",
                    "message": {
                        "role": "user",
                        "content": [{"type": "text", "text": "CANARY_MM_PROMPT"}],
                        "timestamp": 1796896801000,
                    },
                },
                {
                    "message_id": "mm-a1",
                    "turn_id": "t1",
                    "message": {
                        "role": "assistant",
                        "model": "MiniMax-M4",
                        "content": [
                            {"type": "toolCall", "id": "tc-1", "name": "bash", "arguments": {"cmd": "CANARY_MM_ARG"}},
                        ],
                        "usage": {"input": 100, "output": 40, "cacheRead": 500, "cacheWrite": 10, "totalTokens": 650},
                        "timestamp": 1796896810000,
                    },
                },
                # Duplicate message_id -> must not double count
                {
                    "message_id": "mm-a1",
                    "turn_id": "t1",
                    "message": {
                        "role": "assistant",
                        "model": "MiniMax-M4",
                        "usage": {"input": 100, "output": 40, "cacheRead": 500, "cacheWrite": 10, "totalTokens": 650},
                        "timestamp": 1796896810500,
                    },
                },
                # Matching toolResult for tc-1 (must NOT double count bash) + unlinked tc-2
                {
                    "message_id": "mm-tr1",
                    "turn_id": "t1",
                    "message": {"role": "toolResult", "toolCallId": "tc-1", "toolName": "bash", "timestamp": 1796896812000},
                },
                {
                    "message_id": "mm-tr2",
                    "turn_id": "t1",
                    "message": {"role": "toolResult", "toolCallId": "tc-2", "toolName": "read_file", "timestamp": 1796896813000},
                },
            ],
        )
        # History-mutation & snapshots inside v2 session MUST be skipped
        _write_jsonl(
            v2_dir / ".history-mutation-1" / "messages.jsonl",
            [{"message_id": "dup", "message": {"role": "assistant", "usage": {"input": 9999, "output": 9999}, "timestamp": 1796896815000}}],
        )
        _write_jsonl(
            v2_dir / "snapshots" / "messages.jsonl",
            [{"message_id": "dup2", "message": {"role": "assistant", "usage": {"input": 9999, "output": 9999}, "timestamp": 1796896816000}}],
        )

        # 2) Workspace events.jsonl inside ~/.minimax/sessions/mvs_*/workspace/ MUST be ignored
        _write_jsonl(
            mm / "sessions" / "mvs_v2_1" / "workspace" / "keyframes" / "events.jsonl",
            [
                {"type": "thread.started", "thread_id": "fake-ws-thread", "timestamp": "2026-12-10T11:00:00Z"},
                {"type": "turn.completed", "timestamp": "2026-12-10T11:01:00Z", "usage": {"input_tokens": 8888, "output_tokens": 8888}},
            ],
        )

        # 3) Direct ~/.minimax/sessions/mvs_* session with messages.jsonl
        _write_jsonl(
            mm / "sessions" / "mvs_direct_2" / "messages.jsonl",
            [
                {
                    "message_id": "d-a1",
                    "message": {
                        "role": "assistant",
                        "model": "DeepSeek-Flash",
                        "usage": {"input": 50, "output": 10, "cacheRead": 0, "cacheWrite": 0, "totalTokens": 60},
                        "timestamp": 1796897000000,
                    },
                }
            ],
        )

        # 4) Genuine legacy ~/.minimax/sessions/<id>/events.jsonl (input_includes_cache=True)
        _write_jsonl(
            mm / "sessions" / "leg-1" / "events.jsonl",
            [
                {"type": "thread.started", "thread_id": "leg-1", "timestamp": "2026-11-01T10:00:00Z"},
                {"type": "turn.started", "timestamp": "2026-11-01T10:00:05Z"},
                {
                    "type": "turn.completed",
                    "timestamp": "2026-11-01T10:01:00Z",
                    "usage": {"input_tokens": 200, "cached_input_tokens": 120, "output_tokens": 30},
                },
            ],
        )

        # 5) Legacy sqlite.db + v2 runtime-state.sqlite (workspace mapping + migration dedup)
        v2_db = mm / "v2" / "sqlite" / "runtime-state.sqlite"
        v2_db.parent.mkdir(parents=True, exist_ok=True)
        c_v2 = sqlite3.connect(str(v2_db))
        c_v2.execute("CREATE TABLE local_runtime_sessions (session_id TEXT, workspace_dir TEXT, project_workspace_dir TEXT)")
        c_v2.execute("INSERT INTO local_runtime_sessions VALUES ('mvs_v2_1', '/repo/CANARY_MM_WS', NULL)")
        c_v2.execute("CREATE TABLE local_runtime_legacy_migrations (legacy_session_id TEXT, local_session_id TEXT)")
        c_v2.execute("INSERT INTO local_runtime_legacy_migrations VALUES ('leg-migrated', 'mvs_v2_1')")
        c_v2.commit()
        c_v2.close()

        leg_db = mm / "sqlite.db"
        c_leg = sqlite3.connect(str(leg_db))
        c_leg.execute("CREATE TABLE sessions (session_id TEXT, workspace_dir TEXT, effective_model TEXT, created_at INTEGER, updated_at INTEGER)")
        c_leg.execute("INSERT INTO sessions VALUES ('leg-db-1', '/repo/CANARY_MM_LEG', 'minimax/MiniMax-M2.7', 1793500000000, 1793500100000)")
        c_leg.execute("INSERT INTO sessions VALUES ('leg-migrated', '/repo/CANARY_MM_WS', 'minimax/MiniMax-M2.7', 1793500000000, 1793500100000)")
        c_leg.execute("CREATE TABLE session_messages (session_id TEXT, role TEXT, timestamp INTEGER)")
        c_leg.execute("INSERT INTO session_messages VALUES ('leg-db-1', 'user', 1793500001000), ('leg-db-1', 'assistant', 1793500010000)")
        c_leg.execute("INSERT INTO session_messages VALUES ('leg-migrated', 'user', 1793500001000)")
        c_leg.execute("CREATE TABLE token_usage (session_id TEXT, model TEXT, ts INTEGER, input_tokens INTEGER, output_tokens INTEGER, cache_read_tokens INTEGER, cache_write_tokens INTEGER)")
        c_leg.execute("INSERT INTO token_usage VALUES ('leg-db-1', 'minimax/MiniMax-M2.7', 1793500010000, 40, 20, 10, 0)")
        c_leg.execute("INSERT INTO token_usage VALUES ('leg-migrated', 'minimax/MiniMax-M2.7', 1793500010000, 9999, 9999, 0, 0)")
        c_leg.commit()
        c_leg.close()

        stats = self._run(year=2026, sources=["minimax"])
        self.assertEqual(stats["totals"]["sessions"], 4)
        # Turns: mvs_v2_1 (1u+1a=2) + mvs_direct_2 (1a=1) + leg-1 (1u+1a=2) + leg-db-1 (1u+1a=2) = 7
        self.assertEqual(stats["totals"]["turns"], 7)
        toks = stats["totals"]["tokens"]
        # input: 100 + 50 + (200-120) + 40 = 270
        # output: 40 + 10 + 30 + 20 = 100
        # cache_read: 500 + 0 + 120 + 10 = 630
        # cache_write: 10
        self.assertEqual(toks["input"], 270)
        self.assertEqual(toks["output"], 100)
        self.assertEqual(toks["cache_read"], 630)
        self.assertEqual(toks["cache_write"], 10)
        self.assertEqual(toks["total"], 1010)

        tools = {t["name"]: t["calls"] for t in stats["tools"]["top_tools"]}
        self.assertEqual(tools, {"bash": 1, "read_file": 1})
        self.assertEqual(stats["projects"]["unique_count"], 2)
        self.assertNotIn("CANARY_", json.dumps(stats))

    def test_public_github_retry_on_timeout_and_fail_closed(self) -> None:
        self.assertGreaterEqual(collect.GITHUB_VERIFY_TIMEOUT_SECONDS, 6.0)

        attempts: dict[str, int] = {}

        def flaky_fetch(method: str, url: str, timeout: float) -> tuple[int, str, bytes]:
            key = f"{method}:{url}"
            attempts[key] = attempts.get(key, 0) + 1
            n = attempts[key]
            if method == "HEAD":
                if url.endswith("/org/flaky-public"):
                    if n <= 2:
                        raise TimeoutError("timed out")
                    return (200, url, b"")
                if url.endswith("/org/always-timeout"):
                    raise TimeoutError("still timed out")
                if url.endswith("/org/transient-urlerr"):
                    if n == 1:
                        raise urllib.error.URLError("temporary reset")
                    return (200, url, b"")
                if url.endswith("/org/private-404"):
                    raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)  # type: ignore[arg-type]
                if url.endswith("/org/forbidden-403"):
                    return (403, url, b"")
                if url.endswith("/org/login-gated"):
                    return (200, "https://github.com/login", b"")
            if method == "GET":
                return (403, url, b"rate limited")
            return (404, url, b"")

        from collections import Counter

        counts = Counter(
            {
                "org/flaky-public": 5,
                "org/always-timeout": 4,
                "org/transient-urlerr": 3,
                "org/private-404": 2,
                "org/forbidden-403": 2,
                "org/login-gated": 1,
            }
        )
        with mock.patch("collect.time.sleep", return_value=None):
            verified = collect.verify_public_github_repos(counts, offline=False, http_fetch=flaky_fetch)

        self.assertEqual(set(verified.keys()), {"org/flaky-public", "org/transient-urlerr"})
        # Retried up to 2 times (3 attempts total) on timeouts
        self.assertEqual(attempts["HEAD:https://github.com/org/flaky-public"], 3)
        self.assertEqual(attempts["HEAD:https://github.com/org/always-timeout"], 3)
        self.assertEqual(attempts["HEAD:https://github.com/org/transient-urlerr"], 2)
        # Immediately fail-closed without retrying on 404, 403, or /login redirect
        self.assertEqual(attempts["HEAD:https://github.com/org/private-404"], 1)
        self.assertEqual(attempts["HEAD:https://github.com/org/forbidden-403"], 1)
        self.assertEqual(attempts["HEAD:https://github.com/org/login-gated"], 1)

    def test_public_github_multi_worktree_counts(self) -> None:
        # Two distinct local directories/worktrees pointing to the same verified public GitHub repo
        wt1_dir = self.home / "ws" / "oss-main"
        (wt1_dir / ".git").mkdir(parents=True)
        (wt1_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = https://github.com/octocat/hello-world.git\n',
            encoding="utf-8",
        )
        wt2_dir = self.home / "ws" / "oss-worktree-2"
        (wt2_dir / ".git").mkdir(parents=True)
        (wt2_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = git@github.com:octocat/hello-world.git\n',
            encoding="utf-8",
        )
        priv_dir = self.home / "ws" / "local-only"
        priv_dir.mkdir(parents=True)

        _write_jsonl(
            self.home / ".claude" / "projects" / "p-wt1" / "s1.jsonl",
            [{"type": "user", "sessionId": "s-wt1", "timestamp": "2026-06-01T10:00:00Z", "cwd": str(wt1_dir)}],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-wt2" / "s2.jsonl",
            [{"type": "user", "sessionId": "s-wt2", "timestamp": "2026-06-02T10:00:00Z", "cwd": str(wt2_dir)}],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-priv" / "s3.jsonl",
            [{"type": "user", "sessionId": "s-priv", "timestamp": "2026-06-03T10:00:00Z", "cwd": str(priv_dir)}],
        )

        def fake_fetch(method: str, url: str, timeout: float) -> tuple[int, str, bytes]:
            if method == "HEAD" and url == "https://github.com/octocat/hello-world":
                return (200, url, b"")
            if method == "GET" and url == "https://api.github.com/repos/octocat/hello-world":
                body = json.dumps(
                    {"full_name": "octocat/Hello-World", "private": False, "language": "Python", "stargazers_count": 42}
                ).encode("utf-8")
                return (200, url, body)
            return (404, url, b"")

        stats = self._run(year=2026, sources=["claude_code"], offline=False, http_fetch=fake_fetch)
        proj = stats["projects"]
        self.assertEqual(proj["unique_count"], 3)
        self.assertEqual(proj["public_github_count"], 1)
        self.assertEqual(len(proj["public_repos"]), 1)
        self.assertEqual(proj["public_github_workspaces"], 2)
        self.assertEqual(proj["private_or_local_count"], 1)
        self.assertEqual(
            proj["public_github_workspaces"] + proj["private_or_local_count"],
            proj["unique_count"],
        )
        self.assertEqual(proj["public_repos"][0]["repo"], "octocat/Hello-World")
        self.assertEqual(proj["public_repos"][0]["sessions"], 2)

    def test_scope_metadata_zero_content_and_privacy_guarantees(self) -> None:
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-meta" / "s1.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "s-meta-1",
                    "timestamp": "2026-04-10T10:00:00Z",
                    "cwd": "C:/Users/alice/secret-client-repo",
                    "message": {
                        "role": "user",
                        "content": "CANARY_RAW_PROMPT sk-secret1234567890 C:\\Users\\alice\\secret.py",
                    },
                }
            ],
        )
        stats = self._run(year=2026, sources=["claude_code"], scope="metadata")
        self.assertIsNone(stats["prompt_insights"])
        self.assertIsNone(stats["session_highlights"])
        self.assertIsNone(stats["projects"]["local_projects"])
        pg = stats["meta"]["privacy_guarantees"]
        self.assertEqual(pg["scope"], "metadata")
        self.assertEqual(pg["projects_mode"], "public-github")
        self.assertTrue(pg["content_stripped"])
        self.assertTrue(pg["secrets_redacted"])
        self.assertTrue(pg["paths_anonymized"])
        self.assertTrue(pg["private_project_names_omitted"])
        self.assertTrue(pg["public_github_only"])
        serialized = json.dumps(stats)
        for leak in ("CANARY_RAW_PROMPT", "sk-secret1234567890", "secret-client-repo", "alice"):
            self.assertNotIn(leak, serialized)

    def test_scrubbing_helpers_comprehensive(self) -> None:
        raw = (
            "<system-reminder>HIDDEN_SYSTEM</system-reminder>\n"
            "Fix auth using `very_long_inline_code_span_with_secret_stuff()` and\n"
            "```python\napi_key = 'sk-insidecode123456'\n```\n"
            "Keys: sk-proj-abc12345678 gho_1234567890abc ghp_1234567890xyz "
            "github_pat_11ABCDEF012345 xoxb-12345-67890-abcdef AIzaSyD1234567890abc "
            "AKIAIOSFODNN7EXAMPLE eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.sig123 "
            "Bearer my_bearer_token_999\n"
            "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA\n-----END RSA PRIVATE KEY-----\n"
            "api_key=supersecret99 password='my_pass_123' https://admin:s3cr3t@corp.internal/git\n"
            "Mail alice.dev@secretcorp.com\n"
            "Paths: C:\\Users\\alice\\AppData\\Local\\app.py H:\\Code\\my-proj\\main.py "
            "/Users/bob/proj/a.ts /home/dev/work/b.py ~/secrets/key.pem"
        )
        scrubbed = collect.scrub_prompt_text(raw)
        for forbidden in (
            "HIDDEN_SYSTEM",
            "very_long_inline_code",
            "insidecode",
            "sk-proj-",
            "gho_",
            "ghp_",
            "github_pat_",
            "xoxb-",
            "AIza",
            "AKIA",
            "eyJhbG",
            "Bearer",
            "PRIVATE KEY",
            "MIIEowIBAAKCAQEA",
            "supersecret99",
            "my_pass_123",
            "admin:s3cr3t",
            "alice.dev@secretcorp.com",
            "C:\\Users",
            "H:\\Code",
            "AppData",
            "/Users/bob",
            "/home/dev",
            "~/secrets",
        ):
            self.assertNotIn(forbidden, scrubbed)
        self.assertIn("[REDACTED]", scrubbed)
        self.assertIn("[EMAIL]", scrubbed)
        self.assertIn("[PATH]", scrubbed)

        # Basename sanitization checks
        self.assertEqual(collect.sanitize_project_basename("H:\\Code\\year-of-agents"), "year-of-agents")
        self.assertEqual(collect.sanitize_project_basename("/Users/bob/confidential-project"), "confidential-project")
        self.assertEqual(collect.sanitize_project_basename("file:///c%3A/Code/demo-app"), "demo-app")
        self.assertEqual(collect.sanitize_project_basename("C:\\Users\\alice"), "(home)")
        self.assertIsNone(collect.sanitize_project_basename("C:\\Users\\alice\\AppData\\Local\\Temp"))
        self.assertIsNone(collect.sanitize_project_basename("C--Users-alice-Code-app"))
        self.assertIsNone(collect.sanitize_project_basename("0123456789abcdef0123456789abcdef"))

    def test_scope_prompts_insights_and_zero_raw_leaks(self) -> None:
        _write_jsonl(
            self.home / ".claude" / "projects" / "p1" / "s1.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "s1",
                    "timestamp": "2026-03-01T10:00:00Z",
                    "cwd": "C:/Users/alice/my-app",
                    "message": {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Fix the authentication timeout in C:\\Users\\alice\\auth.py with sk-secret12345678?",
                            },
                            {"type": "tool_result", "tool_use_id": "t1", "content": "CANARY_TOOL_RESULT_SECRET"},
                        ],
                    },
                },
                {
                    "type": "user",
                    "sessionId": "s1",
                    "timestamp": "2026-03-01T10:05:00Z",
                    "message": {
                        "role": "user",
                        "content": "Fix the authentication retry logic in /home/alice/retry.py",
                    },
                },
            ],
        )
        _write_jsonl(
            self.home / ".codex" / "sessions" / "2026" / "03" / "rollout-c1.jsonl",
            [
                {"timestamp": "2026-03-02T11:00:00Z", "type": "session_meta", "payload": {"id": "c1", "cwd": "/Users/bob/api"}},
                {
                    "timestamp": "2026-03-02T11:00:05Z",
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "user",
                        "content": [{"type": "input_text", "text": "帮我重构登录模块，为什么会超时？"}],
                    },
                },
                {
                    "timestamp": "2026-03-02T11:00:10Z",
                    "type": "response_item",
                    "payload": {
                        "type": "message",
                        "role": "user",
                        "content": "帮我重构一下 pytest 报错，Bearer tok_supersecret999\n```python\nsecret='ghp_1234567890ab'\n```",
                    },
                },
            ],
        )

        stats = self._run(year=2026, sources=["claude_code", "codex"], scope="prompts")
        self.assertIsNone(stats["session_highlights"])
        pg = stats["meta"]["privacy_guarantees"]
        self.assertEqual(pg["scope"], "prompts")
        self.assertFalse(pg["content_stripped"])
        self.assertTrue(pg["secrets_redacted"])
        self.assertTrue(pg["paths_anonymized"])

        pi = stats["prompt_insights"]
        self.assertIsNotNone(pi)
        self.assertEqual(pi["prompts_analyzed"], 4)
        self.assertGreater(pi["avg_chars"], 0)
        self.assertGreater(pi["median_chars"], 0)
        self.assertGreaterEqual(pi["max_chars"], pi["avg_chars"])
        self.assertEqual(pi["question_share_pct"], 50.0)
        lm = pi["language_mix"]
        self.assertAlmostEqual(lm["cjk_pct"] + lm["latin_pct"] + lm["mixed_pct"], 100.0, delta=0.5)
        self.assertGreater(lm["latin_pct"], 0)
        self.assertGreater(lm["cjk_pct"], 0)
        self.assertGreater(lm["mixed_pct"], 0)

        terms = {t["term"]: t["count"] for t in pi["top_terms"]}
        self.assertIn("authentication", terms)
        self.assertEqual(terms["authentication"], 2)
        for bad_term in ("redacted", "path", "email", "sk-secret", "ghp_", "bearer"):
            self.assertNotIn(bad_term, terms)

        self.assertTrue(len(pi["top_openers"]) >= 1)
        for op in pi["top_openers"]:
            self.assertLessEqual(len(op["opener"]), 12)
        openers_map = {o["opener"]: o["count"] for o in pi["top_openers"]}
        self.assertIn("fix the", openers_map)
        self.assertEqual(openers_map["fix the"], 2)

        serialized = json.dumps(stats, ensure_ascii=False)
        for leak in (
            "Fix the authentication timeout",
            "CANARY_TOOL_RESULT_SECRET",
            "sk-secret12345678",
            "ghp_1234567890ab",
            "Bearer",
            "tok_supersecret999",
            "C:\\Users\\alice",
            "/home/alice",
        ):
            self.assertNotIn(leak, serialized)

    def test_scope_deep_stratified_highlights_and_caps(self) -> None:
        # 6 sessions in 2026-01 (varying turn counts) + 2 sessions in 2026-02
        for idx in range(1, 7):
            rows = [
                {
                    "type": "user",
                    "sessionId": f"jan-{idx}",
                    "timestamp": f"2026-01-{idx:02d}T10:00:00Z",
                    "message": {
                        "role": "user",
                        "content": (
                            f"Jan task {idx} with sk-key12345678 and C:\\Users\\dev\\file.py "
                            + ("extra context words " * 6)
                        ),
                    },
                }
            ]
            for t in range(idx):
                rows.append(
                    {
                        "type": "assistant",
                        "sessionId": f"jan-{idx}",
                        "timestamp": f"2026-01-{idx:02d}T10:0{t + 1}:00Z",
                        "message": {
                            "id": f"m-{idx}-{t}",
                            "model": "claude-sonnet-4",
                            "content": [{"type": "text", "text": "CANARY_ASSISTANT_REPLY"}],
                        },
                    }
                )
            _write_jsonl(self.home / ".claude" / "projects" / "p1" / f"jan-{idx}.jsonl", rows)

        for idx in range(1, 3):
            _write_jsonl(
                self.home / ".claude" / "projects" / "p1" / f"feb-{idx}.jsonl",
                [
                    {
                        "type": "user",
                        "sessionId": f"feb-{idx}",
                        "timestamp": f"2026-02-{idx:02d}T09:00:00Z",
                        "message": {"role": "user", "content": f"Feb debug {idx} email bob@secret.org"},
                    }
                ],
            )

        stats = self._run(year=2026, sources=["claude_code"], scope="deep")
        self.assertIsNotNone(stats["prompt_insights"])
        highlights = stats["session_highlights"]
        self.assertIsNotNone(highlights)
        # 4 capped from Jan + 2 from Feb = 6
        self.assertEqual(len(highlights), 6)
        jan_items = [h for h in highlights if h["month"] == "2026-01"]
        self.assertEqual(len(jan_items), 4)
        # Highest-activity sessions (turns 4,5,6,7 -> jan-3..jan-6) chosen
        self.assertEqual(sorted(h["turns"] for h in jan_items), [4, 5, 6, 7])
        for h in highlights:
            self.assertEqual(set(h.keys()), {"month", "date", "harness", "turns", "topic_snippet"})
            self.assertLessEqual(len(h["topic_snippet"]), 90)
        serialized = json.dumps(stats)
        for leak in ("CANARY_ASSISTANT_REPLY", "sk-key12345678", "C:\\Users\\dev", "bob@secret.org"):
            self.assertNotIn(leak, serialized)

        # Multi-year (>12 months) must cap total highlights at <= 48
        for yr, m_list in ((2025, range(1, 13)), (2026, range(3, 8))):
            for m in m_list:
                for k in range(1, 5):
                    _write_jsonl(
                        self.home / ".claude" / "projects" / "p1" / f"cap-{yr}-{m}-{k}.jsonl",
                        [
                            {
                                "type": "user",
                                "sessionId": f"cap-{yr}-{m}-{k}",
                                "timestamp": f"{yr}-{m:02d}-0{k}T12:00:00Z",
                                "message": {"role": "user", "content": f"Topic {yr}-{m}-{k}"},
                            }
                        ],
                    )
        stats_all = self._run(year=None, sources=["claude_code"], scope="deep")
        self.assertLessEqual(len(stats_all["session_highlights"]), 48)
        self.assertGreaterEqual(len(stats_all["session_highlights"]), 36)

    def test_projects_none_and_all_modes_and_cli(self) -> None:
        pub_dir = self.home / "Code" / "oss-public"
        (pub_dir / ".git").mkdir(parents=True)
        (pub_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = https://github.com/octocat/hello-world.git\n',
            encoding="utf-8",
        )
        priv_dir = self.home / "Work" / "private-payroll"
        priv_dir.mkdir(parents=True)
        appdata_dir = self.home / "AppData" / "Local" / "scratch-ws"
        appdata_dir.mkdir(parents=True)

        _write_jsonl(
            self.home / ".claude" / "projects" / "p-pub" / "s1.jsonl",
            [
                {"type": "user", "sessionId": "s1", "timestamp": "2026-05-01T10:00:00Z", "cwd": str(pub_dir)},
                {"type": "user", "sessionId": "s1b", "timestamp": "2026-05-02T10:00:00Z", "cwd": str(pub_dir)},
            ],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-priv" / "s2.jsonl",
            [{"type": "user", "sessionId": "s2", "timestamp": "2026-05-03T10:00:00Z", "cwd": str(priv_dir)}],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-app" / "s3.jsonl",
            [{"type": "user", "sessionId": "s3", "timestamp": "2026-05-04T10:00:00Z", "cwd": str(appdata_dir)}],
        )

        calls: list[tuple[str, str]] = []

        def fake_fetch(method: str, url: str, timeout: float) -> tuple[int, str, bytes]:
            calls.append((method, url))
            if method == "HEAD" and url == "https://github.com/octocat/hello-world":
                return (200, url, b"")
            if method == "GET" and url == "https://api.github.com/repos/octocat/hello-world":
                return (
                    200,
                    url,
                    json.dumps({"full_name": "octocat/Hello-World", "private": False, "language": "Python", "stargazers_count": 42}).encode("utf-8"),
                )
            return (404, url, b"")

        # 1) --projects none: zero GitHub requests even when offline=False
        stats_none = self._run(
            year=2026,
            sources=["claude_code"],
            offline=False,
            http_fetch=fake_fetch,
            projects_mode="none",
        )
        self.assertEqual(calls, [])
        self.assertEqual(stats_none["projects"]["public_repos"], [])
        self.assertEqual(stats_none["projects"]["public_github_count"], 0)
        self.assertEqual(stats_none["projects"]["public_github_workspaces"], 0)
        self.assertIsNone(stats_none["projects"]["local_projects"])
        pg_none = stats_none["meta"]["privacy_guarantees"]
        self.assertEqual(pg_none["projects_mode"], "none")
        self.assertTrue(pg_none["private_project_names_omitted"])
        self.assertFalse(pg_none["public_github_only"])

        # 2) --projects all: keeps public_repos AND emits basename-only local_projects
        stats_all = self._run(
            year=2026,
            sources=["claude_code"],
            offline=False,
            http_fetch=fake_fetch,
            projects_mode="all",
        )
        self.assertTrue(len(calls) > 0)
        self.assertEqual(stats_all["projects"]["public_github_count"], 1)
        lp = stats_all["projects"]["local_projects"]
        self.assertIsNotNone(lp)
        names = {p["name"]: p for p in lp}
        self.assertEqual(set(names.keys()), {"oss-public", "private-payroll"})
        self.assertTrue(names["oss-public"]["is_public_github"])
        self.assertEqual(names["oss-public"]["sessions"], 2)
        self.assertEqual(names["oss-public"]["first_date"], "2026-05-01")
        self.assertEqual(names["oss-public"]["last_date"], "2026-05-02")
        self.assertFalse(names["private-payroll"]["is_public_github"])
        self.assertEqual(names["private-payroll"]["sessions"], 1)
        self.assertEqual(names["private-payroll"]["first_date"], "2026-05-03")
        self.assertEqual(names["private-payroll"]["last_date"], "2026-05-03")
        pub_repo = stats_all["projects"]["public_repos"][0]
        self.assertEqual(pub_repo["first_date"], "2026-05-01")
        self.assertEqual(pub_repo["last_date"], "2026-05-02")
        pg_all = stats_all["meta"]["privacy_guarantees"]
        self.assertEqual(pg_all["projects_mode"], "all")
        self.assertFalse(pg_all["private_project_names_omitted"])
        self.assertFalse(pg_all["public_github_only"])

        # Ensure parent directory paths never leak in local_projects
        serialized_lp = json.dumps(lp)
        for leak in (str(self.home), "Code", "Work", "AppData", "scratch-ws", "/", "\\"):
            self.assertNotIn(leak, serialized_lp)

        # 3) CLI parsing test for --scope and --projects
        out_fp = self.home / "out" / "cli_scope.json"
        rc = collect.main(
            [
                "--year",
                "2026",
                "--output",
                str(out_fp),
                "--sources",
                "aider",
                "--scope",
                "deep",
                "--projects",
                "none",
            ]
        )
        self.assertEqual(rc, 0)
        cli_data = json.loads(out_fp.read_text(encoding="utf-8"))
        self.assertEqual(cli_data["meta"]["privacy_guarantees"]["scope"], "deep")
        self.assertEqual(cli_data["meta"]["privacy_guarantees"]["projects_mode"], "none")
        self.assertIsNotNone(cli_data["prompt_insights"])
        self.assertEqual(cli_data["session_highlights"], [])
        self.assertIsNone(cli_data["projects"]["local_projects"])

    def test_canonical_model_family_merges_router_variants(self) -> None:
        cases = {
            "klarkxy/kimi-k3.1-pro": "kimi-k3.1-pro",
            "kimi-code-cn~k3.1-pro": "kimi-k3.1-pro",
            "auto~kimi-k3": "kimi-k3",
            "group/auto-kimi-k3": "kimi-k3",
            "MiniMax-M3.1-Flash-Preview": "minimax-m3.1-flash",
            "minimax-code/MiniMax-M3.1-Flash": "minimax-m3.1-flash",
            "auto/minimax-m3.1-flash": "minimax-m3.1-flash",
            "claude-opus-4-6-20260101": "claude-opus-4.6",
            "klarkxy~claude-opus-5-5": "claude-opus-5.5",
            "claude-3-5-sonnet-20241022": "claude-3.5-sonnet",
            "klarkxy/deepseek-v4-1-flash": "deepseek-v4.1-flash",
            "opus": "claude-opus",
            "kiro-claude-opus-5.5": "claude-opus-5.5",
            "gpt-5-mini": "gpt-5-mini",
            "grok-4.7-build": "grok-4.7-build",
            "klarkxy/swe-2": "swe-2",
        }
        for raw, expected in cases.items():
            self.assertEqual(collect.canonical_model_family(raw), expected, msg=raw)

    def test_resolve_auto_year_recaps_previous_year_in_jan_feb(self) -> None:
        from datetime import date

        self.assertEqual(collect.resolve_auto_year(date(2027, 1, 10)), 2026)
        self.assertEqual(collect.resolve_auto_year(date(2027, 2, 28)), 2026)
        self.assertEqual(collect.resolve_auto_year(date(2027, 3, 1)), 2027)
        self.assertEqual(collect.resolve_auto_year(date(2026, 12, 16)), 2026)

    @staticmethod
    def _timed_session(harness: str, key: str, start: datetime, minutes: int, step: int = 10) -> "collect.SessionRecord":
        from datetime import timedelta

        s = collect.SessionRecord(harness=harness, session_key=key)
        for m in range(0, minutes + 1, step):
            s.record_ts(start + timedelta(minutes=m))
        return s

    def test_activity_timeline_concurrency_wall_clock_and_real_sleep(self) -> None:
        utc = timezone.utc
        sessions = [
            self._timed_session("claude_code", "a", datetime(2026, 3, 1, 22, 0, tzinfo=utc), 60),
            self._timed_session("codex", "b", datetime(2026, 3, 1, 22, 30, tzinfo=utc), 60),
            self._timed_session("codex", "c", datetime(2026, 3, 2, 3, 10, tzinfo=utc), 30),
            self._timed_session("codex", "d", datetime(2026, 3, 2, 7, 0, tzinfo=utc), 30),
            self._timed_session("cursor", "e", datetime(2026, 3, 5, 3, 30, tzinfo=utc), 60),
        ]
        act = collect._analyze_activity_timeline(sessions, utc)
        self.assertEqual(act["agent_hours"], 4.0)
        self.assertEqual(act["wall_clock_hours"], 3.5)
        self.assertEqual(act["parallelism_ratio"], 1.14)
        self.assertEqual(act["peak_concurrency"], {"agents": 2, "date": "2026-03-01", "time_label": "22:30"})
        self.assertEqual(act["longest_continuous"]["minutes"], 60.0)
        # Night of 03-01: longest gap overlapping 02:00-06:00 is 23:30 -> 03:10 (220 min), one real night
        self.assertEqual(
            act["shortest_sleep"],
            {
                "night_of": "2026-03-01",
                "quiet_from": "23:30",
                "quiet_from_date": "2026-03-01",
                "resumed_at": "03:10",
                "resumed_date": "2026-03-02",
                "minutes": 220.0,
            },
        )
        self.assertEqual(act["nights_active_at_4am"], 1)

    def test_build_stats_headline_families_and_case_merge(self) -> None:
        utc = timezone.utc
        s1 = self._timed_session("minimax", "s1", datetime(2026, 6, 1, 10, 0, tzinfo=utc), 30)
        s1.add_usage("MiniMax-M3", inp=100, out=10)
        s1.add_usage("minimax-m3", inp=50, out=5)
        s2 = self._timed_session("dsh", "s2", datetime(2026, 6, 2, 10, 0, tzinfo=utc), 30)
        s2.add_usage("minimax/MiniMax-M3", inp=1000, out=100)
        s3 = self._timed_session("dsh", "s3", datetime(2026, 6, 3, 10, 0, tzinfo=utc), 30)
        s3.add_usage("claude-sonnet-4-5-20250929", inp=10, out=1)

        stats = collect.build_stats(
            [s1, s2, s3],
            [],
            target_year=2026,
            platform_name="windows",
            local_tz=utc,
            now_utc=datetime(2026, 12, 15, 12, 0, tzinfo=utc),
            offline=True,
            projects_mode="none",
        )
        self.assertEqual(list(stats.keys())[:2], ["meta", "headline"])
        raw_models = [m["model"] for m in stats["models"]["breakdown"]]
        self.assertEqual(len({m.lower() for m in raw_models}), len(raw_models))
        merged = next(m for m in stats["models"]["breakdown"] if m["model"].lower() == "minimax-m3")
        self.assertEqual(merged["sessions"], 1)
        self.assertEqual(merged["tokens"]["total"], 165)

        fams = {f["family"]: f for f in stats["models"]["family_breakdown"]}
        self.assertEqual(set(fams), {"minimax-m3", "claude-sonnet-4.5"})
        self.assertEqual(fams["minimax-m3"]["sessions"], 2)
        self.assertEqual(fams["minimax-m3"]["tokens_total"], 1265)
        self.assertEqual(stats["models"]["family_breakdown"][0]["family"], "minimax-m3")

        hl = stats["headline"]
        self.assertEqual(hl["sessions"], 3)
        self.assertEqual(hl["tokens_fresh"], hl["tokens_total"])
        self.assertFalse(any("cache re-reads" in c for c in hl["caveats"]))
        self.assertEqual(hl["top_model_family"]["family"], "minimax-m3")
        self.assertEqual(hl["model_families_used"], 2)
        self.assertEqual(hl["harnesses_used"], 2)
        self.assertEqual(hl["wall_clock_hours"], 1.5)
        self.assertEqual(stats["totals"]["agent_hours"], 1.5)
        sig = hl["year_signature"]
        self.assertTrue(0 <= sig["energy"] <= 100)
        self.assertNotIn("rarity", sig)
        self.assertEqual(set(sig["axes"]), {"volume", "intensity", "consistency", "orchestration", "breadth"})
        self.assertNotIn("archetype", sig)
        seed = hl["creative_seed"]
        self.assertTrue(1 <= seed["motif"] <= 36 and 1 <= seed["alt_motif"] <= 36)
        self.assertTrue(1 <= seed["transition"] <= 7 and 0 <= seed["hue"] < 360)
        # Deterministic for the same input
        again = collect.build_stats(
            [s1, s2, s3], [], target_year=2026, platform_name="windows", local_tz=utc,
            now_utc=datetime(2026, 12, 15, 12, 0, tzinfo=utc), offline=True, projects_mode="none",
        )
        self.assertEqual(again["headline"]["creative_seed"], seed)
        # Partial pricing coverage -> lower-bound caveat
        usd = hl["estimated_api_usd"]
        self.assertIsNotNone(usd)
        self.assertTrue(usd["is_lower_bound"])
        self.assertTrue(any("lower bound" in c for c in hl["caveats"]))

    def test_headline_caveats_for_cache_projects_and_agent_quiet_time(self) -> None:
        utc = timezone.utc
        s = self._timed_session("claude_code", "c1", datetime(2026, 4, 1, 23, 0, tzinfo=utc), 60)
        s.add_usage("claude-sonnet-4", inp=100, out=50, cache_read=9000, cache_write=10)
        s.project_hash = "abc123"
        s2 = self._timed_session("claude_code", "c2", datetime(2026, 4, 2, 6, 0, tzinfo=utc), 30)
        stats = collect.build_stats(
            [s, s2], [], target_year=2026, platform_name="windows", local_tz=utc,
            now_utc=datetime(2026, 12, 15, 12, 0, tzinfo=utc), offline=True, projects_mode="none",
        )
        hl = stats["headline"]
        self.assertEqual(hl["tokens_fresh"], 160)
        self.assertEqual(hl["tokens_total"], 9160)
        joined = " ".join(hl["caveats"])
        self.assertIn("cache re-reads", joined)
        self.assertIn("public_github_workspaces + private_or_local_count", joined)
        self.assertIn("your agents rested", joined)

    def test_prompt_insights_flags_pasted_blobs(self) -> None:
        pi = collect._compute_prompt_insights(["why is this failing?"] * 19 + ["x" * 5000])
        self.assertEqual(pi["max_chars"], 5000)
        self.assertTrue(pi["max_chars_is_paste"])
        self.assertEqual(pi["long_paste_prompts"], 1)
        self.assertEqual(pi["p95_chars"], len("why is this failing?"))

    def test_year_signature_has_no_tiers_or_titles(self) -> None:
        light = collect._compute_year_signature(
            tokens_total=None, sessions=1, active_days=1, longest_streak=1,
            peak_concurrency=1, parallelism_ratio=1.0, harness_count=1, model_family_count=1,
        )
        self.assertEqual(light["axes_ranked"][0], "breadth")
        for banned in ("rarity", "archetype", "title"):
            self.assertNotIn(banned, light)
        conductor = collect._compute_year_signature(
            tokens_total=10**8, sessions=50, active_days=20, longest_streak=3,
            peak_concurrency=10, parallelism_ratio=3.0, harness_count=2, model_family_count=2,
        )
        self.assertEqual(conductor["axes_ranked"][0], "orchestration")
        maxed = collect._compute_year_signature(
            tokens_total=10**12, sessions=50000, active_days=365, longest_streak=365,
            peak_concurrency=50, parallelism_ratio=5.0, harness_count=20, model_family_count=40,
        )
        self.assertEqual(maxed["energy"], 100)
        self.assertEqual(maxed["axes_ranked"][0], "orchestration")  # tie-break order

    def test_devin_large_db_counts_only_indexed_messages(self) -> None:
        db_path = self.appdata / "devin" / "cli" / "sessions.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "CREATE TABLE sessions (id TEXT PRIMARY KEY, working_directory TEXT, model TEXT, "
            "created_at INTEGER, last_activity_at INTEGER)"
        )
        conn.execute(
            "CREATE TABLE message_nodes (row_id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, "
            "node_id INTEGER, chat_message TEXT, created_at INTEGER)"
        )
        conn.execute("CREATE TABLE message_search_docsize (id INTEGER PRIMARY KEY, sz BLOB)")
        t_ms = int(datetime(2026, 10, 1, 9, 0, tzinfo=timezone.utc).timestamp() * 1000)
        conn.execute("INSERT INTO sessions VALUES ('dv-1', '/w/x', 'swe-2', ?, ?)", (t_ms, t_ms + 600000))
        conn.execute("INSERT INTO sessions VALUES ('dv-2', '/w/y', 'swe-2', ?, ?)", (t_ms, t_ms + 600000))
        for i in range(10):  # 10 raw nodes: user, assistant, and 8 tool call/result rows
            conn.execute(
                "INSERT INTO message_nodes (session_id, node_id, chat_message, created_at) VALUES ('dv-1', ?, '{}', ?)",
                (i, t_ms + i),
            )
        conn.execute("INSERT INTO message_nodes (session_id, node_id, chat_message, created_at) VALUES ('dv-2', 0, '{}', ?)", (t_ms,))
        conn.execute("INSERT INTO message_search_docsize VALUES (1, x'00'), (2, x'00'), (3, x'00')")
        conn.commit()
        conn.close()

        with mock.patch.object(collect, "DEVIN_LARGE_DB_BYTES", 0):
            stats = self._run(year=2026, sources=["devin"])
        self.assertEqual(stats["totals"]["sessions"], 2)
        # Only 3 indexed text messages count; dv-2 has no indexed rows -> honest null, not inflated
        self.assertEqual(stats["totals"]["turns"], 3)
        self.assertEqual(stats["fun_outliers"]["single_session_max_turns"]["turns"], 3)

    def test_deep_highlight_sizing_options_and_validation(self) -> None:
        long_prompt = (
            "Rewrite the entire local agent orchestration runtime before spring and keep zero regressions "
            "across twenty-five adapters with secret sk-live1234567890 removed cleanly"
        )
        for idx in range(1, 8):
            _write_jsonl(
                self.home / ".claude" / "projects" / "p-letter" / f"jan-{idx}.jsonl",
                [
                    {
                        "type": "user",
                        "sessionId": f"jan-{idx}",
                        "timestamp": f"2026-01-{idx:02d}T10:00:00Z",
                        "message": {"role": "user", "content": f"Goal {idx}: {long_prompt}"},
                    }
                ],
            )

        out_fp = self.home / "out" / "letter_highlights.json"
        with mock.patch.object(collect.Path, "home", return_value=self.home):
            rc = collect.main(
                [
                    "--year",
                    "2026",
                    "--sources",
                    "claude_code",
                    "--scope",
                    "deep",
                    "--projects",
                    "none",
                    "--offline",
                    "--highlight-chars",
                    "140",
                    "--highlights-per-month",
                    "6",
                    "--output",
                    str(out_fp),
                ]
            )
        self.assertEqual(rc, 0)
        data = json.loads(out_fp.read_text(encoding="utf-8"))
        highlights = data["session_highlights"]
        self.assertEqual(len(highlights), 6)
        for item in highlights:
            self.assertGreater(len(item["topic_snippet"]), 90)
            self.assertLessEqual(len(item["topic_snippet"]), 140)
            self.assertNotIn("sk-live1234567890", item["topic_snippet"])

        with mock.patch("sys.stderr"):
            with self.assertRaises(SystemExit):
                collect.parse_args(["--highlight-chars", "999"])
            with self.assertRaises(SystemExit):
                collect.parse_args(["--highlights-per-month", "0"])

        # Eager API validation even when scope != deep
        with self.assertRaises(ValueError):
            collect.collect_all(
                target_year=2026,
                sources=["claude_code"],
                home=self.home,
                env=self.env,
                scope="metadata",
                highlight_chars=5,
            )
        with self.assertRaises(ValueError):
            collect.collect_all(
                target_year=2026,
                sources=["claude_code"],
                home=self.home,
                env=self.env,
                scope="prompts",
                highlights_per_month=0,
            )

        # Default 90-char English word-boundary backtrack stays at index 40 (backwards-compatible)
        boundary_prompt = "Refactor the payment module and check ok " + ("x" * 60)
        self.assertEqual(boundary_prompt[:87].rfind(" "), 40)
        boundary_sess = collect.SessionRecord(
            harness="claude_code",
            session_key="b-1",
            started_at=datetime(2026, 4, 1, 10, 0, tzinfo=timezone.utc),
            user_prompts=[boundary_prompt],
        )
        b_highlights = collect._build_session_highlights([boundary_sess], timezone.utc)
        self.assertEqual(b_highlights[0]["topic_snippet"], "Refactor the payment module and check ok...")

        # Multi-year --year all with small highlights_per_month still covers every month including latest year
        multi_sessions = [
            collect.SessionRecord(
                harness="claude_code",
                session_key=f"m-{yr}-{mo}",
                started_at=datetime(yr, mo, 5, 10, 0, tzinfo=timezone.utc),
                user_prompts=[f"Work in {yr}-{mo:02d}"],
            )
            for yr, months in ((2025, range(1, 13)), (2026, range(1, 6)))
            for mo in months
        ]
        m_highlights = collect._build_session_highlights(multi_sessions, timezone.utc, highlights_per_month=1)
        self.assertEqual(len(m_highlights), 17)
        self.assertIn("2026-05", {h["month"] for h in m_highlights})

    def test_narrative_receipts_dynasties_abandoned_and_privacy(self) -> None:
        abandoned_dir = self.home / "Work" / "feb-hype-app"
        abandoned_dir.mkdir(parents=True)
        keeper_dir = self.home / "Work" / "yearlong-core"
        keeper_dir.mkdir(parents=True)
        oneshot_dir = self.home / "Work" / "weekend-toy"
        oneshot_dir.mkdir(parents=True)

        # Q1: 5 sessions on Codex (gpt-4.1) -> abandoned by Dec; H2: 6 sessions on Claude Code (claude-opus-4.6)
        for day in (5, 8, 12, 16, 20):
            _write_jsonl(
                self.home / ".codex" / "sessions" / "2026" / "02" / f"rollout-{day}.jsonl",
                [
                    {
                        "type": "session_meta",
                        "timestamp": f"2026-02-{day:02d}T10:00:00Z",
                        "payload": {"id": f"cx-{day}", "cwd": str(abandoned_dir if day < 20 else keeper_dir)},
                    },
                    {
                        "type": "token_usage_record",
                        "timestamp": f"2026-02-{day:02d}T10:01:00Z",
                        "payload": {
                            "response_id": f"resp-{day}",
                            "model": "gpt-4.1",
                            "usage": {"input_tokens": 100, "cached_input_tokens": 0, "output_tokens": 50},
                        },
                    },
                    {
                        "type": "event_msg",
                        "timestamp": f"2026-02-{day:02d}T10:02:00Z",
                        "payload": {"type": "user_message", "message": "Ship feb hype app"},
                    },
                ],
            )

        # One-shot project in May
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-one" / "one.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "one-1",
                    "timestamp": "2026-05-10T10:00:00Z",
                    "cwd": str(oneshot_dir),
                    "message": {"role": "user", "content": "Quick experiment"},
                },
                {
                    "type": "assistant",
                    "sessionId": "one-1",
                    "timestamp": "2026-05-10T10:01:00Z",
                    "message": {"id": "m-one", "model": "claude-opus-4-6", "usage": {"input_tokens": 10, "output_tokens": 5}},
                },
            ],
        )

        # H2: 6 sessions on Claude Code across Aug & Dec on keeper_dir
        for idx, ts in enumerate(
            (
                "2026-08-03T10:00:00Z",
                "2026-08-10T10:00:00Z",
                "2026-12-01T10:00:00Z",
                "2026-12-05T10:00:00Z",
                "2026-12-10T10:00:00Z",
                "2026-12-12T10:00:00Z",
            ),
            start=1,
        ):
            _write_jsonl(
                self.home / ".claude" / "projects" / "p-keep" / f"keep-{idx}.jsonl",
                [
                    {
                        "type": "user",
                        "sessionId": f"keep-{idx}",
                        "timestamp": ts,
                        "cwd": str(keeper_dir),
                        "message": {"role": "user", "content": "Keep building core"},
                    },
                    {
                        "type": "assistant",
                        "sessionId": f"keep-{idx}",
                        "timestamp": ts,
                        "message": {
                            "id": f"mk-{idx}",
                            "model": "claude-opus-4-6",
                            "usage": {"input_tokens": 20, "output_tokens": 10},
                        },
                    },
                ],
            )

        # 1) --projects all: surfaces sanitized leaf names for abandoned & longest-running projects
        stats_all = self._run(year=2026, sources=["codex", "claude_code"], projects_mode="all")
        nr = stats_all["narrative_receipts"]
        self.assertEqual(nr["period_span"]["first_active_date"], "2026-02-05")
        self.assertEqual(nr["period_span"]["last_active_date"], "2026-12-12")
        self.assertEqual(nr["period_span"]["h1_sessions"], 6)
        self.assertEqual(nr["period_span"]["h2_sessions"], 6)
        self.assertEqual(nr["period_span"]["busiest_month"]["month"], "2026-02")
        self.assertEqual(nr["period_span"]["quietest_active_month"]["month"], "2026-05")

        self.assertEqual(nr["harness_shifts"]["dynasty_changes"], 1)
        self.assertEqual([d["harness"] for d in nr["harness_shifts"]["dynasties"]], ["codex", "claude_code"])
        self.assertEqual([h["harness"] for h in nr["harness_shifts"]["abandoned_harnesses"]], ["codex"])
        self.assertEqual(nr["harness_shifts"]["abandoned_harnesses"][0]["sessions"], 5)

        self.assertEqual(nr["model_shifts"]["dynasty_changes"], 1)
        self.assertEqual([d["family"] for d in nr["model_shifts"]["dynasties"]], ["gpt-4.1", "claude-opus-4.6"])

        pl = nr["project_lifecycles"]
        self.assertEqual(pl["one_session_graveyard"], 1)
        self.assertEqual(pl["abandoned_count"], 1)
        self.assertEqual([p["name"] for p in pl["named_abandoned"]], ["feb-hype-app"])
        self.assertEqual(pl["named_abandoned"][0]["first_date"], "2026-02-05")
        self.assertEqual(pl["named_abandoned"][0]["last_date"], "2026-02-16")
        self.assertEqual(pl["named_longest_running"][0]["name"], "yearlong-core")
        self.assertNotIn("Work", json.dumps(nr))

        # 2) --projects public-github (online, verified): exposes only verified owner/repo slugs
        (abandoned_dir / ".git").mkdir(parents=True)
        (abandoned_dir / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = https://github.com/octocat/feb-hype-app.git\n',
            encoding="utf-8",
        )

        def fake_pub_fetch(method: str, url: str, timeout: float) -> tuple[int, str, bytes]:
            if method == "HEAD" and url == "https://github.com/octocat/feb-hype-app":
                return (200, url, b"")
            return (404, url, b"")

        stats_pub = self._run(
            year=2026,
            sources=["codex", "claude_code"],
            offline=False,
            http_fetch=fake_pub_fetch,
            projects_mode="public-github",
        )
        pl_pub = stats_pub["narrative_receipts"]["project_lifecycles"]
        self.assertEqual([p["name"] for p in pl_pub["named_abandoned"]], ["octocat/feb-hype-app"])
        self.assertEqual([p["name"] for p in pl_pub["named_longest_running"]], ["octocat/feb-hype-app"])
        self.assertNotIn("yearlong-core", json.dumps(pl_pub))

        # 3) --projects none: keeps anonymous counts, emits ZERO project names
        stats_none = self._run(year=2026, sources=["codex", "claude_code"], projects_mode="none")
        pl_none = stats_none["narrative_receipts"]["project_lifecycles"]
        self.assertEqual(pl_none["one_session_graveyard"], 1)
        self.assertEqual(pl_none["abandoned_count"], 1)
        self.assertEqual(pl_none["named_abandoned"], [])
        self.assertEqual(pl_none["named_longest_running"], [])

        # 3) --year all: h1_sessions / h2_sessions are None (no multi-year conflation)
        stats_multi = self._run(year=None, sources=["codex", "claude_code"], projects_mode="none")
        self.assertIsNone(stats_multi["narrative_receipts"]["period_span"]["h1_sessions"])
        self.assertIsNone(stats_multi["narrative_receipts"]["period_span"]["h2_sessions"])

        # 4) Empty data: safe defaults without errors
        stats_empty = self._run(year=2025, sources=["codex", "claude_code"], projects_mode="none")
        self.assertEqual(stats_empty["narrative_receipts"]["harness_shifts"]["dynasties"], [])
        self.assertIsNone(stats_empty["narrative_receipts"]["period_span"]["busiest_month"])
        self.assertIsNone(stats_empty["narrative_receipts"]["project_lifecycles"]["longest_running_span_days"])

    def test_letter_profile_and_automated_prompt_filtering(self) -> None:
        priv_dir = self.home / "PrivateWork" / "secret-diary-app"
        priv_dir.mkdir(parents=True)

        # Mix genuine human multi-turn conversations with harness/cron/subagent noise
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-human" / "mar-story.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "mar-story",
                    "timestamp": "2026-03-10T15:20:00Z",
                    "cwd": str(priv_dir),
                    "message": {
                        "role": "user",
                        "content": "<agent-context>sessionId: s1</agent-context>\n<USER_REQUEST>你可以帮我做什么？我想从零做一个互动小说编辑器</USER_REQUEST>",
                    },
                },
                {
                    "type": "user",
                    "sessionId": "mar-story",
                    "timestamp": "2026-03-10T15:25:00Z",
                    "message": {
                        "role": "user",
                        "content": "[runaway guard] The immediately repeated tool action has now occurred 3 times.",
                    },
                },
                {
                    "type": "user",
                    "sessionId": "mar-story",
                    "timestamp": "2026-03-10T15:30:00Z",
                    "message": {
                        "role": "user",
                        "content": "不对，这个排版太糙了，不要给我堆一堆指标卡片，要求克制有质感",
                    },
                },
                {
                    "type": "user",
                    "sessionId": "mar-story",
                    "timestamp": "2026-03-10T15:40:00Z",
                    "message": {
                        "role": "user",
                        "content": "其实我今天有点累了，先留个干净的草稿明天再接着磨，sk-secret9999999",
                    },
                },
                {
                    "type": "assistant",
                    "sessionId": "mar-story",
                    "timestamp": "2026-03-10T15:41:00Z",
                    "message": {"id": "m-1", "model": "claude-opus-4-6", "content": [{"type": "text", "text": "CANARY_SECRET_REPLY"}]},
                },
            ],
        )
        # Pure automated cron / subagent session that must be filtered out
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-cron" / "dec-cron.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "dec-cron",
                    "timestamp": "2026-12-20T03:00:00Z",
                    "cwd": str(priv_dir),
                    "message": {
                        "role": "user",
                        "content": "[System CronTask] 统一推进后台队列任务，用户要求尽量提高并发",
                    },
                },
                {
                    "type": "user",
                    "sessionId": "dec-cron",
                    "timestamp": "2026-12-20T03:05:00Z",
                    "message": {
                        "role": "user",
                        "content": "Implement CLI help UX only in cmd/app. Scope: main.go and help.go. resultDelivery: runtime-managed.",
                    },
                },
                {
                    "type": "user",
                    "sessionId": "dec-cron",
                    "timestamp": "2026-12-20T03:10:00Z",
                    "message": {"role": "user", "content": "time sampled checkpoint 123"},
                },
                {
                    "type": "user",
                    "sessionId": "dec-cron",
                    "timestamp": "2026-12-20T03:12:00Z",
                    "message": {
                        "role": "user",
                        "content": "<background-task-finished> Local background tasks have finished in this conversation. Use task_output with each task_id",
                    },
                },
                {
                    "type": "user",
                    "sessionId": "dec-cron",
                    "timestamp": "2026-12-20T03:15:00Z",
                    "message": {
                        "role": "user",
                        "content": "Agent session-92f8d2b3-6107 sent a message: 请现在收敛已有证据返回",
                    },
                },
                {
                    "type": "user",
                    "sessionId": "dec-cron",
                    "timestamp": "2026-12-20T03:16:00Z",
                    "message": {
                        "role": "user",
                        "content": "Briefly summarize the subagent results before closing unless further work is needed.",
                    },
                },
            ],
        )
        # Explicit NSFW/gore creative prompt should be excluded from sampled dossier excerpts
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-human" / "nov-nsfw.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "nov-nsfw",
                    "timestamp": "2026-11-18T12:00:00Z",
                    "message": {
                        "role": "user",
                        "content": "帮我找一点 R18G 秀色小说素材，不要太温和",
                    },
                }
            ],
        )
        # Late-year genuine human session (with Cursor-style wrapper tags)
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-human" / "dec-human.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "dec-human",
                    "timestamp": "2026-12-22T10:15:00Z",
                    "cwd": str(priv_dir),
                    "message": {
                        "role": "user",
                        "content": "<timestamp>Tue Dec 22 2026</timestamp> <user_query>我觉得年底了该做点减法，把之前那些烂尾的小工具整理一下，别再开新坑了</user_query>",
                    },
                }
            ],
        )

        # 1) Full profile: omits letter_dossier key completely so full schema stays unchanged
        meta_full = self._run(year=2026, sources=["claude_code"], scope="metadata", projects_mode="none")
        self.assertNotIn("letter_dossier", meta_full)
        prompts_full = self._run(year=2026, sources=["claude_code"], scope="prompts", projects_mode="none")
        self.assertNotIn("letter_dossier", prompts_full)
        self.assertEqual(prompts_full["prompt_insights"]["prompts_analyzed"], 5)
        # dec-cron is structurally dropped at the session level (resultDelivery: runtime-managed);
        # only mar-story's [runaway guard] remains to be filtered at text level.
        self.assertEqual(prompts_full["prompt_insights"]["automated_prompts_filtered"], 1)

        # 2) Letter profile with deep scope & --projects none: omits BI audit tables, keeps rich scrubbed dossier
        letter_out = self.home / "out" / "letter.json"
        with mock.patch.object(collect.Path, "home", return_value=self.home):
            rc = collect.main(
                [
                    "--year",
                    "2026",
                    "--sources",
                    "claude_code",
                    "--profile",
                    "letter",
                    "--scope",
                    "deep",
                    "--projects",
                    "none",
                    "--offline",
                    "--output",
                    str(letter_out),
                ]
            )
        self.assertEqual(rc, 0)
        ldata = json.loads(letter_out.read_text(encoding="utf-8"))
        self.assertEqual(ldata["meta"]["profile"], "letter")
        self.assertNotIn("sources_discovered", ldata["meta"])
        for omitted in ("totals", "tools", "models", "temporal", "headline", "narrative_receipts"):
            self.assertNotIn(omitted, ldata)

        dossier = ldata["letter_dossier"]
        self.assertEqual(dossier["human_prompts_total"], 5)
        self.assertEqual(dossier["automated_prompts_filtered"], 1)
        self.assertEqual(dossier["first_contact"]["date"], "2026-03-10")
        self.assertIn("互动小说编辑器", dossier["first_contact"]["text"])
        self.assertEqual(dossier["latest_moment"]["date"], "2026-12-22")
        self.assertNotIn("<timestamp>", dossier["latest_moment"]["text"])
        self.assertNotIn("<user_query>", dossier["latest_moment"]["text"])
        self.assertTrue(any("太糙了" in s["text"] for s in dossier["standards_and_pushbacks"]))
        self.assertTrue(any("有点累了" in g["text"] or "做点减法" in g["text"] for g in dossier["human_glimpses"]))
        self.assertEqual(len(dossier["turning_point_threads"]), 1)
        self.assertEqual(len(dossier["turning_point_threads"][0]["excerpts"]), 3)

        serialized = json.dumps(ldata, ensure_ascii=False)
        for forbidden in (
            "System CronTask",
            "runaway guard",
            "time sampled",
            "runtime-managed",
            "Briefly summarize",
            "R18G",
            "秀色",
            "sk-secret9999999",
            "CANARY_SECRET_REPLY",
            "secret-diary-app",
            "PrivateWork",
        ):
            self.assertNotIn(forbidden, serialized)

        # 3) Letter profile with metadata scope emits metadata_anchors and no letter_dossier
        letter_meta = collect.collect_all(
            target_year=2026,
            sources=["claude_code"],
            home=self.home,
            env=self.env,
            offline=True,
            scope="metadata",
            projects_mode="none",
            profile="letter",
        )
        self.assertNotIn("letter_dossier", letter_meta)
        self.assertIn("metadata_anchors", letter_meta["letter_context"])
        self.assertEqual(letter_meta["letter_context"]["metadata_anchors"]["sessions"], 4)

    def test_structural_human_vs_agent_provenance_across_harnesses(self) -> None:
        # 1) Codex: interactive vscode human session vs subagent session vs headless exec session
        _write_jsonl(
            self.home / ".codex" / "sessions" / "2026" / "05" / "rollout-human.jsonl",
            [
                {
                    "type": "session_meta",
                    "timestamp": "2026-05-01T10:00:00Z",
                    "payload": {"id": "cx-human", "cwd": "/work/real-app", "source": "vscode", "originator": "Codex Desktop"},
                },
                {
                    "type": "response_item",
                    "timestamp": "2026-05-01T10:01:00Z",
                    "payload": {"type": "message", "role": "user", "content": "我想给这个播放器加个极简歌词模式"},
                },
            ],
        )
        _write_jsonl(
            self.home / ".codex" / "sessions" / "2026" / "05" / "rollout-sub.jsonl",
            [
                {
                    "type": "session_meta",
                    "timestamp": "2026-05-01T10:02:00Z",
                    "payload": {
                        "id": "cx-sub",
                        "cwd": "/work/real-app",
                        "source": {"subagent": {"other": "guardian"}},
                        "parent_thread_id": "cx-human",
                        "originator": "Codex Desktop",
                    },
                },
                {
                    "type": "response_item",
                    "timestamp": "2026-05-01T10:03:00Z",
                    "payload": {"type": "message", "role": "user", "content": "CANARY_CODEX_SUBAGENT_PROMPT"},
                },
            ],
        )
        _write_jsonl(
            self.home / ".codex" / "sessions" / "2026" / "05" / "rollout-exec.jsonl",
            [
                {
                    "type": "session_meta",
                    "timestamp": "2026-05-01T10:04:00Z",
                    "payload": {"id": "cx-exec", "cwd": "/work/real-app", "source": "exec", "originator": "codex_exec"},
                },
                {
                    "type": "response_item",
                    "timestamp": "2026-05-01T10:05:00Z",
                    "payload": {"type": "message", "role": "user", "content": "CANARY_CODEX_EXEC_PROMPT"},
                },
            ],
        )

        # 2) Claude Code: root human session vs subagents/ file vs E2E sandbox cwd
        _write_jsonl(
            self.home / ".claude" / "projects" / "p1" / "root.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "cc-root",
                    "timestamp": "2026-06-01T10:00:00Z",
                    "cwd": "/work/real-app",
                    "message": {"role": "user", "content": "不要过度封装，先把核心流程写清楚"},
                },
            ],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p1" / "cc-root" / "subagents" / "agent-1.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "cc-root",
                    "timestamp": "2026-06-01T10:01:00Z",
                    "cwd": "/work/real-app",
                    "message": {"role": "user", "content": "CANARY_CLAUDE_SUBAGENT_FILE"},
                },
            ],
        )
        _write_jsonl(
            self.home / ".claude" / "projects" / "p-e2e" / "e2e-run.jsonl",
            [
                {
                    "type": "user",
                    "sessionId": "cc-e2e",
                    "timestamp": "2026-06-02T10:00:00Z",
                    "cwd": "D:\\0 code\\dsh-editor\\e2e\\out\\live-xianxia\\workspace",
                    "message": {"role": "user", "content": "CANARY_E2E_FIXTURE_NOVEL"},
                },
            ],
        )

        # 3) MiniMax v2: SQLite parent_session_id / session_kind='task' + raw <agent-context> parentSessionId
        mm_db = self.home / ".minimax" / "v2" / "sqlite" / "runtime-state.sqlite"
        mm_db.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(mm_db)
        conn.execute(
            "CREATE TABLE local_runtime_sessions ("
            "session_id TEXT, workspace_dir TEXT, project_workspace_dir TEXT, "
            "parent_session_id TEXT, origin_cron_id TEXT, session_kind TEXT, purpose_kind TEXT)"
        )
        conn.execute(
            "INSERT INTO local_runtime_sessions VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("mvs_root", "/work/real-app", "/work/real-app", "", "", "conversation", ""),
        )
        conn.execute(
            "INSERT INTO local_runtime_sessions VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("mvs_child", "/work/real-app", "/work/real-app", "mvs_root", "", "task", ""),
        )
        conn.commit()
        conn.close()

        mm_root_dir = self.home / ".minimax" / "v2" / "sessions" / "2026" / "07" / "01" / "01-00-00-000-session_root"
        (mm_root_dir).mkdir(parents=True, exist_ok=True)
        (mm_root_dir / "manifest.json").write_text(json.dumps({"sessionId": "mvs_root"}), encoding="utf-8")
        _write_jsonl(
            mm_root_dir / "messages.jsonl",
            [
                {
                    "message_id": "m1",
                    "message": {"role": "user", "timestamp": "2026-07-01T10:00:00Z", "content": "对不起，这个选项还是删掉吧"},
                },
                {
                    "message_id": "m2",
                    "message": {
                        "role": "user",
                        "timestamp": "2026-07-01T10:02:00Z",
                        "content": "<background-task-finished>CANARY_MM_BG_NOTICE</background-task-finished>",
                    },
                },
            ],
        )
        mm_child_dir = self.home / ".minimax" / "v2" / "sessions" / "2026" / "07" / "01" / "01-01-00-000-session_child"
        (mm_child_dir).mkdir(parents=True, exist_ok=True)
        (mm_child_dir / "manifest.json").write_text(json.dumps({"sessionId": "mvs_child"}), encoding="utf-8")
        _write_jsonl(
            mm_child_dir / "messages.jsonl",
            [
                {
                    "message_id": "mc1",
                    "message": {"role": "user", "timestamp": "2026-07-01T10:01:00Z", "content": "CANARY_MM_SQLITE_SUBAGENT"},
                },
            ],
        )

        # 4) OpenCode SQLite: root vs parent_id child session
        oc_db = self.home / ".local" / "share" / "opencode" / "opencode.db"
        oc_db.parent.mkdir(parents=True, exist_ok=True)
        ocon = sqlite3.connect(oc_db)
        ocon.execute("CREATE TABLE session (id TEXT, project_id TEXT, directory TEXT, parent_id TEXT, time_created INTEGER, time_updated INTEGER)")
        ocon.execute("CREATE TABLE message (id TEXT, session_id TEXT, time_created INTEGER, data TEXT)")
        ts_ms = int(datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc).timestamp() * 1000)
        ocon.execute("INSERT INTO session VALUES ('oc-root', 'p1', '/work/real-app', NULL, ?, ?)", (ts_ms, ts_ms))
        ocon.execute("INSERT INTO session VALUES ('oc-sub', 'p1', '/work/real-app', 'oc-root', ?, ?)", (ts_ms, ts_ms))
        ocon.execute(
            "INSERT INTO message VALUES ('om1', 'oc-root', ?, ?)",
            (ts_ms, json.dumps({"id": "om1", "role": "user", "text": "帮我看看为什么这个动画卡顿"})),
        )
        ocon.execute(
            "INSERT INTO message VALUES ('om2', 'oc-sub', ?, ?)",
            (ts_ms, json.dumps({"id": "om2", "role": "user", "text": "CANARY_OPENCODE_SUBAGENT"})),
        )
        ocon.commit()
        ocon.close()

        # 5) Cursor: root transcript vs subagents/ transcript (pin mtime into 2026 so test is year-independent)
        cur_root_fp = self.home / ".cursor" / "projects" / "p1" / "agent-transcripts" / "cur-root" / "transcript.jsonl"
        cur_sub_fp = self.home / ".cursor" / "projects" / "p1" / "agent-transcripts" / "subagents" / "sub-1.jsonl"
        _write_jsonl(cur_root_fp, [{"role": "user", "content": "这个页面还是太乱了，先做减法"}])
        _write_jsonl(cur_sub_fp, [{"role": "user", "content": "CANARY_CURSOR_SUBAGENT"}])
        fixed_ts = datetime(2026, 8, 15, 10, 0, tzinfo=timezone.utc).timestamp()
        os.utime(cur_root_fp, (fixed_ts, fixed_ts))
        os.utime(cur_sub_fp, (fixed_ts, fixed_ts))

        # 6) DSH: structural session origin/parentSession/delegationDepth/cordis/e2e + message source.kind
        dsh_root = self.home / ".dsh" / "sessions" / "proj-a"
        dsh_human_fp = dsh_root / "s-human" / "session.jsonl.zstd"
        dsh_sub_fp = dsh_root / "s-sub" / "session.jsonl.zstd"
        dsh_cordis_fp = dsh_root / "s-cordis" / "session.jsonl.zstd"
        dsh_e2e_fp = dsh_root / "s-e2e" / "session.jsonl.zstd"
        for fp in (dsh_human_fp, dsh_sub_fp, dsh_cordis_fp, dsh_e2e_fp):
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_bytes(b"placeholder")

        dsh_map = {
            dsh_human_fp: [
                {"type": "session", "id": "dsh-human", "createdAt": ts_ms, "cwd": "/work/real-app", "delegationDepth": 0, "agentPreset": "standard"},
                {"type": "user/message", "time": ts_ms, "data": {"id": "u1", "source": {"kind": "user", "rpcId": "uuid-1"}, "content": "我觉得这里的交互可以更干脆一点"}},
                {"type": "user/message", "time": ts_ms, "data": {"id": "u2", "source": {"kind": "agent-message", "form": "relay", "senderSessionId": "s-sub"}, "content": "CANARY_DSH_AGENT_RELAY"}},
                {"type": "user/message", "time": ts_ms, "data": {"id": "u3", "source": {"kind": "plugin:@klarkxy/dsh-mood", "form": "snapshot"}, "content": "CANARY_DSH_PLUGIN_SNAPSHOT"}},
                {"type": "user/message", "time": ts_ms, "data": {"id": "u4", "source": {"kind": "user", "rpcId": "req-run-99-initial"}, "content": "CANARY_DSH_RPC_WORKORDER"}},
            ],
            dsh_sub_fp: [
                {"type": "session", "id": "dsh-sub", "createdAt": ts_ms, "cwd": "/work/real-app", "origin": "subagent", "parentSession": "dsh-human", "delegationDepth": 1, "agentPreset": "standard"},
                {"type": "user/message", "time": ts_ms, "data": {"id": "su1", "source": {"kind": "user"}, "content": "CANARY_DSH_SUBAGENT_SESSION"}},
            ],
            dsh_cordis_fp: [
                {"type": "session", "id": "dsh-cordis", "createdAt": ts_ms, "cwd": "/work/real-app", "delegationDepth": 0, "agentPreset": "cordis"},
                {"type": "user/message", "time": ts_ms, "data": {"id": "cu1", "source": {"kind": "user"}, "content": "CANARY_DSH_CORDIS_PRESET"}},
            ],
            dsh_e2e_fp: [
                {"type": "session", "id": "dsh-e2e", "createdAt": ts_ms, "cwd": "D:\\0 code\\dsh-editor\\e2e\\out\\live-xianxia\\workspace", "delegationDepth": 0, "agentPreset": "standard"},
                {"type": "user/message", "time": ts_ms, "data": {"id": "eu1", "source": {"kind": "user"}, "content": "CANARY_DSH_E2E_XIANXIA"}},
            ],
        }

        with mock.patch.object(collect, "_decompress_zstd_lines", side_effect=lambda p: dsh_map.get(p)):
            with mock.patch.object(collect.shutil, "which", return_value="/usr/bin/zstd"):
                stats = self._run(
                    year=2026,
                    sources=["codex", "claude_code", "minimax", "opencode", "cursor", "dsh"],
                    scope="deep",
                    projects_mode="none",
                )
                letter_stats = collect.collect_all(
                    target_year=2026,
                    sources=["codex", "claude_code", "minimax", "opencode", "cursor", "dsh"],
                    home=self.home,
                    env=self.env,
                    offline=True,
                    scope="deep",
                    projects_mode="none",
                    profile="letter",
                )

        # Telemetry still counts all sessions (including subagent/exec/e2e/cordis runs)
        self.assertGreaterEqual(stats["totals"]["sessions"], 13)
        # Prompts & letter_dossier must ONLY contain pure human prompts (6 total across the 6 root sessions)
        self.assertEqual(stats["prompt_insights"]["prompts_analyzed"], 6)
        dossier_json = json.dumps(letter_stats["letter_dossier"], ensure_ascii=False)
        highlights_json = json.dumps(stats["session_highlights"], ensure_ascii=False)
        combined = dossier_json + highlights_json
        for canary in (
            "CANARY_CODEX_SUBAGENT_PROMPT",
            "CANARY_CODEX_EXEC_PROMPT",
            "CANARY_CLAUDE_SUBAGENT_FILE",
            "CANARY_E2E_FIXTURE_NOVEL",
            "CANARY_MM_BG_NOTICE",
            "CANARY_MM_SQLITE_SUBAGENT",
            "CANARY_OPENCODE_SUBAGENT",
            "CANARY_CURSOR_SUBAGENT",
            "CANARY_DSH_AGENT_RELAY",
            "CANARY_DSH_PLUGIN_SNAPSHOT",
            "CANARY_DSH_RPC_WORKORDER",
            "CANARY_DSH_SUBAGENT_SESSION",
            "CANARY_DSH_CORDIS_PRESET",
            "CANARY_DSH_E2E_XIANXIA",
        ):
            self.assertNotIn(canary, combined)
        self.assertIn("极简歌词模式", combined)
        self.assertIn("不要过度封装", combined)
        self.assertIn("这个选项还是删掉吧", combined)
        self.assertIn("交互可以更干脆一点", combined)


if __name__ == "__main__":
    unittest.main()
