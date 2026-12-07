"""异架构拒并红：同批异构必拒，错码钉死，证可核，邻批票禁串。"""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app import seed


def setup_module(_mod=None):
    seed.初始化库()


client = TestClient(app)
袋路径 = Path(__file__).resolve().parents[2] / "fixtures" / "异构工程袋.json"


def _入异构两件():
    assert client.post("/api/链面清匣").json()["ok"] is True
    assert client.post("/api/纳入目标件", json={"件名": "xarch_ban"}).json()["ok"] is True
    assert client.post("/api/纳入目标件", json={"件名": "xarch_leak"}).json()["ok"] is True


def test_异构工程袋单放料名纯净():
    # 异构工程袋单放；邻件禁借与入口钉闸料名禁止进本袋
    袋 = json.loads(袋路径.read_text(encoding="utf-8"))
    名集 = {p["件名"] for p in 袋}
    assert 名集 == {"xarch_ban", "xarch_leak"}
    预置 = json.loads((袋路径.parent / "预置件.json").read_text(encoding="utf-8"))
    assert not (名集 & {p["件名"] for p in 预置})
    架 = {p["件名"]: p["架构文"] for p in 袋}
    assert 架["xarch_ban"] == "amd64" and 架["xarch_leak"] == "arm64"


def test_异架构拒并红():
    _入异构两件()
    # 异构待并：架构灯禁止画可并
    assert client.get("/api/链核位").json()["架构灯"] == "红"
    r = client.post("/api/归并符号").json()
    assert r["ok"] is False
    assert r["错码"] == "异架构并批"  # 异构仍并败方错码钉死
    assert r["批号"].startswith("批-")
    assert r["证号"].startswith("异构-")  # 前缀异构
    assert r["件甲架构"] == "amd64"
    assert r["件乙架构"] == "arm64"
    # 无证却跨架构定符上涨即错：定符零上涨，件仍待并
    assert client.get("/api/列表/符号簿").json() == []
    匣 = client.get("/api/列表/目标匣").json()
    assert len(匣) == 2 and all(x["态"] == "入" for x in 匣)
    # 链核位：批号、异构号同屏；证有无、件甲/件乙架构在列
    核 = client.get("/api/链核位").json()
    assert 核["批号"] == r["批号"]
    assert 核["异构号"] == r["证号"]
    assert 核["异架构证有无"] is True
    assert 核["件甲架构"] == "amd64"
    assert 核["件乙架构"] == "arm64"
    assert 核["架构灯"] == "红"
    # 核异架构证：批号、件甲架构、件乙架构、证号四要素可核
    证 = client.get("/api/异架构证", params={"批号": r["批号"], "证号": r["证号"]}).json()
    assert 证["异架构证有无"] is True
    assert 证["证"]["批号"] == r["批号"]
    assert 证["证"]["件甲架构"] == "amd64"
    assert 证["证"]["件乙架构"] == "arm64"
    assert 证["证"]["证号"] == r["证号"]
    assert 证["证"]["态"] == "全"
    # 导出架构钉：匣列异构，钉不立
    钉 = client.get("/api/架构钉").json()
    assert 钉["架构钉"] is None and 钉["异构"] is True


def test_邻批票禁串():
    _入异构两件()
    r1 = client.post("/api/归并符号").json()
    r2 = client.post("/api/归并符号").json()
    assert r1["ok"] is False and r2["ok"] is False
    assert r1["错码"] == r2["错码"] == "异架构并批"
    assert r1["批号"] != r2["批号"] and r1["证号"] != r2["证号"]
    # 邻批票禁串：旧证禁串新批
    串 = client.get("/api/异架构证", params={"批号": r2["批号"], "证号": r1["证号"]}).json()
    assert 串["异架构证有无"] is False and 串["证"] is None
    串2 = client.get("/api/异架构证", params={"批号": r1["批号"], "证号": r2["证号"]}).json()
    assert 串2["证"] is None
    # 各批各证自可对上
    for 批号, 证号 in ((r1["批号"], r1["证号"]), (r2["批号"], r2["证号"])):
        对 = client.get("/api/异架构证", params={"批号": 批号, "证号": 证号}).json()
        assert 对["异架构证有无"] is True and 对["证"]["证号"] == 证号
