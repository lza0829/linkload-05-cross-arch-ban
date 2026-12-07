"""同架构可并绿：同批架构一致放行，全链贯通，架构钉可导。"""
from fastapi.testclient import TestClient

from app.main import app
from app import seed


def setup_module(_mod=None):
    seed.初始化库()


client = TestClient(app)


def test_同架构可并绿():
    assert client.post("/api/链面清匣").json()["ok"] is True
    assert client.post("/api/纳入目标件", json={"件名": "boot.o"}).json()["ok"] is True
    assert client.post("/api/纳入目标件", json={"件名": "lib.o"}).json()["ok"] is True
    # 同架构待并：架构灯绿（可并）
    assert client.get("/api/链核位").json()["架构灯"] == "绿"
    r = client.post("/api/归并符号").json()
    assert r["ok"] is True
    assert r["批号"].startswith("批-")
    assert r["架构文"] == "amd64"
    assert r["归并数"] == 4
    簿 = client.get("/api/列表/符号簿").json()
    assert len(簿) == 4 and all(x["态"] == "定" for x in 簿)
    批 = client.get("/api/列表/归并批").json()
    assert len(批) == 1 and 批[0]["态"] == "并" and 批[0]["架构文"] == "amd64"
    while client.post("/api/写重定位").json().get("ok"):
        pass
    assert client.post("/api/落盘映像").json()["ok"] is True
    assert client.post("/api/抽装载谱").json()["ok"] is True
    核 = client.get("/api/链核位").json()
    assert 核["核对位"] == "通过"
    assert 核["批号"] == r["批号"] and 核["批态"] == "并"
    assert 核["异架构证有无"] is False and 核["异构号"] is None
    assert 核["架构灯"] == "灰"
    assert 核["主写"] == "目标匣"
    assert 核["符号簿旁听"] == 4 and 核["装载谱旁听"] >= 1
    # 导出架构钉：权威轴=目标匣架构列
    钉 = client.get("/api/架构钉").json()
    assert 钉["ok"] is True and 钉["架构钉"] == "amd64"
    assert 钉["权威轴"] == "目标匣架构列" and 钉["异构"] is False
    assert 钉["批号"] == r["批号"]
