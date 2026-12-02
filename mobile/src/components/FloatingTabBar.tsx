import React, { useEffect, useRef } from 'react';
import { Animated, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { BlurView } from 'expo-blur';
import { useWealth } from '../context/WealthContext';
import { concentricRadius, TABULAR_NUMS, TOKENS, WEB_GLASS_STYLE } from '../theme/tokens';
import { TabType } from '../types';
import { triggerSelectionHaptic } from '../utils/haptics';
import {
  IconArrowRight,
  IconHome,
  IconLayers,
  IconPie,
  IconReceipt,
  PressScale,
} from './ui';

const TABS: { key: TabType; label: string }[] = [
  { key: 'home', label: 'Home' },
  { key: 'portfolio', label: 'Portfolio' },
  { key: 'build', label: 'Build' },
  { key: 'tax', label: 'Tax' },
];

export const FloatingTabBar: React.FC = () => {
  const {
    activeTab,
    setActiveTab,
    isDriftActionable,
    driftPct,
    rebalanceSheetOpen,
    openRebalanceSheet,
  } = useWealth();

  const showAccessory = isDriftActionable && !rebalanceSheetOpen;
  const accessoryAnim = useRef(new Animated.Value(showAccessory ? 1 : 0)).current;

  useEffect(() => {
    Animated.spring(accessoryAnim, {
      toValue: showAccessory ? 1 : 0,
      useNativeDriver: true,
      stiffness: 320,
      damping: 26,
      mass: 0.8,
    }).start();
  }, [showAccessory, accessoryAnim]);

  const renderIcon = (key: TabType, active: boolean) => {
    const color = active ? TOKENS.colors.darkCard : '#788574';
    const strokeWidth = active ? 2.1 : 1.75;
    switch (key) {
      case 'home':
        return <IconHome size={20} color={color} strokeWidth={strokeWidth} />;
      case 'portfolio':
        return <IconPie size={20} color={color} strokeWidth={strokeWidth} />;
      case 'build':
        return <IconLayers size={20} color={color} strokeWidth={strokeWidth} />;
      case 'tax':
        return <IconReceipt size={20} color={color} strokeWidth={strokeWidth} />;
    }
  };

  return (
    <View style={styles.overlayWrap} pointerEvents="box-none">
      {showAccessory && (
        <Animated.View
          style={{
            opacity: accessoryAnim,
            transform: [
              {
                translateY: accessoryAnim.interpolate({
                  inputRange: [0, 1],
                  outputRange: [12, 0],
                }),
              },
              {
                scale: accessoryAnim.interpolate({
                  inputRange: [0, 1],
                  outputRange: [0.94, 1],
                }),
              },
            ],
          }}
        >
          <PressScale
            onPress={() => {
              triggerSelectionHaptic();
              openRebalanceSheet();
            }}
            style={styles.accessoryPill}
          >
            <Text style={styles.accessoryText} numberOfLines={1}>
              Drift {driftPct.toFixed(1)}% · Rebalance Ready
            </Text>
            <IconArrowRight size={14} color={TOKENS.colors.chartreuse} strokeWidth={2} />
          </PressScale>
        </Animated.View>
      )}

      <View style={styles.capsuleShadow}>
        <BlurView intensity={70} tint="light" style={styles.capsuleBlur}>
          <View style={styles.capsuleInner}>
            {TABS.map((tab) => {
              const active = activeTab === tab.key;
              return (
                <Pressable
                  key={tab.key}
                  onPress={() => {
                    if (!active) {
                      triggerSelectionHaptic();
                      setActiveTab(tab.key);
                    }
                  }}
                  style={({ pressed }) => [
                    styles.tabItem,
                    active && styles.tabItemActive,
                    pressed && { opacity: 0.75 },
                  ]}
                >
                  {renderIcon(tab.key, active)}
                  <Text
                    numberOfLines={1}
                    style={[styles.tabLabel, active && styles.tabLabelActive]}
                  >
                    {tab.label}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        </BlurView>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  overlayWrap: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: Platform.OS === 'ios' ? 24 : 14,
    alignItems: 'center',
    paddingHorizontal: 20,
    zIndex: 50,
  },
  accessoryPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: TOKENS.colors.darkCard,
    borderRadius: TOKENS.radius.pill,
    paddingHorizontal: 16,
    paddingVertical: 9,
    marginBottom: 10,
    borderWidth: 1,
    borderColor: TOKENS.colors.darkCardBorder,
    shadowColor: '#192811',
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.16,
    shadowRadius: 14,
    elevation: 4,
  },
  accessoryText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.chartreuse,
    ...TABULAR_NUMS,
  },
  capsuleShadow: {
    width: '100%',
    maxWidth: 390,
    borderRadius: 32,
    shadowColor: '#192811',
    shadowOffset: { width: 0, height: 10 },
    shadowOpacity: 0.1,
    shadowRadius: 24,
    elevation: 8,
  },
  capsuleBlur: {
    borderRadius: 32,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: TOKENS.colors.glassBorder,
    borderTopColor: TOKENS.colors.specularEdge,
    ...WEB_GLASS_STYLE,
  },
  capsuleInner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: TOKENS.colors.glassBar,
    paddingHorizontal: 8,
    paddingVertical: 7,
  },
  tabItem: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 6,
    borderRadius: concentricRadius(32, 7),
    gap: 3,
  },
  tabItemActive: {
    backgroundColor: 'rgba(25, 40, 17, 0.06)',
  },
  tabLabel: {
    fontSize: 11,
    fontWeight: '500',
    color: '#788574',
  },
  tabLabelActive: {
    fontWeight: '600',
    color: TOKENS.colors.darkCard,
  },
});
