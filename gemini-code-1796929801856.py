from multi_tool_agent.tools.math_code import evaluate_math, run_data_transform
from multi_tool_agent.tools.workspace import list_project_files


def test_evaluate_math():
    res = evaluate_math("(10 + 5) * 4")
    assert res["status"] == "success"
    assert res["result"] == 60


def test_blocks_unsafe_eval():
    res = evaluate_math("__import__('os').system('echo hi')")
    assert res["status"] == "error"


def test_run_data_transform():
    res = run_data_transform([10, 20, 30])
    assert res["mean"] == 20
    assert res["sum"] == 60


def test_list_project_files():
    res = list_project_files(".")
    assert res["status"] == "success"
    assert "pyproject.toml" in res["files"]