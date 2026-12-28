import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Desk, HEAD, io, ramp, Rise, SANS, SERIF, useSceneFrame, useTheme} from '../lib';

/** Seismograph trace: the channel's signature mark. Amplitude peaks at `shock` seconds-equivalent x. */
export const Trace: React.FC<{p: number; w?: number; h?: number; color: string; sw?: number; seed?: number}> = ({p, w = 1920, h = 260, color, sw = 4, seed = 1}) => {
  const f = useCurrentFrame();
  const N = 480, pts: string[] = [];
  for (let i = 0; i <= N * p; i++) {
    const x = i / N, env = 0.03 + 0.97 * Math.exp(-Math.pow((x - 0.44) / 0.055, 2)) + 0.38 * Math.exp(-Math.pow((x - 0.6) / 0.1, 2));
    const y = (Math.sin(i * 1.7 + seed + f * 0.05) + 0.7 * Math.sin(i * 0.93 + 2 * seed - f * 0.03) + 0.5 * Math.sin(i * 2.9)) / 2.2;
    pts.push(`${(x * w).toFixed(1)},${(h / 2 + y * env * h * 0.48).toFixed(1)}`);
  }
  return <svg width={w} height={h} style={{overflow: 'visible', display: 'block'}}><polyline points={pts.join(' ')} fill="none" stroke={color} strokeWidth={sw} strokeLinejoin="round" /></svg>;
};

export const Title: React.FC<any> = ({at, len, title, sub, channel}) => {
  const f = useSceneFrame(), t = useTheme();
  return (
    <Desk lines={false}>
      <AbsoluteFill style={{justifyContent: 'center'}}>
        <div style={{position: 'absolute', top: '12%', left: 0, opacity: 0.9}}><Trace p={ramp(f, at, 34, io)} color={t.accent} /></div>
        <div style={{margin: '190px 140px 0'}}>
          <Rise at={at + 12} step={3} text={title} style={{fontFamily: HEAD, fontSize: 190, lineHeight: 0.98, textTransform: 'uppercase', letterSpacing: 1}} />
          {sub ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 50, marginTop: 26, opacity: ramp(f, at + 32, 18)}}>{sub}</div> : null}
        </div>
      </AbsoluteFill>
      {channel ? <div style={{position: 'absolute', left: 140, bottom: 84, fontFamily: SANS, fontWeight: 600, fontSize: 30, opacity: ramp(f, at + 36, 16)}}>{channel}</div> : null}
    </Desk>
  );
};

/** Section break: a link in the chain. */
export const Chapter: React.FC<any> = ({at, title, sub}) => {
  const f = useSceneFrame(), t = useTheme();
  return (
    <Desk lines={false}>
      <div style={{position: 'absolute', left: 0, top: 640, opacity: 0.55}}><Trace p={ramp(f, at, 26, io)} color={t.accent} h={180} /></div>
      <div style={{position: 'absolute', left: 140, top: 330}}>
        <Rise at={at + 3} text={title} step={3} style={{fontFamily: HEAD, fontSize: 200, lineHeight: 1, textTransform: 'uppercase'}} />
        {sub ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 52, marginTop: 16, opacity: ramp(f, at + 14, 14)}}>{sub}</div> : null}
      </div>
    </Desk>
  );
};

export const End: React.FC<any> = ({at, line, channel, next, credits}) => {
  const f = useSceneFrame(), t = useTheme();
  return (
    <Desk lines={false}>
      <div style={{position: 'absolute', left: 0, top: 60, opacity: 0.5}}><Trace p={ramp(f, at, 40, io)} color={t.accent} h={160} /></div>
      <div style={{position: 'absolute', left: 140, top: 300, width: 760}}>
        <div style={{fontFamily: HEAD, fontSize: 130, lineHeight: 1, textTransform: 'uppercase', opacity: ramp(f, at + 6, 14)}}>{channel}</div>
        <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 44, marginTop: 18, lineHeight: 1.25, opacity: ramp(f, at + 14, 14)}}>{line}</div>
        <div style={{fontFamily: SANS, fontSize: 25, marginTop: 60, lineHeight: 1.45, opacity: 0.85 * ramp(f, at + 24, 14), whiteSpace: 'pre-line'}}>{credits}</div>
      </div>
      {/* Clear zone for a YouTube end-screen video (16:9). Drawn only when there is a next film to link. */}
      {next ? <><div style={{position: 'absolute', right: 130, top: 330, width: 700, height: 394, border: `3px solid ${t.dim}`, opacity: 0.8 * ramp(f, at + 18, 14), borderRadius: 6}} />
        <div style={{position: 'absolute', right: 130, top: 744, width: 700, fontFamily: SANS, fontWeight: 600, fontSize: 32, opacity: ramp(f, at + 24, 14)}}>{next}</div></> : null}
    </Desk>
  );
};
