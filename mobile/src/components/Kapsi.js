// Kapsi: maskot kapsul hijau Healthify (sama dengan desain di canvas).
// Pose: wave, cheer, umbrella, clipboard, heart, map, sad, sleepy
import Svg, { Circle, Ellipse, G, Path, Rect, Text as SvgText } from 'react-native-svg';
import { colors } from '../theme';

const O = colors.outline;

function Arm({ d }) {
  return <Path d={d} stroke={O} strokeWidth={3.4} fill="none" strokeLinecap="round" />;
}
const DOWN_L = 'M40 90q-9 6-11 15';
const DOWN_R = 'M100 90q9 6 11 15';
const UP_L = 'M40 86q-12-8-13-24';
const UP_R = 'M100 86q12-8 13-24';

function Eyes({ pose }) {
  if (pose === 'sad') {
    return (
      <G>
        <Ellipse cx={60} cy={59} rx={4.2} ry={5} fill={O} />
        <Ellipse cx={80} cy={59} rx={4.2} ry={5} fill={O} />
        <Path d="M54 52 62 48.5M86 52 78 48.5" stroke={O} strokeWidth={2.6} strokeLinecap="round" />
      </G>
    );
  }
  if (pose === 'sleepy') {
    return <Path d="M55 59q5 4 10 0M75 59q5 4 10 0" stroke={O} strokeWidth={2.8} fill="none" strokeLinecap="round" />;
  }
  return (
    <G>
      <Ellipse cx={60} cy={58} rx={4.5} ry={5.5} fill={O} />
      <Ellipse cx={80} cy={58} rx={4.5} ry={5.5} fill={O} />
      <Circle cx={61.6} cy={55.8} r={1.7} fill="#fff" />
      <Circle cx={81.6} cy={55.8} r={1.7} fill="#fff" />
    </G>
  );
}

function Back({ pose }) {
  if (pose === 'cheer') return <Path d="M18 40l3-6 3 6-6-3h6zM120 30l2-5 2 5-5-2h5z" fill={colors.sun} />;
  if (pose === 'umbrella') {
    return (
      <G>
        <Path d="M111 74V28" stroke={colors.amberText} strokeWidth={3} strokeLinecap="round" />
        <Path d="M84 32Q111-4 138 32Z" fill={colors.sun} stroke={O} strokeWidth={2.5} strokeLinejoin="round" />
        <Path d="M14 40v8M24 26v8M126 52v8" stroke="#6FA8DC" strokeWidth={3} strokeLinecap="round" />
      </G>
    );
  }
  if (pose === 'sleepy') {
    return <SvgText x={104} y={30} fontSize={16} fontWeight="900" fill={colors.primary}>z z</SvgText>;
  }
  return null;
}

function Arms({ pose }) {
  switch (pose) {
    case 'wave': return <G><Arm d={DOWN_L} /><Arm d={UP_R} /></G>;
    case 'cheer': return <G><Arm d={UP_L} /><Arm d={UP_R} /></G>;
    case 'umbrella': return <G><Arm d={DOWN_L} /><Arm d="M100 88q10-2 11-14" /></G>;
    case 'clipboard': return <G><Arm d={DOWN_L} /><Arm d="M100 90q6 2 8 6" /></G>;
    case 'heart': return <G><Arm d="M40 90q8 9 20 10" /><Arm d="M100 90q-8 9-20 10" /></G>;
    case 'map': return <G><Arm d="M40 90q8 7 16 8" /><Arm d="M100 90q-8 7-16 8" /></G>;
    default: return <G><Arm d={DOWN_L} /><Arm d={DOWN_R} /></G>;
  }
}

function Front({ pose }) {
  if (pose === 'clipboard') {
    return (
      <G>
        <Rect x={104} y={84} width={26} height={32} rx={4} fill="#fff" stroke={O} strokeWidth={2.5} />
        <Rect x={111} y={80} width={12} height={7} rx={2} fill={colors.leaf} stroke={O} strokeWidth={2} />
        <Path d="M110 101l5 5 9-10" stroke={colors.primary} strokeWidth={3} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </G>
    );
  }
  if (pose === 'heart') {
    return <Path d="M70 114c-12-7-13-17-6-18 3 0 5 2 6 4 1-2 3-4 6-4 7 1 6 11-6 18z" fill="#E8735A" stroke={O} strokeWidth={2.2} strokeLinejoin="round" />;
  }
  if (pose === 'map') {
    return (
      <G>
        <Path d="M50 94l10-4 10 4 10-4 10 4v20l-10-4-10 4-10-4-10 4z" fill="#fff" stroke={O} strokeWidth={2.2} strokeLinejoin="round" />
        <Circle cx={72} cy={102} r={3} fill={colors.red} />
      </G>
    );
  }
  return null;
}

export default function Kapsi({ size = 120, pose = 'wave', label = 'Kapsi, maskot Healthify' }) {
  const mouth = pose === 'sad'
    ? <Path d="M64 71q6-6 12 0" stroke={O} strokeWidth={2.8} fill="none" strokeLinecap="round" />
    : <Path d="M63 66q7 7 14 0" stroke={O} strokeWidth={2.8} fill={pose === 'cheer' ? '#E8735A' : 'none'} strokeLinecap="round" strokeLinejoin="round" />;
  return (
    <Svg width={size} height={size} viewBox="0 0 140 140" accessible accessibilityLabel={label}>
      <Back pose={pose} />
      <Path d="M58 118v12h-5M82 118v12h5" stroke={O} strokeWidth={3.4} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <Arms pose={pose} />
      <Path d="M40 78V88a30 30 0 0 0 60 0V78z" fill={colors.leaf} />
      <Path d="M40 78V52a30 30 0 0 1 60 0V78z" fill="#C9EDB6" />
      <Rect x={40} y={22} width={60} height={96} rx={30} fill="none" stroke={O} strokeWidth={3} />
      <Path d="M40 78h60" stroke={O} strokeWidth={3} />
      <Rect x={48} y={32} width={7} height={16} rx={3.5} fill="#fff" opacity={0.8} />
      <Path d="M70 22v-9" stroke={O} strokeWidth={3} strokeLinecap="round" />
      <Path d="M70 15c-8-10-18-6-16 0 4 4 11 3 16 0z" fill={colors.leaf} stroke={O} strokeWidth={2.4} strokeLinejoin="round" />
      <Path d="M70 13c6-10 18-8 16-2-4 5-11 5-16 2z" fill={colors.leaf} stroke={O} strokeWidth={2.4} strokeLinejoin="round" />
      <Eyes pose={pose} />
      <Ellipse cx={52} cy={67} rx={4.5} ry={2.8} fill={colors.blush} />
      <Ellipse cx={88} cy={67} rx={4.5} ry={2.8} fill={colors.blush} />
      {mouth}
      <Front pose={pose} />
    </Svg>
  );
}

// Latar bukit (dipakai splash, login, kartu risiko, profil)
export function Hills({ height = 200, sky = colors.mint }) {
  return (
    <Svg width="100%" height={height} viewBox={`0 0 390 ${height}`} preserveAspectRatio="none"
      style={{ position: 'absolute', left: 0, top: 0 }} pointerEvents="none">
      <Rect width={390} height={height} fill={sky} />
      <Ellipse cx={80} cy={height} rx={220} ry={height * 0.42} fill={colors.meadow} />
      <Ellipse cx={330} cy={height + 10} rx={220} ry={height * 0.36} fill={colors.hill} />
      <Circle cx={40} cy={height * 0.8} r={4} fill="#fff" />
      <Circle cx={48} cy={height * 0.83} r={3} fill={colors.sun} />
      <Circle cx={350} cy={height * 0.86} r={4} fill="#fff" />
      <Circle cx={300} cy={height * 0.92} r={3} fill={colors.blush} />
      <Path d="M330 40l3-7 3 7-7-3h7zM60 30l2-5 2 5-5-2h5z" fill="#fff" />
    </Svg>
  );
}
