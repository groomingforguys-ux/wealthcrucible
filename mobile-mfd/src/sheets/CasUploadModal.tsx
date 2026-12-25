import React, { useState } from 'react';
import {
  KeyboardAvoidingView,
  Linking,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import { useMfd } from '../context/MfdContext';
import { DPDP_POLICY_VERSION, PRIVACY_URL } from '../lib/mfdConfig';
import { postConsentAudit, uploadCasPdf } from '../services/mfdApi';
import { fonts, palette, radius } from '../theme/tokens';
import { CloseIcon, DocIcon, UploadIcon } from '../components/Icons';
import { AppButton, ConsentCheckbox } from '../components/Primitives';
import { ShimmerBox } from '../components/Motion';

export const CasUploadModal: React.FC = () => {
  const {
    casModalOpen,
    setCasModalOpen,
    assignedBasket,
    setPortfolio,
    setActiveTab,
    session,
    recordConsent,
  } = useMfd();

  const [file, setFile] = useState<{
    uri: string;
    name: string;
    mimeType?: string;
    size?: number;
  } | null>(null);
  const [password, setPassword] = useState('');
  const [consentChecked, setConsentChecked] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const pickPdf = async () => {
    setError(null);
    const res = await DocumentPicker.getDocumentAsync({
      type: 'application/pdf',
      copyToCacheDirectory: true,
    });
    if (res.canceled || !res.assets?.length) return;
    const asset = res.assets[0];
    setFile({
      uri: asset.uri,
      name: asset.name || 'cas.pdf',
      mimeType: asset.mimeType || 'application/pdf',
      size: asset.size,
    });
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Select a CAMS, KFintech, or MFCentral CAS PDF first.');
      return;
    }
    if (!consentChecked) {
      setError('Please confirm ownership and consent to parse this CAS PDF.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      recordConsent('cas_parse', true);
      if (session?.email) {
        void postConsentAudit({
          email: session.email,
          name: session.name,
          consent_type: 'cas_parse',
          policy_version: DPDP_POLICY_VERSION,
          granted: true,
          basket_id: assignedBasket.id,
        });
      }
      const snap = await uploadCasPdf({
        uri: file.uri,
        name: file.name,
        mimeType: file.mimeType,
        password: password.trim(),
        targetBasketId: assignedBasket.id,
      });
      setPortfolio(snap);
      setFile(null);
      setPassword('');
      setConsentChecked(false);
      setCasModalOpen(false);
      setActiveTab('portfolio');
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to parse CAS PDF right now.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      visible={casModalOpen}
      animationType="slide"
      transparent
      onRequestClose={() => setCasModalOpen(false)}
    >
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        style={styles.backdrop}
      >
        <View style={styles.sheet}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <View style={{ flex: 1 }}>
              <Text style={styles.title}>Upload CAS PDF</Text>
            </View>
            <Pressable
              onPress={() => setCasModalOpen(false)}
              hitSlop={10}
              style={styles.closeBtn}
            >
              <CloseIcon />
            </Pressable>
          </View>

          <ScrollView showsVerticalScrollIndicator={false}>
            <Text style={styles.copy}>
              Upload your Consolidated Account Statement (CAMS, KFintech, or
              MFCentral) to view mutual fund holdings, asset-class allocation,
              duplicate-folio checks, and drift versus your {assignedBasket.name}{' '}
              basket.
            </Text>

            <Pressable
              onPress={pickPdf}
              style={({ pressed }) => [
                styles.dropZone,
                pressed && { opacity: 0.85 },
              ]}
            >
              <View style={styles.dropIconWrap}>
                {file ? <DocIcon color={palette.ink} /> : <UploadIcon color={palette.ink} />}
              </View>
              <Text style={styles.dropTitle}>
                {file ? file.name : 'Choose PDF statement'}
              </Text>
              <Text style={styles.dropSub}>
                {file
                  ? `${file.size ? `${Math.round(file.size / 1024)} KB · ` : ''}Tap to replace file`
                  : 'PDF only · Processed in memory, never stored permanently'}
              </Text>
            </Pressable>

            <Text style={styles.label}>PDF Password (if protected)</Text>
            <TextInput
              value={password}
              onChangeText={setPassword}
              placeholder="Usually your PAN in uppercase"
              placeholderTextColor={palette.inkMuted}
              autoCapitalize="characters"
              secureTextEntry
              style={styles.input}
            />

            <ConsentCheckbox
              checked={consentChecked}
              onToggle={() => {
                setConsentChecked((prev) => !prev);
                setError(null);
              }}
              style={{ marginTop: 12 }}
            >
              I confirm this CAS PDF belongs to me and consent to Sikka parsing
              it to show my mutual fund holdings and drift.{' '}
              <Text
                style={styles.inlineLink}
                onPress={() => void Linking.openURL(PRIVACY_URL)}
              >
                Privacy Policy
              </Text>
            </ConsentCheckbox>

            {loading ? (
              <View style={styles.shimmerWrap}>
                <Text style={styles.shimmerLabel}>
                  Parsing holdings &amp; checking drift...
                </Text>
                <ShimmerBox height={16} width="72%" borderRadius={8} />
                <ShimmerBox height={44} borderRadius={12} />
                <ShimmerBox height={14} width="54%" borderRadius={7} />
              </View>
            ) : null}

            {error ? <Text style={styles.errorText}>{error}</Text> : null}

            <View style={{ gap: 10, marginTop: 14 }}>
              <AppButton
                label="Analyze Mutual Fund Portfolio"
                variant="primary"
                loading={loading}
                disabled={!consentChecked}
                onPress={handleUpload}
                icon={<UploadIcon color={palette.surface} size={16} />}
              />
              <AppButton
                label="Cancel"
                variant="outline"
                onPress={() => setCasModalOpen(false)}
                disabled={loading}
              />
            </View>
          </ScrollView>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
};

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(24, 36, 24, 0.45)',
    justifyContent: 'flex-end',
  },
  sheet: {
    backgroundColor: palette.bg,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    paddingHorizontal: 20,
    paddingTop: 10,
    paddingBottom: Platform.OS === 'ios' ? 34 : 24,
    maxHeight: '86%',
  },
  handle: {
    alignSelf: 'center',
    width: 40,
    height: 4,
    borderRadius: 99,
    backgroundColor: palette.borderStrong,
    marginBottom: 14,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: 12,
    marginBottom: 10,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 22,
    letterSpacing: -0.6,
    color: palette.ink,
  },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  copy: {
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 20,
    color: palette.inkSecondary,
    marginBottom: 16,
  },
  dropZone: {
    borderWidth: 1.5,
    borderStyle: 'dashed',
    borderColor: palette.borderStrong,
    backgroundColor: palette.surface,
    borderRadius: radius.md,
    paddingVertical: 22,
    paddingHorizontal: 16,
    alignItems: 'center',
    marginBottom: 16,
  },
  dropIconWrap: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: palette.acid,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 10,
  },
  dropTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 14,
    color: palette.ink,
    textAlign: 'center',
  },
  dropSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
    marginTop: 4,
    textAlign: 'center',
  },
  label: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
    marginBottom: 6,
  },
  input: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.sm,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontFamily: fonts.sans,
    fontSize: 14,
    color: palette.ink,
  },
  errorText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.danger,
    marginTop: 10,
    lineHeight: 18,
  },
  inlineLink: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
    textDecorationLine: 'underline',
  },
  shimmerWrap: {
    marginTop: 14,
    padding: 14,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: palette.border,
    backgroundColor: palette.surface,
    gap: 10,
  },
  shimmerLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
  },
});
