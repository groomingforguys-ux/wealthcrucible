import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS, FONTS, SPACING } from '../theme';
import { TabType } from '../types';
import { IconDiamond, IconLock, IconPerson, IconTriangle, IconVault } from './Icons';
import { PressScale } from './PressScale';

// ============================================================================
// Bottom Tab Dock — Midnight Forest with gold glow,
// active dot indicator, and unread rebalance notification badge.
// ============================================================================

interface BottomTabBarProps {
  activeTab: TabType;
  onTabChange: (tab: TabType) => void;
  rebalanceCount?: number;
}

const TABS: { key: TabType; label: string; Icon: React.FC<{ size?: number; color?: string; strokeWidth?: number }> }[] = [
  { key: 'home', label: 'Home', Icon: IconVault },
  { key: 'portfolio', label: 'Portfolio', Icon: IconDiamond },
  { key: 'personalise', label: 'Personalise', Icon: IconTriangle },
  { key: 'custody', label: 'Tax & Custody', Icon: IconPerson },
];

export const BottomTabBar: React.FC<BottomTabBarProps> = ({
  activeTab,
  onTabChange,
  rebalanceCount = 0,
}) => {
  return (
    <View style={styles.container}>
      {/* Gold top glow */}
      <View style={styles.goldGlow} />
      <View style={styles.topBorder} />

      <View style={styles.tabRow}>
        {TABS.map((tab) => {
          const isActive = activeTab === tab.key;
          const hasRebalance = tab.key === 'home' && rebalanceCount > 0;
          const color = isActive ? COLORS.goldLight : COLORS.navInactive;
          const { Icon } = tab;

          return (
            <PressScale
              key={tab.key}
              style={styles.tabButton}
              onPress={() => onTabChange(tab.key)}
            >
              <View style={styles.iconWrap}>
                <Icon size={22} color={color} strokeWidth={isActive ? 1.8 : 1.5} />
                {hasRebalance && <View style={styles.badge} />}
              </View>
              <Text
                style={[
                  styles.tabLabel,
                  isActive && styles.tabLabelActive,
                ]}
              >
                {tab.label}
              </Text>
              <View
                style={[
                  styles.activeDot,
                  isActive && styles.activeDotOn,
                ]}
              />
            </PressScale>
          );
        })}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    backgroundColor: COLORS.deep,
    paddingTop: 4,
    paddingBottom: 24,
    paddingHorizontal: SPACING.xs,
  },
  /* Subtle gold top glow */
  goldGlow: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    height: 1,
    backgroundColor: COLORS.gold,
    opacity: 0.25,
  },
  /* Hairline border below glow */
  topBorder: {
    position: 'absolute',
    top: 1,
    left: 0,
    right: 0,
    height: 1,
    backgroundColor: COLORS.navBorder,
  },
  tabRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    alignItems: 'flex-end',
  },
  tabButton: {
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 48,
    minWidth: 76,
    paddingVertical: 4,
    paddingHorizontal: 10,
  },
  iconWrap: {
    position: 'relative',
  },
  /* Notification badge — emerald dot for rebalance */
  badge: {
    position: 'absolute',
    top: -3,
    right: -8,
    width: 7,
    height: 7,
    borderRadius: 3.5,
    backgroundColor: COLORS.emerald,
    borderWidth: 1.5,
    borderColor: COLORS.deep,
  },
  tabLabel: {
    fontFamily: FONTS.sansMedium,
    fontSize: 10.5,
    color: COLORS.navInactive,
    marginTop: 4,
    letterSpacing: 0.3,
  },
  tabLabelActive: {
    fontFamily: FONTS.sansSemibold,
    color: COLORS.navActive,
  },
  /* Active state dot */
  activeDot: {
    width: 4,
    height: 4,
    borderRadius: 2,
    marginTop: 4,
    backgroundColor: 'transparent',
  },
  activeDotOn: {
    backgroundColor: COLORS.gold,
  },
});
