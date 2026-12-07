#!/usr/bin/env python3
"""异架构并对撞：真双线程同点归并，异构必须失败闭（双红），同构恰一绿。

用法：python3 scripts/异架构并对撞.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根 / "backend"))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="linkload-xarch-crash-"))

from app import seed, service  # noqa: E402
from app.db import connect, rows  # noqa: E402


def 对撞(件名列: list[str]) -> list[dict]:
    """两线程同栅同点归并；任何抛错即非失败闭。"""
    service.链面清匣()
    for 名 in 件名列:
        r = service.纳入目标件(名)
        assert r["ok"], r
    闸 = threading.Barrier(2)
    果, 错 = [], []

    def 撞():
        闸.wait()
        try:
            果.append(service.归并符号())
        except Exception as e:  # noqa: BLE001
            错.append(e)

    线 = [threading.Thread(target=撞) for _ in range(2)]
    for t in 线:
        t.start()
    for t in 线:
        t.join()
    assert not 错, f"对撞抛错即非失败闭: {错}"
    assert len(果) == 2
    return 果


def main() -> int:
    seed.初始化库()

    # 异构对撞：双双见红失败闭，证批对得上账，定符零上涨
    果 = 对撞(["xarch_ban", "xarch_leak"])
    for r in 果:
        assert r["ok"] is False and r["错码"] == "异架构并批", r
        assert r["证号"].startswith("异构-") and r["批号"].startswith("批-")
    assert len({r["批号"] for r in 果}) == 2, "对撞须各起各批"
    assert len({r["证号"] for r in 果}) == 2, "对撞须各落各证"
    核 = service.链核位()
    assert 核["异架构证有无"] is True and 核["架构灯"] == "红"
    assert 核["符定"] == 0, "无证却跨架构定符上涨即错"
    con = connect()
    批s = rows(con, "SELECT * FROM 归并批")
    证s = rows(con, "SELECT * FROM 异架构证 WHERE 态='全'")
    con.close()
    assert len(批s) == 2 and all(b["态"] == "拒" for b in 批s), 批s
    assert len(证s) == 2, 证s
    证批 = {z["批号"]: z["证号"] for z in 证s}
    for b in 批s:
        assert 证批.get(b["批号"]) == b["证号"], "批钉与证对不上账"
    print(f"[对撞·异构] 双红失败闭：批 {[r['批号'] for r in 果]} 证 {[r['证号'] for r in 果]}")
    print(f"[对撞·异构] 链核位同屏：批号={核['批号']} 异构号={核['异构号']} 架构灯={核['架构灯']}")

    # 同构对撞：恰一绿，另一撞空闭，符号不双写
    果2 = 对撞(["boot.o", "lib.o"])
    绿 = [r for r in 果2 if r.get("ok")]
    空 = [r for r in 果2 if not r.get("ok") and r.get("错码") == "无入件"]
    assert len(绿) == 1 and len(空) == 1, 果2
    核2 = service.链核位()
    assert 核2["符定"] == 4 and 核2["异架构证有无"] is False, 核2
    print(f"[对撞·同构] 恰一绿：批 {绿[0]['批号']} 归并 {绿[0]['归并数']} 符，另一撞空闭")

    print("异架构并对撞：PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
