import React from 'react';
import {Composition, Sequence, registerRoot} from 'remotion';
import {Sketch, SkTitle, SkNode, SkArrow, SkPacket, SkNote, SkTerminal, SkStamp, SkLedger, SkDoodle, SkCam} from './promptmode/kit';

const S = 30;
const Hook: React.FC = () => (
  <Sketch>
    <SkCam to={{x: 650, y: 366, s: 1.04}} dur={4}>
      <SkTitle at={0.2} y={150} size={76} w={1100} text="Your bank *doesn't* have your money." sub="It keeps about 10 cents of every dollar. Here is why that works." kicker="here is the trick ↓" />
      <SkDoodle x={1060} y={450} at={1.2} mood="calm" label="you, relaxed" />
    </SkCam>
  </Sketch>
);

const Mechanism: React.FC = () => (
  <Sketch>
    <SkCam to={{x: 650, y: 366, s: 1.04}} dur={10}>
      <SkTitle at={0} size={50} text="A bank is a middleman for *time.*" sub="one deposit, three arrows" />
      <SkNode x={90} y={330} at={0.6} kind="client" name="YOU" sub="your $100" w={150} h={100} />
      <SkNode x={470} y={310} at={1.2} kind="master" name="BANK" sub="ledger · loans" />
      <SkNode x={930} y={230} at={3.4} name="LOANS" sub="out in the world" bar={{from: 0, to: 7, at: 4, dur: 1.2}} tag="90%" />
      <SkNode x={930} y={450} at={5.4} name="VAULT" sub="cash on hand" bar={{from: 0, to: 1, at: 6, dur: 0.5}} tag="10%" color="#23e04e" />
      <SkArrow from={[240, 380]} to={[470, 372]} at={1.9} color="#fbbc05" label={{x: 250, y: 300, text: "1. you deposit $100", color: "#9c9c9c", w: 260}} />
      <SkPacket from={[240, 380]} to={[470, 372]} at={2.6} color="#fbbc05" />
      <SkArrow from={[640, 340]} to={[930, 290]} at={3.9} bend={-30} color="#23e04e" label={{x: 700, y: 215, text: "2. lends out $90", color: "#23e04e", w: 260}} />
      <SkPacket from={[640, 340]} to={[930, 290]} bend={-30} at={4.6} color="#23e04e" />
      <SkArrow from={[640, 400]} to={[930, 500]} at={5.9} bend={30} color="#2dd4bf" label={{x: 700, y: 520, text: "3. keeps $10 as cash", color: "#2dd4bf", w: 300}} />
      <SkPacket from={[640, 400]} to={[930, 500]} bend={30} at={6.6} color="#2dd4bf" />
      <SkNote x={90} y={560} at={7.4} color="#fbbc05" size={30} rot={-1.5} w={520} text={"the bank earns on the loan —\nyou get paid from the spread."} />
      <SkTerminal x={90} y={470} w={330} h={92} title="bank.conf" at={8.4} lines={[{k: 'wht', t: 'reserve_ratio = 0.10'}]} />
    </SkCam>
  </Sketch>
);

const Failure: React.FC = () => (
  <Sketch>
    <SkTitle at={0} size={50} text="Then *everyone* shows up at once." sub="the rumour travels faster than the money" />
    <SkNode x={90} y={330} at={0.5} kind="client" name="DEPOSITORS" sub="12,000 people" w={180} h={100} />
    <SkNode x={490} y={310} at={0.9} kind="master" name="BANK" sub="ledger · loans" deadAt={4.6} deadText="BANK RUN · 0 cash" />
    <SkNode x={930} y={310} at={1.3} name="VAULT" sub="cash on hand" bar={{from: 8, to: 0, at: 2.2, dur: 2.2}} color="#23e04e" deadAt={4.4} deadText="VAULT EMPTY" />
    <SkArrow from={[270, 380]} to={[490, 372]} at={1.6} color="#ff3b30" dashed label={{x: 280, y: 296, text: "withdraw it ALL", color: "#ff3b30", w: 260}} />
    {[2.2, 2.55, 2.9, 3.25, 3.6, 3.95].map((a) => <SkPacket key={a} from={[270, 380]} to={[490, 372]} at={a} color="#ff3b30" />)}
    <SkArrow from={[670, 372]} to={[930, 372]} at={2.0} color="#ff3b30" />
    {[2.6, 3.0, 3.4, 3.8].map((a) => <SkPacket key={a} from={[670, 372]} to={[930, 372]} at={a} color="#23e04e" />)}
    <SkNote x={90} y={600} at={4.8} color="#9c9c9c" size={28} rot={-1} w={720} text={"the loans are out. the cash is gone.\nthe bank is healthy — and still broke."} />
    <SkDoodle x={1090} y={470} at={3.2} mood="worried" label="oncall" />
  </Sketch>
);

const Receipt: React.FC = () => (
  <Sketch>
    <SkTitle at={0} size={50} text="Receipts, please." sub="every claim gets one screen of the real thing." />
    <SkTerminal x={150} y={170} w={980} h={420} title="bankwatch — demo" at={0.5} lines={[
      {k: 'cmd', t: './bankwatch --run mon'},
      {k: 'out', t: 'deposits  : $1,000,000'},
      {k: 'out', t: 'loaned    : $900,000  (90%)'},
      {k: 'out', t: 'cash      : $100,000  (10%)'},
      {k: 'red', t: 'withdrawals requested : $400,000'},
      {k: 'yel', t: 'cash short by $300,000 — selling assets at a loss…'},
      {k: 'red', t: 'status : INSOLVENT (liquidity, not value)'},
    ]} />
    <SkNote x={190} y={620} at={3} color="#9c9c9c" size={26} rot={-1} w={700} text="green = the machine talking. gray = you. red = something true." />
  </Sketch>
);

const Ledger: React.FC = () => (
  <Sketch>
    <SkTitle at={0} size={50} text="The bill you *pay.*" sub="fractional reserve pays in three coins:" />
    <SkLedger at={0.8} y={190}
      lose={["a run can break a healthy bank", "your cash is not in a vault", "it needs insurance and a backstop"]}
      get={["loans for homes and businesses", "interest on your savings", "payments that move at speed"]}
      verdict="Verdict: stable only while *nobody panics* — which is why the rules exist." />
    <SkDoodle x={1090} y={470} at={5} mood="calm" label="worth it?" />
  </Sketch>
);

const Scene: React.FC = () => (
  <>
    <Sequence from={0} durationInFrames={4 * S}><Hook /></Sequence>
    <Sequence from={4 * S} durationInFrames={10 * S}><Mechanism /></Sequence>
    <Sequence from={14 * S} durationInFrames={7 * S}><Failure /></Sequence>
    <Sequence from={21 * S} durationInFrames={5 * S}><Receipt /></Sequence>
    <Sequence from={26 * S} durationInFrames={7 * S}><Ledger /></Sequence>
  </>
);

registerRoot(() => (
  <Composition id="SketchTest" component={Scene} durationInFrames={33 * S} fps={S} width={1920} height={1080} />
));
