import React, { useState } from 'react';
import {
  Modal,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { IconClose, StatusPill, SurfaceCard } from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TOKENS } from '../theme/tokens';
import { triggerSelectionHaptic } from '../utils/haptics';

const JARGON_ITEMS = [
  {
    term: 'XIRR',
    en: 'Your true annualized return accounting for every SIP and withdrawal date.',
    hi: 'हर SIP और निकासी की तारीख को गिनकर आपका वास्तविक वार्षिक रिटर्न।',
  },
  {
    term: 'Sec 112A (LTCG)',
    en: 'Up to ₹1.25 lakh of long-term equity gains (>365 days) per financial year are tax-free.',
    hi: 'एक वित्त वर्ष में ₹1.25 लाख तक के लॉन्ग-टर्म इक्विटी लाभ (>365 दिन) कर-मुक्त हैं।',
  },
  {
    term: 'Direct Demat Custody',
    en: 'Shares sit in your own CDSL/NSDL account; SikkaWealth cannot move your money.',
    hi: 'शेयर आपके अपने CDSL/NSDL खाते में रहते हैं; SikkaWealth आपका पैसा नहीं निकाल सकता।',
  },
  {
    term: 'Drift Rebalance',
    en: 'Restores your equity, gold, and debt weights when markets push them beyond your band.',
    hi: 'बाज़ार के उतार-चढ़ाव के बाद इक्विटी, गोल्ड और डेट के तय अनुपात को वापस संतुलित करना।',
  },
];

export const InvestorEducationSheet: React.FC = () => {
  const { investorEducationOpen, closeInvestorEducation } = useWealth();
  const [lang, setLang] = useState<'en' | 'hi'>('en');

  return (
    <Modal
      visible={investorEducationOpen}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={closeInvestorEducation}
    >
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>FISDOM-STYLE BILINGUAL EDUCATION</Text>
            <Text style={styles.title}>Learn &amp; Investor Awareness</Text>
          </View>
          <Pressable onPress={closeInvestorEducation} style={styles.closeBtn}>
            <IconClose size={18} color={TOKENS.colors.textPrimary} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.scroll}>
          <View style={styles.langRow}>
            {(['en', 'hi'] as const).map((code) => (
              <Pressable
                key={code}
                onPress={() => {
                  triggerSelectionHaptic();
                  setLang(code);
                }}
                style={[styles.langChip, lang === code && styles.langChipActive]}
              >
                <Text style={[styles.langText, lang === code && styles.langTextActive]}>
                  {code === 'en' ? 'English' : 'हिन्दी (Hindi)'}
                </Text>
              </Pressable>
            ))}
          </View>

          <SurfaceCard padding={16} style={styles.awarenessCard}>
            <StatusPill label="INVESTOR AWARENESS" tone="emerald" />
            <Text style={styles.awarenessTitle}>
              {lang === 'en' ? 'Samajh Se Investing Simple' : 'समझदारी से निवेश, आसान भाषा में'}
            </Text>
            <Text style={styles.awarenessBody}>
              {lang === 'en'
                ? '• Understand before you invest\n• Choose regulated products in your own Demat\n• Beware of WhatsApp/Telegram stock tips & guaranteed-return fraud'
                : '• निवेश से पहले पूरी जानकारी समझें\n• केवल अपने Demat में विनियमित उत्पाद चुनें\n• WhatsApp/Telegram टिप्स और पक्के रिटर्न के झांसे से सावधान रहें'}
            </Text>
          </SurfaceCard>

          <Text style={styles.sectionHeading}>PLAIN-LANGUAGE JARGON EXPLAINER</Text>
          {JARGON_ITEMS.map((item) => (
            <SurfaceCard key={item.term} padding={14} style={styles.jargonCard}>
              <Text style={styles.jargonTerm}>{item.term}</Text>
              <Text style={styles.jargonBody}>{lang === 'en' ? item.en : item.hi}</Text>
            </SurfaceCard>
          ))}
        </ScrollView>
      </SafeAreaView>
    </Modal>
  );
};

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: TOKENS.colors.canvas },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingTop: 14,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  eyebrow: { fontSize: 10, fontWeight: '700', letterSpacing: 1.0, color: TOKENS.colors.textSecondary },
  title: { fontSize: 21, fontWeight: '700', color: TOKENS.colors.textPrimary, marginTop: 2 },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scroll: { padding: 20, paddingBottom: 40, gap: 14 },
  langRow: { flexDirection: 'row', gap: 8 },
  langChip: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: 999, backgroundColor: TOKENS.colors.groupedFill },
  langChipActive: { backgroundColor: TOKENS.colors.darkCard },
  langText: { fontSize: 12, fontWeight: '700', color: TOKENS.colors.textSecondary },
  langTextActive: { color: TOKENS.colors.chartreuse },
  awarenessCard: { backgroundColor: TOKENS.colors.emeraldSoft, gap: 8 },
  awarenessTitle: { fontSize: 17, fontWeight: '700', color: TOKENS.colors.textPrimary },
  awarenessBody: { fontSize: 13, lineHeight: 20, color: TOKENS.colors.textPrimary },
  sectionHeading: { fontSize: 11, fontWeight: '700', letterSpacing: 0.9, color: TOKENS.colors.textSecondary },
  jargonCard: { gap: 4 },
  jargonTerm: { fontSize: 14, fontWeight: '700', color: TOKENS.colors.textPrimary },
  jargonBody: { fontSize: 13, lineHeight: 18, color: TOKENS.colors.textSecondary },
});
