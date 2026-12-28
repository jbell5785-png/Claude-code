import React from 'react';
import {fmt, HEAD, inOut, io, MONO, out, ramp, Rise, SANS, SERIF, useSceneFrame, useTheme} from './lib';

type O = {at: number; until?: number; [k: string]: any};
const shadow = '0 2px 24px rgba(0,0,0,.75), 0 1px 3px rgba(0,0,0,.8)';

/** Soft darkening behind text, so labels stay readable over bright photographs. */
const Shade: React.FC<{p: number; from: 'top' | 'left' | 'right' | 'bottom'}> = ({p, from}) => {
  const a = {top: 160, left: 30, right: -30, bottom: 0}[from];
  return <div style={{position: 'absolute', inset: 0, opacity: p, background: from === 'top' ? `linear-gradient(${a}deg, rgba(8,9,12,.78) 0%, rgba(8,9,12,.4) 17%, transparent 34%)` : `linear-gradient(${a}deg, rgba(8,9,12,.86) 0%, rgba(8,9,12,.52) 24%, transparent 48%)`}} />;
};
/** Date/place slug, top left. */
const Slug: React.FC<O> = ({at, until, place, time}) => {
  const f = useSceneFrame(), t = useTheme(), p = inOut(f, at, until, 14);
  return (<><Shade p={p} from="top" />
    <div style={{position: 'absolute', left: 96, top: 84, opacity: p, textShadow: shadow}}>
      <div style={{height: 5, width: 64 * ramp(f, at, 20), background: t.accent, marginBottom: 16}} />
      <div style={{fontFamily: HEAD, fontSize: 66, lineHeight: 1, letterSpacing: 1.5, textTransform: 'uppercase'}}>{place}</div>
      {time ? <div style={{fontFamily: MONO, fontSize: 33, marginTop: 14, display: 'inline-block', padding: '3px 14px', marginLeft: -14, borderRadius: 4, background: 'rgba(10,11,14,.62)'}}>{time}</div> : null}
    </div></>
  );
};
const LowerThird: React.FC<O> = ({at, until, name, role, side = 'left'}) => {
  const f = useSceneFrame(), t = useTheme(), p = inOut(f, at, until, 12), w = ramp(f, at, 18);
  return (<><Shade p={p} from={side === 'right' ? 'right' : 'left'} />
    <div style={{position: 'absolute', [side]: 96, bottom: 120, opacity: p, textAlign: side as any, textShadow: shadow}}>
      <div style={{fontFamily: SERIF, fontWeight: 700, fontSize: 60, lineHeight: 1.05, transform: `translateY(${(1 - w) * 20}px)`}}>{name}</div>
      <div style={{height: 4, width: `${w * 100}%`, background: t.accent, margin: '12px 0'}} />
      <div style={{fontFamily: SANS, fontSize: 34, color: t.paper}}>{role}</div>
    </div></>
  );
};
/** Big figure over picture. value counts up from `from`. */
const Figure: React.FC<O> = ({at, until, value, from = 0, prefix = '', suffix = '', label, decimals = 0, dur = 11, pos = 'left', color}) => {
  const f = useSceneFrame(), t = useTheme(), p = inOut(f, at, until, 8);
  const v = from + (value - from) * ramp(f, at, dur, out);
  const place: any = pos === 'center' ? {left: 0, right: 0, textAlign: 'center', top: '34%'} : pos === 'right' ? {right: 96, bottom: 116, textAlign: 'right'} : {left: 96, bottom: 116};
  return (<>{pos === 'center' ? null : <Shade p={p} from={pos === 'right' ? 'right' : 'left'} />}
    <div style={{position: 'absolute', ...place, opacity: p, textShadow: shadow}}>
      <div style={{fontFamily: HEAD, fontSize: 230, lineHeight: 0.92, color: color ? (t as any)[color] : t.paper, fontVariantNumeric: 'tabular-nums'}}>{prefix}{fmt(v, decimals)}{suffix}</div>
      {label ? <div style={{fontFamily: SANS, fontWeight: 600, fontSize: 36, marginTop: 10}}>{label}</div> : null}
    </div></>
  );
};
/** Short phrase set large. */
const Phrase: React.FC<O> = ({at, until, text, size = 120, pos = 'left', hot = [], step = 2, serif}) => {
  const f = useSceneFrame(), p = inOut(f, at, until, 4);
  const place: any = pos === 'center' ? {left: 120, right: 120, textAlign: 'center', top: '50%', transform: 'translateY(-50%)'} : pos === 'top' ? {left: 96, top: 96, right: 96} : {left: 96, right: 96, bottom: 110};
  return <>{pos === 'center' ? null : <Shade p={p} from={pos === 'top' ? 'top' : 'left'} />}<div style={{position: 'absolute', ...place, opacity: p}}><Rise at={at} text={text} hot={hot} step={step}
    style={{fontFamily: serif ? SERIF : HEAD, fontSize: size, lineHeight: serif ? 1.12 : 1, textTransform: serif ? 'none' : 'uppercase', letterSpacing: serif ? 0 : 1, textShadow: shadow}} /></div></>;
};
/** Rubber stamp. */
const Stamp: React.FC<O> = ({at, until, text, x = 50, y = 50, rot = -8, size = 130, color = 'accent'}) => {
  const f = useSceneFrame(), t = useTheme(), k = ramp(f, at, 5, io), p = inOut(f, at, until, 3), c = (t as any)[color] ?? color;
  return (
    <div style={{position: 'absolute', left: `${x}%`, top: `${y}%`, opacity: p * 0.94, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${1.7 - 0.7 * k})`,
      border: `9px solid ${c}`, borderRadius: 10, padding: '8px 40px 14px', color: c, fontFamily: HEAD, fontSize: size, lineHeight: 1.05, letterSpacing: 5, textTransform: 'uppercase', whiteSpace: 'nowrap', background: 'rgba(11,12,15,.76)'}}>{text}</div>
  );
};
/** Quotation over a darkened picture, revealed in speech time. */
const Quote: React.FC<O> = ({at, until, text, by, dim = 0.62, size = 64, step = 5}) => {
  const f = useSceneFrame(), t = useTheme(), p = inOut(f, at, until, 12, 10), n = text.split(' ').length;
  return (
    <div style={{position: 'absolute', inset: 0, opacity: p, background: `rgba(8,9,12,${dim})`, display: 'flex', alignItems: 'center'}}>
      <div style={{margin: '0 230px', borderLeft: `6px solid ${t.accent}`, paddingLeft: 56}}>
        <Rise at={at + 4} step={step} text={`“${text}”`} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: size, lineHeight: 1.3}} />
        <div style={{fontFamily: SANS, fontSize: 32, marginTop: 34, opacity: ramp(f, at + 4 + Math.min(n * step, 40), 16)}}>{by}</div>
      </div>
    </div>
  );
};
/** Archive credit; small, always legible. */
const Credit: React.FC<O> = ({at, until, text}) => {
  const f = useSceneFrame();
  return <div style={{position: 'absolute', right: 44, bottom: 30, fontFamily: SANS, fontSize: 26, padding: '4px 12px', borderRadius: 4, background: 'rgba(10,11,14,.8)', opacity: 0.98 * inOut(f, at, until, 8)}}>{text}</div>;
};
/** Point at something in a picture. */
const Callout: React.FC<O> = ({at, until, x, y, dx = 180, dy = -140, text, r = 34}) => {
  const f = useSceneFrame(), t = useTheme(), p = inOut(f, at, until, 6), k = ramp(f, at, 14), X = x * 19.2, Y = y * 10.8;
  const L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L;
  return (
    <div style={{position: 'absolute', inset: 0, opacity: p}}>
      <svg width={1920} height={1080} style={{position: 'absolute'}}>
        <circle cx={X} cy={Y} r={r * (1.5 - 0.5 * k)} fill="none" stroke={t.accent} strokeWidth={5} />
        <line x1={X + ux * r} y1={Y + uy * r} x2={X + ux * r + (dx - ux * r) * k} y2={Y + uy * r + (dy - uy * r) * k} stroke={t.accent} strokeWidth={5} />
      </svg>
      <div style={{position: 'absolute', top: Y + dy - 34, ...(dx > 0 ? {left: X + dx + 16} : {right: 1920 - X - dx + 16}), opacity: ramp(f, at + 8, 10), fontFamily: SANS, fontWeight: 600, fontSize: 38, textShadow: shadow, maxWidth: 520, lineHeight: 1.15}}>{text}</div>
    </div>
  );
};
export const OVERLAYS: Record<string, React.FC<any>> = {slug: Slug, lower: LowerThird, figure: Figure, phrase: Phrase, stamp: Stamp, quote: Quote, credit: Credit, callout: Callout};
