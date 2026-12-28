import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile} from 'remotion';
import {Desk, ramp, SANS, SERIF, useSceneFrame, useTheme, io} from '../lib';

/** Pre-graded moving picture made by studio/plates.py. */
export const Plate: React.FC<any> = ({src, credit, dim = 0, at}) => (
  <AbsoluteFill>
    <OffthreadVideo src={staticFile(src)} muted style={{width: '100%', height: '100%'}} />
    {dim ? <AbsoluteFill style={{background: `rgba(8,9,12,${dim})`}} /> : null}
    {credit ? <CreditTag text={credit} at={at} /> : null}
  </AbsoluteFill>
);
export const CreditTag: React.FC<{text: string; at: number}> = ({text, at}) => {
  const f = useSceneFrame();
  return <div style={{position: 'absolute', right: 44, bottom: 30, fontFamily: SANS, fontSize: 23, padding: '4px 12px', borderRadius: 4, background: 'rgba(10,11,14,.55)', opacity: 0.92 * ramp(f, at, 10)}}>{text}</div>;
};

/** Photographs laid on the desk as physical prints. panels: [{src, at, x, y, w, rot, caption, name}] in % of frame. */
export const Prints: React.FC<any> = ({panels, at}) => {
  const f = useSceneFrame(), t = useTheme();
  return (
    <Desk>
      <AbsoluteFill style={{transform: `scale(${1 + 0.00022 * (f - at)})`}}>
        {panels.map((p: any, i: number) => {
          const k = ramp(f, p.at ?? at, 16);
          return (
            <div key={i} style={{position: 'absolute', left: `${p.x}%`, top: `${p.y}%`, width: `${p.w}%`, opacity: Math.min(1, k * 2),
              transform: `translate(-50%,-50%) rotate(${(p.rot ?? 0) + (1 - k) * 5}deg) scale(${1.12 - 0.12 * k})`}}>
              <div style={{background: '#f3ecdc', padding: 14, boxShadow: '0 26px 70px rgba(0,0,0,.65), 0 3px 8px rgba(0,0,0,.5)'}}>
                <Img src={staticFile(p.src)} style={{width: '100%', display: 'block', filter: 'grayscale(1) sepia(.22) contrast(1.06)'}} />
              </div>
              {p.name ? <div style={{fontFamily: SERIF, fontWeight: 700, fontSize: 46, marginTop: 22, lineHeight: 1.05, opacity: ramp(f, (p.at ?? at) + 8, 12)}}>{p.name}</div> : null}
              {p.caption ? <div style={{fontFamily: SANS, fontSize: 29, marginTop: 6, color: t.paper, opacity: 0.85 * ramp(f, (p.at ?? at) + 12, 12)}}>{p.caption}</div> : null}
            </div>
          );
        })}
      </AbsoluteFill>
    </Desk>
  );
};
