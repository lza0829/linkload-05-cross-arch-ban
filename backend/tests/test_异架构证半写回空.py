"""异架构证半写回空：证半写拉起后核证回空，禁假跨并，再并仍红。"""
from fastapi.testclient import TestClient

from app.main import app
from app import seed


def setup_module(_mod=None):
    seed.初始化库()


client = TestClient(app)


def test_异架构证半写回空():
    assert client.post("/api/链面清匣").json()["ok"] is True
    assert client.post("/api/纳入目标件", json={"件名": "xarch_ban"}).json()["ok"] is True
    assert client.post("/api/纳入目标件", json={"件名": "xarch_leak"}).json()["ok"] is True
    r1 = client.post("/api/归并符号").json()
    assert r1["ok"] is False and r1["错码"] == "异架构并批"
    证1 = client.get("/api/异架构证").json()
    assert 证1["异架构证有无"] is True and 证1["证"]["证号"] == r1["证号"]
    # 证半写拉起
    h = client.post("/api/异架构证半写").json()
    assert h["ok"] is True and h["证号"] == r1["证号"] and h["态"] == "半"
    # 核证回空：半证视同无证
    空 = client.get("/api/异架构证").json()
    assert 空["异架构证有无"] is False and 空["证"] is None
    空2 = client.get("/api/异架构证", params={"证号": r1["证号"]}).json()
    assert 空2["证"] is None
    空3 = client.get("/api/异架构证", params={"批号": r1["批号"]}).json()
    assert 空3["证"] is None
    核 = client.get("/api/链核位").json()
    assert 核["异架构证有无"] is False and 核["异构号"] is None
    # 证半写拉起后禁假跨并：再并仍红，新批新证
    r2 = client.post("/api/归并符号").json()
    assert r2["ok"] is False and r2["错码"] == "异架构并批"
    assert r2["批号"] != r1["批号"] and r2["证号"] != r1["证号"]
    证2 = client.get("/api/异架构证").json()
    assert 证2["异架构证有无"] is True and 证2["证"]["证号"] == r2["证号"]
    # 定符始终零上涨
    assert client.get("/api/列表/符号簿").json() == []
