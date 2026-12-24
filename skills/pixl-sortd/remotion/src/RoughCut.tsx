import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, Series, staticFile} from 'remotion';

export type Segment = {
  /** path inside remotion/public, e.g. "pixl/C0007.mp4" */
  src: string;
  kind: 'video' | 'image';
  /** frames (at composition fps) to skip from the start of the source */
  trimBefore: number;
  durationInFrames: number;
  /** shot id, shown when showLabels is on */
  label?: string;
  /** on-screen text / caption for this beat */
  caption?: string;
  muted?: boolean;
};

export type RoughCutProps = {
  fps: number;
  width: number;
  height: number;
  showLabels: boolean;
  title?: string;
  segments: Segment[];
};

export const roughCutSchemaDefaults: RoughCutProps = {
  fps: 30,
  width: 1920,
  height: 1080,
  showLabels: true,
  segments: [],
};

const Caption: React.FC<{text: string; height: number}> = ({text, height}) => (
  <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: height * 0.12}}>
    <div
      style={{
        maxWidth: '86%',
        background: 'rgba(0,0,0,0.62)',
        color: 'white',
        fontFamily: 'Inter, Helvetica, Arial, sans-serif',
        fontWeight: 800,
        fontSize: Math.round(height * 0.045),
        lineHeight: 1.2,
        padding: '0.35em 0.6em',
        borderRadius: 14,
        textAlign: 'center',
      }}
    >
      {text}
    </div>
  </AbsoluteFill>
);

const Label: React.FC<{text: string; height: number}> = ({text, height}) => (
  <div
    style={{
      position: 'absolute',
      top: height * 0.025,
      left: height * 0.025,
      background: '#00FF1A',
      color: '#000000',
      fontFamily: 'Menlo, monospace',
      fontWeight: 700,
      fontSize: Math.round(height * 0.022),
      padding: '4px 10px',
      borderRadius: 6,
    }}
  >
    {text}
  </div>
);

export const RoughCut: React.FC<RoughCutProps> = ({segments, showLabels, height, title}) => {
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <Series>
        {segments.map((s, i) => (
          <Series.Sequence key={`${s.label ?? s.src}-${i}`} durationInFrames={Math.max(1, s.durationInFrames)}>
            <AbsoluteFill>
              {s.kind === 'image' ? (
                <Img src={staticFile(s.src)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
              ) : (
                <OffthreadVideo
                  src={staticFile(s.src)}
                  trimBefore={Math.max(0, Math.round(s.trimBefore))}
                  muted={s.muted}
                  style={{width: '100%', height: '100%', objectFit: 'cover'}}
                />
              )}
              {s.caption ? <Caption text={s.caption} height={height} /> : null}
              {showLabels && s.label ? <Label text={`${i + 1}. ${s.label}${title ? `  ·  ${title}` : ''}`} height={height} /> : null}
            </AbsoluteFill>
          </Series.Sequence>
        ))}
      </Series>
    </AbsoluteFill>
  );
};
