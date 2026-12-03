import React from "react";
import { Composition, registerRoot } from "remotion";
import { Video } from "./Video";
import { timings } from "./timings";

const Root: React.FC = () => (
  <Composition
    id="PromptVideo"
    component={Video as unknown as React.FC<Record<string, unknown>>}
    width={timings.width}
    height={timings.height}
    fps={timings.fps}
    durationInFrames={timings.total}
    defaultProps={{ scenes: timings.scenes }}
  />
);

registerRoot(Root);
