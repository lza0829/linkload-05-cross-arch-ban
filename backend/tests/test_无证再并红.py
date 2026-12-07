"""无证再并红：无证（或半证视同无证）状态下跨架构再并必红，定符不涨。"""
from fastapi.testclient import TestClient

from app.main import app
from app import seed


def setup_module(_mod=None):
    seed.初始化库()


client = TestClient(app)


def test_无证再并红():
    assert client.post("/api/链面清匣").json()["ok"] is True
    assert client.post("/api/纳入目标件", json={"件名": "xarch_ban"}).json()["ok"] is True
    assert client.post("/api/纳入目标件", json={"件名": "xarch_leak"}).json()["ok"] is True
    # 无证首并即红
    r1 = client.post("/api/归并符号").json()
    assert r1["ok"] is False and r1["错码"] == "异架构并批"
    # 证半写 → 回到无证态
    assert client.post("/api/异架构证半写").json()["ok"] is True
    assert client.get("/api/异架构证").json()["异架构证有无"] is False
    前符 = client.get("/api/链况览").json()["符定"]
    # 无证再并仍红，败方错码钉死
    r2 = client.post("/api/归并符号").json()
    assert r2["ok"] is False and r2["错码"] == "异架构并批"
    assert r2["证号"].startswith("异构-") and r2["证号"] != r1["证号"]
    assert r2["批号"] != r1["批号"]
    # 无证却跨架构定符上涨即错：定符不得上涨
    后符 = client.get("/api/链况览").json()["符定"]
    assert 后符 == 前符 == 0
    匣 = client.get("/api/列表/目标匣").json()
    assert all(x["态"] == "入" for x in 匣)
    # 新证新批同屏，架构灯仍红
    核 = client.get("/api/链核位").json()
    assert 核["批号"] == r2["批号"] and 核["异构号"] == r2["证号"]
    assert 核["异架构证有无"] is True and 核["架构灯"] == "红"
