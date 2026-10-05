import React from 'react';
import { Platform, StatusBar, StyleSheet, Text, View } from 'react-native';
import { COLORS, FONTS, RADIUS, SPACING } from '../theme';
import { IconBell } from './Icons';
import { MandalaMark } from './MandalaMark';
import { PressScale } from './PressScale';
import { Wordmark } from './Wordmark';

interface HeaderProps {
  onOpenNotifications?: () => void;
  hasAlert?: boolean;
}

export const Header: React.FC<HeaderProps> = ({ onOpenNotifications, hasAlert }) => {
  return (
    <View style={styles.container}>
      <View style={styles.brandRow}>
        <View style={styles.brand}>
          <MandalaMark size={32} />
          <View>
            <Wordmark />
            <View style={styles.subRow}>
              <Text style={styles.byCrucible}>by Crucible</Text>
              <Text style={styles.subDot}> · Process · Custody</Text>
            </View>
          </View>
        </View>

        <PressScale style={styles.iconButton} onPress={onOpenNotifications}>
          <IconBell size={15} color={COLORS.green} />
          {hasAlert && <View style={styles.notifBadge} />}
        </PressScale>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    backgroundColor: 'rgba(251,249,245,0.92)',
    paddingTop: Platform.OS === 'android' ? (StatusBar.currentHeight ?? 24) + 10 : 54,
    paddingHorizontal: SPACING.md,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.line,
  },
  brandRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  brand: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  subRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 1,
  },
  byCrucible: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 7.5,
    letterSpacing: 1.4,
    textTransform: 'uppercase',
    color: COLORS.gold,
  },
  subDot: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 7.5,
    letterSpacing: 1.4,
    textTransform: 'uppercase',
    color: COLORS.dim,
  },
  iconButton: {
    position: 'relative',
    width: 44,
    height: 44,
    borderRadius: RADIUS.pill,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    justifyContent: 'center',
    alignItems: 'center',
  },
  notifBadge: {
    position: 'absolute',
    top: 10,
    right: 12,
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: COLORS.emerald,
    borderWidth: 1.5,
    borderColor: COLORS.surface,
  },
});
