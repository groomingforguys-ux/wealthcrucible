import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import * as Haptics from 'expo-haptics';
import { useMfd, type TabKey } from '../context/MfdContext';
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

export const BottomTabBar: React.FC = () => {
  const { activeTab, setActiveTab } = useMfd();
  const insets = useSafeAreaInsets();

  return (
    <View
      style={[
        styles.container,
        { paddingBottom: Math.max(insets.bottom, 10) },
      ]}
    >
      <View style={styles.bar}>
        {TABS.map((tab) => {
          const active = activeTab === tab.key;
          const color = active ? palette.ink : palette.inkMuted;
          return (
            <Pressable
              key={tab.key}
              accessibilityRole="tab"
              accessibilityState={{ selected: active }}
              onPress={() => {
                Haptics.selectionAsync().catch(() => {});
                setActiveTab(tab.key);
              }}
              style={({ pressed }) => [
                styles.item,
                active && styles.itemActive,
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
    gap: 6,
  },
  item: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 8,
    borderRadius: 12,
    gap: 3,
  },
  itemActive: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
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
