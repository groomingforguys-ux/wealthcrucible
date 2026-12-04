import React, { useEffect, useRef, useState } from 'react';
import {
  Animated,
  Easing,
  KeyboardAvoidingView,
  Modal,
  PanResponder,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { TOKENS } from '../../theme/tokens';
import { triggerSelectionHaptic } from '../../utils/haptics';
import { IconClose } from './Icons';

interface NativeSheetProps {
  visible: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  footer?: React.ReactNode;
  maxHeightPct?: `${number}%`;
}

export const NativeSheet: React.FC<NativeSheetProps> = ({
  visible,
  onClose,
  title,
  subtitle,
  children,
  footer,
  maxHeightPct = '90%',
}) => {
  const [modalVisible, setModalVisible] = useState(visible);
  const backdropOpacity = useRef(new Animated.Value(0)).current;
  const translateY = useRef(new Animated.Value(480)).current;
  const dragY = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    if (visible) {
      setModalVisible(true);
      dragY.setValue(0);
      translateY.setValue(480);
      backdropOpacity.setValue(0);

      Animated.parallel([
        Animated.timing(backdropOpacity, {
          toValue: 1,
          duration: 210,
          easing: Easing.out(Easing.cubic),
          useNativeDriver: true,
        }),
        Animated.spring(translateY, {
          toValue: 0,
          stiffness: 320,
          damping: 30,
          mass: 0.85,
          useNativeDriver: true,
        }),
      ]).start();
    } else if (modalVisible) {
      Animated.parallel([
        Animated.timing(backdropOpacity, {
          toValue: 0,
          duration: 180,
          easing: Easing.in(Easing.quad),
          useNativeDriver: true,
        }),
        Animated.timing(translateY, {
          toValue: 520,
          duration: 200,
          easing: Easing.in(Easing.cubic),
          useNativeDriver: true,
        }),
      ]).start(() => {
        setModalVisible(false);
        dragY.setValue(0);
      });
    }
  }, [visible, modalVisible, backdropOpacity, translateY, dragY]);

  const panResponder = useRef(
    PanResponder.create({
      onStartShouldSetPanResponder: () => false,
      onMoveShouldSetPanResponder: (_, gesture) =>
        gesture.dy > 6 && Math.abs(gesture.dy) > Math.abs(gesture.dx),
      onPanResponderMove: (_, gesture) => {
        if (gesture.dy > 0) {
          dragY.setValue(gesture.dy);
        } else {
          // Subtle rubber-band resistance upward
          dragY.setValue(gesture.dy * 0.18);
        }
      },
      onPanResponderRelease: (_, gesture) => {
        if (gesture.dy > 95 || gesture.vy > 0.65) {
          triggerSelectionHaptic();
          onClose();
        } else {
          Animated.spring(dragY, {
            toValue: 0,
            stiffness: 360,
            damping: 28,
            useNativeDriver: true,
          }).start();
        }
      },
    })
  ).current;

  const combinedY = Animated.add(translateY, dragY);

  return (
    <Modal
      visible={modalVisible}
      transparent
      animationType="none"
      presentationStyle="overFullScreen"
      onRequestClose={onClose}
    >
      <View style={styles.backdropRoot} accessibilityViewIsModal>
        <Animated.View style={[styles.backdropScrim, { opacity: backdropOpacity }]}>
          <Pressable style={styles.dismissArea} onPress={onClose} />
        </Animated.View>

        <KeyboardAvoidingView
          behavior={Platform.OS === 'ios' ? 'padding' : undefined}
          style={[styles.sheetWrap, { maxHeight: maxHeightPct }]}
        >
          <Animated.View
            style={[
              styles.sheet,
              {
                transform: [{ translateY: combinedY }],
              },
            ]}
          >
            <View {...panResponder.panHandlers}>
              <View style={styles.handleRow}>
                <View style={styles.handle} />
              </View>

              <View style={styles.header}>
                <View style={styles.headerTextWrap}>
                  <Text style={styles.title} numberOfLines={1}>
                    {title}
                  </Text>
                  {!!subtitle && (
                    <Text style={styles.subtitle} numberOfLines={2}>
                      {subtitle}
                    </Text>
                  )}
                </View>
                <Pressable
                  onPress={onClose}
                  accessibilityRole="button"
                  accessibilityLabel="Close sheet"
                  style={({ pressed }) => [styles.closeBtn, pressed && { opacity: 0.65 }]}
                  hitSlop={6}
                >
                  <IconClose size={16} color={TOKENS.colors.textPrimary} />
                </Pressable>
              </View>
            </View>

            <ScrollView
              style={styles.scroll}
              contentContainerStyle={styles.scrollContent}
              showsVerticalScrollIndicator={false}
            >
              {children}
            </ScrollView>

            {!!footer && <View style={styles.footer}>{footer}</View>}
          </Animated.View>
        </KeyboardAvoidingView>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  backdropRoot: {
    flex: 1,
    justifyContent: 'flex-end',
    alignItems: 'center',
  },
  backdropScrim: {
    ...StyleSheet.absoluteFill,
    backgroundColor: TOKENS.colors.overlay,
  },
  dismissArea: {
    ...StyleSheet.absoluteFill,
  },
  sheetWrap: {
    width: '100%',
    maxWidth: 430,
  },
  sheet: {
    backgroundColor: TOKENS.colors.canvas,
    borderTopLeftRadius: TOKENS.radius.sheet,
    borderTopRightRadius: TOKENS.radius.sheet,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.specularEdge,
    overflow: 'hidden',
    maxHeight: '100%',
    shadowColor: '#192811',
    shadowOffset: { width: 0, height: -8 },
    shadowOpacity: 0.14,
    shadowRadius: 24,
    elevation: 16,
  },
  handleRow: {
    alignItems: 'center',
    paddingTop: 10,
    paddingBottom: 4,
  },
  handle: {
    width: 38,
    height: 4,
    borderRadius: 2,
    backgroundColor: 'rgba(25, 40, 17, 0.18)',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    paddingHorizontal: TOKENS.spacing.screen,
    paddingTop: 8,
    paddingBottom: 14,
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  headerTextWrap: {
    flex: 1,
    paddingRight: 12,
  },
  title: {
    fontSize: 20,
    fontWeight: '700',
    letterSpacing: -0.5,
    color: TOKENS.colors.textPrimary,
  },
  subtitle: {
    marginTop: 3,
    fontSize: 13,
    color: TOKENS.colors.textSecondary,
  },
  closeBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scroll: {
    flexGrow: 0,
  },
  scrollContent: {
    paddingHorizontal: TOKENS.spacing.screen,
    paddingTop: 16,
    paddingBottom: 24,
  },
  footer: {
    paddingHorizontal: TOKENS.spacing.screen,
    paddingTop: 12,
    paddingBottom: Platform.OS === 'ios' ? 28 : 20,
    backgroundColor: TOKENS.colors.card,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
  },
});
