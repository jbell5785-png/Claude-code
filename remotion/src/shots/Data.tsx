import React from 'react';
import {interpolate} from 'remotion';
import {Desk, fmt, HEAD, io, out, ramp, SANS, SERIF, useSceneFrame, useTheme} from '../lib';

const Head: React.FC<{title: string; sub?: string; at: number}> = ({title, sub, at}) => {
  const f = useSceneFrame();
  return <div style={{position: 'absolute', left: 150, top: 88, right: 150, opacity: ramp(f, at, 12)}}>
    <div style={{fontFamily: SERIF, fontWeight: 700, fontSize: 62, lineHeight: 1.1}}>{title}</div>
    {sub ? <div style={{fontFamily: SANS, fontSize: 31, marginTop: 12, opacity: 0.85}}>{sub}</div> : null}</div>;
};
const Note: React.FC<{note?: string; at: number}> = ({note, at}) => {
  const f = useSceneFrame();
  return note ? <div style={{position: 'absolute', left: 150, bottom: 46, right: 150, fontFamily: SANS, fontSize: 31, opacity: 0.95 * ramp(f, at + 12, 14)}}>{note}</div> : null;
};

/** Horizontal bars on a shared zero baseline. items: [{label, value, at, hot, display}] */
export const Bars: React.FC<any> = ({at, title, sub, items, prefix = '', suffix = '', max, note, decimals = 0}) => {
  const f = useSceneFrame(), t = useTheme(), M = max ?? Math.max(...items.map((i: any) => i.value));
  const H = Math.min(items.length < 3 ? 230 : 150, 640 / items.length);
  return (
    <Desk>
      <Head {...{title, sub, at}} />
      <div style={{position: 'absolute', left: 150, right: 150, top: 290}}>
        {items.map((it: any, i: number) => {
          const k = ramp(f, it.at ?? at + i * 6, 14, out);
          return <div key={i} style={{height: H, marginBottom: 26, opacity: Math.min(1, k * 4)}}>
            <div style={{fontFamily: SANS, fontWeight: 600, fontSize: 34, marginBottom: 8}}>{it.label}</div>
            <div style={{display: 'flex', alignItems: 'center', gap: 24}}>
              <div style={{height: H - 60, width: Math.max(4, 1240 * it.value / M * k), background: it.hot ? t.accent : t.gold}} />
              <div style={{fontFamily: HEAD, fontSize: 76, lineHeight: 1}}>{it.display && k > 0.98 ? it.display : `${prefix}${fmt(it.value * k, decimals)}${suffix}`}</div>
            </div></div>;
        })}
      </div>
      <Note {...{note, at}} />
    </Desk>
  );
};

/** Step/line series drawn left to right. data: [[x, y]], ticks: [[x,label]], marks: [{x, y, at, text, dx, dy}] */
export const Line: React.FC<any> = ({at, len, title, sub, data, yMin, yMax, yTicks, xTicks, unit = '', marks = [], until, step, note, color = 'accent'}) => {
  const f = useSceneFrame(), t: any = useTheme(), X0 = 260, X1 = 1760, Y0 = 880, Y1 = 290;
  const xs = data.map((d: any) => d[0]), xa = Math.min(...xs), xb = Math.max(...xs);
  const sx = (x: number) => X0 + (X1 - X0) * (x - xa) / (xb - xa), sy = (y: number) => Y0 + (Y1 - Y0) * (y - yMin) / (yMax - yMin);
  const end = until ?? at + len * 0.7, km = marks.filter((m: any) => m.at > at + 9 && m.at < end - 1);
  // The line reaches each marked point as its mark is spoken, never before, so the chart cannot give the story away.
  const kt = [at + 8, ...km.map((m: any) => m.at), end], kx = [X0, ...km.map((m: any) => sx(m.x) - 6), X1 + 6];
  const xe = interpolate(f, kt, kx, {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  let d = ''; data.forEach(([x, y]: any, i: number) => {d += i ? (step ? `H${sx(x)}V${sy(y)}` : `L${sx(x)},${sy(y)}`) : `M${sx(x)},${sy(y)}`;});
  return (
    <Desk lines={false}>
      <Head {...{title, sub, at}} />
      <svg width={1920} height={1080} style={{position: 'absolute'}}>
        <defs><clipPath id="c"><rect x={0} y={0} width={xe} height={1080} /></clipPath></defs>
        {yTicks.map((y: number) => <g key={y} opacity={ramp(f, at + 4, 12)}><line x1={X0} x2={X1} y1={sy(y)} y2={sy(y)} stroke={t.paper} opacity={0.16} strokeWidth={2} />
          <text x={X0 - 24} y={sy(y) + 11} textAnchor="end" fill={t.paper} fontFamily={SANS} fontSize={32}>{y}{unit}</text></g>)}
        {xTicks.map(([x, l]: any) => <text key={l} x={sx(x)} y={Y0 + 56} textAnchor="middle" fill={t.paper} fontFamily={SANS} fontSize={30} opacity={ramp(f, at + 4, 12)}>{l}</text>)}
        <path d={d} fill="none" stroke={t[color]} strokeWidth={8} strokeLinejoin="round" clipPath="url(#c)" />
        {marks.map((m: any, i: number) => {const k = ramp(f, m.at, 12); const x = sx(m.x), y = sy(m.y), dx = m.dx ?? 0, dy = m.dy ?? -110;
          return <g key={i} opacity={k}><line x1={x} y1={y} x2={x + dx} y2={y + dy + (dy < 0 ? 12 : -40)} stroke={t.paper} strokeWidth={2} /><circle cx={x} cy={y} r={12} fill={t.ink} stroke={t.paper} strokeWidth={5} />
            {m.text.split('\n').map((s: string, j: number, a: string[]) => <text key={j} x={x + dx} y={y + dy + (dy < 0 ? -(a.length - 1 - j) * 42 : j * 42)} textAnchor={m.anchor ?? 'middle'} fill={t.paper} fontFamily={SANS} fontWeight={600} fontSize={35}>{s}</text>)}</g>;})}
      </svg>
      <Note {...{note, at}} />
    </Desk>
  );
};

/** Recurring causal-chain motif. links: [{label, sub, at}] ; links whose `at` is in the past are lit. */
export const Chain: React.FC<any> = ({at, title, links, note, broken}) => {
  const f = useSceneFrame(), t = useTheme(), n = links.length, W = 1640, w = W / n;
  return (
    <Desk>
      {title ? <Head {...{title, at}} /> : null}
      <svg width={1920} height={1080} style={{position: 'absolute'}}>
        {links.map((l: any, i: number) => {
          const cx = 140 + w * (i + 0.5), k = ramp(f, l.at, 16), on = k > 0, hot = on && (i === n - 1 || f < links[i + 1].at);
          return <g key={i}>
            {i ? <><line x1={cx - w + 78} y1={500} x2={cx - 78} y2={500} stroke={t.dim} strokeWidth={4} opacity={0.4} strokeDasharray={l.weak ? '14 12' : undefined} />
              <line x1={cx - w + 78} y1={500} x2={cx - w + 78 + (w - 156) * k} y2={500} stroke={t.accent} strokeWidth={8} strokeDasharray={l.weak ? '14 12' : undefined} /></> : null}
            <circle cx={cx} cy={500} r={64 + (hot ? 7 * Math.sin((f - l.at) / 7) * Math.exp(-(f - l.at) / 40) : 0)} fill={on ? (hot ? t.accent : '#3a1d18') : t.panel} stroke={on ? t.accent : t.dim} strokeWidth={6} opacity={on ? 0.35 + 0.65 * k : 0.5} />
            <text x={cx} y={522} textAnchor="middle" fill={t.paper} opacity={on ? 1 : 0.5} fontFamily={HEAD} fontSize={64}>{l.mark ?? i + 1}</text>
          </g>;
        })}
      </svg>
      {links.map((l: any, i: number) => {const k = ramp(f, l.at, 16); return (
        <div key={i} style={{position: 'absolute', left: 140 + w * i, width: w, top: 610, textAlign: 'center', opacity: k, transform: `translateY(${(1 - k) * 14}px)`}}>
          <div style={{fontFamily: HEAD, fontSize: n > 5 ? 54 : 66, lineHeight: 1, textTransform: 'uppercase'}}>{l.label}</div>
          <div style={{fontFamily: SANS, fontSize: n > 5 ? 27 : 31, marginTop: 12, padding: '0 12px', lineHeight: 1.2, opacity: 0.9}}>{l.sub}</div></div>);})}
      <Note {...{note, at}} />
    </Desk>
  );
};

/** Dollar split: one bar divided into parts on cue. parts: [{label, value, at, color}] */
export const Scale: React.FC<any> = ({at, title, sub, total, parts, note, prefix = '$', suffix = 'M'}) => {
  const f = useSceneFrame(), t: any = useTheme(); let x = 150;
  return (
    <Desk>
      <Head {...{title, sub, at}} />
      <div style={{position: 'absolute', left: 150, top: 430, width: 1620 * ramp(f, at + 4, 18), height: 170, border: `3px solid ${t.dim}`}} />
      {parts.map((p: any, i: number) => {const W = 1620 * p.value / total, X = x; x += W; const k = ramp(f, p.at, 20);
        return <div key={i} style={{position: 'absolute', left: X, top: 430, width: W * k, height: 170, background: t[p.color] ?? p.color}}>
          <div style={{position: 'absolute', top: 196, left: 0, width: Math.max(W, 360), opacity: k}}>
            <div style={{fontFamily: HEAD, fontSize: 96, lineHeight: 1}}>{p.display ?? `${prefix}${fmt(p.value)}${suffix}`}</div>
            <div style={{fontFamily: SANS, fontWeight: 600, fontSize: 32, marginTop: 8, lineHeight: 1.2}}>{p.label}</div></div></div>;})}
      <Note {...{note, at}} />
    </Desk>
  );
};
