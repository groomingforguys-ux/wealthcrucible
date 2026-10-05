import React from 'react';
import Svg, { Circle, G, Path } from 'react-native-svg';

const PETAL = 'M50 12 C45.5 23 40.5 32 50 42 C59.5 32 54.5 23 50 12 Z';
const INNER = 'M50 22 C47.5 29 45 35 50 42 C55 35 52.5 29 50 22 Z';
const STAR =
  'M 50.0 25.0 L 74.37 55.56 L 39.15 72.52 L 30.45 34.41 L 69.55 34.41 L 60.85 72.52 L 25.63 55.56 L 50.0 25.0 Z';
const PETAL_ROT = [0, 51.43, 102.86, 154.29, 205.71, 257.14, 308.57];
const INNER_ROT = [25.71, 77.14, 128.57, 180, 231.43, 282.86, 334.29];
const BINDUS: [number, number, number][] = [
  [50.0, 4.5, 1.3],
  [69.74, 9.01, 0.9],
  [85.57, 21.63, 1.3],
  [94.36, 39.88, 0.9],
  [94.36, 60.12, 1.3],
  [85.57, 78.37, 0.9],
  [69.74, 90.99, 1.3],
  [50.0, 95.5, 0.9],
  [30.26, 90.99, 1.3],
  [14.43, 78.37, 0.9],
  [5.64, 60.12, 1.3],
  [5.64, 39.88, 0.9],
  [14.43, 21.63, 1.3],
  [30.26, 9.01, 0.9],
];

interface MandalaMarkProps {
  size?: number;
}

export const MandalaMark: React.FC<MandalaMarkProps> = ({ size = 34 }) => {
  return (
    <Svg width={size} height={size} viewBox="0 0 100 100" fill="none">
      {PETAL_ROT.map((deg) => (
        <G key={`p-${deg}`} transform={`rotate(${deg} 50 50)`}>
          <Path d={PETAL} fill="rgba(184,144,71,0.14)" stroke="#B89047" strokeWidth={1.1} />
          <Path d="M50 18 L50 36" stroke="#DFC894" strokeWidth={0.8} strokeLinecap="round" />
        </G>
      ))}
      {INNER_ROT.map((deg) => (
        <G key={`i-${deg}`} transform={`rotate(${deg} 50 50)`}>
          <Path d={INNER} fill="rgba(223,200,148,0.22)" stroke="#B89047" strokeWidth={0.85} />
        </G>
      ))}
      <Path d={STAR} fill="none" stroke="#DFC894" strokeWidth={0.9} strokeOpacity={0.85} />
      <Circle cx={50} cy={50} r={20} fill="none" stroke="#B89047" strokeWidth={0.9} strokeDasharray="2 2" />
      <Circle cx={50} cy={50} r={12} fill="rgba(184,144,71,0.22)" stroke="#B89047" strokeWidth={1.1} />
      <Circle cx={50} cy={50} r={4.8} fill="#B89047" stroke="#DFC894" strokeWidth={0.8} />
      <Circle cx={50} cy={50} r={1.8} fill="#FAF8F5" />
      <Circle cx={50} cy={50} r={45.5} fill="none" stroke="#B89047" strokeWidth={0.75} strokeOpacity={0.8} />
      <Circle
        cx={50}
        cy={50}
        r={43.5}
        fill="none"
        stroke="#DFC894"
        strokeWidth={0.55}
        strokeDasharray="1.5 2.5"
        strokeOpacity={0.7}
      />
      {BINDUS.map(([cx, cy, r], i) => (
        <Circle key={i} cx={cx} cy={cy} r={r} fill={r > 1 ? '#B89047' : '#DFC894'} />
      ))}
    </Svg>
  );
};
