import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS, FONTS, SPACING } from '../theme';
import { TabType } from '../types';
import { IconDiamond, IconPerson, IconTriangle, IconVault } from './Icons';
import { PressScale } from './PressScale';

interface BottomTabBarProps {
  activeTab: TabType;
  onTabChange: (tab: TabType) => void;
  rebalanceCount?: number;
}

const TABS: { key: TabType; label: string; Icon: typeof IconVault }[] = [
  { key: 'home', label: 'Home', Icon: IconVault },
  { key: 'mandate', label: 'Mandate', Icon: IconDiamond },
  { key: 'tax', label: 'Tax', Icon: IconTriangle },
  { key: 'account', label: 'Account', Icon: IconPerson },
];

export const BottomTabBar: React.FC<BottomTabBarProps> = ({
  activeTab,
  onTabChange,
  rebalanceCount = 1,
}) => {
  return (
    <View style={styles.container}>
      <View style={styles.tabRow}>
        {TABS.map((tab) => {
          const isActive = activeTab === tab.key;
          const showBadge = tab.key === 'home' && rebalanceCount > 0;
          const color = isActive ? COLORS.goldLight : COLORS.navInactive;
          const { Icon } = tab;

          return (
            <PressScale key={tab.key} style={styles.tabButton} onPress={() => onTabChange(tab.key)}>
              <View style={styles.iconWrap}>
                <Icon size={20} color={color} strokeWidth={isActive ? 1.7 : 1.45} />
                {showBadge && <View style={styles.badge} />}
              </View>
              <Text style={[styles.tabLabel, isActive && styles.tabLabelActive]}>{tab.label}</Text>
              <View style={[styles.activeDot, isActive && styles.activeDotOn]} />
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
    borderTopWidth: 1,
    borderTopColor: COLORS.navBorder,
    paddingTop: 8,
    paddingBottom: 22,
    paddingHorizontal: SPACING.xs,
  },
  tabRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    alignItems: 'flex-end',
  },
  tabButton: {
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 44,
    minWidth: 72,
    paddingVertical: 4,
    paddingHorizontal: 10,
  },
  iconWrap: {
    position: 'relative',
  },
  badge: {
    position: 'absolute',
    top: -2,
    right: -4,
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: COLORS.emerald,
  },
  tabLabel: {
    fontFamily: FONTS.sansMedium,
    fontSize: 11,
    color: COLORS.navInactive,
    marginTop: 4,
    letterSpacing: 0.3,
  },
  tabLabelActive: {
    fontFamily: FONTS.sansSemibold,
    color: COLORS.navActive,
  },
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
