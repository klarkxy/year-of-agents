import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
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
        self.assertEqual(parsed["meta"]["schema_version"], "1.0")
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
        self.assertEqual(proj["public_github_count"], 2)
        self.assertEqual(proj["private_or_local_count"], 3)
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
        self.assertEqual(stats_off["projects"]["private_or_local_count"], 5)
        self.assertEqual(stats_off["projects"]["public_repos"], [])


if __name__ == "__main__":
    unittest.main()
