#!/usr/bin/env python3
"""异架构证半写：证半写拉起后禁假跨并，核证回空，无证再并仍红。

用法：python3 scripts/异架构证半写.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根 / "backend"))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="linkload-xarch-half-"))

from app import seed, service  # noqa: E402


def main() -> int:
    seed.初始化库()
    service.链面清匣()
    assert service.纳入目标件("xarch_ban")["ok"]
    assert service.纳入目标件("xarch_leak")["ok"]

    # 异构并见红，全证可核
    r1 = service.归并符号()
    assert r1["ok"] is False and r1["错码"] == "异架构并批", r1
    证 = service.核异架构证()
    assert 证["异架构证有无"] is True and 证["证"]["证号"] == r1["证号"]
    print(f"[半写前] 批 {r1['批号']} 证 {r1['证号']} 全证在核")

    # 证半写拉起：核证回空，半证不算证
    h = service.异架构证半写()
    assert h["ok"] is True and h["证号"] == r1["证号"] and h["态"] == "半"
    空 = service.核异架构证()
    assert 空["异架构证有无"] is False and 空["证"] is None, "半写后核证须回空"
    assert service.核异架构证(证号=r1["证号"])["证"] is None, "半证不算证"
    assert service.核异架构证(批号=r1["批号"])["证"] is None, "半证不算证"
    print(f"[半写后] 证 {r1['证号']} 态=半，核证回空")

    # 证半写拉起后禁假跨并：再并仍红，新批新证，定符零上涨
    r2 = service.归并符号()
    assert r2["ok"] is False and r2["错码"] == "异架构并批", "证半写拉起后禁假跨并"
    assert r2["证号"] != r1["证号"] and r2["批号"] != r1["批号"]
    核 = service.链核位()
    assert 核["批号"] == r2["批号"] and 核["异构号"] == r2["证号"]
    assert 核["异架构证有无"] is True and 核["架构灯"] == "红"
    assert 核["符定"] == 0, "无证却跨架构定符上涨即错"
    钉 = service.架构钉()
    assert 钉["异构"] is True and 钉["架构钉"] is None
    print(f"[再并] 仍红：批 {r2['批号']} 证 {r2['证号']}；架构钉={钉['架构钉']}（异构未钉）")

    print("异架构证半写：PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
