import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { TYPE } from '../theme';

interface ScreenIntroProps {
  eyebrow: string;
  title: string;
  sub: string;
}

export const ScreenIntro: React.FC<ScreenIntroProps> = ({ eyebrow, title, sub }) => {
  return (
    <View style={styles.wrap}>
      <Text style={TYPE.eyebrow}>{eyebrow}</Text>
      <Text style={[TYPE.display, styles.title]}>{title}</Text>
      <Text style={TYPE.body}>{sub}</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  wrap: {
    marginBottom: 4,
    gap: 6,
  },
  title: {
    marginTop: 2,
  },
});
