import React from 'react';
import {AbsoluteFill, Sequence} from 'remotion';
import {DEFAULT, Finish, Provider, ramp, Theme, useSceneFrame} from './lib';
import {SHOTS} from './shots';
import {OVERLAYS} from './overlays';

export type SceneProps = {scene: {id: string; frames: number; shots: any[]; overlays: any[]}; theme: Partial<Theme>; fps: number; size: [number, number]};

const Dissolve: React.FC<{at: number; len: number; children: React.ReactNode}> = ({at, len, children}) => {
  const f = useSceneFrame();
  return <AbsoluteFill style={{opacity: len ? ramp(f, at, len, (x) => x) : 1}}>{children}</AbsoluteFill>;
};
const Flash: React.FC<{at: number}> = ({at}) => {
  const f = useSceneFrame();
  return <AbsoluteFill style={{background: '#fff4e0', opacity: 0.85 * (1 - ramp(f, at, 9))}} />;
};
const Fades: React.FC<{i: number; o: number; n: number}> = ({i, o, n}) => {
  const f = useSceneFrame();
  return <AbsoluteFill style={{background: '#000', opacity: Math.max(i ? 1 - ramp(f, 0, i, (x) => x) : 0, o ? ramp(f, n - o - 1, o, (x) => x) : 0)}} />;
};

export const Scene: React.FC<SceneProps> = ({scene, theme}) => {
  const t = {...DEFAULT, ...theme};
  const s: any = scene;
  return (
    <AbsoluteFill style={{background: t.ink, color: t.paper}}>
      {scene.shots.map((sh, i) => {
        const C = SHOTS[sh.type];
        if (!C) throw new Error(`${scene.id}: unknown shot type "${sh.type}"`);
        return (
          <Sequence key={i} from={sh.at} durationInFrames={sh.len} name={sh.type}>
            <Provider value={{theme: t, from: sh.at}}>
              <Dissolve at={sh.at} len={sh.dissolve}><C {...sh} />{sh.flash ? <Flash at={sh.at} /> : null}</Dissolve>
            </Provider>
          </Sequence>
        );
      })}
      <Provider value={{theme: t, from: 0}}>
        <Finish />
        {scene.overlays.map((o, i) => {
          const C = OVERLAYS[o.type];
          if (!C) throw new Error(`${scene.id}: unknown overlay type "${o.type}"`);
          return <C key={i} {...o} />;
        })}
        <Fades i={s.fadeIn ?? 0} o={s.fadeOut ?? 0} n={scene.frames} />
      </Provider>
    </AbsoluteFill>
  );
};
