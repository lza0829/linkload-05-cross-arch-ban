"""异架构拒并闸：同一归并批内架构必须一致。

权威轴（自选一条，禁双轴并行）：目标匣架构列校验拒并。
  - 目标匣主写：架构事实只从 目标匣.架构文 读，批钉由匣列推导，不与匣列对账。
  - 符号簿旁听、装载谱旁听：只读计数，不承载架构事实。
错码钉死：异架构并批。证号前缀：异构。批号前缀：批。
归并与异架构证同窗失败闭：拒批行与证行在同一事务内原子落盘，
半截状态只能由 证半写 混沌钩拉起；半证视同无证，核证回空。
"""
from __future__ import annotations

错码异架构并批 = "异架构并批"
证前缀 = "异构"
批前缀 = "批"
权威轴 = "目标匣架构列"

DDL = """
CREATE TABLE IF NOT EXISTS 归并批(
  批号 TEXT PRIMARY KEY, 架构文 TEXT, 件数 INTEGER, 态 TEXT, 证号 TEXT
);
CREATE TABLE IF NOT EXISTS 异架构证(
  证号 TEXT PRIMARY KEY, 批号 TEXT, 件甲 TEXT, 件甲架构 TEXT,
  件乙 TEXT, 件乙架构 TEXT, 态 TEXT
);
"""

闸表 = ("归并批", "异架构证")


def _架(件: dict) -> str:
    return (件["架构文"] or "").strip()


def 闸归并(con, 批号: str, 件列: list, 取号) -> dict:
    """闸口裁决：同批架构一致放行并记绿批；异构拒并并同窗写全证。

    本函数不写库外状态，拒批行与异架构证由调用方在同一事务提交。
    """
    架构列 = []
    for 件 in 件列:
        a = _架(件)
        if a not in 架构列:
            架构列.append(a)
    if len(架构列) <= 1:
        架构文 = 架构列[0] if 架构列 else ""
        con.execute(
            "INSERT INTO 归并批(批号,架构文,件数,态,证号) VALUES(?,?,?,?,?)",
            (批号, 架构文, len(件列), "并", ""),
        )
        return {"放行": True, "架构文": 架构文}
    甲 = 件列[0]
    乙 = next(件 for 件 in 件列[1:] if _架(件) != _架(甲))
    证号 = 取号(证前缀)
    con.execute(
        "INSERT INTO 异架构证(证号,批号,件甲,件甲架构,件乙,件乙架构,态)"
        " VALUES(?,?,?,?,?,?,?)",
        (证号, 批号, 甲["件名"], _架(甲), 乙["件名"], _架(乙), "全"),
    )
    con.execute(
        "INSERT INTO 归并批(批号,架构文,件数,态,证号) VALUES(?,?,?,?,?)",
        (批号, "", len(件列), "拒", 证号),
    )
    return {
        "放行": False,
        "错码": 错码异架构并批,
        "证号": 证号,
        "件甲": 甲["件名"],
        "件甲架构": _架(甲),
        "件乙": 乙["件名"],
        "件乙架构": _架(乙),
    }


def 核异架构证(con, 批号: str | None = None, 证号: str | None = None) -> dict | None:
    """核证：只认全证；批号、证号给了就必须对上（邻批票禁串）。"""
    sql = "SELECT * FROM 异架构证 WHERE 态='全'"
    args: list = []
    if 批号:
        sql += " AND 批号=?"
        args.append(批号)
    if 证号:
        sql += " AND 证号=?"
        args.append(证号)
    sql += " ORDER BY 证号 DESC LIMIT 1"
    row = con.execute(sql, args).fetchone()
    return dict(row) if row else None


def 证半写(con) -> dict:
    """混沌钩：把最新全证撕成半证（态=半、件乙架构残缺）。调用方提交。"""
    row = con.execute(
        "SELECT 证号 FROM 异架构证 WHERE 态='全' ORDER BY 证号 DESC LIMIT 1"
    ).fetchone()
    if not row:
        return {"ok": False, "错码": "无证可半"}
    con.execute(
        "UPDATE 异架构证 SET 态='半', 件乙架构='' WHERE 证号=?", (row["证号"],)
    )
    return {"ok": True, "证号": row["证号"], "态": "半"}


def 架构钉(con) -> dict:
    """导出架构钉：权威轴=目标匣架构列；匣列异构则钉不立。"""
    架构列 = [
        r["架构文"]
        for r in con.execute(
            "SELECT DISTINCT 架构文 FROM 目标匣 WHERE 态 IN ('入','并') ORDER BY 架构文"
        )
    ]
    批 = con.execute("SELECT * FROM 归并批 ORDER BY 批号 DESC LIMIT 1").fetchone()
    return {
        "ok": True,
        "权威轴": 权威轴,
        "架构钉": 架构列[0] if len(架构列) == 1 else None,
        "异构": len(架构列) > 1,
        "批号": 批["批号"] if 批 else None,
        "批态": 批["态"] if 批 else None,
    }


def 架构灯(con) -> str:
    """架构灯：待并件异构必红（禁止异构画可并）；同构绿；无待并灰。"""
    待并 = [
        r["架构文"]
        for r in con.execute("SELECT DISTINCT 架构文 FROM 目标匣 WHERE 态='入'")
    ]
    if not 待并:
        return "灰"
    return "红" if len(待并) > 1 else "绿"


def 闸链核(con) -> dict:
    """链核位扩展：批号、异构号（证号）、异架构证有无、件甲/件乙架构同屏。"""
    批 = con.execute("SELECT * FROM 归并批 ORDER BY 批号 DESC LIMIT 1").fetchone()
    证 = 核异架构证(con, 批号=批["批号"]) if 批 else None
    return {
        "批号": 批["批号"] if 批 else None,
        "批态": 批["态"] if 批 else None,
        "异构号": 证["证号"] if 证 else None,
        "异架构证有无": 证 is not None,
        "件甲架构": 证["件甲架构"] if 证 else None,
        "件乙架构": 证["件乙架构"] if 证 else None,
        "架构灯": 架构灯(con),
        "主写": "目标匣",
        "符号簿旁听": con.execute("SELECT COUNT(*) c FROM 符号簿").fetchone()["c"],
        "装载谱旁听": con.execute("SELECT COUNT(*) c FROM 装载谱").fetchone()["c"],
    }
