import React, { useState } from 'react';
import { LayoutChangeEvent, StyleSheet, Text, View } from 'react-native';
import Svg, { Polyline } from 'react-native-svg';
import { ChartPoint } from '../types';
import { COLORS, FONTS } from '../theme';

interface CompareChartProps {
  series: ChartPoint[];
  hidden?: boolean;
}

export const CompareChart: React.FC<CompareChartProps> = ({ series, hidden }) => {
  const [width, setWidth] = useState(0);
  const height = 128;
  const pad = 6;

  const onLayout = (e: LayoutChangeEvent) => {
    setWidth(e.nativeEvent.layout.width);
  };

  const a = series.map((p) => p.portfolio);
  const b = series.map((p) => p.nifty);
  const min = Math.min(...a, ...b);
  const max = Math.max(...a, ...b);
  const span = max - min || 1;

  const toPoints = (arr: number[]) =>
    arr
      .map((v, i) => {
        const x = pad + (i / Math.max(arr.length - 1, 1)) * (width - pad * 2);
        const y = height - pad - ((v - min) / span) * (height - pad * 2);
        return `${x},${y}`;
      })
      .join(' ');

  const portReturn = (((a[a.length - 1] ?? 100) / (a[0] ?? 100)) - 1) * 100;
  const niftyReturn = (((b[b.length - 1] ?? 100) / (b[0] ?? 100)) - 1) * 100;

  return (
    <View onLayout={onLayout}>
      <View style={styles.legend}>
        <View style={styles.legendItem}>
          <View style={[styles.swatch, { backgroundColor: COLORS.emerald }]} />
          <Text style={styles.legendText}>
            Your book {hidden ? '••••' : `+${portReturn.toFixed(1)}%`}
          </Text>
        </View>
        <View style={styles.legendItem}>
          <View style={[styles.swatch, { backgroundColor: COLORS.sage }]} />
          <Text style={styles.legendText}>
            Nifty 50 TRI {hidden ? '••••' : `+${niftyReturn.toFixed(1)}%`}
          </Text>
        </View>
      </View>
      {width > 0 && (
        <Svg width={width} height={height}>
          <Polyline points={toPoints(b)} fill="none" stroke={COLORS.sage} strokeWidth={1.6} />
          <Polyline points={toPoints(a)} fill="none" stroke={COLORS.emerald} strokeWidth={2.2} />
        </Svg>
      )}
      <View style={styles.axis}>
        <Text style={styles.axisLabel}>{series[0]?.month}</Text>
        <Text style={styles.axisLabel}>12 months</Text>
        <Text style={styles.axisLabel}>{series[series.length - 1]?.month}</Text>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  legend: {
    flexDirection: 'row',
    gap: 14,
    marginBottom: 8,
  },
  legendItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  swatch: {
    width: 10,
    height: 2,
    borderRadius: 1,
  },
  legendText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 11,
    color: COLORS.body,
    fontVariant: ['tabular-nums'],
  },
  axis: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: 4,
  },
  axisLabel: {
    fontFamily: FONTS.sans,
    fontSize: 10,
    color: COLORS.dim,
  },
});
