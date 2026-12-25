import React, { useMemo, useRef, useState } from 'react';
import {
  PanResponder,
  StyleSheet,
  Text,
  View,
  type LayoutChangeEvent,
} from 'react-native';
import Svg, {
  Circle,
  Defs,
  Line,
  LinearGradient,
  Path,
  Stop,
} from 'react-native-svg';
import * as Haptics from 'expo-haptics';
import { formatInr } from '../lib/format';
import { fonts, palette, radius } from '../theme/tokens';

export interface WealthCurveChartProps {
  monthlySipInr: number;
  lumpsumInr: number;
  annualRatePct: number;
  years?: number;
  /** Compact mode trims outer dark card chrome when already embedded inside a dark card. */
  embedded?: boolean;
}

interface DataPoint {
  year: number;
  invested: number;
  value: number;
}

const CHART_HEIGHT = 152;
const PAD_LEFT = 8;
const PAD_RIGHT = 8;
const PAD_TOP = 16;
const PAD_BOTTOM = 16;

function buildSeries(
  sip: number,
  lump: number,
  ratePct: number,
  years: number
): DataPoint[] {
  const safeSip = Math.max(0, Number.isFinite(sip) ? sip : 0);
  const safeLump = Math.max(0, Number.isFinite(lump) ? lump : 0);
  const rMonth = Math.max(0, ratePct) / 100 / 12;

  const pts: DataPoint[] = [];
  for (let y = 1; y <= years; y++) {
    const n = y * 12;
    const invested = Math.round(safeLump + safeSip * n);
    const lumpFv = safeLump * Math.pow(1 + rMonth, n);
    const sipFv =
      safeSip > 0
        ? rMonth > 0
          ? safeSip * ((Math.pow(1 + rMonth, n) - 1) / rMonth) * (1 + rMonth)
          : safeSip * n
        : 0;
    pts.push({
      year: y,
      invested,
      value: Math.round(lumpFv + sipFv),
    });
  }
  return pts;
}

function buildLinePath(
  pts: DataPoint[],
  key: 'invested' | 'value',
  xForIndex: (i: number) => number,
  yForVal: (v: number) => number
): string {
  if (pts.length === 0) return '';
  return pts
    .map((p, i) => {
      const cmd = i === 0 ? 'M' : 'L';
      return `${cmd} ${xForIndex(i).toFixed(1)} ${yForVal(p[key]).toFixed(1)}`;
    })
    .join(' ');
}

export const WealthCurveChart: React.FC<WealthCurveChartProps> = ({
  monthlySipInr,
  lumpsumInr,
  annualRatePct,
  years = 10,
  embedded = false,
}) => {
  const [width, setWidth] = useState(0);
  const [scrubIndex, setScrubIndex] = useState<number | null>(null);
  const lastYearRef = useRef<number | null>(null);
  const widthRef = useRef(0);

  const series = useMemo(
    () => buildSeries(monthlySipInr, lumpsumInr, annualRatePct, years),
    [monthlySipInr, lumpsumInr, annualRatePct, years]
  );

  const activeIdx = scrubIndex !== null ? scrubIndex : series.length - 1;
  const activePoint = series[activeIdx] || { year: years, invested: 0, value: 0 };
  const gain = Math.max(0, activePoint.value - activePoint.invested);

  const maxVal = useMemo(() => {
    const peak = Math.max(...series.map((p) => p.value), 1);
    return peak * 1.08;
  }, [series]);

  const usableW = Math.max(1, width - PAD_LEFT - PAD_RIGHT);
  const usableH = CHART_HEIGHT - PAD_TOP - PAD_BOTTOM;

  const xForIndex = (i: number) =>
    series.length > 1
      ? PAD_LEFT + (i / (series.length - 1)) * usableW
      : PAD_LEFT + usableW / 2;

  const yForVal = (v: number) =>
    PAD_TOP + usableH - (Math.max(0, v) / maxVal) * usableH;

  const updateScrubFromX = (locX: number) => {
    const w = widthRef.current;
    if (w <= PAD_LEFT + PAD_RIGHT) return;
    const ratio = (locX - PAD_LEFT) / (w - PAD_LEFT - PAD_RIGHT);
    const clamped = Math.max(0, Math.min(1, ratio));
    const idx = Math.round(clamped * (series.length - 1));
    if (lastYearRef.current !== idx) {
      lastYearRef.current = idx;
      setScrubIndex(idx);
      Haptics.selectionAsync().catch(() => {});
    }
  };

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onStartShouldSetPanResponder: () => true,
        onMoveShouldSetPanResponder: () => true,
        onPanResponderGrant: (evt) => {
          updateScrubFromX(evt.nativeEvent.locationX);
        },
        onPanResponderMove: (evt) => {
          updateScrubFromX(evt.nativeEvent.locationX);
        },
        onPanResponderRelease: () => {
          // Keep the last scrubbed year visible so user can read the numbers comfortably
        },
      }),
    [series.length]
  );

  const onLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0 && w !== width) {
      widthRef.current = w;
      setWidth(w);
    }
  };

  const valuePath = buildLinePath(series, 'value', xForIndex, yForVal);
  const investedPath = buildLinePath(series, 'invested', xForIndex, yForVal);
  const areaPath =
    series.length > 0
      ? `${valuePath} L ${xForIndex(series.length - 1).toFixed(1)} ${(
          PAD_TOP + usableH
        ).toFixed(1)} L ${xForIndex(0).toFixed(1)} ${(PAD_TOP + usableH).toFixed(1)} Z`
      : '';

  const activeX = xForIndex(activeIdx);
  const activeY = yForVal(activePoint.value);
  const investedY = yForVal(activePoint.invested);

  return (
    <View style={embedded ? styles.embeddedWrap : styles.card}>
      {/* Floating readout / tooltip header */}
      <View style={styles.headerRow}>
        <View style={{ flex: 1 }}>
          <Text style={styles.eyebrow}>
            Year {activePoint.year} illustrative value · {annualRatePct}% p.a.
          </Text>
          <Text style={styles.heroVal}>{formatInr(activePoint.value, true)}</Text>
        </View>
        <View style={styles.statCol}>
          <Text style={styles.statLabel}>Invested</Text>
          <Text style={styles.statVal}>{formatInr(activePoint.invested, true)}</Text>
          <Text style={styles.gainText}>+{formatInr(gain, true)} est.</Text>
        </View>
      </View>

      {/* Touch-scrubbable SVG curve */}
      <View
        onLayout={onLayout}
        style={styles.chartWrap}
        {...panResponder.panHandlers}
      >
        {width > 0 ? (
          <Svg width={width} height={CHART_HEIGHT}>
            <Defs>
              <LinearGradient id="sikkaGrowthFill" x1="0" y1="0" x2="0" y2="1">
                <Stop offset="0%" stopColor={palette.acid} stopOpacity={0.28} />
                <Stop offset="100%" stopColor={palette.acid} stopOpacity={0.01} />
              </LinearGradient>
            </Defs>

            {/* Subtle bottom baseline */}
            <Line
              x1={PAD_LEFT}
              y1={PAD_TOP + usableH}
              x2={width - PAD_RIGHT}
              y2={PAD_TOP + usableH}
              stroke="rgba(255,255,255,0.1)"
              strokeWidth={1}
            />

            {/* Soft gradient fill under Electric Lime growth curve */}
            {areaPath ? <Path d={areaPath} fill="url(#sikkaGrowthFill)" /> : null}

            {/* Dashed total-invested baseline */}
            {investedPath ? (
              <Path
                d={investedPath}
                stroke="#9BA69A"
                strokeWidth={1.6}
                strokeDasharray="4 4"
                fill="none"
              />
            ) : null}

            {/* Electric Lime compounding curve */}
            {valuePath ? (
              <Path
                d={valuePath}
                stroke={palette.acid}
                strokeWidth={2.6}
                strokeLinecap="round"
                strokeLinejoin="round"
                fill="none"
              />
            ) : null}

            {/* Active scrubber vertical guide */}
            <Line
              x1={activeX}
              y1={PAD_TOP}
              x2={activeX}
              y2={PAD_TOP + usableH}
              stroke="rgba(223,242,100,0.4)"
              strokeWidth={1}
              strokeDasharray="3 3"
            />

            {/* Active invested dot */}
            <Circle
              cx={activeX}
              cy={investedY}
              r={3.5}
              fill={palette.ink}
              stroke="#9BA69A"
              strokeWidth={1.5}
            />

            {/* Active value dot */}
            <Circle
              cx={activeX}
              cy={activeY}
              r={6}
              fill="rgba(223,242,100,0.25)"
            />
            <Circle
              cx={activeX}
              cy={activeY}
              r={3.8}
              fill={palette.acid}
              stroke={palette.ink}
              strokeWidth={1.5}
            />
          </Svg>
        ) : null}
      </View>

      {/* Axis labels + legend */}
      <View style={styles.axisRow}>
        <Text style={styles.axisText}>Yr 1</Text>
        <Text style={styles.scrubHint}>Drag curve to explore Years 1–{years}</Text>
        <Text style={styles.axisText}>Yr {years}</Text>
      </View>

      <View style={styles.legendRow}>
        <View style={styles.legendItem}>
          <View style={[styles.legendSwatch, { backgroundColor: palette.acid }]} />
          <Text style={styles.legendText}>Illustrative Value</Text>
        </View>
        <View style={styles.legendItem}>
          <View style={[styles.legendDash]} />
          <Text style={styles.legendText}>Total Invested</Text>
        </View>
      </View>

      <Text style={styles.footnote}>
        Illustrative compounding only. Mutual fund returns are not guaranteed.
      </Text>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: palette.ink,
    borderRadius: radius.lg,
    padding: 16,
    gap: 8,
  },
  embeddedWrap: {
    backgroundColor: 'rgba(255,255,255,0.04)',
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.08)',
    padding: 12,
    gap: 6,
  },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: 10,
  },
  eyebrow: {
    fontFamily: fonts.sansMedium,
    fontSize: 11,
    color: '#9BA69A',
  },
  heroVal: {
    fontFamily: fonts.displayBold,
    fontSize: 23,
    letterSpacing: -0.6,
    color: palette.acid,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  statCol: {
    alignItems: 'flex-end',
  },
  statLabel: {
    fontFamily: fonts.sans,
    fontSize: 10.5,
    color: '#9BA69A',
  },
  statVal: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12.5,
    color: palette.surface,
    fontVariant: ['tabular-nums'],
  },
  gainText: {
    fontFamily: fonts.sansMedium,
    fontSize: 10.5,
    color: palette.acid,
    fontVariant: ['tabular-nums'],
  },
  chartWrap: {
    height: CHART_HEIGHT,
    width: '100%',
  },
  axisRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  axisText: {
    fontFamily: fonts.sansMedium,
    fontSize: 10.5,
    color: '#9BA69A',
    fontVariant: ['tabular-nums'],
  },
  scrubHint: {
    fontFamily: fonts.sans,
    fontSize: 10,
    color: '#7E8A7D',
  },
  legendRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
    marginTop: 2,
  },
  legendItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  legendSwatch: {
    width: 12,
    height: 3,
    borderRadius: 2,
  },
  legendDash: {
    width: 12,
    height: 0,
    borderTopWidth: 1.5,
    borderStyle: 'dashed',
    borderColor: '#9BA69A',
  },
  legendText: {
    fontFamily: fonts.sans,
    fontSize: 10.5,
    color: '#C7CFC6',
  },
  footnote: {
    fontFamily: fonts.sans,
    fontSize: 10,
    lineHeight: 14,
    color: '#889487',
    marginTop: 2,
  },
});
