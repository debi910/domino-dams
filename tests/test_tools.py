import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import domino_mcp


def test_every_tool_has_a_query_or_is_raw():
    for t in domino_mcp.TOOLS:
        assert t["name"] == "read_cypher" or t["name"] in domino_mcp.Q


def test_tools_list_without_opening_the_store():
    r = domino_mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert {t["name"] for t in r["result"]["tools"]} >= {"what_if", "worst_chains", "explain_dam"}


def test_chain_rules_are_in_the_queries():
    for name in ["what_if", "worst_chains"]:
        q = domino_mcp.Q[name]
        assert "p_overwhelm >= $p" in q and "150" in q
    assert "placement >= 1" in domino_mcp.Q["worst_chains"]
