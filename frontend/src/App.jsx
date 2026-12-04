import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, AreaChart, Area, CartesianGrid } from 'recharts'

const SWATCH = { Red: '#ef4444', Blue: '#3b82f6', White: '#f1f5f9', Black: '#0f172a', Grey: '#94a3b8', Other: '#a78bfa' }
const useApi = (path, ms = 2000) => {
  const [d, setD] = useState(null)
  useEffect(() => {
    const load = () => fetch(path).then(r => r.json()).then(setD).catch(() => setD(null))
    load(); const t = setInterval(load, ms); return () => clearInterval(t)
  }, [path, ms])
  return d
}
const Card = ({ title, children, className = '' }) => (
  <section className={`rounded-xl border border-navy-700 bg-navy-900 p-5 ${className}`}>
    <h3 className="mb-3 text-sm font-medium text-slate-400">{title}</h3>{children}</section>)
const Stat = ({ label, value }) => (
  <div className="rounded-xl border border-navy-700 bg-navy-900 p-5">
    <p className="text-sm text-slate-400">{label}</p><p className="mt-1 text-3xl font-semibold text-white">{value}</p></div>)
const tip = { contentStyle: { background: '#111e42', border: '1px solid #1a2a58', borderRadius: 8 } }

function Overview() {
  const s = useApi('/api/stats'), ev = useApi('/api/events?limit=12')
  if (!s) return <p className="text-slate-400">Cannot reach the API. Start the backend (see README).</p>
  const top = (a) => (a[0] ? a[0].name : '-')
  return (<div className="space-y-5">
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <Stat label="Vehicles counted" value={s.total} /><Stat label="Most common type" value={top(s.types)} />
      <Stat label="Most common colour" value={top(s.colors)} /><Stat label="Directions seen" value={s.directions.length} /></div>
    <div className="grid gap-5 lg:grid-cols-3">
      <Card title="Vehicle types"><div className="h-56"><ResponsiveContainer><BarChart data={s.types}>
        <XAxis dataKey="name" stroke="#64748b" /><YAxis stroke="#64748b" allowDecimals={false} /><Tooltip {...tip} />
        <Bar dataKey="value" fill="#3b82f6" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div></Card>
      <Card title="Colours"><div className="h-56"><ResponsiveContainer><PieChart>
        <Pie data={s.colors} dataKey="value" nameKey="name" innerRadius={45} outerRadius={80} stroke="#0b1530">
          {s.colors.map(c => <Cell key={c.name} fill={SWATCH[c.name] || '#64748b'} />)}</Pie><Tooltip {...tip} /></PieChart></ResponsiveContainer></div></Card>
      <Card title="Counts per minute"><div className="h-56"><ResponsiveContainer><AreaChart data={s.timeline}>
        <CartesianGrid stroke="#1a2a58" /><XAxis dataKey="t" stroke="#64748b" /><YAxis stroke="#64748b" allowDecimals={false} /><Tooltip {...tip} />
        <Area dataKey="count" stroke="#60a5fa" fill="#3b82f6" fillOpacity={0.25} /></AreaChart></ResponsiveContainer></div></Card></div>
    <Card title="Recent detections"><div className="overflow-x-auto"><table className="w-full text-left text-sm">
      <thead className="text-slate-400"><tr>{['ID', 'Vehicle', 'Type', 'Colour', 'Direction', 'Time'].map(h => <th key={h} className="pb-2 pr-4 font-medium">{h}</th>)}</tr></thead>
      <tbody>{(ev || []).map(e => (<tr key={e.id} className="border-t border-navy-700">
        <td className="py-2 pr-4">{e.id}</td><td className="pr-4">#{e.vehicle_id}</td><td className="pr-4 capitalize">{e.vehicle_type}</td>
        <td className="pr-4"><span className="mr-2 inline-block h-2.5 w-2.5 rounded-full" style={{ background: SWATCH[e.color] }} />{e.color}</td>
        <td className="pr-4">{e.direction}</td><td>{new Date(e.created_at).toLocaleTimeString()}</td></tr>))}</tbody></table>
      {ev && !ev.length && <p className="py-4 text-slate-400">No detections yet. Upload a video on the Processing page.</p>}</div></Card></div>)
}

function Processing() {
  const st = useApi('/api/status', 1000); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState('')
  const [tick, setTick] = useState(0)
  useEffect(() => { const t = setInterval(() => setTick(x => x + 1), 400); return () => clearInterval(t) }, [])
  const upload = async (e) => {
    const f = e.target.files[0]; if (!f) return
    setBusy(true); setMsg(''); const fd = new FormData(); fd.append('file', f)
    const r = await fetch('/api/upload', { method: 'POST', body: fd }); const j = await r.json()
    setMsg(r.ok ? 'Processing started.' : j.error || 'Upload failed'); setBusy(false)
  }
  const run = st && st.status === 'processing'
  return (<div className="grid gap-5 lg:grid-cols-3">
    <Card title="Annotated preview" className="lg:col-span-2">
      {st && st.frames > 0 ? <img src={`/api/frame?t=${tick}`} alt="Annotated traffic frame" className="w-full rounded-lg" />
        : <p className="py-16 text-center text-slate-400">Upload a traffic video to see detections with boxes, IDs and colours.</p>}</Card>
    <div className="space-y-5">
      <Card title="Upload video"><label className="block cursor-pointer rounded-lg bg-blue-600 px-4 py-3 text-center font-medium text-white transition hover:bg-blue-500">
        {busy ? 'Uploading…' : 'Choose MP4 file'}<input type="file" accept="video/*" className="hidden" onChange={upload} disabled={busy || run} /></label>
        {msg && <p className="mt-3 text-sm text-slate-300">{msg}</p>}</Card>
      <Card title="Processing status"><p className="flex items-center gap-2 text-lg capitalize text-white">
        <span className={`h-2.5 w-2.5 rounded-full ${run ? 'animate-pulse bg-blue-400' : st?.status === 'error' ? 'bg-red-500' : 'bg-slate-500'}`} />{st ? st.status : 'offline'}</p>
        {st && <p className="mt-2 text-sm text-slate-400">{st.frames} frames, {st.total} vehicles counted</p>}
        {st?.error && <p className="mt-2 text-sm text-red-400">{st.error}</p>}</Card></div></div>)
}

export default function App() {
  const [page, setPage] = useState('overview')
  const nav = [['overview', 'Overview'], ['processing', 'Video processing']]
  return (<div className="flex min-h-screen flex-col md:flex-row">
    <aside className="border-b border-navy-700 bg-navy-900 p-5 md:w-60 md:border-b-0 md:border-r">
      <h1 className="mb-6 text-lg font-semibold text-white">Vehicle Analytics</h1>
      <nav className="flex gap-2 md:flex-col">{nav.map(([k, l]) => (
        <button key={k} onClick={() => setPage(k)} className={`rounded-lg px-3 py-2 text-left text-sm transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-400 ${page === k ? 'bg-blue-600 text-white' : 'text-slate-300 hover:bg-navy-800'}`}>{l}</button>))}</nav></aside>
    <main className="flex-1 p-5 md:p-8"><h2 className="mb-5 text-2xl font-semibold text-white">{nav.find(n => n[0] === page)[1]}</h2>
      {page === 'overview' ? <Overview /> : <Processing />}</main></div>)
}
