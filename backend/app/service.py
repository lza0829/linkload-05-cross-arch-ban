from __future__ import annotations

import json

from app.db import connect, rows
from app.modules.跨架构禁并 import xarch_ban_gate


def _next(con, prefix: str) -> str:
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='序号'").fetchone()["值"]) + 1
    con.execute("UPDATE 元 SET 值=? WHERE 键='序号'", (str(n),))
    return f"{prefix}-{n:04d}"


def _next_addr(con) -> str:
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='下一址'").fetchone()["值"])
    con.execute("UPDATE 元 SET 值=? WHERE 键='下一址'", (str(n + 64),))
    return hex(n)


def 链况览() -> dict:
    con = connect()
    g = {
        "件入": con.execute("SELECT COUNT(*) c FROM 目标匣 WHERE 态 IN ('入','并')").fetchone()["c"],
        "符定": con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"],
        "笺写": con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'").fetchone()["c"],
        "像落": con.execute("SELECT COUNT(*) c FROM 映像本 WHERE 态='落'").fetchone()["c"],
        "轨成": con.execute("SELECT COUNT(*) c FROM 段映轨 WHERE 结果文='成'").fetchone()["c"],
        "谱行": con.execute("SELECT COUNT(*) c FROM 装载谱").fetchone()["c"],
        "半截脏": con.execute("SELECT 值 FROM 元 WHERE 键='半截脏'").fetchone()["值"] == "1",
    }
    con.close()
    return g


def 列表(名: str) -> list[dict]:
    table = {
        "目标匣": "目标匣",
        "符号簿": "符号簿",
        "重定位笺": "重定位笺",
        "映像本": "映像本",
        "段映轨": "段映轨",
        "装载谱": "装载谱",
        "归并批": "归并批",
        "异架构证": "异架构证",
    }.get(名)
    if not table:
        return []
    con = connect()
    out = rows(con, f"SELECT * FROM {table} ORDER BY 1")
    con.close()
    return out


def 链核位() -> dict:
    con = connect()
    半截 = con.execute("SELECT 值 FROM 元 WHERE 键='半截脏'").fetchone()["值"] == "1"
    件入 = con.execute("SELECT COUNT(*) c FROM 目标匣 WHERE 态 IN ('入','并')").fetchone()["c"]
    符定 = con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"]
    像落 = con.execute("SELECT COUNT(*) c FROM 映像本 WHERE 态='落'").fetchone()["c"]
    齐 = (not 半截) and 件入 > 0 and 符定 > 0 and 像落 > 0
    闸 = xarch_ban_gate.闸链核(con)
    con.close()
    return {
        "核对位": "通过" if 齐 else "未齐",
        "件入": 件入,
        "符定": 符定,
        "像落": 像落,
        "半截脏": 半截,
        **闸,
    }


def 链面清匣() -> dict:
    con = connect()
    for t in ("目标匣", "符号簿", "重定位笺", "映像本", "段映轨", "装载谱", *xarch_ban_gate.闸表):
        con.execute(f"DELETE FROM {t}")
    con.execute("UPDATE 元 SET 值='0' WHERE 键='半截脏'")
    con.execute("UPDATE 元 SET 值='0' WHERE 键='序号'")
    con.execute("UPDATE 元 SET 值='4096' WHERE 键='下一址'")
    con.execute(
        "INSERT INTO 元(键,值) VALUES('待并符','{}') ON CONFLICT(键) DO UPDATE SET 值='{}'"
    )
    con.commit()
    con.close()
    return {"ok": True, "件入": 0, "像落": 0}


def 纳入目标件(件名: str = "boot.o") -> dict:
    con = connect()
    packs = json.loads(con.execute("SELECT 值 FROM 元 WHERE 键='预置件'").fetchone()["值"])
    by = {p["件名"]: p for p in packs}
    if 件名 not in by:
        con.close()
        return {"ok": False, "错码": "无此件"}
    if con.execute("SELECT 1 FROM 目标匣 WHERE 件名=?", (件名,)).fetchone():
        con.close()
        return {"ok": False, "错码": "件已入"}
    p = by[件名]
    件号 = _next(con, "件")
    con.execute(
        "INSERT INTO 目标匣(件号,件名,架构文,态) VALUES(?,?,?,?)",
        (件号, p["件名"], p["架构文"], "入"),
    )
    row = con.execute("SELECT 值 FROM 元 WHERE 键='待并符'").fetchone()
    stash = json.loads(row["值"]) if row else {}
    stash[件号] = p.get("符号", [])
    con.execute(
        "INSERT INTO 元(键,值) VALUES('待并符',?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (json.dumps(stash, ensure_ascii=False),),
    )
    con.commit()
    行 = rows(con, "SELECT * FROM 目标匣 WHERE 件号=?", (件号,))
    con.close()
    return {"ok": True, "件号": 件号, "件名": 件名, "行": 行}


def 归并符号() -> dict:
    """归并一批待并件：同批架构必须一致（异架构拒并闸）。

    归并与异架构证同窗失败闭：拒批行与证行同事务原子落；任一步异常全回滚。
    """
    con = connect()
    try:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT 值 FROM 元 WHERE 键='半截脏'").fetchone()["值"] == "1":
            con.rollback()
            return {"ok": False, "错码": "半截脏"}
        件列 = rows(con, "SELECT * FROM 目标匣 WHERE 态='入' ORDER BY 件号")
        if not 件列:
            con.rollback()
            return {"ok": False, "错码": "无入件"}
        批号 = _next(con, xarch_ban_gate.批前缀)
        裁 = xarch_ban_gate.闸归并(con, 批号, 件列, lambda 前缀: _next(con, 前缀))
        if not 裁["放行"]:
            con.commit()
            裁.pop("放行")
            return {"ok": False, "批号": 批号, **裁}
        row = con.execute("SELECT 值 FROM 元 WHERE 键='待并符'").fetchone()
        stash = json.loads(row["值"]) if row else {}
        added = []
        for obj in 件列:
            for name in stash.get(obj["件号"], ["_start"]):
                if con.execute("SELECT 1 FROM 符号簿 WHERE 符号=?", (name,)).fetchone():
                    continue
                addr = _next_addr(con)
                con.execute(
                    "INSERT INTO 符号簿(符号,名文,件号,址值,态) VALUES(?,?,?,?,?)",
                    (name, name, obj["件号"], addr, "定"),
                )
                added.append(name)
                笺号 = _next(con, "笺")
                con.execute(
                    "INSERT INTO 重定位笺(笺号,符号,偏移,态) VALUES(?,?,?,?)",
                    (笺号, name, "0x10", "待"),
                )
            con.execute("UPDATE 目标匣 SET 态='并' WHERE 件号=?", (obj["件号"],))
        con.commit()
        return {
            "ok": True,
            "批号": 批号,
            "架构文": 裁["架构文"],
            "归并数": len(added),
            "符号": added,
            "件号列": [o["件号"] for o in 件列],
        }
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def 核异架构证(批号: str | None = None, 证号: str | None = None) -> dict:
    """读/核异架构证：只认全证，半证回空；批号证号给了就必须对上。"""
    con = connect()
    证 = xarch_ban_gate.核异架构证(con, 批号=批号, 证号=证号)
    con.close()
    return {"ok": True, "异架构证有无": 证 is not None, "证": 证}


def 异架构证半写() -> dict:
    """混沌钩：拉起证半写；此后核证回空，禁假跨并。"""
    con = connect()
    r = xarch_ban_gate.证半写(con)
    con.commit()
    con.close()
    return r


def 架构钉() -> dict:
    """导出架构钉：权威轴=目标匣架构列。"""
    con = connect()
    r = xarch_ban_gate.架构钉(con)
    con.close()
    return r


def 写重定位() -> dict:
    con = connect()
    note = con.execute("SELECT * FROM 重定位笺 WHERE 态='待' ORDER BY 笺号 LIMIT 1").fetchone()
    if not note:
        con.close()
        return {"ok": False, "错码": "无待笺"}
    sym = con.execute("SELECT * FROM 符号簿 WHERE 符号=? AND 态='定'", (note["符号"],)).fetchone()
    if not sym:
        con.close()
        return {"ok": False, "错码": "符未定"}
    con.execute("UPDATE 重定位笺 SET 态='写' WHERE 笺号=?", (note["笺号"],))
    con.commit()
    con.close()
    return {"ok": True, "笺号": note["笺号"], "符号": note["符号"], "址值": sym["址值"]}


def 落盘映像() -> dict:
    con = connect()
    if con.execute("SELECT 值 FROM 元 WHERE 键='半截脏'").fetchone()["值"] == "1":
        con.close()
        return {"ok": False, "错码": "半截脏"}
    n_sym = con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"]
    n_rel = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'").fetchone()["c"]
    if n_sym < 1 or n_rel < 1:
        con.close()
        return {"ok": False, "错码": "未齐链"}
    entry = con.execute("SELECT 址值 FROM 符号簿 WHERE 态='定' ORDER BY 符号 LIMIT 1").fetchone()["址值"]
    像号 = _next(con, "像")
    字节长 = 256 + n_sym * 32 + n_rel * 8
    con.execute(
        "INSERT INTO 映像本(像号,入口址,字节长,态) VALUES(?,?,?,?)",
        (像号, entry, 字节长, "落"),
    )
    轨号 = _next(con, "轨")
    con.execute(
        "INSERT INTO 段映轨(轨号,像号,段名,起址,结果文) VALUES(?,?,?,?,?)",
        (轨号, 像号, ".text", entry, "成"),
    )
    谱号 = _next(con, "谱")
    con.execute(
        "INSERT INTO 装载谱(谱号,像号,符数,重定条数) VALUES(?,?,?,?)",
        (谱号, 像号, n_sym, n_rel),
    )
    con.commit()
    con.close()
    return {"ok": True, "像号": 像号, "入口址": entry, "字节长": 字节长}


def 钉段映轨() -> dict:
    con = connect()
    img = con.execute("SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1").fetchone()
    if not img:
        con.close()
        return {"ok": False, "错码": "无落像"}
    轨号 = _next(con, "轨")
    con.execute(
        "INSERT INTO 段映轨(轨号,像号,段名,起址,结果文) VALUES(?,?,?,?,?)",
        (轨号, img["像号"], ".data", hex(int(img["入口址"], 16) + 0x200), "成"),
    )
    con.commit()
    con.close()
    return {"ok": True, "轨号": 轨号, "像号": img["像号"]}


def 抽装载谱() -> dict:
    con = connect()
    img = con.execute("SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1").fetchone()
    if not img:
        con.close()
        return {"ok": False, "错码": "无落像"}
    n_sym = con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"]
    n_rel = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'").fetchone()["c"]
    谱号 = _next(con, "谱")
    con.execute(
        "INSERT INTO 装载谱(谱号,像号,符数,重定条数) VALUES(?,?,?,?)",
        (谱号, img["像号"], n_sym, n_rel),
    )
    con.commit()
    con.close()
    return {"ok": True, "谱号": 谱号, "像号": img["像号"]}


def 打半截链票() -> dict:
    con = connect()
    con.execute("UPDATE 元 SET 值='1' WHERE 键='半截脏'")
    img = con.execute("SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1").fetchone()
    if img:
        con.execute("UPDATE 映像本 SET 态='脏' WHERE 像号=?", (img["像号"],))
    con.commit()
    con.close()
    return {"ok": True, "半截脏": True}
