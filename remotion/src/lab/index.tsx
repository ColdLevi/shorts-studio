import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { Video } from './Video';

registerRoot(() => <Composition id="PromptLab" component={Video} durationInFrames={720} fps={30} width={1080} height={1920} />);
