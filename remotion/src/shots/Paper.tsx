import React from 'react';
import {Desk, HEAD, io, MONO, ramp, SANS, SERIF, useSceneFrame, useTheme} from '../lib';

const sheet: React.CSSProperties = {position: 'absolute', background: 'linear-gradient(165deg,#f2e8d2,#e6d8ba)', color: '#1d1913', boxShadow: '0 50px 120px rgba(0,0,0,.7), 0 4px 14px rgba(0,0,0,.5)'};

/** A document with phrases highlighted as they are spoken.
 *  marks: [{text, at, style: 'mark'|'strike'|'circle'}]. `note` states whether wording is verbatim. */
export const Clause: React.FC<any> = ({at, len, heading, body, marks = [], note, size = 50}) => {
  const f = useSceneFrame(), t = useTheme(), k = ramp(f, at, 20);
  let parts: {s: string; m?: any}[] = [{s: body}];
  for (const m of marks) parts = parts.flatMap((p) => {
    if (p.m) return [p]; const i = p.s.indexOf(m.text);
    return i < 0 ? [p] : [{s: p.s.slice(0, i)}, {s: m.text, m}, {s: p.s.slice(i + m.text.length)}];
  });
  for (const m of marks) if (!body.includes(m.text)) throw new Error(`Clause mark not in body: ${m.text}`);
  return (
    <Desk>
      <div style={{...sheet, left: 250, right: 250, top: 120, minHeight: 760, padding: '78px 110px', opacity: k, transform: `translateY(${(1 - k) * 60 - (f - at) * 0.12}px) rotate(-.7deg) scale(${1 + 0.0002 * (f - at)})`}}>
        <div style={{fontFamily: SERIF, fontWeight: 700, fontSize: 56, borderBottom: '3px double #1d1913', paddingBottom: 22, marginBottom: 38}}>{heading}</div>
        <div style={{fontFamily: SERIF, fontSize: size, lineHeight: 1.45}}>
          {parts.map((p, i) => {
            if (!p.m) return <span key={i}>{p.s}</span>;
            const q = ramp(f, p.m.at, 14, io) * 100;
            const bg = p.m.style === 'strike' ? `linear-gradient(${t.accent},${t.accent}) 0 58%/${q}% 6px no-repeat` : `linear-gradient(rgba(224,69,47,.42),rgba(224,69,47,.42)) 0 70%/${q}% 82% no-repeat`;
            return <span key={i} style={{background: bg, boxDecorationBreak: 'clone'} as any}>{p.s}</span>;
          })}
        </div>
      </div>
      {note ? <div style={{position: 'absolute', left: 250, bottom: 58, fontFamily: SANS, fontSize: 31, opacity: 0.95 * ramp(f, at + 14, 14)}}>{note}</div> : null}
    </Desk>
  );
};

/** Telegram typed out. */
export const Telegram: React.FC<any> = ({at, header, to, text, cps = 22, fps = 24, note}) => {
  const f = useSceneFrame(), k = ramp(f, at, 14), n = Math.floor(Math.max(0, f - at - 10) * cps / fps);
  return (
    <Desk>
      <div style={{...sheet, left: 300, right: 300, top: 190, height: 640, padding: '56px 84px', opacity: k, transform: `rotate(${0.8 + (1 - k) * 2}deg) scale(${1 + 0.0003 * (f - at)})`}}>
        <div style={{display: 'flex', justifyContent: 'space-between', borderBottom: '4px solid #1d1913', paddingBottom: 18}}>
          <span style={{fontFamily: HEAD, fontSize: 74, lineHeight: 1}}>{header}</span></div>
        <div style={{fontFamily: SANS, fontSize: 30, margin: '24px 0 40px'}}>{to}</div>
        <div style={{fontFamily: MONO, fontWeight: 600, fontSize: 52, lineHeight: 1.5, textTransform: 'uppercase'}}>{text.slice(0, n)}<span style={{opacity: n < text.length && f % 12 < 7 ? 1 : 0}}>▌</span></div>
      </div>
      {note ? <div style={{position: 'absolute', left: 300, bottom: 70, fontFamily: SANS, fontSize: 31, opacity: 0.95 * k}}>{note}</div> : null}
    </Desk>
  );
};

/** Ledger page: rows appear on cue. rows: [{at, a, b, c?, hot?}] */
export const Ledger: React.FC<any> = ({at, title, cols, rows, note, size = 46}) => {
  const f = useSceneFrame(), t = useTheme(), w = cols.length === 3 ? '1.5fr 1fr 1fr' : '1.8fr 1fr';
  return (
    <Desk>
      <div style={{position: 'absolute', left: 150, right: 150, top: 90, bottom: 130, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        <div style={{fontFamily: HEAD, fontSize: 88, lineHeight: 1, opacity: ramp(f, at, 12)}}>{title}</div>
        <div style={{display: 'grid', gridTemplateColumns: w, gap: 30, fontFamily: SANS, fontWeight: 600, fontSize: 28, color: t.gold, borderBottom: `3px solid ${t.gold}`, padding: '30px 0 14px', opacity: ramp(f, at + 4, 12)}}>
          {cols.map((c: string, i: number) => <div key={i} style={{textAlign: i ? 'right' : 'left'}}>{c}</div>)}</div>
        {rows.map((r: any, i: number) => {
          const k = ramp(f, r.at, 14);
          return <div key={i} style={{display: 'grid', gridTemplateColumns: w, gap: 30, alignItems: 'baseline', padding: '32px 0', borderBottom: `1px solid rgba(239,230,214,.22)`, opacity: k, transform: `translateX(${(1 - k) * -26}px)`, color: r.hot ? t.accent : t.paper}}>
            <div style={{fontFamily: SERIF, fontSize: size}}>{r.a}</div>
            <div style={{fontFamily: HEAD, fontSize: size * 1.28, textAlign: 'right', lineHeight: 1}}>{r.b}</div>
            {cols.length === 3 ? <div style={{fontFamily: HEAD, fontSize: size * 1.28, textAlign: 'right', lineHeight: 1}}>{r.c}</div> : null}
          </div>;
        })}
      </div>
      {note ? <div style={{position: 'absolute', left: 150, bottom: 52, fontFamily: SANS, fontSize: 31, opacity: 0.95 * ramp(f, at + 12, 14)}}>{note}</div> : null}
    </Desk>
  );
};
