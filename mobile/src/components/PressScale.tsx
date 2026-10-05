import React from 'react';
import { Pressable, StyleProp, ViewStyle } from 'react-native';

interface PressScaleProps {
  onPress?: () => void;
  disabled?: boolean;
  style?: StyleProp<ViewStyle>;
  children: React.ReactNode;
}

export const PressScale: React.FC<PressScaleProps> = ({ onPress, disabled, style, children }) => {
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      style={({ pressed }) => [style, pressed && { transform: [{ scale: 0.98 }] }]}
    >
      {children}
    </Pressable>
  );
};
