import React, { useEffect, useRef, useState } from 'react';
import {
  Animated,
  Pressable,
  StyleSheet,
  Text,
  View,
  type LayoutChangeEvent,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import * as Haptics from 'expo-haptics';
import { useMfd, type TabKey } from '../context/MfdContext';
import { useReduceMotion } from '../lib/motion';
import { fonts, palette } from '../theme/tokens';
import { AccountIcon, BasketsIcon, HomeIcon, PortfolioIcon } from './Icons';

const TABS: Array<{
  key: TabKey;
  label: string;
  renderIcon: (color: string) => React.ReactNode;
}> = [
  { key: 'home', label: 'Home', renderIcon: (c) => <HomeIcon color={c} /> },
  { key: 'baskets', label: 'Baskets', renderIcon: (c) => <BasketsIcon color={c} /> },
  { key: 'portfolio', label: 'Portfolio', renderIcon: (c) => <PortfolioIcon color={c} /> },
  { key: 'account', label: 'Account', renderIcon: (c) => <AccountIcon color={c} /> },
];

const TAB_GAP = 6;

export const BottomTabBar: React.FC = () => {
  const { activeTab, setActiveTab } = useMfd();
  const insets = useSafeAreaInsets();
  const reduceMotion = useReduceMotion();
  const [barWidth, setBarWidth] = useState(0);

  const activeIndex = Math.max(
    0,
    TABS.findIndex((t) => t.key === activeTab)
  );
  const translateX = useRef(new Animated.Value(0)).current;
  const itemWidth =
    barWidth > 0
      ? (barWidth - TAB_GAP * (TABS.length - 1)) / TABS.length
      : 0;

  useEffect(() => {
    if (itemWidth <= 0) return;
    const targetX = activeIndex * (itemWidth + TAB_GAP);
    if (reduceMotion) {
      translateX.setValue(targetX);
      return;
    }
    Animated.spring(translateX, {
      toValue: targetX,
      stiffness: 340,
      damping: 30,
      mass: 0.9,
      useNativeDriver: true,
    }).start();
  }, [activeIndex, itemWidth, reduceMotion, translateX]);

  const onBarLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0 && w !== barWidth) {
      setBarWidth(w);
    }
  };

  return (
    <View
      style={[
        styles.container,
        { paddingBottom: Math.max(insets.bottom, 10) },
      ]}
    >
      <View style={styles.bar} onLayout={onBarLayout}>
        {itemWidth > 0 ? (
          <Animated.View
            pointerEvents="none"
            style={[
              styles.activeIndicator,
              {
                width: itemWidth,
                transform: [{ translateX }],
              },
            ]}
          />
        ) : null}

        {TABS.map((tab) => {
          const active = activeTab === tab.key;
          const color = active ? palette.ink : palette.inkMuted;
          return (
            <Pressable
              key={tab.key}
              accessibilityRole="tab"
              accessibilityState={{ selected: active }}
              onPress={() => {
                if (activeTab === tab.key) return;
                Haptics.selectionAsync().catch(() => {});
                setActiveTab(tab.key);
              }}
              style={({ pressed }) => [
                styles.item,
                pressed && { transform: [{ scale: 0.96 }] },
              ]}
            >
              {tab.renderIcon(color)}
              <Text style={[styles.label, active && styles.labelActive]}>
                {tab.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    paddingHorizontal: 14,
    paddingTop: 6,
    backgroundColor: palette.bg,
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  bar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: TAB_GAP,
    position: 'relative',
  },
  activeIndicator: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    left: 0,
    backgroundColor: palette.surface,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: palette.border,
  },
  item: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 8,
    borderRadius: 12,
    gap: 3,
    zIndex: 1,
  },
  label: {
    fontFamily: fonts.sansMedium,
    fontSize: 10.5,
    color: palette.inkMuted,
  },
  labelActive: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
  },
});
