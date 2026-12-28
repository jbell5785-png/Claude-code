import React, {useMemo} from 'react';
import {geoGraticule10, geoInterpolate, geoMercator, geoOrthographic, geoPath} from 'd3-geo';
import {feature, mesh} from 'topojson-client';
import {interpolate, staticFile, delayRender, continueRender} from 'remotion';
import land from 'world-atlas/countries-50m.json';
import states from 'us-atlas/states-10m.json';
import {Desk, HEAD, io, MONO, ramp, SANS, useSceneFrame, useTheme} from '../lib';

const L: any = feature(land as any, (land as any).objects.land), B: any = mesh(land as any, (land as any).objects.countries, (a: any, b: any) => a !== b);
const ST: any = mesh(states as any, (states as any).objects.states, (a: any, b: any) => a !== b);
const US: any = feature(states as any, (states as any).objects.nation);  // finer coast for close views
const GR = geoGraticule10();

/** Globe with animated great-circle routes. cam: [{at, lon, lat, scale}], places: [{name, lon, lat, at, dx, dy}], routes: [{from:[lon,lat], to, at, until, color, label}] */
export const Route: React.FC<any> = ({at, cam, places = [], routes = [], title, note}) => {
  const f = useSceneFrame(), t: any = useTheme();
  const ks = cam.map((c: any) => c.at), iv = (k: string) => cam.length === 1 ? cam[0][k] : interpolate(f, ks, cam.map((c: any) => c[k]), {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: io});
  const proj = geoOrthographic().rotate([-iv('lon'), -iv('lat')]).scale(iv('scale') * (1 + 0.0002 * (f - at))).translate([960, 540]).clipAngle(90).precision(0.4);
  const path = geoPath(proj), vis = (p: any) => path({type: 'Point', coordinates: p} as any) !== null;
  return (
    <Desk lines={false} tint="#1b2028">
      <svg width={1920} height={1080} style={{position: 'absolute'}}>
        <path d={path({type: 'Sphere'} as any)!} fill="#11161d" stroke="#2c3440" strokeWidth={2} />
        <path d={path(GR)!} fill="none" stroke="#6f8096" opacity={0.16} strokeWidth={1.3} />
        <path d={path(L)!} fill="#3a3a38" stroke="#8b8577" strokeWidth={1.2} />
        {iv('scale') > 2000 ? <path d={path(US)!} fill="#3a3a38" stroke="#8b8577" strokeWidth={1.6} /> : null}
        <path d={path(B)!} fill="none" stroke="#8b8577" opacity={0.35} strokeWidth={1} />
        {iv('scale') > 600 ? <path d={path(ST)!} fill="none" stroke="#8b8577" opacity={0.28} strokeWidth={1} /> : null}
        {routes.map((r: any, i: number) => {
          const p = ramp(f, r.at, r.until - r.at, io); if (p <= 0) return null;
          const ip = geoInterpolate(r.from, r.to), a = r.trail ? Math.max(0, p - r.trail) : 0, N = 60;
          const co = Array.from({length: N + 1}, (_, j) => ip(a + (p - a) * j / N)), h = proj(ip(p)), c = t[r.color ?? 'gold'];
          return <g key={i}><path d={path({type: 'LineString', coordinates: co} as any) ?? ''} fill="none" stroke={c} strokeWidth={r.w ?? 7} strokeLinecap="round" />
            {h && vis(ip(p)) && p < 1 ? <><circle cx={h[0]} cy={h[1]} r={26} fill={c} opacity={0.25} /><circle cx={h[0]} cy={h[1]} r={13} fill={t.paper} /></> : null}</g>;
        })}
        {places.map((q: any, i: number) => {const c = [q.lon, q.lat]; if (!vis(c)) return null; const [x, y] = proj(c as any)!, k = ramp(f, q.at ?? at, 12);
          return <g key={i} opacity={k}><circle cx={x} cy={y} r={20 + 26 * ((f / 40 + i * 0.3) % 1)} fill="none" stroke={t.accent} strokeWidth={3} opacity={1 - ((f / 40 + i * 0.3) % 1)} /><circle cx={x} cy={y} r={11} fill={t.accent} stroke={t.paper} strokeWidth={3} />
            <text x={x + (q.dx ?? 26)} y={y + (q.dy ?? 14)} textAnchor={(q.dx ?? 26) < 0 ? 'end' : 'start'} fill={t.paper} fontFamily={HEAD} fontSize={56} style={{textTransform: 'uppercase', paintOrder: 'stroke', stroke: '#0B0C0F', strokeWidth: 9}}>{q.name}</text>
            {q.sub ? <text x={x + (q.dx ?? 26)} y={y + (q.dy ?? 14) + 38} textAnchor={(q.dx ?? 26) < 0 ? 'end' : 'start'} fill={t.paper} fontFamily={SANS} fontSize={30} style={{paintOrder: 'stroke', stroke: '#0B0C0F', strokeWidth: 7}}>{q.sub}</text> : null}</g>;})}
      </svg>
      {title ? <div style={{position: 'absolute', left: 96, top: 84, fontFamily: HEAD, fontSize: 80, opacity: ramp(f, at, 12)}}>{title}</div> : null}
      {note ? <div style={{position: 'absolute', left: 84, bottom: 40, padding: '4px 12px', borderRadius: 4, background: 'rgba(10,11,14,.8)', fontFamily: SANS, fontSize: 31, opacity: 0.98 * ramp(f, at + 10, 12)}}>{note}</div> : null}
    </Desk>
  );
};

/** Street map with an area that spreads outward from ignition points.
 *  geo: public JSON {streets:[[[lon,lat]..]..], shore:[...], area:[[lon,lat]..], }, origins:[[lon,lat]], burn:{at,until} */
export const City: React.FC<any> = ({at, geo, center, scale, zoomTo = 1.06, len, burn, origins = [], places = [], note, title}) => {
  const f = useSceneFrame(), t = useTheme();
  const [d, setD] = React.useState<any>(null), [h] = React.useState(() => delayRender('geo'));
  React.useEffect(() => {fetch(staticFile(geo)).then((r) => r.json()).then((j) => {setD(j); continueRender(h);});}, []);
  const proj = useMemo(() => geoMercator().center(center).scale(scale).translate([960, 540]), [center, scale]);
  const p2 = useMemo(() => {if (!d) return null; const g = geoPath(proj);
    // Planar rings, not geoPath: d3 treats clockwise rings as "everything but", which inverts land and sea.
    const ring = (r: any) => 'M' + r.map((c: any) => proj(c)!.map((v: number) => v.toFixed(1)).join(',')).join('L') + 'Z';
    return {streets: g({type: 'MultiLineString', coordinates: d.streets} as any)!, land: d.land ? d.land.flat().map(ring).join('') : '',
      area: ring(d.area)};}, [d, proj]);
  if (!p2) return null;
  const k = burn ? ramp(f, burn.at, burn.until - burn.at, (x) => x) : 0, z = 1 + (zoomTo - 1) * ((f - at) / len);
  return (
    <Desk lines={false} tint="#1b2028">
      <svg width={1920} height={1080} style={{position: 'absolute', transform: `scale(${z})`}}>
        <defs><clipPath id="burn"><path d={p2.area} /></clipPath><filter id="rough" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves="3" seed="4" /><feDisplacementMap in="SourceGraphic" scale="90" /></filter>
          <radialGradient id="fire"><stop offset="0" stopColor="#5d160e" /><stop offset=".72" stopColor="#a52a18" /><stop offset=".93" stopColor="#f0652f" /><stop offset="1" stopColor="#ffc46b" /></radialGradient></defs>
        {p2.land ? <path d={p2.land} fill="#2a2b2e" fillRule="evenodd" stroke="#8b8577" strokeWidth={2.5} /> : null}
        <g clipPath="url(#burn)"><g filter="url(#rough)">{origins.map((o: any, i: number) => {const [x, y] = proj(o)!, dl = i / origins.length * 0.25, q = Math.max(0, (k - dl) / (1 - dl)); return q > 0 ? <circle key={i} cx={x} cy={y} r={Math.pow(q, 0.85) * 760} fill="url(#fire)" opacity={0.92} /> : null;})}</g></g>
        <path d={p2.streets} fill="none" stroke="#b9b09e" strokeWidth={1.5} opacity={0.5} />
        <path d={p2.area} fill="none" stroke={t.accent} strokeWidth={5} opacity={ramp(k, 0.9, 0.1)} />
        {places.map((q: any, i: number) => {const [x, y] = proj([q.lon, q.lat])!, o = ramp(f, q.at ?? at, 12); return <g key={i} opacity={o}><circle cx={x} cy={y} r={10} fill={t.paper} />
          <text x={x + (q.dx ?? 22)} y={y + (q.dy ?? 12)} textAnchor={(q.dx ?? 22) < 0 ? 'end' : 'start'} fill={t.paper} fontFamily={SANS} fontWeight={600} fontSize={34} style={{paintOrder: 'stroke', stroke: '#0B0C0F', strokeWidth: 8}}>{q.name}</text></g>;})}
      </svg>
      {title ? <div style={{position: 'absolute', left: 96, top: 84, fontFamily: HEAD, fontSize: 80, opacity: ramp(f, at, 12)}}>{title}</div> : null}
      {note ? <div style={{position: 'absolute', left: 84, bottom: 40, padding: '4px 12px', borderRadius: 4, background: 'rgba(10,11,14,.8)', fontFamily: SANS, fontSize: 31, opacity: 0.98 * ramp(f, at + 10, 12)}}>{note}</div> : null}
    </Desk>
  );
};
