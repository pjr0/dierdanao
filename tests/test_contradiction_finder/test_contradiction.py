import json
import tempfile
from pathlib import Path

import pytest

from dierdanao.contradiction_finder.contradiction import (
    detect_metadata_conflict,
    detect_negation,
    detect_opposition_keywords,
    extract_keywords,
    scan,
)
from dierdanao.contradiction_finder.dictionary import load_dictionary
from dierdanao.contradiction_finder.models import Memory


def test_load_default_dictionary():
    d = load_dictionary()
    assert "对立概念" in d
    assert "否定模式词" in d
    assert len(d["对立概念"]) >= 7
    assert len(d["否定模式词"]) >= 8


# CONTR-004
def test_load_custom_dictionary():
    custom = {
        "对立概念": [["foo", "bar"]],
        "否定模式词": ["never"],
    }
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as f:
        json.dump(custom, f, ensure_ascii=False)
        p = f.name
    try:
        d = load_dictionary(Path(p))
        assert d["对立概念"] == [["foo", "bar"]]
        assert d["否定模式词"] == ["never"]
    finally:
        Path(p).unlink()


def test_load_dictionary_not_found():
    with pytest.raises(FileNotFoundError):
        load_dictionary(Path("/nonexistent/dict.json"))


# CONTR-001
def test_detect_opposition_keywords():
    dict_data = load_dictionary()
    mem_a = Memory(id="a", content="单体数据库很方便", keywords=["单体", "数据库"])
    mem_b = Memory(id="b", content="微服务架构更好", keywords=["微服务", "架构"])
    ev = detect_opposition_keywords(mem_a, mem_b, dict_data)
    assert ev is not None
    assert ev.type == "对立关键词"


def test_detect_opposition_keywords_no_match():
    dict_data = load_dictionary()
    mem_a = Memory(id="a", content="今天天气很好", keywords=["天气"])
    mem_b = Memory(id="b", content="明天会下雨", keywords=["下雨"])
    ev = detect_opposition_keywords(mem_a, mem_b, dict_data)
    assert ev is None


# CONTR-002
def test_detect_negation_a_negates():
    dict_data = load_dictionary()
    mem_a = Memory(id="a", content="共享数据库不应该被采用")
    mem_b = Memory(id="b", content="共享数据库很方便")
    ev = detect_negation(mem_a, mem_b, dict_data)
    assert ev is not None
    assert ev.type == "否定词"
    assert "记忆 A" in ev.detail


# CONTR-002
def test_detect_negation_b_negates():
    dict_data = load_dictionary()
    mem_a = Memory(id="a", content="使用单体架构比较好")
    mem_b = Memory(id="b", content="不应使用单体架构")
    ev = detect_negation(mem_a, mem_b, dict_data)
    assert ev is not None
    assert ev.type == "否定词"
    assert "记忆 B" in ev.detail


def test_detect_negation_no_match():
    dict_data = load_dictionary()
    mem_a = Memory(id="a", content="今天天气不错")
    mem_b = Memory(id="b", content="明天可能会下雨")
    ev = detect_negation(mem_a, mem_b, dict_data)
    assert ev is None


def test_detect_metadata_conflict_stance():
    mem_a = Memory(id="a", content="db split", stance="pro")
    mem_b = Memory(id="b", content="db split bad", stance="con")
    ev = detect_metadata_conflict(mem_a, mem_b)
    assert ev is not None
    assert ev.type == "元数据冲突"


def test_detect_metadata_conflict_no_match():
    mem_a = Memory(id="a", content="db split", stance="pro")
    mem_b = Memory(id="b", content="db split good", stance="pro")
    ev = detect_metadata_conflict(mem_a, mem_b)
    assert ev is None


def test_detect_metadata_conflict_missing():
    mem_a = Memory(id="a", content="hello")
    mem_b = Memory(id="b", content="world")
    ev = detect_metadata_conflict(mem_a, mem_b)
    assert ev is None


# CONTR-005
def test_scan_empty():
    result = scan([])
    assert result == []


def test_scan_single():
    mem = Memory(id="a", content="test")
    result = scan([mem])
    assert result == []


# CONTR-006
def test_scan_no_contradiction():
    mem_a = Memory(id="a", content="今天天气很好")
    mem_b = Memory(id="b", content="Python 是一种编程语言")
    result = scan([mem_a, mem_b])
    assert result == []


# CONTR-001
def test_scan_with_opposition():
    mem_a = Memory(id="a", content="单体数据库很方便", keywords=["单体", "数据库"])
    mem_b = Memory(id="b", content="微服务架构应该避免共享数据库", keywords=["微服务", "共享数据库"])
    result = scan([mem_a, mem_b], similarity_threshold=0.0)
    assert len(result) >= 1
    assert any(e.type == "对立关键词" for c in result for e in c.evidence)


def test_scan_max_pairs():
    mems = [
        Memory(id=str(i), content=f"test {i} 单体", keywords=["单体"])
        for i in range(10)
    ]
    mems.append(Memory(id="last", content="最后一条 微服务", keywords=["微服务"]))
    result = scan(mems, similarity_threshold=0.0, max_pairs=2)
    assert len(result) <= 2


# CONTR-003
def test_scan_similarity_threshold_filters():
    mem_a = Memory(id="a", content="完全不同的话题内容 blah blah")
    mem_b = Memory(id="b", content="也是完全不同的话题内容 foo bar")
    result = scan([mem_a, mem_b], similarity_threshold=0.99)
    assert result == []


# CONTR-009
def test_extract_keywords_chinese():
    """Chinese text should produce character ngrams, not single whole-sentence tokens."""
    keywords = extract_keywords("组织扁平化是应该推行的管理实践")
    assert len(keywords) > 1, "Chinese text must produce multiple ngram tokens"
    # "应该" is a 2-char bigram that should be in the keywords
    assert "应该" in keywords, f"'应该' should be in keywords, got: {keywords}"
    # "不应该" is NOT in this text
    assert "不应该" not in keywords


# CONTR-009
def test_scan_chinese_memories():
    """Chinese memories with opposing concepts should be detected."""
    mem_a = Memory(
        id="a",
        content="组织扁平化是应该推行的管理实践",
    )
    mem_b = Memory(
        id="b",
        content="组织扁平化不应该大规模推行，缺乏中层会导致混乱",
    )
    result = scan([mem_a, mem_b])
    # With ngram extraction and the "应该"/"不应该" pair in dictionary,
    # these should be detected as a contradiction
    assert len(result) >= 1
    assert any(
        e.type == "对立关键词" for c in result for e in c.evidence
    )


# CONTR-010
def test_extended_dictionary_has_general_concepts():
    """Default dictionary must include non-IT opposing concepts."""
    from dierdanao.contradiction_finder.dictionary import DEFAULT_DICTIONARY
    pairs = DEFAULT_DICTIONARY["对立概念"]
    # General concepts should exist
    assert ["个体", "群体"] in pairs
    assert ["服从", "反抗"] in pairs
    assert ["正确", "错误"] in pairs
