import React from 'react';
import {Composition} from 'remotion';
import {Scene, SceneProps} from './Scene';
import {Thumb} from './Thumb';
import {DEFAULT} from './lib';

const empty: SceneProps = {scene: {id: 'x', frames: 24, shots: [], overlays: []}, theme: DEFAULT, fps: 24, size: [1920, 1080]};
export const Root: React.FC = () => (
  <>
    <Composition id="Scene" component={Scene as React.FC<any>} durationInFrames={24} fps={24} width={1920} height={1080} defaultProps={empty}
      calculateMetadata={({props}: any) => ({durationInFrames: props.scene.frames, fps: props.fps, width: props.size[0], height: props.size[1]})} />
    <Composition id="Thumb" component={Thumb as React.FC<any>} durationInFrames={1} fps={24} width={1280} height={720} defaultProps={{layers: [], theme: DEFAULT}} />
  </>
);
