import React from 'react';
import { Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { BlurView } from 'expo-blur';
import { useWealth } from '../context/WealthContext';
import { TOKENS, WEB_GLASS_STYLE } from '../theme/tokens';
import { TabType } from '../types';
import { triggerSelectionHaptic } from '../utils/haptics';
import {
  IconHome,
  IconLayers,
  IconPie,
  IconReceipt,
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
  } = useWealth();

  const renderIcon = (key: TabType, active: boolean) => {
    const color = active ? TOKENS.colors.textPrimary : TOKENS.colors.textTertiary;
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
    <View style={styles.dockedBar}>
      <BlurView intensity={80} tint="light" style={styles.blurWrap}>
        <View style={styles.innerRow}>
          {TABS.map((tab) => {
            const active = activeTab === tab.key;
            const showAlertBadge = tab.key === 'home' && isDriftActionable;
            return (
              <Pressable
                key={tab.key}
                accessibilityRole="tab"
                accessibilityState={{ selected: active }}
                accessibilityLabel={showAlertBadge ? `${tab.label}, action available` : tab.label}
                onPress={() => {
                  if (!active) {
                    triggerSelectionHaptic();
                    setActiveTab(tab.key);
                  }
                }}
                style={({ pressed }) => [
                  styles.tabItem,
                  pressed && { opacity: 0.7 },
                ]}
              >
                <View style={styles.iconWrap}>
                  {renderIcon(tab.key, active)}
                  {showAlertBadge && <View style={styles.badgeDot} />}
                </View>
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
  );
};

const styles = StyleSheet.create({
  dockedBar: {
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.glassBorder,
    backgroundColor: TOKENS.colors.glassBar,
    ...WEB_GLASS_STYLE,
  },
  blurWrap: {
    width: '100%',
  },
  innerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-around',
    paddingTop: 8,
    paddingBottom: Platform.OS === 'ios' ? 22 : 10,
    paddingHorizontal: 8,
    backgroundColor: TOKENS.colors.glassBar,
  },
  tabItem: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 2,
    gap: 4,
  },
  iconWrap: {
    position: 'relative',
  },
  badgeDot: {
    position: 'absolute',
    top: -1,
    right: -4,
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: TOKENS.colors.emerald,
  },
  tabLabel: {
    fontSize: 11.5,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
  },
  tabLabelActive: {
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
});
