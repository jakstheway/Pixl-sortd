import React from 'react';
import {Composition} from 'remotion';
import {RoughCut, roughCutSchemaDefaults, type RoughCutProps} from './RoughCut';

// Pixl-Sortd compositions.
//  - RoughCut: plays an edit plan (list of shot in/outs) back-to-back with optional captions + labels.
//    Fed by skills/pixl-sortd-content-write/scripts/render_preview.py via --props.
export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="RoughCut"
      component={RoughCut}
      fps={30}
      width={1920}
      height={1080}
      durationInFrames={30}
      defaultProps={roughCutSchemaDefaults}
      calculateMetadata={({props}: {props: RoughCutProps}) => {
        const total = props.segments.reduce((acc, s) => acc + Math.max(1, s.durationInFrames), 0);
        return {
          durationInFrames: Math.max(1, total),
          fps: props.fps,
          width: props.width,
          height: props.height,
        };
      }}
    />
  );
};
