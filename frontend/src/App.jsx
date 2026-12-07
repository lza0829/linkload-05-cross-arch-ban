import React, { useCallback, useEffect, useState } from 'react'

const PAGES = ["链眉栏", "目标匣", "符号簿", "重定位笺", "映像本", "段映轨", "装载谱", "归并批", "异架构证", "链核位"]
const LIST_MAP = {
  目标匣: '目标匣',
  符号簿: '符号簿',
  重定位笺: '重定位笺',
  映像本: '映像本',
  段映轨: '段映轨',
  装载谱: '装载谱',
  归并批: '归并批',
  异架构证: '异架构证',
  链核位: null,
  链眉栏: null,
}
const 灯类 = { 绿: 'ok', 红: 'bad', 灰: 'idle' }

function 读错(err) {
  let raw = err?.message || String(err || '')
  if (raw.startsWith('Error: ')) raw = raw.slice(7)
  try {
    const j = JSON.parse(raw)
    const d = j.detail
    if (typeof d === 'string') {
      if (d === 'Not Found') return '接口不存在或路径写错了'
      return d
    }
    if (Array.isArray(d) && d[0]?.msg) return d.map((x) => x.msg).join('；')
    if (j.错码) return String(j.错码)
  } catch (_) { /* 非 JSON */ }
  if (/not found/i.test(raw)) return '接口不存在或路径写错了'
  return raw || '请求失败'
}

async function api(path, opts) {
  const r = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

function 回执文案(path, r) {
  if (!r || typeof r !== 'object') return String(r)
  if (path.includes('归并符号') && r.ok === false) {
    return `批并灯红：${r.错码 || '未知原因'}（批 ${r.批号 || '—'}｜证 ${r.证号 || '—'}）`
  }
  if (r.ok === false) return `未成：${r.错码 || '未知原因'}`
  if (path.includes('链面清匣')) return '链面已清匣。目标与映像归空。'
  if (path.includes('纳入目标件')) return `目标件 ${r.件名 || ''} 已入（${r.件号 || ''}）。`
  if (path.includes('归并符号')) return `批 ${r.批号 || ''} 归并 ${r.归并数 ?? 0} 个符号（${r.架构文 || ''}）。`
  if (path.includes('写重定位')) return `重定位笺 ${r.笺号 || ''} 已写 → ${r.址值 || '—'}`
  if (path.includes('落盘映像')) return `映像 ${r.像号 || ''} 已落，入口 ${r.入口址 || '—'}`
  if (path.includes('钉段映轨')) return `段映轨 ${r.轨号 || ''} 已钉。`
  if (path.includes('抽装载谱')) return `装载谱 ${r.谱号 || ''} 已抽。`
  if (path.includes('打半截链票')) return '已打半截链票，链核位会未齐。'
  if (path.includes('异架构证半写')) return `证 ${r.证号 || ''} 已半写，核证将回空。`
  if (path.includes('异架构证')) {
    return r.证
      ? `异架构证 ${r.证.证号}｜批 ${r.证.批号}｜${r.证.件甲架构} × ${r.证.件乙架构}`
      : '异架构证回空（无全证）。'
  }
  if (path.includes('架构钉')) return `架构钉 ${r.架构钉 || '—'}｜权威轴 ${r.权威轴 || ''}｜批 ${r.批号 || '—'}`
  return '操作完成。'
}

export default function App() {
  const [page, setPage] = useState('链眉栏')
  const [概, set概] = useState(null)
  const [rows, setRows] = useState([])
  const [核, set核] = useState(null)
  const [msg, setMsg] = useState('')
  const [bad, setBad] = useState(false)

  const refresh = useCallback(async () => {
    const g = await api('/api/链况览')
    set概(g)
    const k = await api('/api/链核位')
    set核(k)
    if (LIST_MAP[page]) {
      setRows(await api('/api/列表/' + LIST_MAP[page]))
    } else {
      setRows([])
    }
  }, [page])

  useEffect(() => {
    refresh()
      .then(() => { setBad(false) })
      .catch((e) => { setBad(true); setMsg(读错(e)) })
  }, [refresh])

  async function act(path, body) {
    setMsg('')
    setBad(false)
    try {
      const r = await api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined })
      setMsg(回执文案(path, r))
      setBad(r?.ok === false)
      await refresh()
    } catch (e) {
      setBad(true)
      setMsg(读错(e))
    }
  }

  async function ask(path) {
    setMsg('')
    setBad(false)
    try {
      const r = await api(path)
      setMsg(回执文案(path, r))
      setBad(r?.ok === false || (path.includes('异架构证') && !r.证))
      await refresh()
    } catch (e) {
      setBad(true)
      setMsg(读错(e))
    }
  }

  const cols = rows[0] ? Object.keys(rows[0]) : []

  return (
    <div className="shell">
      <aside className="rail" aria-label="主链导航">
        <div className="rail-brand">
          <div className="mark">链</div>
          <div>
            <div className="brand">链装</div>
            <div className="sub">linkload</div>
          </div>
        </div>
        <nav className="rail-nav">
          {PAGES.map((p) => (
            <button key={p} className={`rail-item${page === p ? ' active' : ''}`} onClick={() => setPage(p)}>
              {p}
            </button>
          ))}
        </nav>
      </aside>

      <div className="stage">
        <header className="top">
          <h1 className="headline">链装</h1>
          <p className="tagline">目标入匣、符号归并、重定位写址、映像落盘；符号簿与映像本同票可核。</p>
        </header>

        <main className="main">
          <section className="panel">
            <h2>水位</h2>
            <div className="stats">
              <div className="stat"><b>{概?.件入 ?? '—'}</b><span>件入</span></div>
              <div className="stat"><b>{概?.符定 ?? '—'}</b><span>符定</span></div>
              <div className="stat"><b>{概?.笺写 ?? '—'}</b><span>笺写</span></div>
              <div className="stat"><b>{概?.像落 ?? '—'}</b><span>像落</span></div>
              <div className="stat"><b>{概?.轨成 ?? '—'}</b><span>轨成</span></div>
              <div className="stat"><b>{概?.谱行 ?? '—'}</b><span>谱行</span></div>
              <div className={`stat lamp lamp-${灯类[核?.架构灯] || 'idle'}`}>
                <b>{核?.架构灯 ?? '—'}</b><span>架构灯</span>
              </div>
            </div>
          </section>

          <section className="panel">
            <h2>{page}</h2>
            <div className="actions">
              <button className="act" onClick={() => act('/api/链面清匣')}>链面清匣</button>
              <button className="act" onClick={() => act('/api/纳入目标件', { 件名: 'boot.o' })}>纳入目标件</button>
              <button className="act" onClick={() => act('/api/纳入目标件', { 件名: 'xarch_ban' })}>纳入异构甲</button>
              <button className="act" onClick={() => act('/api/纳入目标件', { 件名: 'xarch_leak' })}>纳入异构乙</button>
              <button className="act" onClick={() => act('/api/归并符号')}>归并符号</button>
              <button className="act" onClick={() => act('/api/写重定位')}>写重定位</button>
              <button className="act" onClick={() => act('/api/落盘映像')}>落盘映像</button>
              <button className="act" onClick={() => act('/api/钉段映轨')}>钉段映轨</button>
              <button className="act" onClick={() => act('/api/抽装载谱')}>抽装载谱</button>
              <button className="act" onClick={() => ask('/api/异架构证')}>核异架构证</button>
              <button className="act" onClick={() => ask('/api/架构钉')}>导出架构钉</button>
              <button className="act warn" onClick={() => act('/api/异架构证半写')}>异架构证半写</button>
              <button className="act warn" onClick={() => act('/api/打半截链票')}>打半截链票</button>
            </div>
            {msg ? <div className={`msg${bad ? ' bad' : ' ok'}`}>{msg}</div> : null}

            {page === '链核位' && 核 ? (
              <div className="核格">
                <div className="cell">核对位 <strong>{核.核对位}</strong></div>
                <div className="cell">架构灯 <strong>{核.架构灯}</strong></div>
                <div className="cell">批号 <strong>{核.批号 || '—'}</strong></div>
                <div className="cell">异构号 <strong>{核.异构号 || '—'}</strong></div>
                <div className="cell">批态 <strong>{核.批态 || '—'}</strong></div>
                <div className="cell">异架构证 <strong>{核.异架构证有无 ? '有' : '无'}</strong></div>
                <div className="cell">件甲架构 <strong>{核.件甲架构 || '—'}</strong></div>
                <div className="cell">件乙架构 <strong>{核.件乙架构 || '—'}</strong></div>
                <div className="cell">件入 <strong>{核.件入}</strong></div>
                <div className="cell">符定 <strong>{核.符定}</strong></div>
                <div className="cell">像落 <strong>{核.像落}</strong></div>
                <div className="cell">半截脏 <strong>{核.半截脏 ? '是' : '否'}</strong></div>
                <div className="cell">主写 <strong>{核.主写}</strong></div>
                <div className="cell">符号簿旁听 <strong>{核.符号簿旁听}</strong></div>
                <div className="cell">装载谱旁听 <strong>{核.装载谱旁听}</strong></div>
              </div>
            ) : null}

            {page === '链眉栏' ? (
              <p className="empty">从纳入目标件开始，再归并符号、写重定位、落盘映像；链核位看同票是否齐。</p>
            ) : null}

            {LIST_MAP[page] ? (
              rows.length ? (
                <table>
                  <thead>
                    <tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={i}>{cols.map((c) => <td key={c}>{String(r[c])}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              ) : <p className="empty">尚无行。</p>
            ) : null}
          </section>
        </main>
      </div>
    </div>
  )
}
