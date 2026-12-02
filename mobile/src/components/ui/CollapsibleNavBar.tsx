import React from 'react';
import { Animated, StyleSheet, Text, View } from 'react-native';
import { BlurView } from 'expo-blur';
import { TOKENS, WEB_GLASS_STYLE } from '../../theme/tokens';

interface CollapsibleNavBarProps {
  scrollY: Animated.Value;
  title: string;
  rightAccessory?: React.ReactNode;
}

export const CollapsibleNavBar: React.FC<CollapsibleNavBarProps> = ({
  scrollY,
  title,
  rightAccessory,
}) => {
  const barOpacity = scrollY.interpolate({
    inputRange: [18, 42],
    outputRange: [0, 1],
    extrapolate: 'clamp',
  });

  const titleTranslateY = scrollY.interpolate({
    inputRange: [18, 42],
    outputRange: [6, 0],
    extrapolate: 'clamp',
  });

  return (
    <Animated.View
      pointerEvents="box-none"
      style={[styles.wrap, { opacity: barOpacity }]}
    >
      <BlurView intensity={75} tint="light" style={styles.blur}>
        <View style={styles.inner}>
          <View style={styles.sideSlot} />
          <Animated.Text
            numberOfLines={1}
            style={[
              styles.inlineTitle,
              { transform: [{ translateY: titleTranslateY }] },
            ]}
          >
            {title}
          </Animated.Text>
          <View style={styles.sideSlot}>{rightAccessory}</View>
        </View>
      </BlurView>
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  wrap: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    zIndex: 30,
  },
  blur: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.glassBorder,
    ...WEB_GLASS_STYLE,
  },
  inner: {
    height: 46,
    paddingHorizontal: TOKENS.spacing.screen,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: TOKENS.colors.glassBar,
  },
  sideSlot: {
    width: 60,
    alignItems: 'flex-end',
    justifyContent: 'center',
  },
  inlineTitle: {
    fontSize: 16,
    fontWeight: '600',
    letterSpacing: -0.3,
    color: TOKENS.colors.textPrimary,
  },
});
