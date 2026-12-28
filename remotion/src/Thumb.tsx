import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {DEFAULT, HEAD, Theme} from './lib';

/** Thumbnail: graded still + few very large words. props come from productions/<slug>/thumbnail.yaml. */
export const Thumb: React.FC<{layers?: any; image?: string; text?: {t: string; color?: string; size?: number; x: number; y: number; rot?: number}[]; theme: Partial<Theme>;
  pos?: string; scale?: number; grade?: string; shade?: string; circle?: any; arrow?: any}> = ({image, text = [], theme, pos = '50% 50%', scale = 1, grade = 'contrast(1.15) sepia(.25)', shade, circle}) => {
  const t: any = {...DEFAULT, ...theme};
  return (
    <AbsoluteFill style={{background: t.ink, overflow: 'hidden'}}>
      {image ? <Img src={staticFile(image)} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: pos, transform: `scale(${scale})`, transformOrigin: pos, filter: grade}} /> : null}
      <AbsoluteFill style={{background: shade ?? 'linear-gradient(90deg, rgba(8,9,12,.82) 0%, rgba(8,9,12,.35) 48%, transparent 75%)'}} />
      {circle ? <div style={{position: 'absolute', left: circle.x, top: circle.y, width: circle.w, height: circle.h, border: `10px solid ${t.accent}`, borderRadius: '50%'}} /> : null}
      {text.map((l, i) => <div key={i} style={{position: 'absolute', left: l.x, top: l.y, fontFamily: HEAD, fontSize: l.size ?? 200, lineHeight: 0.9, color: t[l.color ?? 'paper'] ?? l.color, textTransform: 'uppercase',
        transform: `rotate(${l.rot ?? 0}deg)`, whiteSpace: 'pre', textShadow: '0 6px 40px rgba(0,0,0,.85), 0 2px 6px rgba(0,0,0,.9)'}}>{l.t}</div>)}
    </AbsoluteFill>
  );
};
