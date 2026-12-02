import React, { useEffect, useRef, useState } from 'react';
import { Animated, LayoutChangeEvent, Pressable, StyleSheet, Text, View } from 'react-native';
import { TOKENS } from '../../theme/tokens';
import { triggerSelectionHaptic } from '../../utils/haptics';

interface SegmentedOption<T extends string> {
  label: string;
  value: T;
}

interface SegmentedControlProps<T extends string> {
  options: SegmentedOption<T>[];
  value: T;
  onChange: (val: T) => void;
  compact?: boolean;
}

export function SegmentedControl<T extends string>({
  options,
  value,
  onChange,
  compact = false,
}: SegmentedControlProps<T>) {
  const [width, setWidth] = useState(0);
  const activeIndex = Math.max(
    0,
    options.findIndex((o) => o.value === value)
  );
  const translateX = useRef(new Animated.Value(0)).current;
  const padding = 3;
  const segmentWidth = width > 0 ? (width - padding * 2) / options.length : 0;

  useEffect(() => {
    if (segmentWidth <= 0) return;
    Animated.spring(translateX, {
      toValue: activeIndex * segmentWidth,
      useNativeDriver: true,
      stiffness: 280,
      damping: 26,
      mass: 0.8,
    }).start();
  }, [activeIndex, segmentWidth, translateX]);

  const handleLayout = (e: LayoutChangeEvent) => {
    setWidth(e.nativeEvent.layout.width);
  };

  return (
    <View
      onLayout={handleLayout}
      style={[styles.container, compact && styles.containerCompact]}
    >
      {segmentWidth > 0 && (
        <Animated.View
          style={[
            styles.thumb,
            compact && styles.thumbCompact,
            {
              width: segmentWidth,
              transform: [{ translateX }],
            },
          ]}
        />
      )}
      {options.map((opt) => {
        const selected = opt.value === value;
        return (
          <Pressable
            key={opt.value}
            style={[styles.item, compact && styles.itemCompact]}
            onPress={() => {
              if (!selected) {
                triggerSelectionHaptic();
                onChange(opt.value);
              }
            }}
          >
            <Text
              numberOfLines={1}
              style={[
                styles.label,
                compact && styles.labelCompact,
                selected && styles.labelActive,
              ]}
            >
              {opt.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: TOKENS.radius.pill,
    padding: 3,
    position: 'relative',
    alignItems: 'center',
  },
  containerCompact: {
    padding: 2,
  },
  thumb: {
    position: 'absolute',
    left: 3,
    top: 3,
    bottom: 3,
    backgroundColor: TOKENS.colors.card,
    borderRadius: TOKENS.radius.pill,
    shadowColor: '#192811',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.06,
    shadowRadius: 6,
    elevation: 1,
  },
  thumbCompact: {
    left: 2,
    top: 2,
    bottom: 2,
  },
  item: {
    flex: 1,
    paddingVertical: 9,
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1,
  },
  itemCompact: {
    paddingVertical: 7,
  },
  label: {
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  labelCompact: {
    fontSize: 12,
  },
  labelActive: {
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
});
