import { Composition } from 'remotion';
import { BloombergVideo } from './BloombergVideo';

export const Root: React.FC = () => {
  return (
    <Composition
      id="BloombergVideo"
      component={BloombergVideo}
      durationInFrames={3600}
      fps={60}
      width={2160}
      height={3840}
      defaultProps={{
        dateStr: '2026-05-11',
        displayDate: '05-11',
        sectors: [],
      }}
    />
  );
};
