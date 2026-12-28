import './fonts.css';
import React, {createContext, useContext} from 'react';
import {continueRender, delayRender, Easing, interpolate, random, useCurrentFrame, useVideoConfig} from 'remotion';

export type Theme = {ink: string; paper: string; accent: string; gold: string; dim: string; panel: string};
export const DEFAULT: Theme = {ink: '#0B0C0F', paper: '#EFE6D6', accent: '#E0452F', gold: '#D0A24C', dim: '#8F897D', panel: '#15171C'};
const Ctx = createContext<{theme: Theme; from: number}>({theme: DEFAULT, from: 0});
export const Provider = Ctx.Provider;
export const useTheme = () => useContext(Ctx).theme;
/** Frame counted from the start of the SCENE. All `at` cues are expressed in it. */
export const useSceneFrame = () => useCurrentFrame() + useContext(Ctx).from;
export const HEAD = 'Gothic, sans-serif', SERIF = 'Standard, serif', SANS = 'Plex, sans-serif', MONO = 'PlexMono, monospace';

const fontsHandle = delayRender('fonts');
Promise.all(['16px Gothic', '16px Standard', '700 16px Standard', 'italic 16px Standard', '16px Plex', '600 16px Plex', '16px PlexMono', '600 16px PlexMono']
  .map((f) => document.fonts.load(f))).then((r) => {
    if (r.some((x) => !x.length)) throw new Error('A font failed to load');
    continueRender(fontsHandle);
  });

export const out = Easing.bezier(0.16, 1, 0.3, 1);
export const io = Easing.bezier(0.65, 0, 0.35, 1);
export const ramp = (f: number, a: number, len: number, e: (n: number) => number = out) =>
  interpolate(f, [a, a + Math.max(1, len)], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: e});
export const inOut = (f: number, at: number, until: number | undefined, i = 10, o = 8) =>
  ramp(f, at, i) * (until === undefined ? 1 : 1 - ramp(f, until - o, o, io));
export const fmt = (n: number, d = 0) => n.toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});

/** Dark working surface behind every graphic: soft light, faint ruled-ledger lines, never flat black. */
export const Desk: React.FC<{children?: React.ReactNode; lines?: boolean; tint?: string}> = ({children, lines = true, tint}) => {
  const t = useTheme(), f = useSceneFrame(), f0 = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return (
    <div style={{position: 'absolute', inset: 0, background: t.ink, overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, background: `radial-gradient(${width * 0.75}px ${height * 0.85}px at ${46 + 4 * Math.sin(f / 130)}% 42%, ${tint ?? '#23262d'} 0%, ${t.ink} 78%)`}} />
      {lines ? <div style={{position: 'absolute', inset: -60, opacity: 0.09, transform: `translateY(${(f * 0.12) % 54}px)`,
        backgroundImage: `repeating-linear-gradient(0deg, ${t.paper} 0 1px, transparent 1px 54px)`}} /> : null}
      {/* Slow push so a held card never reads as a frozen frame. */}
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.02 * (1 - Math.exp(-f0 / 260))})`}}>{children}</div>
    </div>
  );
};

/** Film grain + vignette. Tile offset changes every 2 frames. */
export const Finish: React.FC<{grain?: number}> = ({grain = 0.1}) => {
  const f = useCurrentFrame(), k = Math.floor(f / 2);
  const x = Math.floor(random(`x${k}`) * 512), y = Math.floor(random(`y${k}`) * 512);
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at center, transparent 52%, rgba(0,0,0,.5) 118%)'}} />
      <div style={{position: 'absolute', inset: 0, opacity: grain, backgroundImage: `url(${GRAIN})`, backgroundPosition: `${x}px ${y}px`}} />
    </>
  );
};
const GRAIN = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 512;
  const g = c.getContext('2d')!, im = g.createImageData(512, 512);
  for (let i = 0; i < 512 * 512; i++) {const v = random(`g${i}`); const s = v > 0.5 ? 255 : 0; im.data.set([s, s, s, Math.abs(v - 0.5) * 190], i * 4);}
  g.putImageData(im, 0, 0); return c.toDataURL();
})();

/** Words rise in one after another. */
export const Rise: React.FC<{text: string; at: number; step?: number; style?: React.CSSProperties; hot?: string[]}> = ({text, at, step = 2, style, hot = []}) => {
  const f = useSceneFrame(), t = useTheme();
  return (
    <div style={style}>
      {text.split('\n').map((ln, li, all) => {
        const base = all.slice(0, li).join(' ').split(' ').filter(Boolean).length;
        return <div key={li}>{ln.split(' ').map((w, i) => {
          const p = ramp(f, at + (base + i) * step, 14);
          const isHot = hot.some((h) => h.toLowerCase() === w.replace(/[^\w$%']/g, '').toLowerCase());
          return <span key={i} style={{display: 'inline-block', whiteSpace: 'pre', opacity: p, transform: `translateY(${(1 - p) * 0.35}em)`, color: isHot ? t.accent : undefined}}>{w + ' '}</span>;
        })}</div>;
      })}
    </div>
  );
};
