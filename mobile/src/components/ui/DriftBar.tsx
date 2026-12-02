import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { TABULAR_NUMS, TOKENS } from '../../theme/tokens';

interface DriftBarProps {
  targetPct: number;
  actualPct: number;
  maxScalePct?: number;
  showLabels?: boolean;
}

export const DriftBar: React.FC<DriftBarProps> = ({
  targetPct,
  actualPct,
  maxScalePct = 16,
  showLabels = true,
}) => {
  const diff = actualPct - targetPct;
  const absDiff = Math.abs(diff);
  const targetRatio = Math.min(100, Math.max(4, (targetPct / maxScalePct) * 100));
  const actualRatio = Math.min(100, Math.max(4, (actualPct / maxScalePct) * 100));

  const barColor =
    absDiff >= 1.4
      ? TOKENS.colors.amber
      : diff < -0.8
        ? TOKENS.colors.emerald
        : TOKENS.colors.darkCard;

  return (
    <View style={styles.wrap}>
      <View style={styles.track}>
        <View style={[styles.fill, { width: `${actualRatio}%`, backgroundColor: barColor }]} />
        <View style={[styles.targetMarker, { left: `${targetRatio}%` }]} />
      </View>
      {showLabels && (
        <Text style={styles.caption}>
          Target {targetPct.toFixed(1)}% · Now {actualPct.toFixed(1)}%
        </Text>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  wrap: {
    marginTop: 8,
  },
  track: {
    height: 5,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
    overflow: 'visible',
    position: 'relative',
    justifyContent: 'center',
  },
  fill: {
    height: 5,
    borderRadius: TOKENS.radius.pill,
  },
  targetMarker: {
    position: 'absolute',
    width: 2,
    height: 9,
    borderRadius: 1,
    backgroundColor: TOKENS.colors.textPrimary,
    marginLeft: -1,
  },
  caption: {
    marginTop: 5,
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
});
